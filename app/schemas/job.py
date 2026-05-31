from decimal import Decimal
from datetime import date, time

from pydantic import BaseModel, Field

from app.models.enums import JobStatus, PayType


class JobRequiredSkillCreate(BaseModel):
    skill_id: int
    required_level: int | None = Field(default=None, ge=1, le=10)


class JobCreate(BaseModel):
    title: str = Field(min_length=3, max_length=180)
    description: str
    location_text: str | None = Field(default=None, max_length=255)
    required_workers: int = Field(default=1, ge=1, le=500)
    pay_type: PayType = PayType.DAILY
    pay_amount: Decimal = Field(ge=0)
    start_date: date | None = None
    end_date: date | None = None
    start_time: time | None = None
    end_time: time | None = None
    required_skills: list[JobRequiredSkillCreate] = Field(default_factory=list)


class JobUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=3, max_length=180)
    description: str | None = None
    location_text: str | None = Field(default=None, max_length=255)
    required_workers: int | None = Field(default=None, ge=1, le=500)
    pay_type: PayType | None = None
    pay_amount: Decimal | None = Field(default=None, ge=0)
    start_date: date | None = None
    end_date: date | None = None
    start_time: time | None = None
    end_time: time | None = None
    status: JobStatus | None = None
    required_skills: list[JobRequiredSkillCreate] | None = Field(default=None)


class JobRequiredSkillResponse(BaseModel):
    id: int
    skill_id: int
    required_level: int | None

    class Config:
        from_attributes = True


class JobResponse(BaseModel):
    id: int
    employer_profile_id: int
    title: str
    description: str
    location_text: str | None
    required_workers: int
    pay_type: PayType
    pay_amount: Decimal
    start_date: date | None
    end_date: date | None
    start_time: time | None
    end_time: time | None
    status: JobStatus
    required_skills: list[JobRequiredSkillResponse] = []

    class Config:
        from_attributes = True