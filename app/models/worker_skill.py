from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, Integer, UniqueConstraint, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base


class WorkerSkill(Base):
    __tablename__ = "worker_skills"
    __table_args__ = (
        UniqueConstraint("worker_profile_id", "skill_id", name="uq_worker_skill_pair"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    worker_profile_id: Mapped[int] = mapped_column(
        ForeignKey("worker_profiles.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    skill_id: Mapped[int] = mapped_column(
        ForeignKey("skills.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    years_experience: Mapped[int | None] = mapped_column(Integer, nullable=True)
    experience_level: Mapped[int | None] = mapped_column(Integer, nullable=True)

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )

    worker_profile = relationship("WorkerProfile", back_populates="worker_skills")
    skill = relationship("Skill", back_populates="worker_skills")