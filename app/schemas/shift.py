from datetime import date

from pydantic import BaseModel, Field

from app.enums import ShiftType
from app.schemas.duty_block import DutyBlock


class RotationWarning(BaseModel):
    code: str
    message: str


class GenerateShiftRequest(BaseModel):
    shift_date: date
    shift_type: ShiftType
    staff_ids: list[str] = Field(min_length=1)
    resident_ids: list[str] = Field(min_length=1)


class GenerateShiftResponse(BaseModel):
    blocks: list[DutyBlock]
    warnings: list[RotationWarning] = Field(default_factory=list)
