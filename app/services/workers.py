from sqlalchemy import select, or_
from sqlalchemy.orm import Session, selectinload

from app.models.availability_block import AvailabilityBlock
from app.models.skill import Skill
from app.models.user import User
from app.models.worker_profile import WorkerProfile
from app.models.worker_skill import WorkerSkill
from app.models.enums import UserRole
from app.models.availability_block import AvailabilityBlock



def get_worker_profile_by_user_id(db: Session, user_id: int) -> WorkerProfile | None:
    stmt = (
        select(WorkerProfile)
        .where(WorkerProfile.user_id == user_id)
        .options(
            selectinload(WorkerProfile.worker_skills).selectinload(WorkerSkill.skill),
            selectinload(WorkerProfile.availability_blocks),
        )
    )
    return db.execute(stmt).scalar_one_or_none()


def get_worker_profile_by_id(db: Session, worker_profile_id: int) -> WorkerProfile | None:
    stmt = (
        select(WorkerProfile)
        .where(WorkerProfile.id == worker_profile_id)
        .options(
            selectinload(WorkerProfile.worker_skills).selectinload(WorkerSkill.skill),
            selectinload(WorkerProfile.availability_blocks),
        )
    )
    return db.execute(stmt).scalar_one_or_none()


def upsert_worker_profile(db: Session, user: User, data: dict) -> WorkerProfile:
    profile = get_worker_profile_by_user_id(db, user.id)
    if profile is None:
        profile = WorkerProfile(user_id=user.id)
        db.add(profile)

    for key, value in data.items():
        if value is not None:
            setattr(profile, key, value)

    db.commit()
    db.refresh(profile)
    return profile


def list_workers(
    db: Session,
    *,
    q: str | None = None,
    skill_id: int | None = None,
    location_text: str | None = None,
    availability_status: str | None = None,
    limit: int = 20,
    offset: int = 0,
) -> list[WorkerProfile]:
    stmt = (
        select(WorkerProfile)
        .join(User, WorkerProfile.user_id == User.id)
        .where(User.role == UserRole.WORKER)
        .options(
            selectinload(WorkerProfile.worker_skills).selectinload(WorkerSkill.skill),
            selectinload(WorkerProfile.availability_blocks),
        )
        .order_by(WorkerProfile.id.desc())
        .limit(limit)
        .offset(offset)
    )

    if skill_id is not None:
        stmt = stmt.join(WorkerSkill).where(WorkerSkill.skill_id == skill_id)

    if location_text:
        stmt = stmt.where(WorkerProfile.location_text.ilike(f"%{location_text}%"))

    if availability_status:
        stmt = stmt.where(WorkerProfile.availability_status == availability_status)

    return list(db.execute(stmt).scalars().unique().all())


def add_worker_skill(db: Session, worker_profile_id: int, payload: dict) -> WorkerSkill:
    skill = db.get(Skill, payload["skill_id"])
    if skill is None:
        raise ValueError("Skill not found")

    existing = (
        db.query(WorkerSkill)
        .filter(
            WorkerSkill.worker_profile_id == worker_profile_id,
            WorkerSkill.skill_id == payload["skill_id"],
        )
        .first()
    )
    if existing:
        for key, value in payload.items():
            if key != "skill_id" and value is not None:
                setattr(existing, key, value)
        db.commit()
        db.refresh(existing)
        return existing

    row = WorkerSkill(worker_profile_id=worker_profile_id, **payload)
    db.add(row)
    db.commit()
    db.refresh(row)
    return row


def remove_worker_skill(db: Session, worker_profile_id: int, worker_skill_id: int) -> bool:
    row = (
        db.query(WorkerSkill)
        .filter(
            WorkerSkill.id == worker_skill_id,
            WorkerSkill.worker_profile_id == worker_profile_id,
        )
        .first()
    )
    if row is None:
        return False
    db.delete(row)
    db.commit()
    return True


def add_availability_block(db: Session, worker_profile_id: int, payload: dict) -> AvailabilityBlock:
    row = AvailabilityBlock(worker_profile_id=worker_profile_id, **payload)
    db.add(row)
    db.commit()
    db.refresh(row)
    return row


def remove_availability_block(db: Session, worker_profile_id: int, availability_block_id: int) -> bool:
    row = (
        db.query(AvailabilityBlock)
        .filter(
            AvailabilityBlock.id == availability_block_id,
            AvailabilityBlock.worker_profile_id == worker_profile_id,
        )
        .first()
    )
    if row is None:
        return False
    db.delete(row)
    db.commit()
    return True


def get_worker_profile_by_user_id(db: Session, user_id: int) -> WorkerProfile | None:
    stmt = (
        select(WorkerProfile)
        .where(WorkerProfile.user_id == user_id)
        .options(
            selectinload(WorkerProfile.worker_skills).selectinload(WorkerSkill.skill),
            selectinload(WorkerProfile.availability_blocks),
        )
    )
    return db.execute(stmt).scalar_one_or_none()


def get_worker_profile_by_id(db: Session, worker_profile_id: int) -> WorkerProfile | None:
    stmt = (
        select(WorkerProfile)
        .where(WorkerProfile.id == worker_profile_id)
        .options(
            selectinload(WorkerProfile.worker_skills).selectinload(WorkerSkill.skill),
            selectinload(WorkerProfile.availability_blocks),
        )
    )
    return db.execute(stmt).scalar_one_or_none()


def list_workers(
    db: Session,
    *,
    q: str | None = None,
    skill_id: int | None = None,
    location_text: str | None = None,
    availability_status: str | None = None,
    limit: int = 20,
    offset: int = 0,
) -> list[WorkerProfile]:
    stmt = (
        select(WorkerProfile)
        .join(User, WorkerProfile.user_id == User.id)
        .where(User.role == UserRole.WORKER)
        .options(
            selectinload(WorkerProfile.worker_skills).selectinload(WorkerSkill.skill),
            selectinload(WorkerProfile.availability_blocks),
        )
        .order_by(WorkerProfile.id.desc())
        .limit(limit)
        .offset(offset)
    )

    if q:
        query = f"%{q}%"
        stmt = stmt.where(
            or_(
                WorkerProfile.bio.ilike(query),
                WorkerProfile.location_text.ilike(query),
                User.full_name.ilike(query),
                User.email.ilike(query),
            )
        )

    if skill_id is not None:
        stmt = stmt.join(WorkerSkill).where(WorkerSkill.skill_id == skill_id)

    if location_text:
        stmt = stmt.where(WorkerProfile.location_text.ilike(f"%{location_text}%"))

    if availability_status:
        stmt = stmt.where(WorkerProfile.availability_status == availability_status)

    return list(db.execute(stmt).scalars().unique().all())