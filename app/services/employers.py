from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.employer_profile import EmployerProfile
from app.models.user import User


def get_employer_profile_by_user_id(db: Session, user_id: int) -> EmployerProfile | None:
    stmt = select(EmployerProfile).where(EmployerProfile.user_id == user_id)
    return db.execute(stmt).scalar_one_or_none()


def get_employer_profile_by_id(db: Session, employer_profile_id: int) -> EmployerProfile | None:
    return db.get(EmployerProfile, employer_profile_id)


def upsert_employer_profile(db: Session, user: User, data: dict) -> EmployerProfile:
    profile = get_employer_profile_by_user_id(db, user.id)
    if profile is None:
        profile = EmployerProfile(user_id=user.id)
        db.add(profile)

    for key, value in data.items():
        if value is not None:
            setattr(profile, key, value)

    db.commit()
    db.refresh(profile)
    return profile