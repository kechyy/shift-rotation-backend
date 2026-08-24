from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.auth import get_current_staff
from app.database import get_db
from app.models.staff import Staff as StaffModel
from app.repositories.staff_repository import StaffRepository
from app.schemas.auth import LoginRequest, LoginResponse, LoginStaffOption
from app.schemas.staff import Staff
from app.security import create_access_token, verify_pin

router = APIRouter(prefix="/auth", tags=["auth"])


@router.get("/staff", response_model=list[LoginStaffOption])
def list_login_staff(db: Session = Depends(get_db)):
    """Staff names for the login picker — no credentials."""
    return [
        LoginStaffOption(id=s.id, name=s.name, is_floor_lead=s.is_floor_lead)
        for s in StaffRepository(db).get_all()
    ]


@router.post("/login", response_model=LoginResponse)
def login(body: LoginRequest, db: Session = Depends(get_db)):
    staff = StaffRepository(db).get_by_id(body.staff_id)
    if staff is None or not verify_pin(body.pin, staff.pin_hash):
        raise HTTPException(status_code=401, detail="Invalid staff or PIN")
    token = create_access_token(staff.id)
    return LoginResponse(
        access_token=token,
        staff=Staff.model_validate(staff),
    )


@router.get("/me", response_model=Staff)
def me(current: StaffModel = Depends(get_current_staff)):
    return Staff.model_validate(current)
