from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel

from app.models.enums import AssignmentSource, AssignmentStatus, JobStatus, PayType


class UserSummary(BaseModel):
    id: int
    full_name: str
    email: str

    class Config:
        from_attributes = True


class WorkerProfileSummary(BaseModel):
    id: int
    user_id: int
    bio: str | None
    location_text: str | None
    hourly_expected_rate: Decimal | None
    availability_status: str
    verification_status: str
    is_active: bool
    user: UserSummary | None = None

    class Config:
        from_attributes = True


class JobSummary(BaseModel):
    id: int
    title: str
    location_text: str | None
    pay_type: PayType
    pay_amount: Decimal
    status: JobStatus
    required_workers: int

    class Config:
        from_attributes = True


class AssignmentResponse(BaseModel):
    id: int
    job_id: int
    worker_profile_id: int
    status: AssignmentStatus
    source: AssignmentSource
    assigned_at: datetime | None
    accepted_at: datetime | None
    rejected_at: datetime | None
    started_at: datetime | None
    completed_at: datetime | None
    cancelled_at: datetime | None
    job: JobSummary | None = None
    worker_profile: WorkerProfileSummary | None = None

    class Config:
        from_attributes = True