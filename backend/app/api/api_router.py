"""
API Router configuration.
Aggregates endpoints for recommendations, careers, and skills.
"""

from fastapi import APIRouter
from backend.app.api.endpoints.recommendations import router as recommendations_router
from backend.app.api.endpoints.careers import router as careers_router
from backend.app.api.endpoints.mentor import router as mentor_router

api_router = APIRouter()
api_router.include_router(recommendations_router)
api_router.include_router(careers_router)
api_router.include_router(mentor_router)

__all__ = ["api_router"]
