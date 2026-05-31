from datetime import time
from decimal import Decimal

from pydantic import BaseModel, Field


class SkillSummary(BaseModel):
    id: int
    name: str
    category: str

    class Config:
        from_attributes = True


class WorkerSkillCreate(BaseModel):
    skill_id: int
    years_experience: int | None = Field(default=None, ge=0, le=60)
    experience_level: int | None = Field(default=None, ge=1, le=10)


class AvailabilityBlockCreate(BaseModel):
    day_of_week: int = Field(ge=0, le=6)
    start_time: time
    end_time: time
    is_recurring: bool = True
    active: bool = True


class WorkerSkillResponse(BaseModel):
    id: int
    skill_id: int
    years_experience: int | None
    experience_level: int | None
    skill: SkillSummary | None = None

    class Config:
        from_attributes = True


class AvailabilityBlockResponse(BaseModel):
    id: int
    day_of_week: int
    start_time: time
    end_time: time
    is_recurring: bool
    active: bool

    class Config:
        from_attributes = True


class WorkerProfileUpsert(BaseModel):
    bio: str | None = None
    years_experience: int | None = Field(default=None, ge=0, le=60)
    location_text: str | None = Field(default=None, max_length=255)
    hourly_expected_rate: Decimal | None = Field(default=None, ge=0)
    availability_status: str = Field(default="available", max_length=40)
    profile_photo_url: str | None = Field(default=None, max_length=512)


class WorkerProfileResponse(BaseModel):
    id: int
    user_id: int
    bio: str | None
    years_experience: int | None
    location_text: str | None
    hourly_expected_rate: Decimal | None
    availability_status: str
    profile_photo_url: str | None
    verification_status: str
    is_active: bool
    worker_skills: list[WorkerSkillResponse] = []
    availability_blocks: list[AvailabilityBlockResponse] = []

    class Config:
        from_attributes = True