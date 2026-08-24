from datetime import date

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.auth import get_current_staff, require_floor_lead
from app.database import get_db
from app.enums import ShiftType
from app.models.staff import Staff as StaffModel
from app.repositories.duty_block_repository import DutyBlockRepository
from app.repositories.resident_repository import ResidentRepository
from app.repositories.staff_repository import StaffRepository
from app.schemas.duty_block import DutyBlock
from app.schemas.resident import Resident
from app.schemas.shift import GenerateShiftRequest, GenerateShiftResponse
from app.schemas.staff import Staff
from app.services.rotation_service import RotationService

router = APIRouter(prefix="/shifts", tags=["shifts"])


@router.post("/generate", response_model=GenerateShiftResponse, status_code=201)
def generate_shift(
    body: GenerateShiftRequest,
    db: Session = Depends(get_db),
    _: StaffModel = Depends(require_floor_lead),
):
    staff = _ordered_by_ids(
        StaffRepository(db).get_by_ids(body.staff_ids),
        body.staff_ids,
    )
    if len(staff) != len(set(body.staff_ids)):
        missing = sorted(set(body.staff_ids) - {s.id for s in staff})
        raise HTTPException(status_code=404, detail=f"Unknown staff ids: {missing}")

    residents = _ordered_by_ids(
        ResidentRepository(db).get_by_ids(body.resident_ids),
        body.resident_ids,
    )
    if len(residents) != len(set(body.resident_ids)):
        missing = sorted(set(body.resident_ids) - {r.id for r in residents})
        raise HTTPException(status_code=404, detail=f"Unknown resident ids: {missing}")

    return RotationService(db).generate_and_save(
        staff=[Staff.model_validate(s) for s in staff],
        residents=[Resident.model_validate(r) for r in residents],
        shift_date=body.shift_date,
        shift_type=body.shift_type,
    )


@router.get("/duty-blocks", response_model=list[DutyBlock])
def get_shift_duty_blocks(
    shift_date: date,
    shift_type: ShiftType,
    db: Session = Depends(get_db),
    _: StaffModel = Depends(get_current_staff),
):
    blocks = DutyBlockRepository(db).get_by_shift(shift_date, shift_type)
    return [DutyBlock.model_validate(block) for block in blocks]


def _ordered_by_ids(rows: list, ids: list[str]) -> list:
    by_id = {row.id: row for row in rows}
    return [by_id[item_id] for item_id in ids if item_id in by_id]
