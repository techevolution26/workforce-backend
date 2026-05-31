from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.dependencies import get_db
from app.services.skills import list_skills

router = APIRouter(prefix="/skills", tags=["skills"])


@router.get("")
def read_skills(db: Session = Depends(get_db)):
    return list_skills(db)