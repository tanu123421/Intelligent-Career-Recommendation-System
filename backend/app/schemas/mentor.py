"""
Pydantic Schemas for AI Career Mentor.
Defines structured request and response contracts for personalized career guidance,
offline rule engine fallbacks, and learning plans.
"""

from typing import List, Optional, Dict, Any
from pydantic import BaseModel, Field, ConfigDict
from backend.app.schemas.student import StudentSkillInput


class MentorQueryRequest(BaseModel):
    """Request payload for Career Mentor advice."""
    career_slug: str = Field(..., description="Slug of the target career profile (e.g. 'data-scientist')")
    prompt_type: str = Field(
        "explain_match",
        description="Type of guidance requested: 'explain_match', 'learning_plan_30_days', 'project_ideas', 'skill_gap_guidance', 'interview_prep', 'resume_portfolio', 'custom'"
    )
    custom_query: Optional[str] = Field(
        None,
        max_length=500,
        description="Optional custom student question (max 500 characters)"
    )

    # Student context (optional, can be passed directly or derived from assessment)
    student_name: Optional[str] = Field("Student", max_length=150)
    education_level: Optional[str] = Field("BCA", max_length=100)
    experience_level: Optional[str] = Field("Beginner", max_length=50)
    preferred_domain: Optional[str] = Field("", max_length=100)
    interests: List[str] = Field(default_factory=list)
    projects_summary: Optional[str] = Field("", max_length=1000)
    certifications: List[str] = Field(default_factory=list)
    skills: List[StudentSkillInput] = Field(default_factory=list)

    # Optional reference to existing saved recommendation ID
    recommendation_id: Optional[int] = None

    model_config = ConfigDict(from_attributes=True)


class MentorPromptOption(BaseModel):
    """Available mentor prompt template chip."""
    prompt_type: str
    title: str
    description: str
    icon_name: str


class MentorResponse(BaseModel):
    """Grounded advice response from Career Mentor (Gemini or Offline Rule Engine)."""
    career_title: str
    career_slug: str
    prompt_type: str
    provider: str = Field(..., description="'gemini' if generated via Google GenAI, 'offline_rule_engine' if fallback")
    model_used: Optional[str] = None
    advice_markdown: str = Field(..., description="Formatted markdown guidance grounded in assessment and curriculum")
    actionable_steps: List[str] = Field(default_factory=list, description="Top actionable bullet points")
    suggested_resources: List[str] = Field(default_factory=list, description="Recommended learning resources and projects")
    disclaimer: str = Field(..., description="Standard academic / AI disclaimer")
    timestamp: str

    model_config = ConfigDict(from_attributes=True)
