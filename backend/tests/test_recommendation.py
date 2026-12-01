"""
Comprehensive Pytest Suite for Recommendation Engine & ML Benchmark.
Tests:
- Deterministic weighted scoring algorithm
- Multi-tier Top 5 ranking
- Skill-gap identification and priority mapping
- Beginner, advanced, and partial match scenarios
- Empty assessments and invalid level boundary handling
- TF-IDF + Cosine similarity calculations
- API endpoints (assessment submission, career detail, skills catalog)
- Strict reproducibility across repeated runs
- Uses isolated in-memory SQLite database (user's real DB is never modified)
"""

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from fastapi.testclient import TestClient

from sqlalchemy.pool import StaticPool
from backend.app.database.base import Base
from backend.app.database.session import get_db
from backend.app.database.seed_data import seed_database
from backend.app.models.career import Career
from backend.app.models.skill import Skill
from backend.app.models.student import Student
from backend.app.models.recommendation import Recommendation
from backend.app.schemas.student import AssessmentRequest, StudentSkillInput
from backend.app.recommendation.engine import CareerRecommendationEngine
from backend.app.recommendation.similarity import TFIDFSimilarityEngine
from backend.app.main import app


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

    # Seed initial 15 careers and 81 skills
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
# 1. Core Scoring and Ranking Tests
# =====================================================================

def test_scoring_and_ranking_top_5(isolated_db):
    """Verify that a Data Science student profile correctly ranks Data Scientist as #1 with Top 5."""
    engine = CareerRecommendationEngine(isolated_db)

    assessment = AssessmentRequest(
        full_name="Aarav Mehta",
        education_level="BCA",
        graduation_year=2026,
        experience_level="Intermediate",
        preferred_domain="Data & Artificial Intelligence",
        interests=["Machine Learning", "Data Analysis", "Predictive Modeling"],
        projects_summary="Built a predictive regression model and sales analysis dashboard.",
        certifications=["Python for Data Science"],
        skills=[
            StudentSkillInput(skill_name="Python", proficiency_level=4.5),
            StudentSkillInput(skill_name="SQL", proficiency_level=4.0),
            StudentSkillInput(skill_name="Pandas", proficiency_level=4.5),
            StudentSkillInput(skill_name="NumPy", proficiency_level=4.0),
            StudentSkillInput(skill_name="Scikit-learn", proficiency_level=4.0),
            StudentSkillInput(skill_name="Data Visualization", proficiency_level=3.5),
            StudentSkillInput(skill_name="Git", proficiency_level=3.0),
        ],
        top_n=5
    )

    response = engine.evaluate(assessment)

    assert response is not None
    assert len(response.recommendations) == 5
    assert response.total_evaluated_careers == 15

    top = response.top_recommendation
    assert top is not None
    assert top.slug in ("data-scientist", "data-analyst", "machine-learning-engineer")
    assert top.match_percentage >= 70.0

    # Ensure ranking is strictly non-increasing by match_percentage
    percentages = [rec.match_percentage for rec in response.recommendations]
    assert percentages == sorted(percentages, reverse=True)


def test_deterministic_reproducibility(isolated_db):
    """Verify that identical inputs produce 100% identical recommendation results across evaluations."""
    engine = CareerRecommendationEngine(isolated_db)

    payload = {
        "full_name": "Rohan Gupta",
        "education_level": "BCA",
        "preferred_domain": "Cloud & Infrastructure",
        "skills": [
            {"skill_name": "Linux", "proficiency_level": 4.0},
            {"skill_name": "Docker", "proficiency_level": 3.5},
            {"skill_name": "AWS", "proficiency_level": 3.0},
            {"skill_name": "Git", "proficiency_level": 3.5}
        ],
        "top_n": 5
    }

    run_1 = engine.evaluate(payload)
    run_2 = engine.evaluate(payload)

    assert run_1.top_recommendation.slug == run_2.top_recommendation.slug
    assert run_1.top_recommendation.match_percentage == run_2.top_recommendation.match_percentage
    assert [r.slug for r in run_1.recommendations] == [r.slug for r in run_2.recommendations]
    assert [r.match_percentage for r in run_1.recommendations] == [r.match_percentage for r in run_2.recommendations]


# =====================================================================
# 2. Skill Gap and Breakdown Tests
# =====================================================================

def test_skill_gap_analysis(isolated_db):
    """Verify missing, matched, and partially matched skill categorization and gap priorities."""
    engine = CareerRecommendationEngine(isolated_db)

    # Student has Python at level 2.0, but Data Scientist requires 4.5
    assessment = AssessmentRequest(
        full_name="Priya Nair",
        skills=[
            StudentSkillInput(skill_name="Python", proficiency_level=2.0)
        ],
        top_n=15
    )

    response = engine.evaluate(assessment, top_n=15)
    ds_rec = next((r for r in response.recommendations if r.slug == "data-scientist"), None)
    assert ds_rec is not None

    # Python should be in partially matched skills
    partial_names = [s.skill_name for s in ds_rec.partially_matched_skills]
    assert "Python" in partial_names

    # Missing skills should contain required skills like SQL, Pandas, Scikit-learn
    missing_names = [s.skill_name for s in ds_rec.missing_skills]
    assert "SQL" in missing_names
    assert "Pandas" in missing_names

    # Check skill gaps priority
    assert len(ds_rec.skill_gaps) > 0
    # Python gap is 4.5 - 2.0 = 2.5 on a core skill, so priority must be Critical or High
    py_gap = next((g for g in ds_rec.skill_gaps if g.skill_name == "Python"), None)
    assert py_gap is not None
    assert py_gap.gap == pytest.approx(2.5, abs=0.1)
    assert py_gap.priority in ("Critical", "High")


