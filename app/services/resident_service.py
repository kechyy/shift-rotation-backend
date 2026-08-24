from sqlalchemy.orm import Session

from app.models.resident import Resident as ResidentModel
from app.repositories.resident_repository import ResidentRepository
from app.schemas.resident import Resident, ResidentUpdate


class ResidentService:
    def __init__(self, db: Session) -> None:
        self._repository = ResidentRepository(db)

    def list_residents(self) -> list[Resident]:
        return [Resident.model_validate(r) for r in self._repository.get_all()]

    def create_resident(self, data: Resident) -> Resident:
        resident = ResidentModel(
            id=data.id,
            name=data.name,
            requires_one_to_one=data.requires_one_to_one,
            risk_tier=data.risk_tier.value,
        )
        created = self._repository.create(resident)
        return Resident.model_validate(created)

    def update_resident(self, resident_id: str, data: ResidentUpdate) -> Resident | None:
        resident = self._repository.get_by_id(resident_id)
        if resident is None:
            return None
        if data.requires_one_to_one is not None:
            resident.requires_one_to_one = data.requires_one_to_one
        if data.risk_tier is not None:
            resident.risk_tier = data.risk_tier.value
        updated = self._repository.update(resident)
        return Resident.model_validate(updated)
