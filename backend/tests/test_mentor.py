"""
Comprehensive Pytest Suite for Phase 4: AI Career Mentor & Offline Fallback.
Tests:
- Offline rule engine fallback when GEMINI_API_KEY is not configured
- 30-Day learning plan, project ideas, skill gap, and interview prompt intents
- Mocked Gemini API success (without real API calls)
- Mocked Gemini API exception / timeout / quota failure graceful degradation
- Mentor prompt templates and status endpoints
- Isolated in-memory database execution without modifying user's database
"""

import pytest
from unittest.mock import MagicMock, patch
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool
from fastapi.testclient import TestClient

from backend.app.database.base import Base
from backend.app.database.session import get_db
from backend.app.database.seed_data import seed_database
from backend.app.main import app
from backend.app.ai.mentor import CareerMentorService
from backend.app.schemas.student import StudentSkillInput
from backend.app.schemas.mentor import MentorQueryRequest


@pytest.fixture(scope="module")
def isolated_db():
    """Create an isolated in-memory SQLite database seeded with standard catalog using StaticPool."""
    engine = create_engine(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool
    )
    Base.metadata.create_all(bind=engine)
    TestingSession = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    db = TestingSession()

    seed_database(db, force_reload=True)

    try:
        yield db
    finally:
        db.close()
        Base.metadata.drop_all(bind=engine)


@pytest.fixture(scope="module")
def api_client(isolated_db):
    """FastAPI TestClient with isolated in-memory database dependency override."""
    def override_get_db():
        session_factory = sessionmaker(bind=isolated_db.get_bind())
        session = session_factory()
        try:
            yield session
        finally:
            session.close()

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as client:
        yield client
    app.dependency_overrides.clear()


# =====================================================================
# 1. Offline Fallback & Template Tests
# =====================================================================

def test_mentor_offline_fallback_when_no_api_key(api_client):
    """Verify that mentor provides rich advice using the offline rule engine when API key is absent."""
    payload = {
        "career_slug": "data-scientist",
        "prompt_type": "explain_match",
        "student_name": "Aarav Sharma",
        "education_level": "BCA",
        "preferred_domain": "Data & Artificial Intelligence",
        "skills": [
            {"skill_name": "Python", "proficiency_level": 4.0},
            {"skill_name": "SQL", "proficiency_level": 3.0}
        ]
    }

    res = api_client.post("/api/v1/mentor/advice", json=payload)
    assert res.status_code == 200

    data = res.json()
    assert data["career_slug"] == "data-scientist"
    assert data["career_title"] == "Data Scientist"
    assert data["provider"] == "offline_rule_engine"
    assert "Career Fit Analysis" in data["advice_markdown"]
    assert len(data["actionable_steps"]) > 0
    assert len(data["suggested_resources"]) > 0
    assert "offline mentor engine" in data["disclaimer"]


def test_mentor_learning_plan_30_days(api_client):
    """Verify that a 30-day learning sprint breaks down into 4 structured weekly milestones."""
    payload = {
        "career_slug": "full-stack-developer",
        "prompt_type": "learning_plan_30_days",
        "student_name": "Riya Patel",
        "education_level": "BCA",
        "skills": [
            {"skill_name": "JavaScript", "proficiency_level": 3.0},
            {"skill_name": "React", "proficiency_level": 3.0}
        ]
    }

    res = api_client.post("/api/v1/mentor/advice", json=payload)
    assert res.status_code == 200

    data = res.json()
    text = data["advice_markdown"]
    assert "30-Day Personalized Learning Sprint" in text
    assert "Week 1" in text
    assert "Week 2" in text
    assert "Week 3" in text
    assert "Week 4" in text
    assert data["provider"] == "offline_rule_engine"


def test_mentor_project_ideas_and_skill_gaps(api_client):
    """Verify project suggestions and skill gap remediation intents."""
    # Project ideas
    p_res = api_client.post("/api/v1/mentor/advice", json={
        "career_slug": "machine-learning-engineer",
        "prompt_type": "project_ideas",
        "student_name": "Kabir",
        "skills": [{"skill_name": "Python", "proficiency_level": 4.0}]
    })
    assert p_res.status_code == 200
    p_data = p_res.json()
    assert "Recommended Capstone Projects" in p_data["advice_markdown"]

    # Skill gaps guidance
    g_res = api_client.post("/api/v1/mentor/advice", json={
        "career_slug": "cloud-engineer",
        "prompt_type": "skill_gap_guidance",
        "skills": [{"skill_name": "Linux", "proficiency_level": 2.0}]
    })
    assert g_res.status_code == 200
    g_data = g_res.json()
    assert "Skill Gap Remediation" in g_data["advice_markdown"]


def test_mentor_prompts_and_status_endpoints(api_client):
    """Verify GET /api/v1/mentor/prompts and GET /api/v1/mentor/status."""
    p_res = api_client.get("/api/v1/mentor/prompts")
    assert p_res.status_code == 200
    prompts = p_res.json()
    assert len(prompts) == 6
    prompt_types = [p["prompt_type"] for p in prompts]
    assert "explain_match" in prompt_types
    assert "learning_plan_30_days" in prompt_types
    assert "project_ideas" in prompt_types

    s_res = api_client.get("/api/v1/mentor/status")
    assert s_res.status_code == 200
    status_data = s_res.json()
    assert "mode" in status_data
    assert "model" in status_data


# =====================================================================
# 2. Mocked Gemini API Integration Tests (No Real API Calls)
# =====================================================================

def test_mentor_mocked_gemini_success(isolated_db):
    """Verify successful Gemini generation using unittest.mock without real network requests."""
    service = CareerMentorService()
    service.api_key = "mock-valid-gemini-key"

    mock_client = MagicMock()
    mock_response = MagicMock()
    mock_response.text = (
        "### Gemini Mentor Advice\n\n"
        "You have excellent foundational skills in Python and SQL. "
        "For Data Science, continue advancing your statistics and machine learning pipeline skills."
    )
    mock_client.models.generate_content.return_value = mock_response

    with patch("google.genai.Client", return_value=mock_client):
        req = MentorQueryRequest(
            career_slug="data-scientist",
            prompt_type="explain_match",
            student_name="Test Student",
            skills=[StudentSkillInput(skill_name="Python", proficiency_level=4.0)]
        )
        res = service.generate_advice(isolated_db, req)

        assert res.provider == "gemini"
        assert res.model_used == service.model_name
        assert "Gemini Mentor Advice" in res.advice_markdown
        assert "Google Gemini" in res.disclaimer


def test_mentor_mocked_gemini_failure_degradation(isolated_db):
    """Verify that if the Gemini API throws a rate limit or timeout, the service degrades gracefully to offline fallback."""
    service = CareerMentorService()
    service.api_key = "mock-key-that-will-fail"

    mock_client = MagicMock()
    mock_client.models.generate_content.side_effect = Exception("Rate limit exceeded (HTTP 429 Quota Exceeded)")

    with patch("google.genai.Client", return_value=mock_client):
        req = MentorQueryRequest(
            career_slug="data-scientist",
            prompt_type="learning_plan_30_days",
            student_name="Test Student",
            skills=[StudentSkillInput(skill_name="Python", proficiency_level=3.0)]
        )
        res = service.generate_advice(isolated_db, req)

        # Must NOT crash; must degrade gracefully to offline rule engine
        assert res.provider == "offline_rule_engine"
        assert "30-Day Personalized Learning Sprint" in res.advice_markdown
        assert "offline mentor engine" in res.disclaimer
        assert "unavailable" in res.disclaimer
