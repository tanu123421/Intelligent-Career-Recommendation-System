from datetime import datetime, timezone
from typing import Any, Dict
from sqlalchemy import Integer, String, DateTime, JSON, ForeignKey
from sqlalchemy.orm import Mapped, mapped_column, relationship
from backend.app.database.base import Base


class Recommendation(Base):
    __tablename__ = "recommendations"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True, autoincrement=True)
    student_id: Mapped[str] = mapped_column(String(36), ForeignKey("students.id", ondelete="CASCADE"), nullable=False, index=True)
    top_career_id: Mapped[int] = mapped_column(Integer, ForeignKey("careers.id", ondelete="SET NULL"), nullable=True)
    
    # Complete assessment snapshot and calculated recommendation results
    assessment_data: Mapped[Dict[str, Any]] = mapped_column(JSON, default=dict)
    results_data: Mapped[Dict[str, Any]] = mapped_column(JSON, default=dict)
    
    created_at: Mapped[datetime] = mapped_column(
        DateTime, default=lambda: datetime.now(timezone.utc), nullable=False
    )

    # Relationships
    student: Mapped["Student"] = relationship("Student", back_populates="recommendations")
    top_career: Mapped["Career"] = relationship("Career")

    def __repr__(self) -> str:
        return f"<Recommendation(id={self.id}, student_id='{self.student_id}', top_career_id={self.top_career_id})>"
