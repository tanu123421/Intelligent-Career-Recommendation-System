"""
Careers and Skills API Endpoints.
Provides career catalog exploration, detailed learning roadmap endpoints, and skill queries.
"""

from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.orm import Session

from backend.app.database.session import get_db
from backend.app.models.career import Career
from backend.app.models.skill import Skill
from backend.app.schemas.career import (
    CareerSummaryResponse,
    CareerDetailResponse,
    CareerSkillDetail,
    RoadmapStageResponse,
    SkillResponse
)

router = APIRouter(tags=["Careers & Skills"])


@router.get(
    "/careers",
    response_model=List[CareerSummaryResponse],
    summary="List all Career Profiles"
)
def list_careers(
    category: Optional[str] = Query(None, description="Filter by category"),
    db: Session = Depends(get_db)
):
    """Retrieve catalog of all active careers with summary metadata and skill counts."""
    query = db.query(Career).filter(Career.is_active == True)
    if category:
        query = query.filter(Career.category.ilike(f"%{category}%"))

    careers = query.order_by(Career.title.asc()).all()

    results = []
    for c in careers:
        results.append(
            CareerSummaryResponse(
                id=c.id,
                slug=c.slug,
                title=c.title,
                category=c.category,
                short_description=c.short_description,
                salary_range=c.salary_range,
                job_outlook=c.job_outlook,
                primary_domains=c.primary_domains or [],
                skill_count=len(c.skills or [])
            )
        )
    return results


@router.get(
    "/careers/{slug}",
    response_model=CareerDetailResponse,
    summary="Get Detailed Career Profile by Slug"
)
def get_career_by_slug(
    slug: str,
    db: Session = Depends(get_db)
):
    """Retrieve complete career profile including required skills, weights, and learning roadmaps."""
    career = db.query(Career).filter(Career.slug == slug).first()
    if not career:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Career profile with slug '{slug}' not found."
        )

    skills_data = []
    for cs in career.skills or []:
        skills_data.append(
            CareerSkillDetail(
                skill_name=cs.skill.name if cs.skill else "Unknown",
                category=cs.skill.category if cs.skill else "General",
                required_level=cs.required_level,
                importance=cs.importance,
                is_core=cs.is_core
            )
        )

    roadmaps_data = []
    for r in career.roadmaps or []:
        roadmaps_data.append(
            RoadmapStageResponse(
                stage_order=r.stage_order,
                stage_title=r.stage_title,
                estimated_weeks=r.estimated_weeks,
                topics=r.topics or [],
                recommended_courses=r.recommended_courses or [],
                hands_on_projects=r.hands_on_projects or []
            )
        )

    return CareerDetailResponse(
        id=career.id,
        slug=career.slug,
        title=career.title,
        category=career.category,
        short_description=career.short_description,
        full_description=career.full_description,
        salary_range=career.salary_range,
        job_outlook=career.job_outlook,
        primary_domains=career.primary_domains or [],
        skills=skills_data,
        roadmaps=roadmaps_data
    )


@router.get(
    "/skills",
    response_model=List[SkillResponse],
    summary="List all Standard Skills in Knowledge Base"
)
def list_skills(
    category: Optional[str] = Query(None, description="Filter skills by category"),
    db: Session = Depends(get_db)
):
    """Retrieve all standard technical and domain skills available for student assessment."""
    query = db.query(Skill)
    if category:
        query = query.filter(Skill.category.ilike(f"%{category}%"))

    skills = query.order_by(Skill.category.asc(), Skill.name.asc()).all()
    return skills
