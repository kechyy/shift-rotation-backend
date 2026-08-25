from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.auth import get_current_staff, require_floor_lead
from app.database import get_db
from app.models.staff import Staff as StaffModel
from app.repositories.resident_repository import ResidentRepository
from app.schemas.resident import Resident, ResidentUpdate
from app.services.resident_service import ResidentService

router = APIRouter(prefix="/residents", tags=["residents"])


@router.get("", response_model=list[Resident])
def list_residents(
    db: Session = Depends(get_db),
    _: StaffModel = Depends(get_current_staff),
):
    return ResidentService(db).list_residents()


@router.post("", response_model=Resident, status_code=201)
def create_resident(
    data: Resident,
    db: Session = Depends(get_db),
    _: StaffModel = Depends(require_floor_lead),
):
    """Create resident — Floor Lead for now; Home Manager role later."""
    if ResidentRepository(db).get_by_id(data.id) is not None:
        raise HTTPException(status_code=409, detail=f"Resident id already exists: {data.id}")
    return ResidentService(db).create_resident(data)


@router.patch("/{resident_id}", response_model=Resident)
def update_resident(
    resident_id: str,
    data: ResidentUpdate,
    db: Session = Depends(get_db),
    _: StaffModel = Depends(require_floor_lead),
):
    updated = ResidentService(db).update_resident(resident_id, data)
    if updated is None:
        raise HTTPException(status_code=404, detail=f"Unknown resident id: {resident_id}")
    return updated
