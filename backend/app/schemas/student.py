from typing import List, Optional, Dict, Any
from pydantic import BaseModel, Field


class StudentSkillInput(BaseModel):
    skill_name: str = Field(..., description="Name of the skill, e.g., 'Python'")
    proficiency_level: float = Field(..., ge=1.0, le=5.0, description="Proficiency level from 1.0 (Novice) to 5.0 (Expert)")


class AssessmentRequest(BaseModel):
    full_name: str = Field("BCA Student", description="Student's name")
    education_level: str = Field("BCA", description="Degree or program, e.g., BCA, B.Tech, MCA")
    graduation_year: int = Field(2026, ge=2000, le=2100, description="Anticipated graduation year")
    experience_level: str = Field("Beginner", description="Experience level: Beginner, Intermediate, Advanced")
    preferred_domain: str = Field("Data & Artificial Intelligence", description="Primary area of career interest")
    interests: List[str] = Field(default_factory=list, description="List of personal or academic interests")
    projects_summary: Optional[str] = Field("", description="Summary of academic or personal projects")
    certifications: List[str] = Field(default_factory=list, description="List of relevant certifications completed")
    skills: List[StudentSkillInput] = Field(..., min_length=0, description="List of technical and soft skills with proficiency levels")
    top_n: int = Field(5, ge=1, le=15, description="Number of top career recommendations to return")
