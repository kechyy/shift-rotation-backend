"""Verify staffing-tier behavior from STAFFING_TIERS_SPEC.

Run from backend/:  poetry run python scripts/verify_staffing_tiers.py
"""

from __future__ import annotations

import sys
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.enums import DutyType, RiskTier, ShiftType
from app.schemas.resident import Resident
from app.schemas.staff import Staff
from app.services.rotation_generator import (
    InsufficientStaffingError,
    RotationGenerator,
)

SHIFT_DATE = date(2026, 8, 17)


def _staff(n: int, *, lead: bool = True) -> list[Staff]:
    out: list[Staff] = []
    if lead:
        out.append(Staff(id="lead", name="Lead", is_floor_lead=True))
        start = 1
    else:
        start = 0
    for i in range(start, n):
        out.append(Staff(id=f"s{i}", name=f"Staff{i}", is_floor_lead=False))
    assert len(out) == n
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


def _codes(result) -> set[str]:
    return {w.code for w in result.warnings}


def _floor_empty_during_breaks(blocks) -> bool:
    """True if any break hour in 00–03 has zero FLOOR_WATCH staff on duty."""
    from datetime import time

    slots = [(time(0, 0), time(1, 0)), (time(1, 0), time(2, 0)),
             (time(2, 0), time(3, 0)), (time(3, 0), time(4, 0))]
    for slot_start, slot_end in slots:
        watchers = 0
        for b in blocks:
            if b.type != DutyType.FLOOR_WATCH:
                continue
            # Block overlaps this hour
            if b.start_time <= slot_start and b.end_time >= slot_end:
                watchers += 1
            elif b.start_time == slot_start and b.end_time == slot_end:
                watchers += 1
        # Also count partial overlaps from split blocks
        overlapping = [
            b for b in blocks
            if b.type == DutyType.FLOOR_WATCH
            and b.start_time < slot_end
            and b.end_time > slot_start
        ]
        if len(overlapping) == 0:
            # Only fail if someone is on BREAK in this hour (otherwise pre-break)
            on_break = [
                b for b in blocks
                if b.type == DutyType.BREAK
                and b.start_time < slot_end
                and b.end_time > slot_start
            ]
            if on_break:
                return True
    return False


