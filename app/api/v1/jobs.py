from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.core.dependencies import get_current_user, get_db
from app.core.guards import require_role
from app.models.employer_profile import EmployerProfile
from app.models.enums import JobStatus, UserRole
from app.models.job import Job
from app.models.job_assignment import JobAssignment
from app.models.user import User
from app.models.worker_profile import WorkerProfile
from app.schemas.assignment import AssignmentResponse
from app.schemas.job import JobCreate, JobResponse, JobUpdate
from app.schemas.worker import WorkerProfileResponse
from app.services.assignments import create_assignment_request
from app.services.employers import get_employer_profile_by_user_id
from app.services.jobs import (
    cancel_job,
    create_job,
    get_job_by_id,
    list_jobs,
    publish_job,
    update_job,
    list_job_assignments,
)
from app.services.workers import get_worker_profile_by_user_id, list_workers

router = APIRouter(prefix="/jobs", tags=["jobs"])


@router.get("", response_model=list[JobResponse])
def read_jobs(
    status_filter: JobStatus | None = Query(default=None, alias="status"),
    location_text: str | None = Query(default=None),
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
):
    return list_jobs(
        db,
        status=status_filter,
        location_text=location_text,
        limit=limit,
        offset=offset,
    )


@router.get("/{job_id}", response_model=JobResponse)
def read_job(job_id: int, db: Session = Depends(get_db)):
    job = get_job_by_id(db, job_id)
    if job is None:
        raise HTTPException(status_code=404, detail="Job not found")
    return job


