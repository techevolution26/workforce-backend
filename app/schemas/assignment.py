from datetime import datetime

from pydantic import BaseModel

from app.models.enums import AssignmentStatus


class AssignmentResponse(BaseModel):
    id: int
    job_id: int
    worker_profile_id: int
    status: AssignmentStatus
    assigned_at: datetime | None
    accepted_at: datetime | None
    rejected_at: datetime | None
    started_at: datetime | None
    completed_at: datetime | None
    cancelled_at: datetime | None

    class Config:
        from_attributes = True