# =====================================================================
# 3. Edge Cases & Boundary Handling
# =====================================================================

def test_empty_assessment_safe_handling(isolated_db):
    """Verify that an empty assessment executes cleanly without throwing exceptions."""
    engine = CareerRecommendationEngine(isolated_db)

    empty_assessment = AssessmentRequest(
        full_name="",
        education_level="BCA",
        preferred_domain="",
        interests=[],
        projects_summary="",
        certifications=[],
        skills=[],
        top_n=5
    )

    response = engine.evaluate(empty_assessment)

    assert response is not None
    assert response.total_evaluated_careers == 15
    assert len(response.recommendations) == 5
    for rec in response.recommendations:
        assert rec.match_percentage == 0.0
        assert len(rec.matched_skills) == 0
        assert len(rec.missing_skills) > 0
        assert "No overlapping technical skills" in rec.explanation or "Foundational" in rec.explanation


def test_invalid_and_out_of_bounds_inputs(isolated_db):
    """Verify that out-of-boundary levels are clamped safely and skill names normalized."""
    engine = CareerRecommendationEngine(isolated_db)

    assessment = {
        "full_name": "Test Boundary",
        "skills": [
            {"skill_name": "  pYtHoN  ", "proficiency_level": 999.0},  # Clamped to 5.0
            {"skill_name": "SqL", "proficiency_level": -50.0},          # Clamped to 1.0
            {"skill_name": "   ", "proficiency_level": 3.0}            # Ignored empty
        ],
        "top_n": 5
    }

    skills_map = engine.extract_student_skills(assessment)
    assert skills_map["python"] == 5.0
    assert skills_map["sql"] == 1.0
    assert "" not in skills_map


def test_advanced_profile_scoring(isolated_db):
    """Verify that a candidate who fulfills all requirements gets near 100% score."""
    engine = CareerRecommendationEngine(isolated_db)

    career = isolated_db.query(Career).filter(Career.slug == "frontend-developer").first()
    assert career is not None

    # Supply max level for all required skills of Frontend Developer
    perfect_skills = [
        StudentSkillInput(skill_name=cs.skill.name, proficiency_level=5.0)
        for cs in career.skills
    ]

    assessment = AssessmentRequest(
        full_name="Frontend Master",
        preferred_domain="Web Development & Software Engineering",
        skills=perfect_skills,
        top_n=5
    )

    response = engine.evaluate(assessment)
    fe_rec = next((r for r in response.recommendations if r.slug == "frontend-developer"), None)
    assert fe_rec is not None
    assert fe_rec.match_percentage == 100.0
    assert len(fe_rec.matched_skills) == len(career.skills)
    assert len(fe_rec.missing_skills) == 0


# =====================================================================
# 4. Secondary ML TF-IDF Cosine Similarity Tests
# =====================================================================

def test_tfidf_cosine_similarity(isolated_db):
    """Verify TF-IDF vectorizer and Cosine Similarity benchmark calculations."""
    ml_engine = TFIDFSimilarityEngine()
    careers = isolated_db.query(Career).all()

    student_data = {
        "preferred_domain": "Data & Artificial Intelligence",
        "interests": ["Machine Learning", "Neural Networks", "Data Mining"],
        "projects_summary": "Implemented CNN model using PyTorch and Scikit-learn.",
        "certifications": ["Deep Learning Specialization"],
        "skills": [
            {"skill_name": "Python", "proficiency_level": 4.0},
            {"skill_name": "PyTorch", "proficiency_level": 4.0},
            {"skill_name": "Scikit-learn", "proficiency_level": 4.0}
        ]
    }

    scores = ml_engine.calculate_similarities(student_data, careers)

    assert len(scores) == 15
    for slug, score in scores.items():
        assert 0.0 <= score <= 100.0

    # Data/AI careers should have noticeably higher cosine similarity than UI/UX or DBA
    ai_score = scores.get("data-scientist", 0.0)
    ml_score = scores.get("machine-learning-engineer", 0.0)
    ui_score = scores.get("ui-ux-designer", 0.0)

    assert ai_score > ui_score or ml_score > ui_score


def test_tfidf_empty_text_graceful_handling(isolated_db):
    """Verify that completely empty student text returns 0.0 without crashing."""
    ml_engine = TFIDFSimilarityEngine()
    careers = isolated_db.query(Career).all()

    scores = ml_engine.calculate_similarities({}, careers)
    assert all(score == 0.0 for score in scores.values())


# =====================================================================
# 5. FastAPI API Endpoints Integration Tests
# =====================================================================

