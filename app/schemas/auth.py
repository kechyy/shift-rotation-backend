from pydantic import BaseModel, Field

from app.schemas.staff import Staff


class LoginStaffOption(BaseModel):
    """Public staff row for the login picker (no secrets)."""

    id: str
    name: str
    is_floor_lead: bool = False


class LoginRequest(BaseModel):
    staff_id: str
    pin: str = Field(min_length=4, max_length=6)


class LoginResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    staff: Staff
