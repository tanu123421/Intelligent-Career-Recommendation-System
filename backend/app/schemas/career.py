from typing import List, Optional, Any
from pydantic import BaseModel, ConfigDict


class SkillResponse(BaseModel):
    id: int
    name: str
    category: str
    description: Optional[str] = ""

    model_config = ConfigDict(from_attributes=True)


class CareerSkillDetail(BaseModel):
    skill_name: str
    category: str
    required_level: float
    importance: float
    is_core: bool


class RoadmapStageResponse(BaseModel):
    stage_order: int
    stage_title: str
    estimated_weeks: int
    topics: List[str]
    recommended_courses: List[str]
    hands_on_projects: List[str]

    model_config = ConfigDict(from_attributes=True)


class CareerSummaryResponse(BaseModel):
    id: int
    slug: str
    title: str
    category: str
    short_description: str
    salary_range: str
    job_outlook: str
    primary_domains: List[str]
    skill_count: int

    model_config = ConfigDict(from_attributes=True)


class CareerDetailResponse(BaseModel):
    id: int
    slug: str
    title: str
    category: str
    short_description: str
    full_description: str
    salary_range: str
    job_outlook: str
    primary_domains: List[str]
    skills: List[CareerSkillDetail]
    roadmaps: List[RoadmapStageResponse]

    model_config = ConfigDict(from_attributes=True)
