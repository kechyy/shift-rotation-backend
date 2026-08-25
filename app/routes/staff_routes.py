from datetime import date

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.auth import get_current_staff, require_floor_lead
from app.database import get_db
from app.enums import ShiftType
from app.models.staff import Staff as StaffModel
from app.repositories.duty_block_repository import DutyBlockRepository
from app.schemas.duty_block import DutyBlock
from app.repositories.staff_repository import StaffRepository
from app.schemas.staff import Staff, StaffCreate
from app.services.staff_service import StaffService

router = APIRouter(prefix="/staff", tags=["staff"])


@router.get("", response_model=list[Staff])
def list_staff(
    db: Session = Depends(get_db),
    _: StaffModel = Depends(get_current_staff),
):
    return StaffService(db).list_staff()


@router.post("", response_model=Staff, status_code=201)
def create_staff(
    data: StaffCreate,
    db: Session = Depends(get_db),
    _: StaffModel = Depends(require_floor_lead),
):
    """Create staff — Floor Lead for now; Home Manager role later."""
    if StaffRepository(db).get_by_id(data.id) is not None:
        raise HTTPException(status_code=409, detail=f"Staff id already exists: {data.id}")
    return StaffService(db).create_staff(data)


@router.get("/{staff_id}/duty-blocks", response_model=list[DutyBlock])
def get_staff_duty_blocks(
    staff_id: str,
    shift_date: date,
    shift_type: ShiftType,
    db: Session = Depends(get_db),
    current: StaffModel = Depends(get_current_staff),
):
    if current.id != staff_id and not current.is_floor_lead:
        raise HTTPException(status_code=403, detail="Cannot view another staff member's duties")
    blocks = DutyBlockRepository(db).get_by_staff_and_shift(staff_id, shift_date, shift_type)
    return [DutyBlock.model_validate(block) for block in blocks]