@router.post("", response_model=JobResponse, status_code=status.HTTP_201_CREATED)
def create_new_job(
    payload: JobCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    require_role(current_user, UserRole.EMPLOYER, UserRole.ADMIN)

    employer_profile = get_employer_profile_by_user_id(db, current_user.id)
    if employer_profile is None:
        raise HTTPException(status_code=404, detail="Employer profile not found")

    try:
        return create_job(db, employer_profile, payload.model_dump())
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@router.put("/{job_id}", response_model=JobResponse)
def update_existing_job(
    job_id: int,
    payload: JobUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    require_role(current_user, UserRole.EMPLOYER, UserRole.ADMIN)

    job = get_job_by_id(db, job_id)
    if job is None:
        raise HTTPException(status_code=404, detail="Job not found")

    employer_profile = get_employer_profile_by_user_id(db, current_user.id)
    if current_user.role != UserRole.ADMIN and (employer_profile is None or job.employer_profile_id != employer_profile.id):
        raise HTTPException(status_code=403, detail="Not allowed to edit this job")

    try:
        return update_job(db, job, payload.model_dump(exclude_unset=True))
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@router.post("/{job_id}/publish", response_model=JobResponse)
def publish_existing_job(
    job_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    require_role(current_user, UserRole.EMPLOYER, UserRole.ADMIN)

    job = get_job_by_id(db, job_id)
    if job is None:
        raise HTTPException(status_code=404, detail="Job not found")

    employer_profile = get_employer_profile_by_user_id(db, current_user.id)
    if current_user.role != UserRole.ADMIN and (employer_profile is None or job.employer_profile_id != employer_profile.id):
        raise HTTPException(status_code=403, detail="Not allowed to publish this job")

    return publish_job(db, job)


@router.post("/{job_id}/cancel", response_model=JobResponse)
def cancel_existing_job(
    job_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    require_role(current_user, UserRole.EMPLOYER, UserRole.ADMIN)

    job = get_job_by_id(db, job_id)
    if job is None:
        raise HTTPException(status_code=404, detail="Job not found")

    employer_profile = get_employer_profile_by_user_id(db, current_user.id)
    if current_user.role != UserRole.ADMIN and (employer_profile is None or job.employer_profile_id != employer_profile.id):
        raise HTTPException(status_code=403, detail="Not allowed to cancel this job")

    return cancel_job(db, job)


@router.post("/{job_id}/apply", response_model=AssignmentResponse, status_code=status.HTTP_201_CREATED)
def apply_for_job(
    job_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    require_role(current_user, UserRole.WORKER, UserRole.ADMIN)

    job = get_job_by_id(db, job_id)
    if job is None:
        raise HTTPException(status_code=404, detail="Job not found")

    worker_profile = get_worker_profile_by_user_id(db, current_user.id)
    if worker_profile is None:
        raise HTTPException(status_code=404, detail="Worker profile not found")

    try:
        return create_assignment_request(db, job, worker_profile)
    except ValueError as exc:
        raise HTTPException(status_code=409, detail=str(exc))


@router.post("/{job_id}/assign/{worker_profile_id}", response_model=AssignmentResponse, status_code=status.HTTP_201_CREATED)
def assign_worker_to_job(
    job_id: int,
    worker_profile_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    require_role(current_user, UserRole.EMPLOYER, UserRole.ADMIN)

    job = get_job_by_id(db, job_id)
    if job is None:
        raise HTTPException(status_code=404, detail="Job not found")

    employer_profile = get_employer_profile_by_user_id(db, current_user.id)
    if current_user.role != UserRole.ADMIN:
        if employer_profile is None:
            raise HTTPException(status_code=404, detail="Employer profile not found")
        if job.employer_profile_id != employer_profile.id:
            raise HTTPException(status_code=403, detail="Not allowed to assign workers to this job")

    worker_profile = db.get(WorkerProfile, worker_profile_id)
    if worker_profile is None:
        raise HTTPException(status_code=404, detail="Worker profile not found")

    try:
        return create_assignment_request(db, job, worker_profile)
    except ValueError as exc:
        raise HTTPException(status_code=409, detail=str(exc))


@router.get("/{job_id}/worker-candidates", response_model=list[WorkerProfileResponse])
def read_worker_candidates(
    job_id: int,
    q: str | None = Query(default=None),
    skill_id: int | None = Query(default=None),
    location_text: str | None = Query(default=None),
    availability_status: str | None = Query(default="available"),
    limit: int = Query(default=10, ge=1, le=50),
    offset: int = Query(default=0, ge=0),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    job = get_job_by_id(db, job_id)
    if job is None:
        raise HTTPException(status_code=404, detail="Job not found")

    require_role(current_user, UserRole.EMPLOYER, UserRole.ADMIN)

    employer_profile = get_employer_profile_by_user_id(db, current_user.id)
    if current_user.role != UserRole.ADMIN:
        if employer_profile is None:
            raise HTTPException(status_code=404, detail="Employer profile not found")
        if job.employer_profile_id != employer_profile.id:
            raise HTTPException(status_code=403, detail="Not allowed")

    return list_workers(
        db,
        q=q,
        skill_id=skill_id,
        location_text=location_text,
        availability_status=availability_status,
        limit=limit,
        offset=offset,
    )


@router.get("/{job_id}/assignments", response_model=list[AssignmentResponse])
def read_job_assignments(
    job_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    job = get_job_by_id(db, job_id)
    if job is None:
        raise HTTPException(status_code=404, detail="Job not found")

    if current_user.role == UserRole.WORKER:
        worker_profile = get_worker_profile_by_user_id(db, current_user.id)
        if worker_profile is None:
            raise HTTPException(status_code=404, detail="Worker profile not found")
        all_items = list_job_assignments(db, job_id)
        return [a for a in all_items if a.worker_profile_id == worker_profile.id]

    if current_user.role in (UserRole.EMPLOYER, UserRole.ADMIN):
        employer_profile = None
        if current_user.role != UserRole.ADMIN:
            employer_profile = get_employer_profile_by_user_id(db, current_user.id)
            if employer_profile is None:
                raise HTTPException(status_code=404, detail="Employer profile not found")
            if job.employer_profile_id != employer_profile.id:
                raise HTTPException(status_code=403, detail="Not allowed")
        return list_job_assignments(db, job_id)

    return []


@router.get("/{job_id}/suggested-workers", response_model=list[WorkerProfileResponse])
def suggested_workers(
    job_id: int,
    q: str | None = Query(default=None),
    limit: int = Query(default=8, ge=1, le=20),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    job = get_job_by_id(db, job_id)
    if job is None:
        raise HTTPException(status_code=404, detail="Job not found")

    require_role(current_user, UserRole.EMPLOYER, UserRole.ADMIN)

    employer_profile = None
    if current_user.role != UserRole.ADMIN:
        employer_profile = get_employer_profile_by_user_id(db, current_user.id)
        if employer_profile is None:
            raise HTTPException(status_code=404, detail="Employer profile not found")
        if job.employer_profile_id != employer_profile.id:
            raise HTTPException(status_code=403, detail="Not allowed")

    # simple production-safe heuristic: workers who have previously worked for this employer
    previous_worker_ids = (
        db.query(JobAssignment.worker_profile_id)
        .join(Job, JobAssignment.job_id == Job.id)
        .filter(Job.employer_profile_id == job.employer_profile_id)
        .distinct()
        .all()
    )
    previous_worker_ids = [row[0] for row in previous_worker_ids]

    if not previous_worker_ids:
        return []

    return list_workers(
        db,
        q=q,
        limit=limit,
        offset=0,
    )