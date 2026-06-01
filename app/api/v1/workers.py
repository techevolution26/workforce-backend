from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.core.dependencies import get_current_user, get_db
from app.core.guards import require_role
from app.models.enums import UserRole
from app.models.user import User
from app.schemas.worker import (
    AvailabilityBlockCreate,
    AvailabilityBlockResponse,
    WorkerProfileResponse,
    WorkerProfileUpsert,
    WorkerSkillCreate,
    WorkerSkillResponse,
)
from app.services.workers import (
    add_availability_block,
    add_worker_skill,
    get_worker_profile_by_id,
    get_worker_profile_by_user_id,
    list_workers,
    remove_worker_skill,
    remove_availability_block,
    upsert_worker_profile,
)

from fastapi import Query
from app.models.availability_block import AvailabilityBlock
from app.services.skills import list_skills

router = APIRouter(prefix="/workers", tags=["workers"])


@router.get("", response_model=list[WorkerProfileResponse])
def read_workers(
    q: str | None = Query(default=None),
    skill_id: int | None = Query(default=None),
    location_text: str | None = Query(default=None),
    availability_status: str | None = Query(default=None),
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
):
    return list_workers(
        db,
        q=q,
        skill_id=skill_id,
        location_text=location_text,
        availability_status=availability_status,
        limit=limit,
        offset=offset,
    )


@router.get("/{worker_profile_id}", response_model=WorkerProfileResponse)
def read_worker_profile(worker_profile_id: int, db: Session = Depends(get_db)):
    profile = get_worker_profile_by_id(db, worker_profile_id)
    if profile is None:
        raise HTTPException(status_code=404, detail="Worker profile not found")
    return profile


@router.get("/me/profile", response_model=WorkerProfileResponse)
def read_my_worker_profile(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    require_role(current_user, UserRole.WORKER, UserRole.ADMIN)
    profile = get_worker_profile_by_user_id(db, current_user.id)
    if profile is None:
        raise HTTPException(status_code=404, detail="Worker profile not found")
    return profile


@router.put("/me/profile", response_model=WorkerProfileResponse)
def update_my_worker_profile(
    payload: WorkerProfileUpsert,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    require_role(current_user, UserRole.WORKER, UserRole.ADMIN)
    return upsert_worker_profile(db, current_user, payload.model_dump())


@router.post("/me/skills", response_model=WorkerSkillResponse, status_code=status.HTTP_201_CREATED)
def create_my_worker_skill(
    payload: WorkerSkillCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    require_role(current_user, UserRole.WORKER, UserRole.ADMIN)
    profile = get_worker_profile_by_user_id(db, current_user.id)
    if profile is None:
        raise HTTPException(status_code=404, detail="Worker profile not found")
    try:
        return add_worker_skill(db, profile.id, payload.model_dump())
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@router.delete("/me/skills/{worker_skill_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_my_worker_skill(
    worker_skill_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    require_role(current_user, UserRole.WORKER, UserRole.ADMIN)
    profile = get_worker_profile_by_user_id(db, current_user.id)
    if profile is None:
        raise HTTPException(status_code=404, detail="Worker profile not found")

    deleted = remove_worker_skill(db, profile.id, worker_skill_id)
    if not deleted:
        raise HTTPException(status_code=404, detail="Worker skill not found")


@router.post("/me/availability", response_model=AvailabilityBlockResponse, status_code=status.HTTP_201_CREATED)
def create_my_availability(
    payload: AvailabilityBlockCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    require_role(current_user, UserRole.WORKER, UserRole.ADMIN)
    profile = get_worker_profile_by_user_id(db, current_user.id)
    if profile is None:
        raise HTTPException(status_code=404, detail="Worker profile not found")
    return add_availability_block(db, profile.id, payload.model_dump())


@router.delete("/me/availability/{availability_block_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_my_availability(
    availability_block_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    require_role(current_user, UserRole.WORKER, UserRole.ADMIN)
    profile = get_worker_profile_by_user_id(db, current_user.id)
    if profile is None:
        raise HTTPException(status_code=404, detail="Worker profile not found")

    deleted = remove_availability_block(db, profile.id, availability_block_id)
    if not deleted:
        raise HTTPException(status_code=404, detail="Availability block not found")