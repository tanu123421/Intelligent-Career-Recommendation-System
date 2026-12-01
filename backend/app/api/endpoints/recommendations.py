"""
Recommendation API Endpoints.
Handles student assessment submission, evaluation, and recommendation retrieval.
"""

from typing import List, Any
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from backend.app.database.session import get_db
from backend.app.schemas.student import AssessmentRequest
from backend.app.schemas.recommendation import AssessmentResponse
from backend.app.models.recommendation import Recommendation
from backend.app.models.student import Student
from backend.app.recommendation.engine import CareerRecommendationEngine

router = APIRouter(prefix="/recommendations", tags=["Recommendations"])


@router.post(
    "/assess",
    response_model=AssessmentResponse,
    status_code=status.HTTP_200_OK,
    summary="Submit Student Assessment and Generate Career Recommendations"
)
def assess_student_career(
    assessment: AssessmentRequest,
    db: Session = Depends(get_db)
):
    """
    Evaluate student skills and profile against the career-skill knowledge base.
    Calculates explainable weighted skill match percentages, identifies actionable
    skill gaps, computes secondary ML TF-IDF cosine similarities, and persists results.
    """
    try:
        engine = CareerRecommendationEngine(db)
        response = engine.evaluate_and_save(assessment, db)
        return response
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Recommendation evaluation failed: {str(e)}"
        )


@router.get(
    "/{recommendation_id}",
    summary="Retrieve Stored Recommendation Record"
)
def get_recommendation_by_id(
    recommendation_id: int,
    db: Session = Depends(get_db)
):
    """Retrieve previously calculated recommendation snapshot by its ID."""
    rec = db.query(Recommendation).filter(Recommendation.id == recommendation_id).first()
    if not rec:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Recommendation with ID {recommendation_id} not found."
        )

    return {
        "id": rec.id,
        "student_id": rec.student_id,
        "top_career_id": rec.top_career_id,
        "created_at": rec.created_at.isoformat() if rec.created_at else None,
        "assessment_data": rec.assessment_data,
        "results": rec.results_data
    }


@router.get(
    "/student/{student_id}",
    summary="Retrieve Recommendation History for Student"
)
def get_recommendations_for_student(
    student_id: str,
    db: Session = Depends(get_db)
):
    """Retrieve all recommendation history for a specific student."""
    student = db.query(Student).filter(Student.id == student_id).first()
    if not student:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Student with ID '{student_id}' not found."
        )

    records = db.query(Recommendation).filter(Recommendation.student_id == student_id).order_by(Recommendation.created_at.desc()).all()
    return [
        {
            "id": r.id,
            "created_at": r.created_at.isoformat() if r.created_at else None,
            "top_career": r.top_career.title if r.top_career else None,
            "top_career_slug": r.top_career.slug if r.top_career else None,
            "results": r.results_data
        }
        for r in records
    ]
