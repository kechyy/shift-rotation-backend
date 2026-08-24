"""Seed staff and residents from the handwritten night-shift rota.

Run from backend/:  poetry run python scripts/seed_night_shift.py

Demo PIN for every seeded staff: 1234
Then POST /auth/login, use Bearer token for generate / duties.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.database import Base, SessionLocal, engine
from app.demo_roster import (
    DEMO_SHIFT_DATE,
    RESIDENT_ROSTER,
    STAFF_IDS,
    STAFF_ROSTER,
)
from app.models.duty_block import DutyBlock
from app.models.resident import Resident
from app.models.staff import Staff
from app.security import DEMO_PIN, hash_pin


def seed() -> None:
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        pin_hash = hash_pin(DEMO_PIN)
        for row in STAFF_ROSTER:
            staff = Staff(**row, pin_hash=pin_hash)
            db.merge(staff)
        roster_staff_ids = set(STAFF_IDS)
        roster_resident_ids = {row["id"] for row in RESIDENT_ROSTER}
        for row in RESIDENT_ROSTER:
            db.merge(Resident(**row))
        for staff in db.query(Staff).all():
            if staff.id not in roster_staff_ids:
                db.query(DutyBlock).filter(DutyBlock.staff_id == staff.id).delete(
                    synchronize_session=False
                )
                db.delete(staff)
            elif not staff.pin_hash:
                staff.pin_hash = pin_hash
        for resident in db.query(Resident).all():
            if resident.id not in roster_resident_ids:
                resident.requires_one_to_one = False
        db.commit()
        one_to_one_count = (
            db.query(Resident).filter(Resident.requires_one_to_one.is_(True)).count()
        )
        print(f"Seeded {len(STAFF_ROSTER)} staff, {len(RESIDENT_ROSTER)} residents")
        lead_count = (
            db.query(Staff).filter(Staff.is_floor_lead.is_(True)).count()
        )
        print(f"Floor leads in roster: {lead_count}")
        print(f"Residents requiring 1:1: {one_to_one_count}")
        print(f"Demo shift date: {DEMO_SHIFT_DATE} (NIGHT)")
        print(f"Demo PIN for all staff: {DEMO_PIN}")
        print("Login: POST /auth/login { staff_id, pin } then use Authorization: Bearer")
    finally:
        db.close()


if __name__ == "__main__":
    seed()
