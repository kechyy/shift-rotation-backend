from datetime import date, time
from typing import TYPE_CHECKING

from sqlalchemy import Boolean, Date, Enum, ForeignKey, Integer, Time
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base
from app.enums import DutyType, ShiftType

if TYPE_CHECKING:
    from app.models.resident import Resident
    from app.models.staff import Staff


class DutyBlock(Base):
    __tablename__ = "duty_blocks"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    shift_date: Mapped[date] = mapped_column(Date)
    shift_type: Mapped[ShiftType] = mapped_column(Enum(ShiftType))
    staff_id: Mapped[str] = mapped_column(ForeignKey("staff.id"))
    type: Mapped[DutyType] = mapped_column(Enum(DutyType))
    start_time: Mapped[time] = mapped_column(Time)
    end_time: Mapped[time] = mapped_column(Time)
    resident_id: Mapped[str | None] = mapped_column(ForeignKey("residents.id"), nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, server_default="1")

    staff: Mapped["Staff"] = relationship(back_populates="duty_blocks")
    # One-directional: navigate duty_block → resident, not resident → duty_blocks.
    resident: Mapped["Resident | None"] = relationship()
