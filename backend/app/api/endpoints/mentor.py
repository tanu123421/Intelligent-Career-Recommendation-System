"""
AI Career Mentor API Endpoints.
Provides grounded career mentorship advice, 30-day learning sprints,
project recommendations, and interview preparation guidance.
"""

from typing import List, Dict, Any
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from backend.app.database.session import get_db
from backend.app.schemas.mentor import MentorQueryRequest, MentorResponse, MentorPromptOption
from backend.app.ai.mentor import CareerMentorService
from backend.app.config import settings

router = APIRouter(prefix="/mentor", tags=["AI Career Mentor"])

mentor_service = CareerMentorService()


@router.post(
    "/advice",
    response_model=MentorResponse,
    status_code=status.HTTP_200_OK,
    summary="Get Grounded AI Career Mentorship Guidance"
)
def get_career_mentor_advice(
    request: MentorQueryRequest,
    db: Session = Depends(get_db)
):
    """
    Generate personalized academic and technical career guidance.
    Uses Google Gemini if configured; automatically falls back to the deterministic
    offline curriculum engine if the API key is not provided or unavailable.
    """
    try:
        response = mentor_service.generate_advice(db, request)
        return response
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Mentor guidance generation failed: {str(e)}"
        )


@router.get(
    "/prompts",
    response_model=List[MentorPromptOption],
    summary="Get Available Mentor Prompt Templates"
)
def get_mentor_prompt_templates():
    """Retrieve predefined guidance prompt chips for the mentor panel."""
    return mentor_service.get_prompt_options()


@router.get(
    "/status",
    summary="Get Career Mentor Provider Status"
)
def get_mentor_status():
    """Check whether Gemini AI is active or running in offline fallback mode."""
    return {
        "gemini_configured": mentor_service.is_configured,
        "mode": "gemini_generative_ai" if mentor_service.is_configured else "offline_fallback_mode",
        "model": settings.GEMINI_MODEL if mentor_service.is_configured else "rule_engine_offline",
        "description": "Google Gemini Generative AI active" if mentor_service.is_configured else "Operating in explainable offline fallback mode with curriculum roadmaps"
    }
