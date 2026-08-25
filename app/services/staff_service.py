from sqlalchemy.orm import Session

from app.models.staff import Staff as StaffModel
from app.repositories.staff_repository import StaffRepository
from app.schemas.staff import Staff, StaffCreate
from app.security import hash_pin


class StaffService:
    def __init__(self, db: Session) -> None:
        self._repository = StaffRepository(db)

    def list_staff(self) -> list[Staff]:
        return [Staff.model_validate(s) for s in self._repository.get_all()]

    def create_staff(self, data: StaffCreate) -> Staff:
        staff = StaffModel(
            id=data.id,
            name=data.name,
            is_floor_lead=data.is_floor_lead,
            pin_hash=hash_pin(data.pin),
        )
        created = self._repository.create(staff)
        return Staff.model_validate(created)
