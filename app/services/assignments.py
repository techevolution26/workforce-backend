from __future__ import annotations

from datetime import datetime, time, timezone

from sqlalchemy import func, select
from sqlalchemy.orm import Session, selectinload

from app.core.exceptions import AppConflictError, AppNotFoundError
from app.models.enums import AssignmentSource, AssignmentStatus, JobStatus
from app.models.job import Job
from app.models.job_assignment import JobAssignment
from app.models.worker_profile import WorkerProfile


def get_assignment_by_id(db: Session, assignment_id: int) -> JobAssignment | None:
    stmt = (
        select(JobAssignment)
        .where(JobAssignment.id == assignment_id)
        .options(
            selectinload(JobAssignment.job),
            selectinload(JobAssignment.worker_profile).selectinload(WorkerProfile.user),
        )
    )
    return db.execute(stmt).scalar_one_or_none()


def list_assignments_for_worker(db: Session, worker_profile_id: int) -> list[JobAssignment]:
    stmt = (
        select(JobAssignment)
        .where(JobAssignment.worker_profile_id == worker_profile_id)
        .options(
            selectinload(JobAssignment.job),
            selectinload(JobAssignment.worker_profile).selectinload(WorkerProfile.user),
        )
        .order_by(JobAssignment.id.desc())
    )
    return list(db.execute(stmt).scalars().all())


def list_assignments_for_employer(db: Session, employer_profile_id: int) -> list[JobAssignment]:
    stmt = (
        select(JobAssignment)
        .join(Job, JobAssignment.job_id == Job.id)
        .where(Job.employer_profile_id == employer_profile_id)
        .options(
            selectinload(JobAssignment.job),
            selectinload(JobAssignment.worker_profile).selectinload(WorkerProfile.user),
        )
        .order_by(JobAssignment.id.desc())
    )
    return list(db.execute(stmt).scalars().all())


def create_assignment_request(
    db: Session,
    job: Job,
    worker_profile: WorkerProfile,
    *,
    source: AssignmentSource,
) -> JobAssignment:
    if job.status in (JobStatus.CANCELLED, JobStatus.COMPLETED):
        raise AppConflictError("This job can no longer accept applications")

    existing = (
        db.query(JobAssignment)
        .filter(
            JobAssignment.job_id == job.id,
            JobAssignment.worker_profile_id == worker_profile.id,
        )
        .first()
    )
    if existing is not None:
        raise AppConflictError("An assignment already exists for this worker on this job")

    assignment = JobAssignment(
        job_id=job.id,
        worker_profile_id=worker_profile.id,
        source=source,
        status=AssignmentStatus.PENDING,
        assigned_at=None,
    )
    db.add(assignment)
    db.commit()
    db.refresh(assignment)
    return assignment


def count_job_assignments(
    db: Session,
    job_id: int,
    statuses: tuple[AssignmentStatus, ...] | None = None,
) -> int:
    stmt = select(func.count()).select_from(JobAssignment).where(JobAssignment.job_id == job_id)
    if statuses is not None:
        stmt = stmt.where(JobAssignment.status.in_(statuses))
    return int(db.scalar(stmt) or 0)


def count_worker_active_assignments(
    db: Session,
    worker_profile_id: int,
    exclude_job_id: int | None = None,
) -> int:
    stmt = (
        select(func.count())
        .select_from(JobAssignment)
        .where(
            JobAssignment.worker_profile_id == worker_profile_id,
            JobAssignment.status == AssignmentStatus.ACCEPTED,
        )
    )
    if exclude_job_id is not None:
        stmt = stmt.where(JobAssignment.job_id != exclude_job_id)
    return int(db.scalar(stmt) or 0)


def worker_has_time_conflict(
    db: Session,
    worker_profile_id: int,
    job: Job,
    exclude_assignment_id: int | None = None,
) -> bool:
    if not job.start_date or not job.end_date:
        return False

    job_start_time = job.start_time or time.min
    job_end_time = job.end_time or time.max
    job_start = datetime.combine(job.start_date, job_start_time)
    job_end = datetime.combine(job.end_date, job_end_time)

    stmt = (
        select(JobAssignment)
        .join(Job, JobAssignment.job_id == Job.id)
        .where(
            JobAssignment.worker_profile_id == worker_profile_id,
            JobAssignment.status == AssignmentStatus.ACCEPTED,
            Job.id != job.id,
            Job.start_date.isnot(None),
            Job.end_date.isnot(None),
        )
        .options(selectinload(JobAssignment.job))
    )

    if exclude_assignment_id is not None:
        stmt = stmt.where(JobAssignment.id != exclude_assignment_id)

    active_assignments = list(db.execute(stmt).scalars().all())

    for assignment in active_assignments:
        other = assignment.job
        if not other.start_date or not other.end_date:
            continue

        other_start = datetime.combine(other.start_date, other.start_time or time.min)
        other_end = datetime.combine(other.end_date, other.end_time or time.max)

        overlaps = job_start <= other_end and other_start <= job_end
        if overlaps:
            return True

    return False