def test_api_assess_endpoint(api_client):
    """Verify POST /api/v1/recommendations/assess end-to-end integration."""
    payload = {
        "full_name": "Tanvi Sharma",
        "education_level": "BCA",
        "graduation_year": 2026,
        "experience_level": "Intermediate",
        "preferred_domain": "Web Development & Software Engineering",
        "interests": ["Frontend Architecture", "React", "State Management"],
        "projects_summary": "Created an e-commerce dashboard using React and Tailwind.",
        "certifications": ["Responsive Web Design"],
        "skills": [
            {"skill_name": "JavaScript", "proficiency_level": 4.0},
            {"skill_name": "React", "proficiency_level": 4.0},
            {"skill_name": "HTML5", "proficiency_level": 4.5},
            {"skill_name": "CSS3", "proficiency_level": 4.0},
            {"skill_name": "Tailwind CSS", "proficiency_level": 4.0},
            {"skill_name": "Git", "proficiency_level": 3.5}
        ],
        "top_n": 5
    }

    response = api_client.post("/api/v1/recommendations/assess", json=payload)
    assert response.status_code == 200

    data = response.json()
    assert "recommendations" in data
    assert len(data["recommendations"]) == 5
    assert data["student_name"] == "Tanvi Sharma"
    assert data["recommendation_id"] is not None
    assert data["student_id"] is not None
    assert data["top_recommendation"] is not None
    assert data["top_recommendation"]["slug"] in ("frontend-developer", "full-stack-developer", "software-developer")


def test_api_get_recommendation_by_id(api_client):
    """Verify GET /api/v1/recommendations/{id} retrieves persisted recommendation."""
    # First submit an assessment
    payload = {
        "full_name": "Test Persistence",
        "skills": [{"skill_name": "Python", "proficiency_level": 4.0}],
        "top_n": 3
    }
    post_res = api_client.post("/api/v1/recommendations/assess", json=payload)
    rec_id = post_res.json()["recommendation_id"]
    student_id = post_res.json()["student_id"]

    # Retrieve by ID
    get_res = api_client.get(f"/api/v1/recommendations/{rec_id}")
    assert get_res.status_code == 200
    retrieved = get_res.json()
    assert retrieved["id"] == rec_id
    assert retrieved["student_id"] == student_id

    # Non-existent ID returns 404
    err_res = api_client.get("/api/v1/recommendations/999999")
    assert err_res.status_code == 404


def test_api_careers_and_skills_endpoints(api_client):
    """Verify GET /api/v1/careers and GET /api/v1/skills catalog endpoints."""
    # List careers
    c_res = api_client.get("/api/v1/careers")
    assert c_res.status_code == 200
    careers_list = c_res.json()
    assert len(careers_list) == 15
    first_career = careers_list[0]
    assert "slug" in first_career
    assert "skill_count" in first_career

    # Filter careers by category
    filter_res = api_client.get("/api/v1/careers?category=Data")
    assert filter_res.status_code == 200
    filtered_list = filter_res.json()
    assert len(filtered_list) > 0

    # Career detail
    detail_res = api_client.get("/api/v1/careers/data-scientist")
    assert detail_res.status_code == 200
    detail = detail_res.json()
    assert detail["slug"] == "data-scientist"
    assert len(detail["skills"]) > 0
    assert len(detail["roadmaps"]) == 4

    # Non-existent career detail
    not_found = api_client.get("/api/v1/careers/non-existent-career")
    assert not_found.status_code == 404

    # List skills
    s_res = api_client.get("/api/v1/skills")
    assert s_res.status_code == 200
    skills_list = s_res.json()
    assert len(skills_list) >= 65


def test_api_cors_preflight(api_client):
    """Verify that OPTIONS preflight requests from dynamic local Vite dev ports succeed."""
    for test_origin in ["http://localhost:5173", "http://localhost:5174", "http://127.0.0.1:5174"]:
        res = api_client.options(
            "/api/v1/recommendations/assess",
            headers={
                "Origin": test_origin,
                "Access-Control-Request-Method": "POST",
                "Access-Control-Request-Headers": "content-type",
            }
        )
        assert res.status_code == 200
        assert res.headers.get("access-control-allow-origin") == test_origin
        assert "POST" in res.headers.get("access-control-allow-methods", "")


def test_api_extended_edge_cases(api_client):
    """Verify assessments with extended graduation years (e.g. 2045) and zero skills."""
    # Extended graduation year
    payload = {
        "full_name": "Future Graduate",
        "graduation_year": 2045,
        "skills": [{"skill_name": "Python", "proficiency_level": 4.0}],
        "top_n": 3
    }
    res = api_client.post("/api/v1/recommendations/assess", json=payload)
    assert res.status_code == 200
    assert res.json()["top_recommendation"] is not None

    # Empty skills list
    empty_payload = {
        "full_name": "Zero Skills Student",
        "skills": [],
        "top_n": 3
    }
    empty_res = api_client.post("/api/v1/recommendations/assess", json=empty_payload)
    assert empty_res.status_code == 200
    assert empty_res.json()["total_evaluated_careers"] == 15

