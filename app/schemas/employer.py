from pydantic import BaseModel, Field


class EmployerProfileUpsert(BaseModel):
    company_name: str | None = Field(default=None, max_length=255)
    business_type: str | None = Field(default=None, max_length=120)
    contact_person: str | None = Field(default=None, max_length=120)
    location_text: str | None = Field(default=None, max_length=255)
    description: str | None = None


class EmployerProfileResponse(BaseModel):
    id: int
    user_id: int
    company_name: str | None
    business_type: str | None
    contact_person: str | None
    location_text: str | None
    description: str | None
    verification_status: str
    is_active: bool

    class Config:
        from_attributes = True