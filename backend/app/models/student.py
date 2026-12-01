import uuid
from datetime import datetime, timezone
from typing import List, Optional, Any
from sqlalchemy import Integer, String, Text, Float, DateTime, JSON, ForeignKey
from sqlalchemy.orm import Mapped, mapped_column, relationship
from backend.app.database.base import Base


class Student(Base):
    __tablename__ = "students"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    full_name: Mapped[str] = mapped_column(String(150), nullable=False)
    education_level: Mapped[str] = mapped_column(String(100), nullable=False, default="BCA")
    graduation_year: Mapped[int] = mapped_column(Integer, nullable=False, default=2026)
    experience_level: Mapped[str] = mapped_column(String(50), nullable=False, default="Beginner")
    preferred_domain: Mapped[str] = mapped_column(String(100), nullable=False, default="Software Engineering")
    interests: Mapped[List[str]] = mapped_column(JSON, default=list)
    projects_summary: Mapped[str] = mapped_column(Text, nullable=True, default="")
    certifications: Mapped[List[str]] = mapped_column(JSON, default=list)
    created_at: Mapped[datetime] = mapped_column(
        DateTime, default=lambda: datetime.now(timezone.utc), nullable=False
    )

    # Relationships
    skills: Mapped[List["StudentSkill"]] = relationship(
        "StudentSkill", back_populates="student", cascade="all, delete-orphan"
    )
    recommendations: Mapped[List["Recommendation"]] = relationship(
        "Recommendation", back_populates="student", cascade="all, delete-orphan"
    )

    def __repr__(self) -> str:
        return f"<Student(id='{self.id}', name='{self.full_name}', education='{self.education_level}')>"


class StudentSkill(Base):
    __tablename__ = "student_skills"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True, autoincrement=True)
    student_id: Mapped[str] = mapped_column(String(36), ForeignKey("students.id", ondelete="CASCADE"), nullable=False, index=True)
    skill_id: Mapped[int] = mapped_column(Integer, ForeignKey("skills.id", ondelete="CASCADE"), nullable=False, index=True)
    proficiency_level: Mapped[float] = mapped_column(Float, nullable=False, default=1.0)

    # Relationships
    student: Mapped["Student"] = relationship("Student", back_populates="skills")
    skill: Mapped["Skill"] = relationship("Skill")

    def __repr__(self) -> str:
        return f"<StudentSkill(student_id='{self.student_id}', skill_id={self.skill_id}, prof={self.proficiency_level})>"
