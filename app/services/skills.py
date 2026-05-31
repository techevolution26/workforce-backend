from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.skill import Skill


def list_skills(db: Session, *, active_only: bool = True) -> list[Skill]:
    stmt = select(Skill).order_by(Skill.category.asc(), Skill.name.asc())
    if active_only:
        stmt = stmt.where(Skill.active.is_(True))
    return list(db.execute(stmt).scalars().all())