def main() -> None:
    gen = RotationGenerator()
    failures: list[str] = []

    # Tier 1 — Critical
    try:
        _gen(_staff(3), _high(4))
        failures.append("Tier 1: expected InsufficientStaffingError")
    except InsufficientStaffingError as e:
        if "Tier 1" not in str(e):
            failures.append(f"Tier 1: message should name tier: {e}")
        else:
            print("OK Tier 1 refused:", e)

    # Tier 2 — Severe
    try:
        _gen(_staff(4), _high(4))
        failures.append("Tier 2: expected InsufficientStaffingError")
    except InsufficientStaffingError as e:
        if "Tier 2" not in str(e):
            failures.append(f"Tier 2: message should name tier: {e}")
        else:
            print("OK Tier 2 refused:", e)

    # Tier 3 — Tight (5 staff, 4 HIGH, 2 MONITORED)
    r3 = _gen(_staff(5), _high(4) + _monitored(2))
    c3 = _codes(r3)
    print("OK Tier 3 generated; warnings:", sorted(c3))
    if "STAFFING_TIER_TIGHT" not in c3:
        failures.append("Tier 3: missing STAFFING_TIER_TIGHT")
    if "BREAKS_LIMITED_BY_FLOOR_COVERAGE" not in c3:
        failures.append("Tier 3: missing BREAKS_LIMITED_BY_FLOOR_COVERAGE")
    if "MONITORED_SENSOR_ONLY" not in c3:
        failures.append("Tier 3: expected MONITORED_SENSOR_ONLY")
    breaks3 = [b for b in r3.blocks if b.type == DutyType.BREAK]
    if breaks3:
        failures.append(f"Tier 3: expected no breaks, got {len(breaks3)}")

    # Tier 4 — 6 staff, 4 HIGH + 2 MON (demo subset): spare=2, both MON on sensors
    staff6 = _staff(6)
    r6 = _gen(staff6, _high(4) + _monitored(2))
    c6 = [w.code for w in r6.warnings]
    print("OK Tier 4 (6 staff) generated; warnings:", sorted(set(c6)))
    if "STAFFING_TIER_WORKABLE" not in c6:
        failures.append("6 staff: missing STAFFING_TIER_WORKABLE")
    if c6.count("MONITORED_SENSOR_ONLY") != 2:
        failures.append("6 staff: both MONITORED should be sensor-only")
    lead6 = next(s for s in staff6 if s.is_floor_lead)
    lead_breaks6 = [b for b in r6.blocks if b.staff.id == lead6.id and b.type == DutyType.BREAK]
    if len(lead_breaks6) != 1:
        failures.append(f"6 staff: Lead should get 1 break, got {len(lead_breaks6)}")
    from datetime import time

    first_oto6 = {
        b.staff.id
        for b in r6.blocks
        if b.type == DutyType.ONE_TO_ONE and b.start_time == time(20, 0)
    }
    if len(first_oto6) != 4:
        failures.append(f"6 staff: expected 4 on 1:1 at shift start, got {len(first_oto6)}")
    floor6 = {b.staff.id for b in r6.blocks if b.type == DutyType.FLOOR_WATCH}
    if len(floor6) != 2:
        failures.append(f"6 staff: expected 2 on floor watch, got {len(floor6)}")

    # Tier 4 — Workable with Lead break + floating cover
    r4 = _gen(_staff(9), _high(4) + _monitored(2))
    c4 = _codes(r4)
    print("OK Tier 4 generated; warnings:", sorted(c4))
    lead_breaks = [
        b for b in r4.blocks
        if b.type == DutyType.BREAK and b.staff.id == "lead"
    ]
    if len(lead_breaks) != 1:
        failures.append(
            f"Tier 4: Lead should have exactly 1 break, got {len(lead_breaks)}"
        )
    else:
        print("OK Tier 4 Lead break at", lead_breaks[0].start_time)

    # Floor never empty while anyone is on break
    if _floor_empty_during_breaks(r4.blocks):
        failures.append("Tier 4: floor watch empty during a break hour")
    else:
        print("OK Tier 4 floor watch never empty during breaks")

    # Every staff at most one break
    from collections import Counter
    break_counts = Counter(
        b.staff.id for b in r4.blocks if b.type == DutyType.BREAK
    )
    if any(v > 1 for v in break_counts.values()):
        failures.append(f"Tier 4: someone has >1 break: {dict(break_counts)}")

    # No double-duty: same staff shouldn't have overlapping blocks
    by_staff: dict[str, list] = {}
    for b in r4.blocks:
        by_staff.setdefault(b.staff.id, []).append(b)
    for sid, blist in by_staff.items():
        ordered = sorted(blist, key=lambda b: (b.start_time.hour % 24, b.start_time))
        for a, b in zip(ordered, ordered[1:]):
            # Night wrap: treat simply — if same calendar times overlap wrongly
            if a.end_time > a.start_time and b.start_time < a.end_time and b.start_time >= a.start_time:
                # Allow adjacent (end == start)
                if b.start_time < a.end_time:
                    # Check true overlap excluding touch
                    if not (b.start_time == a.end_time or a.start_time == b.end_time):
                        # Midnight wrap blocks are tricky; skip wrap pairs
                        if a.start_time <= a.end_time and b.start_time <= b.end_time:
                            if a.start_time < b.end_time and b.start_time < a.end_time and a.end_time != b.start_time:
                                failures.append(
                                    f"Overlap for {sid}: {a.type} {a.start_time}-{a.end_time} "
                                    f"vs {b.type} {b.start_time}-{b.end_time}"
                                )

    if failures:
        print("\nFAILURES:")
        for f in failures:
            print(" -", f)
        sys.exit(1)
    print("\nAll staffing-tier checks passed.")


if __name__ == "__main__":
    main()
