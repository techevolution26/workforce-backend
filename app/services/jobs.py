from __future__ import annotations

from datetime import date, datetime, time, timezone
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.core.exceptions import AppConflictError, AppNotFoundError, AppValidationError
from app.models.employer_profile import EmployerProfile
from app.models.enums import JobStatus
from app.models.job import Job
from app.models.job_assignment import JobAssignment
from app.models.job_required_skill import JobRequiredSkill
from app.models.skill import Skill
from app.models.worker_profile import WorkerProfile


ALLOWED_JOB_TRANSITIONS: dict[JobStatus, set[JobStatus]] = {
    JobStatus.DRAFT: {JobStatus.OPEN, JobStatus.CANCELLED},
    JobStatus.OPEN: {JobStatus.ASSIGNED, JobStatus.IN_PROGRESS, JobStatus.CANCELLED},
    JobStatus.ASSIGNED: {JobStatus.IN_PROGRESS, JobStatus.CANCELLED},
    JobStatus.IN_PROGRESS: {JobStatus.COMPLETED, JobStatus.CANCELLED},
    JobStatus.COMPLETED: set(),
    JobStatus.CANCELLED: set(),
}


def get_job_by_id(db: Session, job_id: int) -> Job | None:
    stmt = (
        select(Job)
        .where(Job.id == job_id)
        .options(selectinload(Job.required_skills))
    )
    return db.execute(stmt).scalar_one_or_none()


def list_jobs(
    db: Session,
    *,
    status: JobStatus | None = None,
    location_text: str | None = None,
    limit: int = 20,
    offset: int = 0,
) -> list[Job]:
    stmt = (
        select(Job)
        .options(selectinload(Job.required_skills))
        .order_by(Job.id.desc())
        .limit(limit)
        .offset(offset)
    )

    if status is not None:
        stmt = stmt.where(Job.status == status)

    if location_text:
        stmt = stmt.where(Job.location_text.ilike(f"%{location_text}%"))

    return list(db.execute(stmt).scalars().all())


def _validate_job_dates(data: dict[str, Any]) -> None:
    start_date = data.get("start_date")
    end_date = data.get("end_date")
    start_time = data.get("start_time")
    end_time = data.get("end_time")

    if start_date and end_date and end_date < start_date:
        raise AppValidationError("end_date cannot be earlier than start_date")

    if start_time and end_time and end_time <= start_time:
        raise AppValidationError("end_time must be later than start_time")


def _validate_required_skills(required_skills: list[dict[str, Any]]) -> None:
    seen: set[int] = set()
    for item in required_skills:
        skill_id = item["skill_id"]
        if skill_id in seen:
            raise AppValidationError("Duplicate skill_id in required_skills")
        seen.add(skill_id)


def _ensure_transition_allowed(current: JobStatus, target: JobStatus) -> None:
    allowed = ALLOWED_JOB_TRANSITIONS.get(current, set())
    if target not in allowed and target != current:
        raise AppConflictError(
            f"Invalid job status transition from {current.value} to {target.value}"
        )


def transition_job_status(db: Session, job: Job, target_status: JobStatus) -> Job:
    _ensure_transition_allowed(job.status, target_status)
    job.status = target_status
    db.commit()
    db.refresh(job)
    return job


def create_job(db: Session, employer_profile: EmployerProfile, data: dict[str, Any]) -> Job:
    required_skills = data.pop("required_skills", [])
    _validate_job_dates(data)
    _validate_required_skills(required_skills)

    job = Job(
        employer_profile_id=employer_profile.id,
        **data,
        status=JobStatus.DRAFT,
    )
    db.add(job)
    db.flush()

    for item in required_skills:
        skill = db.get(Skill, item["skill_id"])
        if skill is None:
            raise AppNotFoundError(f"Skill {item['skill_id']} not found")

        db.add(
            JobRequiredSkill(
                job_id=job.id,
                skill_id=item["skill_id"],
                required_level=item.get("required_level"),
            )
        )

    db.commit()
    db.refresh(job)
    return job


def update_job(db: Session, job: Job, data: dict[str, Any]) -> Job:
    if job.status not in (JobStatus.DRAFT, JobStatus.OPEN):
        raise AppConflictError("Only draft or open jobs can be edited")

    required_skills = data.pop("required_skills", None)
    _validate_job_dates(data)

    if required_skills is not None:
        _validate_required_skills(required_skills)

    for key, value in data.items():
        if value is not None:
            setattr(job, key, value)

    if required_skills is not None:
        db.query(JobRequiredSkill).filter(JobRequiredSkill.job_id == job.id).delete()
        for item in required_skills:
            skill = db.get(Skill, item["skill_id"])
            if skill is None:
                raise AppNotFoundError(f"Skill {item['skill_id']} not found")

            db.add(
                JobRequiredSkill(
                    job_id=job.id,
                    skill_id=item["skill_id"],
                    required_level=item.get("required_level"),
                )
            )

    db.commit()
    db.refresh(job)
    return job


def publish_job(db: Session, job: Job) -> Job:
    if job.status not in (JobStatus.DRAFT, JobStatus.OPEN):
        raise AppConflictError("Only draft or open jobs can be published")

    if job.status != JobStatus.OPEN:
        job.status = JobStatus.OPEN
        db.commit()
        db.refresh(job)

    return job


def cancel_job(db: Session, job: Job) -> Job:
    if job.status == JobStatus.COMPLETED:
        raise AppConflictError("Completed jobs cannot be cancelled")

    if job.status != JobStatus.CANCELLED:
        job.status = JobStatus.CANCELLED
        db.commit()
        db.refresh(job)

    return job


def list_job_assignments(db: Session, job_id: int) -> list[JobAssignment]:
    stmt = (
        select(JobAssignment)
        .where(JobAssignment.job_id == job_id)
        .options(
            selectinload(JobAssignment.job),
            selectinload(JobAssignment.worker_profile).selectinload(WorkerProfile.user),
        )
        .order_by(JobAssignment.id.desc())
    )
    return list(db.execute(stmt).scalars().all())