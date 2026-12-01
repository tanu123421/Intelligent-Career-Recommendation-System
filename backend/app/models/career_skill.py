from sqlalchemy import Integer, Float, Boolean, ForeignKey
from sqlalchemy.orm import Mapped, mapped_column, relationship
from backend.app.database.base import Base


class CareerSkill(Base):
    __tablename__ = "career_skills"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True, autoincrement=True)
    career_id: Mapped[int] = mapped_column(Integer, ForeignKey("careers.id", ondelete="CASCADE"), nullable=False, index=True)
    skill_id: Mapped[int] = mapped_column(Integer, ForeignKey("skills.id", ondelete="CASCADE"), nullable=False, index=True)
    
    # Required proficiency level: 1.0 (Novice) to 5.0 (Expert)
    required_level: Mapped[float] = mapped_column(Float, nullable=False, default=3.0)
    
    # Skill weight / importance: 3.0 (Essential/Core), 2.0 (High Importance), 1.0 (Nice-to-have)
    importance: Mapped[float] = mapped_column(Float, nullable=False, default=2.0)
    
    # Is this skill an absolute core requirement
    is_core: Mapped[bool] = mapped_column(Boolean, default=False)

    # Relationships
    career: Mapped["Career"] = relationship("Career", back_populates="skills")
    skill: Mapped["Skill"] = relationship("Skill", back_populates="career_skills")

    def __repr__(self) -> str:
        return f"<CareerSkill(career_id={self.career_id}, skill_id={self.skill_id}, req={self.required_level}, imp={self.importance})>"
