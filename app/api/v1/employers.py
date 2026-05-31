from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.core.dependencies import get_current_user, get_db
from app.core.guards import require_role
from app.models.enums import UserRole
from app.models.user import User
from app.schemas.employer import EmployerProfileResponse, EmployerProfileUpsert
from app.services.employers import (
    get_employer_profile_by_id,
    get_employer_profile_by_user_id,
    upsert_employer_profile,
)

router = APIRouter(prefix="/employers", tags=["employers"])


@router.get("/me/profile", response_model=EmployerProfileResponse)
def read_my_employer_profile(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    require_role(current_user, UserRole.EMPLOYER, UserRole.ADMIN)
    profile = get_employer_profile_by_user_id(db, current_user.id)
    if profile is None:
        raise HTTPException(status_code=404, detail="Employer profile not found")
    return profile


@router.put("/me/profile", response_model=EmployerProfileResponse)
def update_my_employer_profile(
    payload: EmployerProfileUpsert,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    require_role(current_user, UserRole.EMPLOYER, UserRole.ADMIN)
    return upsert_employer_profile(db, current_user, payload.model_dump())


@router.get("/{employer_profile_id}", response_model=EmployerProfileResponse)
def read_employer_profile(employer_profile_id: int, db: Session = Depends(get_db)):
    profile = get_employer_profile_by_id(db, employer_profile_id)
    if profile is None:
        raise HTTPException(status_code=404, detail="Employer profile not found")
    return profile