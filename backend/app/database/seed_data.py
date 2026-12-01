import json
import logging
from pathlib import Path
from typing import Dict, Any, Optional
from sqlalchemy.orm import Session
from backend.app.models.skill import Skill
from backend.app.models.career import Career
from backend.app.models.career_skill import CareerSkill
from backend.app.models.roadmap import LearningRoadmap

logger = logging.getLogger("career_system.seeder")


def get_seed_dir() -> Path:
    """Resolve directory containing seed JSON files."""
    # Try relative to this file: backend/app/database/ -> project_root/database/seed/
    current_file = Path(__file__).resolve()
    project_root = current_file.parent.parent.parent.parent
    seed_dir = project_root / "database" / "seed"
    if seed_dir.exists():
        return seed_dir
    # Fallback to local working directory
    fallback = Path("database/seed")
    if fallback.exists():
        return fallback.resolve()
    raise FileNotFoundError(f"Seed data directory not found at {seed_dir} or {fallback}")


def seed_database(db: Session, force_reload: bool = False) -> Dict[str, Any]:
    """
    Populate database from external JSON seed files (database/seed/skills.json & careers.json).
    Ensures zero hardcoding in Python logic and idempotency.
    """
    seed_dir = get_seed_dir()
    skills_file = seed_dir / "skills.json"
    careers_file = seed_dir / "careers.json"

    if not skills_file.exists() or not careers_file.exists():
        raise FileNotFoundError(f"Seed files missing in {seed_dir}")

    existing_skills_count = db.query(Skill).count()
    existing_careers_count = db.query(Career).count()

    if existing_skills_count > 0 and existing_careers_count > 0 and not force_reload:
        logger.info("Database already seeded. Skipping initial seeding.")
        return {
            "status": "already_seeded",
            "skills_count": existing_skills_count,
            "careers_count": existing_careers_count
        }

    if force_reload:
        logger.warning("Force reload requested. Clearing existing careers and skills data...")
        db.query(CareerSkill).delete()
        db.query(LearningRoadmap).delete()
        db.query(Career).delete()
        db.query(Skill).delete()
        db.commit()

    # 1. Load and Seed Skills
    with open(skills_file, "r", encoding="utf-8") as f:
        skills_data = json.load(f)

    skill_lookup: Dict[str, Skill] = {}
    for item in skills_data:
        skill = db.query(Skill).filter(Skill.name == item["name"]).first()
        if not skill:
            skill = Skill(
                name=item["name"],
                category=item["category"],
                description=item.get("description", "")
            )
            db.add(skill)
            db.flush()
        skill_lookup[item["name"].strip().lower()] = skill

    db.commit()
    logger.info("Seeded %d skills", len(skill_lookup))

    # 2. Load and Seed Careers, CareerSkills & Roadmaps
    with open(careers_file, "r", encoding="utf-8") as f:
        careers_data = json.load(f)

    total_mappings = 0
    total_roadmaps = 0

    for c_data in careers_data:
        career = db.query(Career).filter(Career.slug == c_data["slug"]).first()
        if not career:
            career = Career(
                slug=c_data["slug"],
                title=c_data["title"],
                category=c_data["category"],
                short_description=c_data["short_description"],
                full_description=c_data["full_description"],
                salary_range=c_data["salary_range"],
                job_outlook=c_data["job_outlook"],
                primary_domains=c_data.get("primary_domains", []),
                is_active=True
            )
            db.add(career)
            db.flush()

        # Add Career Skills
        for s_mapping in c_data.get("skills", []):
            s_name = s_mapping["skill_name"].strip().lower()
            target_skill = skill_lookup.get(s_name)
            if not target_skill:
                # Skill might be in database from another case
                target_skill = db.query(Skill).filter(Skill.name.ilike(s_name)).first()
            
            if target_skill:
                existing_cs = db.query(CareerSkill).filter(
                    CareerSkill.career_id == career.id,
                    CareerSkill.skill_id == target_skill.id
                ).first()

                if not existing_cs:
                    career_skill = CareerSkill(
                        career_id=career.id,
                        skill_id=target_skill.id,
                        required_level=float(s_mapping.get("required_level", 3.0)),
                        importance=float(s_mapping.get("importance", 2.0)),
                        is_core=bool(s_mapping.get("is_core", False))
                    )
                    db.add(career_skill)
                    total_mappings += 1

        # Add Learning Roadmaps
        for r_stage in c_data.get("roadmaps", []):
            existing_stage = db.query(LearningRoadmap).filter(
                LearningRoadmap.career_id == career.id,
                LearningRoadmap.stage_order == r_stage["stage_order"]
            ).first()

            if not existing_stage:
                roadmap_stage = LearningRoadmap(
                    career_id=career.id,
                    stage_order=int(r_stage["stage_order"]),
                    stage_title=r_stage["stage_title"],
                    estimated_weeks=int(r_stage.get("estimated_weeks", 4)),
                    topics=r_stage.get("topics", []),
                    recommended_courses=r_stage.get("recommended_courses", []),
                    hands_on_projects=r_stage.get("hands_on_projects", [])
                )
                db.add(roadmap_stage)
                total_roadmaps += 1

    db.commit()
    logger.info("Seeded %d careers with %d skill mappings and %d roadmap stages",
                len(careers_data), total_mappings, total_roadmaps)

    return {
        "status": "success",
        "skills_count": db.query(Skill).count(),
        "careers_count": db.query(Career).count(),
        "mappings_count": db.query(CareerSkill).count(),
        "roadmaps_count": db.query(LearningRoadmap).count()
    }
