from datetime import date, timedelta

from sqlalchemy.orm import Session

from app.enums import ShiftType
from app.models.duty_block import DutyBlock as DutyBlockModel
from app.repositories.duty_block_repository import DutyBlockRepository
from app.schemas.duty_block import DutyBlock
from app.schemas.resident import Resident
from app.schemas.shift import GenerateShiftResponse, RotationWarning
from app.schemas.staff import Staff
from app.services.rotation_generator import RotationGenerator

FAIRNESS_LOOKBACK_DAYS = 14


class RotationService:
    """Orchestrates generate-then-persist for a shift rotation.

    RotationGenerator stays a pure algorithm (Pydantic DutyBlocks, no DB).
    This service owns history lookup, schema → model mapping, and the save.
    """

    def __init__(self, db: Session) -> None:
        self._generator = RotationGenerator()
        self._duty_blocks = DutyBlockRepository(db)

    def generate_and_save(
        self,
        staff: list[Staff],
        residents: list[Resident],
        shift_date: date,
        shift_type: ShiftType,
    ) -> GenerateShiftResponse:
        since = shift_date - timedelta(days=FAIRNESS_LOOKBACK_DAYS)
        prior_hours = self._duty_blocks.sum_one_to_one_hours_since(
            since,
            exclude_shift_date=shift_date,
            exclude_shift_type=shift_type,
        )
        result = self._generator.generate(
            staff=staff,
            residents=residents,
            shift_date=shift_date,
            shift_type=shift_type,
            prior_one_to_one_hours=prior_hours,
        )
        self._duty_blocks.replace_shift(
            shift_date,
            shift_type,
            [self._to_model(block) for block in result.blocks],
        )
        return GenerateShiftResponse(
            blocks=result.blocks,
            warnings=[
                RotationWarning(code=w.code, message=w.message)
                for w in result.warnings
            ],
        )

    def _to_model(self, block: DutyBlock) -> DutyBlockModel:
        return DutyBlockModel(
            shift_date=block.shift_date,
            shift_type=block.shift_type,
            staff_id=block.staff.id,
            type=block.type,
            start_time=block.start_time,
            end_time=block.end_time,
            resident_id=block.resident.id if block.resident else None,
            is_active=True,
        )
