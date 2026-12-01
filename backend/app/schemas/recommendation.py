from typing import List, Optional, Dict, Any
from pydantic import BaseModel, Field


class SkillMatchItem(BaseModel):
    skill_name: str
    student_level: float
    required_level: float
    match_ratio: float
    importance: float
    is_core: bool
    status: str  # "matched", "partially_matched", "missing"


class SkillGapItem(BaseModel):
    skill_name: str
    student_level: float
    required_level: float
    gap: float
    importance: float
    is_core: bool
    priority: str  # "Critical", "High", "Medium", "Low"


class CareerRecommendationItem(BaseModel):
    career_id: int
    slug: str
    title: str
    category: str
    short_description: str
    salary_range: str
    job_outlook: str
    primary_domains: List[str]
    
    # Core explainable deterministic match metric
    match_percentage: float = Field(..., description="Weighted skill match score (0.0 to 100.0%)")
    
    # Secondary ML benchmark similarity metric
    ml_similarity_score: float = Field(..., description="TF-IDF + Cosine vector similarity score (0.0 to 100.0%)")
    
    # Skill breakdown
    matched_skills: List[SkillMatchItem] = Field(default_factory=list)
    partially_matched_skills: List[SkillMatchItem] = Field(default_factory=list)
    missing_skills: List[SkillMatchItem] = Field(default_factory=list)
    
    # Strengths and actionable skill gaps
    strengths: List[str] = Field(default_factory=list)
    skill_gaps: List[SkillGapItem] = Field(default_factory=list)
    
    # Explainable textual rationale
    explanation: str


class AssessmentResponse(BaseModel):
    recommendation_id: Optional[int] = None
    student_id: Optional[str] = None
    student_name: str
    education_level: str
    preferred_domain: str
    top_recommendation: Optional[CareerRecommendationItem] = None
    recommendations: List[CareerRecommendationItem] = Field(default_factory=list)
    total_evaluated_careers: int
    engine_type: str = "Explainable Weighted Matching + ML Cosine Benchmark"
