from typing import List, Optional, Any
from sqlalchemy import Integer, String, Text, Boolean, JSON
from sqlalchemy.orm import Mapped, mapped_column, relationship
from backend.app.database.base import Base


class Career(Base):
    __tablename__ = "careers"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True, autoincrement=True)
    slug: Mapped[str] = mapped_column(String(100), unique=True, index=True, nullable=False)
    title: Mapped[str] = mapped_column(String(150), nullable=False)
    category: Mapped[str] = mapped_column(String(100), index=True, nullable=False)
    short_description: Mapped[str] = mapped_column(Text, nullable=False)
    full_description: Mapped[str] = mapped_column(Text, nullable=False)
    salary_range: Mapped[str] = mapped_column(String(120), nullable=False)
    job_outlook: Mapped[str] = mapped_column(String(120), nullable=False)
    primary_domains: Mapped[List[str]] = mapped_column(JSON, default=list)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)

    # Relationships
    skills: Mapped[List["CareerSkill"]] = relationship(
        "CareerSkill", back_populates="career", cascade="all, delete-orphan"
    )
    roadmaps: Mapped[List["LearningRoadmap"]] = relationship(
        "LearningRoadmap", back_populates="career", order_by="LearningRoadmap.stage_order", cascade="all, delete-orphan"
    )

    def __repr__(self) -> str:
        return f"<Career(id={self.id}, slug='{self.slug}', title='{self.title}')>"
