from sqlalchemy.orm import Session

from app.models.staff import Staff


class StaffRepository:
    def __init__(self, db: Session):
        self.db = db

    def create(self, staff: Staff) -> Staff:
        self.db.add(staff)
        self.db.commit()
        self.db.refresh(staff)
        return staff

    def get_by_id(self, staff_id: str) -> Staff | None:
        return self.db.query(Staff).filter(Staff.id == staff_id).first()

    def get_all(self) -> list[Staff]:
        return self.db.query(Staff).all()

    def get_by_ids(self, staff_ids: list[str]) -> list[Staff]:
        return self.db.query(Staff).filter(Staff.id.in_(staff_ids)).all()

    def delete(self, staff_id: str) -> bool:
        staff = self.get_by_id(staff_id)
        if staff is None:
            return False
        self.db.delete(staff)
        self.db.commit()
        return True
