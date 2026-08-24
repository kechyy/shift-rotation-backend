"""Proof scenarios — MONITORED-as-reserve + all-staff night breaks.

Source of truth: MONITORED_RESERVE_FIX.pdf
Run from backend/:  poetry run python scripts/verify_shortage_logic.py
"""

from __future__ import annotations

import sys
from collections import Counter
from datetime import date, time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.demo_roster import RESIDENT_ROSTER, STAFF_ROSTER
from app.enums import DutyType, RiskTier, ShiftType
from app.schemas.resident import Resident
from app.schemas.staff import Staff
from app.services.rotation_generator import (
    InsufficientStaffingError,
    RotationGenerator,
)

SHIFT_DATE = date(2026, 8, 17)
BREAK_HOURS = [
    (time(0, 0), time(1, 0)),
    (time(1, 0), time(2, 0)),
    (time(2, 0), time(3, 0)),
    (time(3, 0), time(4, 0)),
]


def _staff(n: int, *, lead: bool = True) -> list[Staff]:
    out: list[Staff] = []
    if lead:
        out.append(Staff(id="lead", name="Lead", is_floor_lead=True))
        start = 1
    else:
        start = 0
    for i in range(start, n):
        out.append(Staff(id=f"s{i}", name=f"Staff{i}", is_floor_lead=False))
    return out


def _high(n: int) -> list[Resident]:
    return [
        Resident(
            id=f"h{i}",
            name=f"High{i}",
            requires_one_to_one=True,
            risk_tier=RiskTier.HIGH,
        )
        for i in range(n)
    ]


def _monitored(n: int) -> list[Resident]:
    return [
        Resident(
            id=f"m{i}",
            name=f"Mon{i}",
            requires_one_to_one=True,
            risk_tier=RiskTier.MONITORED,
        )
        for i in range(n)
    ]


def _gen(staff: list[Staff], residents: list[Resident]):
    return RotationGenerator().generate(
        staff=staff,
        residents=residents,
        shift_date=SHIFT_DATE,
        shift_type=ShiftType.NIGHT,
    )


def _floor_never_zero(blocks) -> bool:
    for start, end in BREAK_HOURS:
        count = 0
        for b in blocks:
            if b.type != DutyType.FLOOR_WATCH:
                continue
            if b.start_time < end and b.end_time > start:
                count += 1
        if count < 1:
            return False
    return True


def _all_staff_have_break(blocks, staff: list[Staff]) -> bool:
    counts = Counter(b.staff.id for b in blocks if b.type == DutyType.BREAK)
    return all(counts.get(s.id, 0) >= 1 for s in staff)


def _oto_resident_ids(blocks) -> set[str]:
    return {
        b.resident.id
        for b in blocks
        if b.type == DutyType.ONE_TO_ONE and b.resident is not None
    }


