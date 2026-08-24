from datetime import date, time
from typing import Optional

from pydantic import BaseModel, ConfigDict

from app.enums import DutyType, ShiftType
from app.schemas.resident import Resident
from app.schemas.staff import Staff


class DutyBlock(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    shift_date: date
    shift_type: ShiftType
    staff: Staff
    type: DutyType
    start_time: time
    end_time: time
    resident: Optional[Resident] = None
    is_active: bool = True
