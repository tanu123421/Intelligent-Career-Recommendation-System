"""
Core Explainable Career Recommendation Engine.
Calculates deterministic weighted skill-matching percentages, performs skill-gap
analysis with prioritized remediation, extracts student strengths, integrates secondary
TF-IDF vector similarity benchmarks, and generates explainable advisory narratives.
"""

from typing import List, Dict, Any, Optional, Tuple, Union
import logging
from sqlalchemy.orm import Session

from backend.app.models.career import Career
from backend.app.models.career_skill import CareerSkill
from backend.app.models.skill import Skill
from backend.app.models.student import Student, StudentSkill
from backend.app.models.recommendation import Recommendation
from backend.app.schemas.student import AssessmentRequest, StudentSkillInput
from backend.app.schemas.recommendation import (
    AssessmentResponse,
    CareerRecommendationItem,
    SkillMatchItem,
    SkillGapItem
)
from backend.app.recommendation.similarity import TFIDFSimilarityEngine

logger = logging.getLogger("career_system.recommendation_engine")


class CareerRecommendationEngine:
    """
    Deterministic, explainable recommendation engine for students.
    Uses SQLAlchemy ORM models and mathematically grounded skill weighting.
    """

    def __init__(self, db: Session):
        self.db = db
        self.ml_engine = TFIDFSimilarityEngine()

    @staticmethod
    def normalize_skill_name(name: str) -> str:
        """Strip and lowercase skill names for robust case-insensitive matching."""
        if not name:
            return ""
        return " ".join(name.strip().lower().split())

    @staticmethod
    def clamp_level(level: Any, default: float = 1.0) -> float:
        """Clamp proficiency level within valid 1.0 to 5.0 boundary."""
        try:
            val = float(level)
            return max(1.0, min(5.0, val))
        except (ValueError, TypeError):
            return default

    def extract_student_skills(
        self,
        assessment: Union[AssessmentRequest, Dict[str, Any]]
    ) -> Dict[str, float]:
        """
        Extract a normalized dictionary mapping {normalized_skill_name: clamped_level}.
        Handles both AssessmentRequest Pydantic objects and raw dicts.
        """
        student_skills_map: Dict[str, float] = {}

        if isinstance(assessment, AssessmentRequest):
            raw_skills = assessment.skills
        elif isinstance(assessment, dict):
            raw_skills = assessment.get("skills", [])
        else:
            raw_skills = []

        for item in raw_skills:
            if isinstance(item, StudentSkillInput):
                name = self.normalize_skill_name(item.skill_name)
                level = self.clamp_level(item.proficiency_level)
            elif isinstance(item, dict):
                name = self.normalize_skill_name(item.get("skill_name") or item.get("name", ""))
                level = self.clamp_level(item.get("proficiency_level") or item.get("level", 1.0))
            elif hasattr(item, "skill_name") and hasattr(item, "proficiency_level"):
                name = self.normalize_skill_name(getattr(item, "skill_name"))
                level = self.clamp_level(getattr(item, "proficiency_level"))
            else:
                continue

            if name:
                # If duplicate provided, take highest reported level
                student_skills_map[name] = max(student_skills_map.get(name, 0.0), level)

        return student_skills_map

    @staticmethod
    def determine_gap_priority(
        is_core: bool,
        importance: float,
        gap: float
    ) -> str:
        """
        Determine actionable priority for a skill gap:
        - Critical: Core or high-importance skill with substantial gap (>= 2.0)
        - High: Core skill or importance >= 2.5, or large gap
        - Medium: Moderate importance (>= 2.0) or moderate gap
        - Low: Nice-to-have or minor gap
        """
        if (is_core or importance >= 3.0) and gap >= 2.0:
            return "Critical"
        if is_core or importance >= 2.5 or gap >= 2.0:
            return "High"
        if importance >= 2.0 or gap >= 1.0:
            return "Medium"
        return "Low"

    def evaluate_career_match(
        self,
        career: Career,
        student_skills_map: Dict[str, float],
        student_domain: str = ""
    ) -> Tuple[float, List[SkillMatchItem], List[SkillMatchItem], List[SkillMatchItem], List[SkillGapItem], List[str]]:
        """
        Compute deterministic weighted match score and detailed skill breakdowns for a career.
        Formula:
          Total Potential Weight = sum(importance for each career skill)
          Earned Weight = sum(match_ratio * importance)
          Match Percentage = (Earned Weight / Total Potential Weight) * 100
        """
        career_skills: List[CareerSkill] = career.skills or []
        if not career_skills:
            return 0.0, [], [], [], [], []

        total_weight = 0.0
        earned_weight = 0.0

        matched_skills: List[SkillMatchItem] = []
        partially_matched_skills: List[SkillMatchItem] = []
        missing_skills: List[SkillMatchItem] = []
        skill_gaps: List[SkillGapItem] = []
        strengths: List[str] = []

        for cs in career_skills:
            skill_name = cs.skill.name if cs.skill else "Unknown Skill"
            norm_name = self.normalize_skill_name(skill_name)
            req_level = float(cs.required_level)
            importance = float(cs.importance)
            is_core = bool(cs.is_core)

            total_weight += importance

            student_level = student_skills_map.get(norm_name, 0.0)

            if student_level <= 0.0:
                # Skill is missing
                match_ratio = 0.0
                gap = req_level
                status = "missing"
                priority = self.determine_gap_priority(is_core, importance, gap)

                item = SkillMatchItem(
                    skill_name=skill_name,
                    student_level=0.0,
                    required_level=req_level,
                    match_ratio=0.0,
                    importance=importance,
                    is_core=is_core,
                    status=status
                )
                missing_skills.append(item)
                skill_gaps.append(
                    SkillGapItem(
                        skill_name=skill_name,
                        student_level=0.0,
                        required_level=req_level,
                        gap=round(gap, 2),
                        importance=importance,
                        is_core=is_core,
                        priority=priority
                    )
                )

            elif student_level >= req_level:
                # Fully matched or exceeded
                match_ratio = 1.0
                earned_weight += match_ratio * importance
                status = "matched"

                item = SkillMatchItem(
                    skill_name=skill_name,
                    student_level=round(student_level, 2),
                    required_level=req_level,
                    match_ratio=1.0,
                    importance=importance,
                    is_core=is_core,
                    status=status
                )
                matched_skills.append(item)
                strengths.append(f"{skill_name} (Proficiency: {student_level:.1f}/{req_level:.1f})")

            else:
                # Partially matched
                match_ratio = round(student_level / req_level, 4)
                earned_weight += match_ratio * importance
                gap = round(req_level - student_level, 2)
                status = "partially_matched"
                priority = self.determine_gap_priority(is_core, importance, gap)

                item = SkillMatchItem(
                    skill_name=skill_name,
                    student_level=round(student_level, 2),
                    required_level=req_level,
                    match_ratio=round(match_ratio, 2),
                    importance=importance,
                    is_core=is_core,
                    status=status
                )
                partially_matched_skills.append(item)

                if student_level >= 3.0:
                    strengths.append(f"Working foundation in {skill_name} ({student_level:.1f}/{req_level:.1f})")

                skill_gaps.append(
                    SkillGapItem(
                        skill_name=skill_name,
                        student_level=round(student_level, 2),
                        required_level=req_level,
                        gap=gap,
                        importance=importance,
                        is_core=is_core,
                        priority=priority
                    )
                )

        match_pct = (earned_weight / total_weight) * 100.0 if total_weight > 0 else 0.0
        match_pct = round(min(100.0, max(0.0, match_pct)), 2)

        # Sort skill gaps by priority severity: Critical -> High -> Medium -> Low, then by gap descending
        priority_order = {"Critical": 0, "High": 1, "Medium": 2, "Low": 3}
        skill_gaps.sort(key=lambda g: (priority_order.get(g.priority, 4), -g.gap))

        return match_pct, matched_skills, partially_matched_skills, missing_skills, skill_gaps, strengths

    @staticmethod
    def generate_explanation(
        career_title: str,
        match_percentage: float,
        matched_count: int,
        total_skills: int,
        strengths: List[str],
        skill_gaps: List[SkillGapItem],
        domain_aligned: bool
    ) -> str:
        """Synthesize a transparent, explainable narrative summary for student guidance."""
        if total_skills == 0:
            return f"Curriculum mapping for {career_title} is currently being updated."

        domain_clause = " Domain aligns directly with your stated preferences." if domain_aligned else ""

        if match_percentage >= 80.0:
            tone = "Strong direct match."
        elif match_percentage >= 55.0:
            tone = "Competitive candidate profile with high transition potential."
        elif match_percentage >= 30.0:
            tone = "Moderate match. Has foundational skills with actionable learning gaps."
        elif match_percentage > 0.0:
            tone = "Early-stage alignment. Core prerequisite skills required."
        else:
            top_cores = [g.skill_name for g in skill_gaps if g.is_core][:3]
            cores_str = ", ".join(top_cores) if top_cores else "introductory coursework"
            return (
                f"No overlapping technical skills identified for {career_title} in this assessment.{domain_clause} "
                f"Begin your preparation by establishing foundational proficiency in {cores_str}."
            )

        strengths_str = f" Demonstrated competency in {', '.join([s.split(' (')[0] for s in strengths[:3]])}." if strengths else ""
        
        critical_gaps = [g.skill_name for g in skill_gaps if g.priority in ("Critical", "High")][:3]
        gaps_str = f" Targeted upskilling recommended in {', '.join(critical_gaps)}." if critical_gaps else " Skill requirements largely satisfied."

        return (
            f"{tone} Matches {matched_count} of {total_skills} target career competencies "
            f"({match_percentage:.1f}% weighted score).{domain_clause}{strengths_str}{gaps_str}"
        )

    def evaluate(
        self,
        assessment: Union[AssessmentRequest, Dict[str, Any]],
        top_n: int = 5
    ) -> AssessmentResponse:
        """
        Evaluate student assessment against all active careers in the database.
        Returns complete AssessmentResponse schema with explainable breakdowns.
        """
        # 1. Parse student metadata
        if isinstance(assessment, AssessmentRequest):
            student_name = assessment.full_name or "Student"
            education_level = assessment.education_level or "BCA"
            preferred_domain = assessment.preferred_domain or ""
            assessment_dict = assessment.model_dump()
            top_n = assessment.top_n or top_n
        elif isinstance(assessment, dict):
            student_name = assessment.get("full_name") or "Student"
            education_level = assessment.get("education_level") or "BCA"
            preferred_domain = assessment.get("preferred_domain") or ""
            assessment_dict = assessment
            top_n = int(assessment.get("top_n", top_n))
        else:
            student_name = "Student"
            education_level = "BCA"
            preferred_domain = ""
            assessment_dict = {}

        top_n = max(1, min(15, top_n))

        # 2. Extract normalized student skills
        student_skills_map = self.extract_student_skills(assessment)

        # 3. Fetch all active careers from database
        careers = self.db.query(Career).filter(Career.is_active == True).all()

        # 4. Calculate secondary ML cosine similarity scores
        ml_scores = self.ml_engine.calculate_similarities(assessment_dict, careers)

        # 5. Evaluate each career
        evaluated_items: List[CareerRecommendationItem] = []

        for career in careers:
            match_pct, matched, partially, missing, gaps, strengths = self.evaluate_career_match(
                career=career,
                student_skills_map=student_skills_map,
                student_domain=preferred_domain
            )

            # Check domain alignment
            domain_aligned = False
            if preferred_domain:
                pref_norm = preferred_domain.strip().lower()
                cat_norm = (career.category or "").strip().lower()
                domains_norm = [d.strip().lower() for d in (career.primary_domains or [])]
                if pref_norm in cat_norm or cat_norm in pref_norm or any(pref_norm in d or d in pref_norm for d in domains_norm):
                    domain_aligned = True

            explanation = self.generate_explanation(
                career_title=career.title,
                match_percentage=match_pct,
                matched_count=len(matched) + len(partially),
                total_skills=len(career.skills or []),
                strengths=strengths,
                skill_gaps=gaps,
                domain_aligned=domain_aligned
            )

            ml_sim = ml_scores.get(career.slug, 0.0)

            item = CareerRecommendationItem(
                career_id=career.id,
                slug=career.slug,
                title=career.title,
                category=career.category,
                short_description=career.short_description,
                salary_range=career.salary_range,
                job_outlook=career.job_outlook,
                primary_domains=career.primary_domains or [],
                match_percentage=match_pct,
                ml_similarity_score=ml_sim,
                matched_skills=matched,
                partially_matched_skills=partially,
                missing_skills=missing,
                strengths=strengths,
                skill_gaps=gaps,
                explanation=explanation
            )
            # Store temporary helper attribute for ranking
            item._domain_aligned = domain_aligned  # type: ignore
            evaluated_items.append(item)

        # 6. Deterministic Multi-Tier Ranking
        # Primary: match_percentage DESC
        # Secondary: domain_aligned DESC
        # Tertiary: ml_similarity_score DESC
        # Quaternary: career title ASC (ensures 100% deterministic reproducibility)
        evaluated_items.sort(
            key=lambda x: (
                -x.match_percentage,
                -1 if getattr(x, "_domain_aligned", False) else 0,
                -x.ml_similarity_score,
                x.title
            )
        )

        ranked_recommendations = evaluated_items[:top_n]
        top_rec = ranked_recommendations[0] if ranked_recommendations else None

        return AssessmentResponse(
            recommendation_id=None,
            student_id=None,
            student_name=student_name,
            education_level=education_level,
            preferred_domain=preferred_domain,
            top_recommendation=top_rec,
            recommendations=ranked_recommendations,
            total_evaluated_careers=len(careers),
            engine_type="Explainable Weighted Matching + ML Cosine Benchmark"
        )

    def evaluate_and_save(
        self,
        assessment: AssessmentRequest,
        db: Optional[Session] = None
    ) -> AssessmentResponse:
        """
        Evaluate assessment, persist Student, StudentSkills, and Recommendation snapshot
        to the database, and return complete AssessmentResponse with IDs.
        """
        session = db or self.db
        response = self.evaluate(assessment)

        try:
            # 1. Create Student record
            student = Student(
                full_name=assessment.full_name or "Student",
                education_level=assessment.education_level or "BCA",
                graduation_year=int(assessment.graduation_year or 2026),
                experience_level=assessment.experience_level or "Beginner",
                preferred_domain=assessment.preferred_domain or "General",
                interests=assessment.interests or [],
                projects_summary=assessment.projects_summary or "",
                certifications=assessment.certifications or []
            )
            session.add(student)
            session.flush()

            # 2. Persist Student Skills
            all_skills = session.query(Skill).all()
            skill_lookup = {self.normalize_skill_name(s.name): s.id for s in all_skills}

            for s_in in assessment.skills:
                norm = self.normalize_skill_name(s_in.skill_name)
                skill_id = skill_lookup.get(norm)
                if skill_id:
                    st_skill = StudentSkill(
                        student_id=student.id,
                        skill_id=skill_id,
                        proficiency_level=self.clamp_level(s_in.proficiency_level)
                    )
                    session.add(st_skill)

            # 3. Create Recommendation Record
            top_career_id = response.top_recommendation.career_id if response.top_recommendation else None
            rec = Recommendation(
                student_id=student.id,
                top_career_id=top_career_id,
                assessment_data=assessment.model_dump(),
                results_data=response.model_dump()
            )
            session.add(rec)
            session.commit()
            session.refresh(rec)

            response.student_id = student.id
            response.recommendation_id = rec.id

        except Exception as e:
            session.rollback()
            logger.error("Failed to persist recommendation assessment: %s", str(e))
            # Still return evaluated response even if database persistence fails

        return response
