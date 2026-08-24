from sqlalchemy.orm import Session

from app.models.resident import Resident


class ResidentRepository:
    def __init__(self, db: Session):
        self.db = db

    def create(self, resident: Resident) -> Resident:
        self.db.add(resident)
        self.db.commit()
        self.db.refresh(resident)
        return resident

    def get_by_id(self, resident_id: str) -> Resident | None:
        return self.db.query(Resident).filter(Resident.id == resident_id).first()

    def get_all(self) -> list[Resident]:
        return self.db.query(Resident).all()

    def get_residents_requiring_one_to_one(self) -> list[Resident]:
        return (
            self.db.query(Resident)
            .filter(Resident.requires_one_to_one.is_(True))
            .all()
        )

    def get_by_ids(self, resident_ids: list[str]) -> list[Resident]:
        return self.db.query(Resident).filter(Resident.id.in_(resident_ids)).all()

    def update(self, resident: Resident) -> Resident:
        self.db.commit()
        self.db.refresh(resident)
        return resident

    def delete(self, resident_id: str) -> bool:
        resident = self.get_by_id(resident_id)
        if resident is None:
            return False
        self.db.delete(resident)
        self.db.commit()
        return True
