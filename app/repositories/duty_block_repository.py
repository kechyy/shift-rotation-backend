from datetime import date, datetime, time, timedelta

from sqlalchemy.orm import Session, joinedload

from app.enums import DutyType, ShiftType
from app.models.duty_block import DutyBlock


def block_duration_hours(start: time, end: time) -> int:
    """Whole hours between start and end, handling midnight wrap (e.g. 22:00→00:00)."""
    start_dt = datetime.combine(date.min, start)
    end_dt = datetime.combine(date.min, end)
    if end_dt <= start_dt:
        end_dt += timedelta(days=1)
    return int((end_dt - start_dt).total_seconds() // 3600)


class DutyBlockRepository:
    def __init__(self, db: Session):
        self.db = db

    def create(self, duty_block: DutyBlock) -> DutyBlock:
        self.db.add(duty_block)
        self.db.commit()
        self.db.refresh(duty_block)
        return duty_block

    def create_many(self, duty_blocks: list[DutyBlock]) -> list[DutyBlock]:
        self.db.add_all(duty_blocks)
        self.db.commit()
        for duty_block in duty_blocks:
            self.db.refresh(duty_block)
        return duty_blocks

    def get_by_id(self, duty_block_id: int) -> DutyBlock | None:
        return self.db.query(DutyBlock).filter(DutyBlock.id == duty_block_id).first()

    def get_all(self) -> list[DutyBlock]:
        return self.db.query(DutyBlock).all()

    def get_by_staff_id(self, staff_id: str) -> list[DutyBlock]:
        return (
            self.db.query(DutyBlock)
            .filter(
                DutyBlock.staff_id == staff_id,
                DutyBlock.is_active.is_(True),
            )
            .order_by(DutyBlock.shift_date, DutyBlock.start_time)
            .all()
        )

    def get_by_shift(self, shift_date: date, shift_type: ShiftType) -> list[DutyBlock]:
        return (
            self.db.query(DutyBlock)
            .options(joinedload(DutyBlock.staff), joinedload(DutyBlock.resident))
            .filter(
                DutyBlock.shift_date == shift_date,
                DutyBlock.shift_type == shift_type,
                DutyBlock.is_active.is_(True),
            )
            .order_by(DutyBlock.start_time)
            .all()
        )

    def get_by_staff_and_shift(
        self,
        staff_id: str,
        shift_date: date,
        shift_type: ShiftType,
    ) -> list[DutyBlock]:
        return (
            self.db.query(DutyBlock)
            .options(joinedload(DutyBlock.staff), joinedload(DutyBlock.resident))
            .filter(
                DutyBlock.staff_id == staff_id,
                DutyBlock.shift_date == shift_date,
                DutyBlock.shift_type == shift_type,
                DutyBlock.is_active.is_(True),
            )
            .order_by(DutyBlock.start_time)
            .all()
        )

    def sum_one_to_one_hours_since(
        self,
        since: date,
        *,
        exclude_shift_date: date | None = None,
        exclude_shift_type: ShiftType | None = None,
    ) -> dict[str, int]:
        """Sum ONE_TO_ONE duty hours per staff from `since` onward (inclusive).

        Duration is end_time − start_time (midnight-safe), not row count — so
        future mid-block splits stay fair by construction.
        """
        query = self.db.query(DutyBlock).filter(
            DutyBlock.type == DutyType.ONE_TO_ONE,
            DutyBlock.shift_date >= since,
            DutyBlock.is_active.is_(True),
        )
        if exclude_shift_date is not None and exclude_shift_type is not None:
            query = query.filter(
                ~(
                    (DutyBlock.shift_date == exclude_shift_date)
                    & (DutyBlock.shift_type == exclude_shift_type)
                )
            )

        hours: dict[str, int] = {}
        for block in query.all():
            hours[block.staff_id] = hours.get(block.staff_id, 0) + block_duration_hours(
                block.start_time,
                block.end_time,
            )
        return hours

    def get_by_ids(self, duty_block_ids: list[int]) -> list[DutyBlock]:
        return self.db.query(DutyBlock).filter(DutyBlock.id.in_(duty_block_ids)).all()

    def replace_shift(
        self,
        shift_date: date,
        shift_type: ShiftType,
        duty_blocks: list[DutyBlock],
    ) -> list[DutyBlock]:
        """Archive the current rota (is_active=False) and insert the new version.

        Never hard-deletes — previous versions stay for audit. One transaction.
        """
        existing_active = (
            self.db.query(DutyBlock)
            .filter(
                DutyBlock.shift_date == shift_date,
                DutyBlock.shift_type == shift_type,
                DutyBlock.is_active.is_(True),
            )
            .all()
        )
        for row in existing_active:
            row.is_active = False
        self.db.add_all(duty_blocks)
        try:
            self.db.commit()
        except Exception:
            self.db.rollback()
            raise
        for duty_block in duty_blocks:
            self.db.refresh(duty_block)
        return duty_blocks

    def delete(self, duty_block_id: int) -> bool:
        duty_block = self.get_by_id(duty_block_id)
        if duty_block is None:
            return False
        duty_block.is_active = False
        self.db.commit()
        return True
