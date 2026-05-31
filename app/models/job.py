from datetime import date, datetime, time

from sqlalchemy import Date, DateTime, Enum as SAEnum, ForeignKey, Integer, Numeric, String, Text, Time, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base
from app.models.enums import JobStatus, PayType


class Job(Base):
    __tablename__ = "jobs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    employer_profile_id: Mapped[int] = mapped_column(
        ForeignKey("employer_profiles.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    title: Mapped[str] = mapped_column(String(180), nullable=False, index=True)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    location_text: Mapped[str | None] = mapped_column(String(255), nullable=True, index=True)

    required_workers: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    pay_type: Mapped[PayType] = mapped_column(
        SAEnum(PayType, name="pay_type"),
        nullable=False,
        default=PayType.DAILY,
    )
    pay_amount: Mapped[float] = mapped_column(Numeric(10, 2), nullable=False)

    start_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    end_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    start_time: Mapped[time | None] = mapped_column(Time, nullable=True)
    end_time: Mapped[time | None] = mapped_column(Time, nullable=True)

    status: Mapped[JobStatus] = mapped_column(
        SAEnum(JobStatus, name="job_status"),
        nullable=False,
        default=JobStatus.DRAFT,
        index=True,
    )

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

    employer_profile = relationship("EmployerProfile", back_populates="jobs")
    required_skills = relationship(
        "JobRequiredSkill",
        back_populates="job",
        cascade="all, delete-orphan",
    )
    assignments = relationship(
        "JobAssignment",
        back_populates="job",
        cascade="all, delete-orphan",
    )
    reviews = relationship(
        "Review",
        back_populates="job",
        cascade="all, delete-orphan",
    )