def sync_job_status(db: Session, job: Job) -> Job:
    if job.status in (JobStatus.CANCELLED, JobStatus.COMPLETED):
        return job

    accepted_count = count_job_assignments(db, job.id, (AssignmentStatus.ACCEPTED,))
    pending_count = count_job_assignments(db, job.id, (AssignmentStatus.PENDING,))
    started_count_stmt = (
        select(func.count())
        .select_from(JobAssignment)
        .where(
            JobAssignment.job_id == job.id,
            JobAssignment.status == AssignmentStatus.ACCEPTED,
            JobAssignment.started_at.isnot(None),
        )
    )
    started_count = int(db.scalar(started_count_stmt) or 0)

    completed_count = count_job_assignments(db, job.id, (AssignmentStatus.COMPLETED,))

    if completed_count >= job.required_workers:
        job.status = JobStatus.COMPLETED
    elif started_count > 0:
        job.status = JobStatus.IN_PROGRESS
    elif accepted_count >= job.required_workers:
        job.status = JobStatus.ASSIGNED
    elif accepted_count > 0 or pending_count > 0:
        job.status = JobStatus.OPEN
    else:
        job.status = JobStatus.OPEN

    db.flush()
    return job


def create_assignment_request(
    db: Session,
    job: Job,
    worker_profile: WorkerProfile,
) -> JobAssignment:
    if job.status in (JobStatus.CANCELLED, JobStatus.COMPLETED):
        raise AppConflictError("This job can no longer accept applications")

    existing = (
        db.query(JobAssignment)
        .filter(
            JobAssignment.job_id == job.id,
            JobAssignment.worker_profile_id == worker_profile.id,
        )
        .first()
    )
    if existing is not None:
        raise AppConflictError("You already applied for this job")

    assignment = JobAssignment(
        job_id=job.id,
        worker_profile_id=worker_profile.id,
        status=AssignmentStatus.PENDING,
        assigned_at=None,
    )
    db.add(assignment)
    db.commit()
    db.refresh(assignment)
    return assignment


def accept_assignment(db: Session, assignment: JobAssignment, *, actor_role: str) -> JobAssignment:
    if assignment.status != AssignmentStatus.PENDING:
        raise AppConflictError("Only pending assignments can be accepted")

    if actor_role == "worker" and assignment.source != AssignmentSource.INVITATION:
        raise AppConflictError("Workers can only accept employer invitations")

    if actor_role in ("employer", "admin") and assignment.source != AssignmentSource.APPLICATION:
        raise AppConflictError("Employers can only accept worker applications")

    accepted_for_job = count_job_assignments(db, assignment.job_id, (AssignmentStatus.ACCEPTED,))
    if accepted_for_job >= assignment.job.required_workers:
        raise AppConflictError("This job has reached its worker limit")

    now = datetime.now(timezone.utc)
    assignment.status = AssignmentStatus.ACCEPTED
    assignment.assigned_at = assignment.assigned_at or now
    assignment.accepted_at = now

    sync_job_status(db, assignment.job)
    db.commit()
    db.refresh(assignment)
    return assignment


def reject_assignment(db: Session, assignment: JobAssignment, *, actor_role: str) -> JobAssignment:
    if assignment.status != AssignmentStatus.PENDING:
        raise AppConflictError("Only pending assignments can be rejected")

    if actor_role == "worker" and assignment.source != AssignmentSource.INVITATION:
        raise AppConflictError("Workers can only reject employer invitations")

    if actor_role in ("employer", "admin") and assignment.source != AssignmentSource.APPLICATION:
        raise AppConflictError("Employers can only reject worker applications")

    assignment.status = AssignmentStatus.REJECTED
    assignment.rejected_at = datetime.now(timezone.utc)

    sync_job_status(db, assignment.job)
    db.commit()
    db.refresh(assignment)
    return assignment


def start_assignment(db: Session, assignment: JobAssignment) -> JobAssignment:
    if assignment.status != AssignmentStatus.ACCEPTED:
        raise AppConflictError("Only accepted assignments can be started")

    now = datetime.now(timezone.utc)
    assignment.started_at = assignment.started_at or now
    assignment.job.status = JobStatus.IN_PROGRESS

    db.commit()
    db.refresh(assignment)
    return assignment


def cancel_assignment(db: Session, assignment: JobAssignment) -> JobAssignment:
    if assignment.status == AssignmentStatus.COMPLETED:
        raise AppConflictError("Completed assignments cannot be cancelled")

    assignment.status = AssignmentStatus.CANCELLED
    assignment.cancelled_at = datetime.now(timezone.utc)

    sync_job_status(db, assignment.job)
    db.commit()
    db.refresh(assignment)
    return assignment


def complete_assignment(db: Session, assignment: JobAssignment) -> JobAssignment:
    if assignment.started_at is None:
        raise AppConflictError("Assignment must be started before completion")

    now = datetime.now(timezone.utc)
    assignment.completed_at = now
    assignment.status = AssignmentStatus.COMPLETED

    sync_job_status(db, assignment.job)
    db.commit()
    db.refresh(assignment)
    return assignment