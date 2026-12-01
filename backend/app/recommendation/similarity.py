"""
Secondary ML Benchmark: TF-IDF Vectorizer + Cosine Similarity.
Provides a content-based vector similarity benchmark alongside the primary
explainable weighted skill-matching recommendation engine.
"""

from typing import List, Dict, Any, Optional
import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity


class TFIDFSimilarityEngine:
    """
    Computes text-based vector similarity between a student profile
    and career profiles using TF-IDF and Cosine Similarity.
    """

    def __init__(self):
        self.vectorizer = TfidfVectorizer(
            stop_words="english",
            token_pattern=r"(?u)\b[a-zA-Z0-9_+#.-]+\b",
            ngram_range=(1, 2),
            lowercase=True
        )
        self.is_fitted = False
        self.career_slugs: List[str] = []
        self.career_matrix = None

    @staticmethod
    def build_career_document(career: Any) -> str:
        """
        Synthesizes a rich text document for a career from its metadata,
        domain tags, descriptions, and mapped skills weighted by importance.
        """
        parts = [
            career.title,
            career.title,  # Repeat title for emphasis
            career.category,
            career.short_description or "",
            career.full_description or "",
        ]

        if hasattr(career, "primary_domains") and career.primary_domains:
            parts.extend(career.primary_domains)

        # Append skills, repeated proportionally by importance weight
        if hasattr(career, "skills") and career.skills:
            for cs in career.skills:
                skill_name = cs.skill.name if hasattr(cs, "skill") and cs.skill else ""
                if skill_name:
                    repeat_count = max(1, int(round(getattr(cs, "importance", 2.0))))
                    parts.extend([skill_name] * repeat_count)

        return " ".join(part for part in parts if part).strip()

    @staticmethod
    def build_student_document(student_data: Dict[str, Any]) -> str:
        """
        Synthesizes a query document from student assessment fields.
        Safely handles empty, missing, or malformed inputs.
        """
        parts = []

        preferred_domain = student_data.get("preferred_domain")
        if preferred_domain:
            parts.extend([str(preferred_domain), str(preferred_domain)])

        interests = student_data.get("interests", [])
        if isinstance(interests, list):
            parts.extend(str(item) for item in interests if item)

        projects_summary = student_data.get("projects_summary")
        if projects_summary:
            parts.append(str(projects_summary))

        certifications = student_data.get("certifications", [])
        if isinstance(certifications, list):
            parts.extend(str(item) for item in certifications if item)

        skills = student_data.get("skills", [])
        if isinstance(skills, list):
            for s in skills:
                if isinstance(s, dict):
                    name = s.get("skill_name") or s.get("name")
                    level = float(s.get("proficiency_level") or s.get("level") or 1.0)
                elif hasattr(s, "skill_name") and hasattr(s, "proficiency_level"):
                    name = s.skill_name
                    level = float(s.proficiency_level)
                else:
                    name = str(s)
                    level = 1.0

                if name:
                    # Repeat higher-proficiency skills more for TF-IDF weight
                    repeat = max(1, min(5, int(round(level))))
                    parts.extend([str(name)] * repeat)

        return " ".join(parts).strip()

    def fit(self, careers: List[Any]) -> None:
        """Fit TF-IDF matrix on all active career documents."""
        if not careers:
            self.is_fitted = False
            self.career_slugs = []
            self.career_matrix = None
            return

        documents = [self.build_career_document(c) for c in careers]
        self.career_slugs = [c.slug for c in careers]
        
        # Guard against all documents being empty
        if not any(doc.strip() for doc in documents):
            self.is_fitted = False
            return

        self.career_matrix = self.vectorizer.fit_transform(documents)
        self.is_fitted = True

    def calculate_similarities(
        self,
        student_data: Dict[str, Any],
        careers: List[Any]
    ) -> Dict[str, float]:
        """
        Calculate cosine similarity percentage (0.0 to 100.0) between student
        query vector and each career document.
        Returns a dictionary mapping career slug -> similarity score.
        """
        # Default all to 0.0 in case of empty data or unfitted model
        default_scores = {c.slug: 0.0 for c in careers}

        if not careers:
            return default_scores

        student_doc = self.build_student_document(student_data)
        if not student_doc.strip():
            return default_scores

        # Ensure model is fitted
        current_slugs = [c.slug for c in careers]
        if not self.is_fitted or current_slugs != self.career_slugs:
            self.fit(careers)

        if not self.is_fitted or self.career_matrix is None:
            return default_scores

        try:
            student_vector = self.vectorizer.transform([student_doc])
            # If student vector is completely zero (no overlapping vocabulary)
            if student_vector.nnz == 0:
                return default_scores

            sims = cosine_similarity(student_vector, self.career_matrix)[0]
            scores = {}
            for slug, sim in zip(self.career_slugs, sims):
                score_pct = float(np.clip(sim * 100.0, 0.0, 100.0))
                scores[slug] = round(score_pct, 2)
            return scores
        except Exception:
            # Fallback safely to 0.0 without crashing the main recommendation flow
            return default_scores
