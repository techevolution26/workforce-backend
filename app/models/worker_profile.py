from datetime import datetime

from sqlalchemy import Boolean, DateTime, ForeignKey, Integer, Numeric, String, Text, UniqueConstraint, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base
from app.models.enums import VerificationStatus


class WorkerProfile(Base):
    __tablename__ = "worker_profiles"
    __table_args__ = (
        UniqueConstraint("user_id", name="uq_worker_profiles_user_id"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    bio: Mapped[str | None] = mapped_column(Text, nullable=True)
    years_experience: Mapped[int | None] = mapped_column(Integer, nullable=True)
    location_text: Mapped[str | None] = mapped_column(String(255), nullable=True, index=True)
    hourly_expected_rate: Mapped[float | None] = mapped_column(Numeric(10, 2), nullable=True)
    availability_status: Mapped[str] = mapped_column(String(40), nullable=False, default="available")
    profile_photo_url: Mapped[str | None] = mapped_column(String(512), nullable=True)
    verification_status: Mapped[VerificationStatus] = mapped_column(
        String(20),
        nullable=False,
        default=VerificationStatus.UNVERIFIED.value,
    )
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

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

    user = relationship("User", back_populates="worker_profile")
    worker_skills = relationship(
        "WorkerSkill",
        back_populates="worker_profile",
        cascade="all, delete-orphan",
    )
    availability_blocks = relationship(
        "AvailabilityBlock",
        back_populates="worker_profile",
        cascade="all, delete-orphan",
    )
    assignments = relationship(
        "JobAssignment",
        back_populates="worker_profile",
        cascade="all, delete-orphan",
    )