def main() -> None:
    failures: list[str] = []
    high = 4

    # 1. total_staff == HIGH_count → must raise
    try:
        _gen(_staff(high), _high(high))
        failures.append("Scenario 1: expected InsufficientStaffingError")
    except InsufficientStaffingError as e:
        print("Scenario 1 OK:", e)

    # 2. total_staff == HIGH_count + 1 → refuse (best-case still no break capacity)
    try:
        _gen(_staff(high + 1), _high(high))
        failures.append("Scenario 2: expected InsufficientStaffingError (all-staff breaks)")
    except InsufficientStaffingError as e:
        msg = str(e)
        if "even after moving every eligible MONITORED" not in msg:
            failures.append(f"Scenario 2: expected new refusal wording, got: {e}")
        else:
            print("Scenario 2 OK (refused — breaks):", e)

    # 3. 6 staff, 4 HIGH only → refuse (capacity 4 < 6)
    try:
        _gen(_staff(high + 2), _high(high))
        failures.append("Scenario 3: expected InsufficientStaffingError (6 staff breaks)")
    except InsufficientStaffingError as e:
        msg = str(e)
        if "only 4 of 6 required breaks" not in msg and "You need at least" not in msg:
            failures.append(f"Scenario 3: expected shortfall message, got: {e}")
        else:
            print("Scenario 3 OK (refused — 6 staff / 4 HIGH):", e)

    # 4. total_staff == HIGH_count + 3 → succeed; everyone breaks including Lead
    staff7 = _staff(high + 3)
    r4 = _gen(staff7, _high(high))
    print(
        "Scenario 4 breaks:",
        dict(Counter(b.staff.id for b in r4.blocks if b.type == DutyType.BREAK)),
    )
    if not _all_staff_have_break(r4.blocks, staff7):
        failures.append("Scenario 4: not every staff member received a BREAK block")
    if not _floor_never_zero(r4.blocks):
        failures.append("Scenario 4: floor watch not covered every break hour")
    lead_breaks = [
        b for b in r4.blocks if b.staff.id == "lead" and b.type == DutyType.BREAK
    ]
    if not lead_breaks:
        failures.append("Scenario 4: Floor Lead must receive a BREAK block")

    # 5. PDF proof — 6 staff, 3 HIGH, 2 MONITORED → both sensor-only; all 6 break
    staff6 = _staff(6)
    residents_3h2m = _high(3) + _monitored(2)
    r5 = _gen(staff6, residents_3h2m)
    sensor_warnings = [
        w for w in r5.warnings if w.code == "MONITORED_SENSOR_ONLY"
    ]
    print(
        "Scenario 5 (6 staff / 3 HIGH / 2 MON):",
        len(sensor_warnings),
        "sensor warnings;",
        len([b for b in r5.blocks if b.type == DutyType.BREAK]),
        "breaks",
    )
    if len(sensor_warnings) != 2:
        failures.append(
            f"Scenario 5: expected 2 MONITORED_SENSOR_ONLY, got {len(sensor_warnings)}"
        )
    for w in sensor_warnings:
        if "freeing up a staff member" not in w.message:
            failures.append(f"Scenario 5: warning should explain trade-off: {w.message}")
    oto_ids = _oto_resident_ids(r5.blocks)
    if any(rid.startswith("m") for rid in oto_ids):
        failures.append("Scenario 5: MONITORED must not be on real 1:1")
    if not _all_staff_have_break(r5.blocks, staff6):
        failures.append("Scenario 5: not every staff member received a BREAK block")
    if not _floor_never_zero(r5.blocks):
        failures.append("Scenario 5: floor watch empty during a break hour")
    free_on_floor = {
        b.staff.id
        for b in r5.blocks
        if b.type == DutyType.FLOOR_WATCH and b.start_time == time(20, 0)
    }
    if len(free_on_floor) < 3:
        failures.append(
            f"Scenario 5: expected ≥3 free from 1:1 at shift start, got {len(free_on_floor)}"
        )

    # 6. PDF proof — 6 staff, 4 HIGH, 2 MONITORED → still refuse; new message
    try:
        _gen(_staff(6), _high(4) + _monitored(2))
        failures.append("Scenario 6: expected InsufficientStaffingError")
    except InsufficientStaffingError as e:
        msg = str(e)
        ok = (
            "even after moving every eligible MONITORED" in msg
            and "You need at least" in msg
            and ("Mon0" in msg or "MONITORED already assumed" in msg)
        )
        if not ok:
            failures.append(f"Scenario 6: expected new shortfall wording, got: {e}")
        else:
            print("Scenario 6 OK (6 staff / 4 HIGH / 2 MON still refuse):", e)

    # 7. PDF proof — surplus > 0 → at least one MONITORED upgraded to real 1:1
    staff9 = _staff(9)
    r7 = _gen(staff9, _high(4) + _monitored(2))
    oto_ids7 = _oto_resident_ids(r7.blocks)
    upgraded = [rid for rid in oto_ids7 if rid.startswith("m")]
    sensor7 = [w for w in r7.warnings if w.code == "MONITORED_SENSOR_ONLY"]
    print(
        "Scenario 7 (9 staff / 4 HIGH / 2 MON):",
        f"{len(upgraded)} MONITORED on 1:1,",
        f"{len(sensor7)} sensor-only",
    )
    if not upgraded:
        failures.append("Scenario 7: expected at least one MONITORED on real 1:1")
    if not _all_staff_have_break(r7.blocks, staff9):
        failures.append("Scenario 7: not every staff member received a BREAK block")

    # 8. Demo roster (9 staff, 4 HIGH + 2 MONITORED) → succeed; HIGH stays 1:1
    demo_staff = [
        Staff(id=r["id"], name=r["name"], is_floor_lead=r["is_floor_lead"])
        for r in STAFF_ROSTER
    ]
    demo_residents = [
        Resident(
            id=r["id"],
            name=r["name"],
            requires_one_to_one=True,
            risk_tier=RiskTier(r["risk_tier"]),
        )
        for r in RESIDENT_ROSTER
    ]
    r8 = _gen(demo_staff, demo_residents)
    if not _all_staff_have_break(r8.blocks, demo_staff):
        failures.append("Scenario 8 (demo): not every staff member received a BREAK block")
    high_ids = {r.id for r in demo_residents if r.risk_tier == RiskTier.HIGH}
    for block in r8.blocks:
        if block.type == DutyType.ONE_TO_ONE and block.resident:
            high_ids.discard(block.resident.id)
    if high_ids:
        failures.append("Scenario 8 (demo): HIGH residents missing from 1:1 schedule")
    print(
        "Scenario 8 OK (demo roster):",
        len([b for b in r8.blocks if b.type == DutyType.BREAK]),
        "breaks",
    )

    if failures:
        print("\nFAILURES:")
        for f in failures:
            print(" -", f)
        sys.exit(1)
    print("\nAll shortage / MONITORED-reserve scenarios passed.")


if __name__ == "__main__":
    main()
