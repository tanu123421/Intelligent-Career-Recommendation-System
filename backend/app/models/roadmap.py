from typing import List, Any
from sqlalchemy import Integer, String, JSON, ForeignKey
from sqlalchemy.orm import Mapped, mapped_column, relationship
from backend.app.database.base import Base


class LearningRoadmap(Base):
    __tablename__ = "learning_roadmaps"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True, autoincrement=True)
    career_id: Mapped[int] = mapped_column(Integer, ForeignKey("careers.id", ondelete="CASCADE"), nullable=False, index=True)
    
    stage_order: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    stage_title: Mapped[str] = mapped_column(String(150), nullable=False)
    estimated_weeks: Mapped[int] = mapped_column(Integer, nullable=False, default=4)
    
    # Detailed lists stored as JSON
    topics: Mapped[List[str]] = mapped_column(JSON, default=list)
    recommended_courses: Mapped[List[str]] = mapped_column(JSON, default=list)
    hands_on_projects: Mapped[List[str]] = mapped_column(JSON, default=list)

    # Relationships
    career: Mapped["Career"] = relationship("Career", back_populates="roadmaps")

    def __repr__(self) -> str:
        return f"<LearningRoadmap(id={self.id}, career_id={self.career_id}, stage={self.stage_order}: '{self.stage_title}')>"
