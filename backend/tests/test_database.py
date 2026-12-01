import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from backend.app.database.base import Base
from backend.app.models.career import Career
from backend.app.models.skill import Skill
from backend.app.models.career_skill import CareerSkill
from backend.app.models.roadmap import LearningRoadmap
from backend.app.models.student import Student, StudentSkill
from backend.app.models.recommendation import Recommendation
from backend.app.database.seed_data import seed_database


@pytest.fixture(scope="module")
def test_db():
    """Create an isolated in-memory SQLite database for testing."""
    engine = create_engine("sqlite:///:memory:", echo=False)
    Base.metadata.create_all(bind=engine)
    TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    db = TestingSessionLocal()
    try:
        yield db
    finally:
        db.close()
        Base.metadata.drop_all(bind=engine)


def test_seed_database(test_db):
    """Verify that seed_database populates 15 careers and 65+ skills."""
    result = seed_database(test_db, force_reload=True)
    assert result["status"] == "success"
    
    # Check careers count
    careers_count = test_db.query(Career).count()
    assert careers_count == 15, f"Expected 15 careers, found {careers_count}"
    
    # Check skills count (requirement: 65+ skills)
    skills_count = test_db.query(Skill).count()
    assert skills_count >= 65, f"Expected at least 65 skills, found {skills_count}"
    
    # Check mappings count
    mappings_count = test_db.query(CareerSkill).count()
    assert mappings_count > 0, "Career-skill mappings should not be empty"
    
    # Check roadmap stages count
    roadmaps_count = test_db.query(LearningRoadmap).count()
    assert roadmaps_count == 15 * 4, f"Expected 60 roadmap stages (4 per career), found {roadmaps_count}"


def test_career_profiles_content(test_db):
    """Verify specific required career profiles exist with valid fields."""
    expected_slugs = [
        "data-scientist",
        "data-analyst",
        "machine-learning-engineer",
        "ai-engineer",
        "software-developer",
        "full-stack-developer",
        "frontend-developer",
        "backend-developer",
        "cloud-engineer",
        "devops-engineer",
        "cybersecurity-analyst",
        "business-analyst",
        "database-administrator",
        "business-intelligence-analyst",
        "ui-ux-designer"
    ]
    for slug in expected_slugs:
        career = test_db.query(Career).filter(Career.slug == slug).first()
        assert career is not None, f"Career '{slug}' must exist in seed data"
        assert len(career.title) > 0
        assert len(career.category) > 0
        assert len(career.short_description) > 0
        assert len(career.full_description) > 0
        assert len(career.salary_range) > 0
        assert len(career.job_outlook) > 0
        assert len(career.skills) > 0, f"Career '{slug}' must have mapped skills"
        assert len(career.roadmaps) == 4, f"Career '{slug}' must have 4 roadmap stages"


def test_career_skill_weights_and_levels(test_db):
    """Verify all career-skill mappings conform to valid level and importance boundaries."""
    mappings = test_db.query(CareerSkill).all()
    for cs in mappings:
        assert 1.0 <= cs.required_level <= 5.0, f"required_level {cs.required_level} must be between 1.0 and 5.0"
        assert 1.0 <= cs.importance <= 3.0, f"importance {cs.importance} must be between 1.0 and 3.0"
        assert isinstance(cs.is_core, bool)
        assert cs.skill is not None
        assert cs.career is not None


def test_learning_roadmaps_integrity(test_db):
    """Verify learning roadmap structure and content."""
    career = test_db.query(Career).filter(Career.slug == "data-scientist").first()
    assert career is not None
    roadmaps = career.roadmaps
    assert len(roadmaps) == 4
    
    for i, stage in enumerate(roadmaps, start=1):
        assert stage.stage_order == i
        assert len(stage.stage_title) > 0
        assert stage.estimated_weeks > 0
        assert len(stage.topics) > 0
        assert len(stage.recommended_courses) > 0
        assert len(stage.hands_on_projects) > 0


def test_student_and_recommendation_models(test_db):
    """Verify student and recommendation model creation, relationships, and persistence."""
    student = Student(
        full_name="Tanvi Sharma",
        education_level="BCA",
        graduation_year=2026,
        experience_level="Intermediate",
        preferred_domain="Data & Artificial Intelligence",
        interests=["Machine Learning", "Python", "Predictive Analytics"],
        projects_summary="Built a student grade predictor and sentiment analyzer.",
        certifications=["Python for Data Science"]
    )
    test_db.add(student)
    test_db.commit()
    test_db.refresh(student)
    assert student.id is not None

    # Add student skills
    python_skill = test_db.query(Skill).filter(Skill.name == "Python").first()
    assert python_skill is not None
    
    st_skill = StudentSkill(
        student_id=student.id,
        skill_id=python_skill.id,
        proficiency_level=4.0
    )
    test_db.add(st_skill)
    test_db.commit()

    # Add a recommendation snapshot
    ds_career = test_db.query(Career).filter(Career.slug == "data-scientist").first()
    rec = Recommendation(
        student_id=student.id,
        top_career_id=ds_career.id,
        assessment_data={"preferred_domain": student.preferred_domain},
        results_data={"top_match": "Data Scientist", "match_percentage": 88.5}
    )
    test_db.add(rec)
    test_db.commit()
    test_db.refresh(rec)

    # Verify relationships
    queried_student = test_db.query(Student).filter(Student.id == student.id).first()
    assert len(queried_student.skills) == 1
    assert queried_student.skills[0].skill.name == "Python"
    assert len(queried_student.recommendations) == 1
    assert queried_student.recommendations[0].top_career.title == "Data Scientist"
