from dataclasses import dataclass, field
from datetime import date, datetime, time, timedelta
from math import ceil

from app.enums import DutyType, RiskTier, ShiftType
from app.repositories.duty_block_repository import block_duration_hours
from app.schemas.duty_block import DutyBlock
from app.schemas.resident import Resident
from app.schemas.staff import Staff

BLOCK_HOURS = 2
BLOCKS_PER_SHIFT = 6
FIXED_FLOOR_WATCHERS = 1
BREAK_HOURS = 4  # 00:00, 01:00, 02:00, 03:00

# Care-home defaults: day 08:00–20:00, night 20:00–08:00
_SHIFT_START: dict[ShiftType, time] = {
    ShiftType.DAY: time(8, 0),
    ShiftType.NIGHT: time(20, 0),
}

_BREAK_PARENT_WINDOWS: frozenset[tuple[time, time]] = frozenset(
    {(time(0, 0), time(2, 0)), (time(2, 0), time(4, 0))}
)
_BREAK_SLOT_STARTS: tuple[time, ...] = (time(0, 0), time(1, 0), time(2, 0), time(3, 0))
_PARENT_BY_BREAK_START: dict[time, tuple[time, time]] = {
    time(0, 0): (time(0, 0), time(2, 0)),
    time(1, 0): (time(0, 0), time(2, 0)),
    time(2, 0): (time(2, 0), time(4, 0)),
    time(3, 0): (time(2, 0), time(4, 0)),
}


@dataclass(frozen=True)
class RotationWarning:
    code: str
    message: str


@dataclass
class RotationResult:
    blocks: list[DutyBlock] = field(default_factory=list)
    warnings: list[RotationWarning] = field(default_factory=list)


@dataclass(frozen=True)
class _BreakPlan:
    slot_start: time
    cover_staff: Staff | None = None
    """When the fixed floor watcher breaks, a 1:1 staff member temporarily takes floor."""
    floor_swap_staff: Staff | None = None


class InsufficientStaffingError(ValueError):
    """Raised when present staff cannot satisfy non-negotiable coverage rules."""


class RotationGenerator:
    """Builds a duty rotation with mandatory HIGH 1:1 and all-staff night breaks.

    spare = total_staff − HIGH_count

    Step 1 — refuse if total_staff < HIGH_count or total_staff == HIGH_count
    Step 2 — reserve floor watch (+ night break floaters) first; upgrade MONITORED
             to real 1:1 only with genuine surplus (MONITORED is a reserve pool)
    Step 3 — six 2-hour blocks; fair 1:1 pairing; everyone else FLOOR_WATCH
    Step 4 — night breaks: every staff member including Floor Lead gets 1 hour;
             capacity = (people free from 1:1 − 1 floor watcher) × 4 break hours
    """

    def generate(
        self,
        staff: list[Staff],
        residents: list[Resident],
        shift_date: date,
        shift_type: ShiftType,
        prior_one_to_one_hours: dict[str, int] | None = None,
    ) -> RotationResult:
        one_to_one_residents = [r for r in residents if r.requires_one_to_one]
        strict, monitored = self._split_by_risk(one_to_one_residents)
        all_staff = staff

        active_residents, warnings = self._plan_shift(
            all_staff, strict, monitored, shift_type
        )

        prior = prior_one_to_one_hours or {}
        one_to_one_hours: dict[str, int] = {s.id: prior.get(s.id, 0) for s in all_staff}

        schedule = self._generate_stage_one(
            staff=all_staff,
            one_to_one_residents=active_residents,
            shift_date=shift_date,
            shift_type=shift_type,
            one_to_one_hours=one_to_one_hours,
            warnings=warnings,
        )

        if shift_type == ShiftType.NIGHT:
            people_free = len(all_staff) - len(active_residents)
            floaters_available = people_free - FIXED_FLOOR_WATCHERS
            schedule = self._apply_breaks(
                schedule=schedule,
                staff=all_staff,
                floaters_available=floaters_available,
                one_to_one_hours=one_to_one_hours,
            )

        return RotationResult(blocks=schedule, warnings=warnings)

    @staticmethod
    def _floaters_needed_for_breaks(total_staff: int) -> int:
        """Minimum floaters so each staff member can take one of the 4 break hours."""
        if total_staff <= 0:
            return 0
        return ceil(total_staff / BREAK_HOURS)

    @staticmethod
    def _max_breaks(people_free_from_1to1: int) -> int:
        floaters = people_free_from_1to1 - FIXED_FLOOR_WATCHERS
        if floaters <= 0:
            return 0
        return floaters * BREAK_HOURS

    @staticmethod
    def _staff_shortfall_for_breaks(total_staff: int, high_count: int) -> int:
        """Extra staff needed so best-case (all MONITORED on sensors) covers breaks."""
        for extra in range(0, total_staff + high_count + BREAK_HOURS + 1):
            staff_count = total_staff + extra
            people_free = staff_count - high_count
            if RotationGenerator._max_breaks(people_free) >= staff_count:
                return extra
        return total_staff

    def _break_capacity_refusal_message(
        self,
        total_staff: int,
        high_count: int,
        max_breaks: int,
        monitored: list[Resident],
    ) -> str:
        shortfall = self._staff_shortfall_for_breaks(total_staff, high_count)
        monitored_note = ""
        if monitored:
            names = ", ".join(r.name for r in monitored)
            monitored_note = (
                f" (MONITORED already assumed sensor-only: {names})"
            )
        return (
            f"Cannot roster this shift. {total_staff} staff are present, but even after "
            f"moving every eligible MONITORED resident to sensor-only tonight, only "
            f"{max_breaks} of {total_staff} required breaks can be covered"
            f"{monitored_note}. You need at least {shortfall} more staff, or fewer "
            f"HIGH-risk residents on this shift, to proceed."
        )

    @staticmethod
    def _break_refusal_message(staff: list[Staff], break_plans: dict[str, _BreakPlan]) -> str:
        missing = [member.name for member in staff if member.id not in break_plans]
        names = ", ".join(missing)
        return (
            f"Cannot roster this shift — could not give a 1-hour break to: {names}. "
            "Every staff member including the Floor Lead must break without leaving "
            "floor watch empty. Add more staff, or fewer HIGH-risk residents."
        )

    def _split_by_risk(
        self,
        residents: list[Resident],
    ) -> tuple[list[Resident], list[Resident]]:
        strict = [r for r in residents if r.risk_tier == RiskTier.HIGH]
        monitored = [r for r in residents if r.risk_tier == RiskTier.MONITORED]
        return strict, monitored

    def _plan_shift(
        self,
        all_staff: list[Staff],
        strict: list[Resident],
        monitored: list[Resident],
        shift_type: ShiftType,
    ) -> tuple[list[Resident], list[RotationWarning]]:
        # TODO: over-staffing signal — pending product decision (out of scope)
        warnings: list[RotationWarning] = []

        if not all_staff:
            raise InsufficientStaffingError("At least one staff member is required")

        total_staff = len(all_staff)
        high_count = len(strict)
        spare = total_staff - high_count

        if total_staff < high_count:
            raise InsufficientStaffingError(
                f"Cannot cover {high_count} 1:1 high-risk resident(s) with "
                f"{total_staff} staff present"
            )

        if total_staff == high_count:
            raise InsufficientStaffingError(
                f"Need at least {high_count + 1} staff to cover {high_count} "
                f"high-risk resident(s) and keep at least one person on floor watch"
            )

        # Best-case free people: all MONITORED on sensors (not real 1:1).
        best_case_free = spare
        if shift_type == ShiftType.NIGHT:
            best_max_breaks = self._max_breaks(best_case_free)
            if best_max_breaks < total_staff:
                raise InsufficientStaffingError(
                    self._break_capacity_refusal_message(
                        total_staff, high_count, best_max_breaks, monitored
                    )
                )
            floaters_needed = self._floaters_needed_for_breaks(total_staff)
            reserve_needed = FIXED_FLOOR_WATCHERS + floaters_needed
        else:
            reserve_needed = FIXED_FLOOR_WATCHERS

        surplus = spare - reserve_needed
        active = list(strict)
        sensor_message = (
            "{name}: sensor monitoring only tonight — freeing up a staff member "
            "so breaks and floor watch can be covered for the full shift"
        )

        if surplus <= 0:
            for resident in monitored:
                warnings.append(
                    RotationWarning(
                        code="MONITORED_SENSOR_ONLY",
                        message=sensor_message.format(name=resident.name),
                    )
                )
        else:
            upgrade_count = min(surplus, len(monitored))
            active.extend(monitored[:upgrade_count])
            for resident in monitored[upgrade_count:]:
                warnings.append(
                    RotationWarning(
                        code="MONITORED_SENSOR_ONLY",
                        message=sensor_message.format(name=resident.name),
                    )
                )

        return active, warnings

    def _generate_stage_one(
        self,
        staff: list[Staff],
        one_to_one_residents: list[Resident],
        shift_date: date,
        shift_type: ShiftType,
        one_to_one_hours: dict[str, int],
        warnings: list[RotationWarning],
    ) -> list[DutyBlock]:
        block_windows = self._block_windows(shift_type)
        duty_blocks: list[DutyBlock] = []
        lead_assigned_1to1 = False

        staff_rank = {
            s.id: rank
            for rank, (_, s) in enumerate(
                sorted(
                    enumerate(staff),
                    key=lambda item: (one_to_one_hours[item[1].id], item[0]),
                )
            )
        }
        last_resident_by_staff: dict[str, str | None] = {s.id: None for s in staff}

        for block_index, (start_time, end_time) in enumerate(block_windows):
            assignees = self._pick_one_to_one_staff(
                staff,
                one_to_one_residents,
                one_to_one_hours,
            )
            assigned_ids = {s.id for s in assignees}

            pairs = self._pair_staff_to_residents(
                assignees=assignees,
                residents=one_to_one_residents,
                block_index=block_index,
                staff_rank=staff_rank,
                last_resident_by_staff=last_resident_by_staff,
            )

            for staff_member in assignees:
                if staff_member.is_floor_lead:
                    lead_assigned_1to1 = True

            for staff_member, resident in pairs:
                duty_blocks.append(
                    DutyBlock(
                        shift_date=shift_date,
                        shift_type=shift_type,
                        staff=staff_member,
                        type=DutyType.ONE_TO_ONE,
                        start_time=start_time,
                        end_time=end_time,
                        resident=resident,
                    )
                )
                one_to_one_hours[staff_member.id] += block_duration_hours(
                    start_time, end_time
                )

            for staff_member in staff:
                if staff_member.id in assigned_ids:
                    continue
                duty_blocks.append(
                    DutyBlock(
                        shift_date=shift_date,
                        shift_type=shift_type,
                        staff=staff_member,
                        type=DutyType.FLOOR_WATCH,
                        start_time=start_time,
                        end_time=end_time,
                        resident=None,
                    )
                )

        if lead_assigned_1to1 and not any(
            w.code == "LEAD_ON_1TO1" for w in warnings
        ):
            warnings.append(
                RotationWarning(
                    code="LEAD_ON_1TO1",
                    message="Floor Lead assigned to 1:1 duties due to staff shortage",
                )
            )

        return duty_blocks

    def _apply_breaks(
        self,
        schedule: list[DutyBlock],
        staff: list[Staff],
        floaters_available: int,
        one_to_one_hours: dict[str, int],
    ) -> list[DutyBlock]:
        """Step 4 — place a 1-hour break for every staff member or refuse."""
        if floaters_available <= 0:
            raise InsufficientStaffingError(
                "Cannot roster this shift — every staff member including the Floor Lead "
                "must have a 1-hour break, but after reserving floor watch there are no "
                "floaters left to cover breaks. Add more staff, or fewer HIGH-risk "
                "residents."
            )

        floor_watch_by_staff_window = {
            (block.staff.id, block.start_time, block.end_time): block
            for block in schedule
            if block.type == DutyType.FLOOR_WATCH
        }
        one_to_one_by_staff_window = {
            (block.staff.id, block.start_time, block.end_time): block
            for block in schedule
            if block.type == DutyType.ONE_TO_ONE
        }

        fixed_watcher_by_window: dict[tuple[time, time], str] = {}
        for parent_start, parent_end in _BREAK_PARENT_WINDOWS:
            watchers = [
                staff_id
                for (staff_id, start, end) in floor_watch_by_staff_window
                if start == parent_start and end == parent_end
            ]
            if watchers:
                non_lead = [
                    sid
                    for sid in watchers
                    if not any(s.id == sid and s.is_floor_lead for s in staff)
                ]
                fixed_watcher_by_window[(parent_start, parent_end)] = (
                    non_lead[0] if non_lead else watchers[0]
                )

        eligibility: dict[str, list[time]] = {s.id: [] for s in staff}
        for member in staff:
            for slot_start in _BREAK_SLOT_STARTS:
                parent_start, parent_end = _PARENT_BY_BREAK_START[slot_start]
                fixed_id = fixed_watcher_by_window.get((parent_start, parent_end))
                window_key = (member.id, parent_start, parent_end)
                if window_key in one_to_one_by_staff_window:
                    eligibility[member.id].append(slot_start)
                elif (
                    window_key in floor_watch_by_staff_window
                    and member.id != fixed_id
                ):
                    eligibility[member.id].append(slot_start)

        ordered = sorted(
            staff,
            key=lambda s: (one_to_one_hours.get(s.id, 0), s.id),
        )

        remaining_capacity = {
            slot: floaters_available for slot in _BREAK_SLOT_STARTS
        }
        break_plans: dict[str, _BreakPlan] = {}
        on_break_at_slot: dict[time, set[str]] = {
            slot: set() for slot in _BREAK_SLOT_STARTS
        }
        cover_staff_at_slot: dict[time, set[str]] = {
            slot: set() for slot in _BREAK_SLOT_STARTS
        }

        for member in ordered:
            placed = False
            for slot_start in eligibility.get(member.id, []):
                if remaining_capacity[slot_start] <= 0:
                    continue
                if member.id in cover_staff_at_slot[slot_start]:
                    continue

                parent_start, parent_end = _PARENT_BY_BREAK_START[slot_start]
                window_key = (member.id, parent_start, parent_end)
                oto_block = one_to_one_by_staff_window.get(window_key)

                cover: Staff | None = None
                if oto_block is not None:
                    cover = self._pick_break_cover(
                        parent_start=parent_start,
                        parent_end=parent_end,
                        slot_start=slot_start,
                        breaking_staff_id=member.id,
                        floor_watch_by_staff_window=floor_watch_by_staff_window,
                        one_to_one_by_staff_window=one_to_one_by_staff_window,
                        fixed_watcher_by_window=fixed_watcher_by_window,
                        on_break_at_slot=on_break_at_slot,
                        cover_staff_at_slot=cover_staff_at_slot,
                    )
                    if cover is None:
                        continue

                break_plans[member.id] = _BreakPlan(
                    slot_start=slot_start, cover_staff=cover
                )
                remaining_capacity[slot_start] -= 1
                on_break_at_slot[slot_start].add(member.id)
                if cover is not None:
                    cover_staff_at_slot[slot_start].add(cover.id)
                placed = True
                break

            if not placed:
                swap_plan = self._try_fixed_watcher_break(
                    member=member,
                    fixed_watcher_by_window=fixed_watcher_by_window,
                    floor_watch_by_staff_window=floor_watch_by_staff_window,
                    one_to_one_by_staff_window=one_to_one_by_staff_window,
                    remaining_capacity=remaining_capacity,
                    on_break_at_slot=on_break_at_slot,
                    cover_staff_at_slot=cover_staff_at_slot,
                )
                if swap_plan is not None:
                    break_plans[member.id] = swap_plan
                    slot_start = swap_plan.slot_start
                    remaining_capacity[slot_start] -= 1
                    on_break_at_slot[slot_start].add(member.id)
                    if swap_plan.cover_staff is not None:
                        cover_staff_at_slot[slot_start].add(
                            swap_plan.cover_staff.id
                        )
                    placed = True

            if not placed:
                raise InsufficientStaffingError(
                    self._break_refusal_message(staff, break_plans)
                )

        if len(break_plans) < len(staff):
            raise InsufficientStaffingError(
                self._break_refusal_message(staff, break_plans)
            )

        if not break_plans:
            return schedule

        rewritten = self._rewrite_schedule_with_breaks(schedule, break_plans)
        self._validate_break_blocks(rewritten, staff)
        self._validate_high_one_to_one_coverage(rewritten)
        return rewritten

    def _validate_break_blocks(
        self, schedule: list[DutyBlock], staff: list[Staff]
    ) -> None:
        """Every staff member must have exactly one 1-hour BREAK block."""
        missing: list[str] = []
        for member in staff:
            break_blocks = [
                block
                for block in schedule
                if block.staff.id == member.id and block.type == DutyType.BREAK
            ]
            if len(break_blocks) != 1:
                missing.append(member.name)
                continue
            block = break_blocks[0]
            start = datetime.combine(date.min, block.start_time)
            end = datetime.combine(date.min, block.end_time)
            if end <= start:
                end += timedelta(days=1)
            if end - start != timedelta(hours=1):
                missing.append(member.name)

        if missing:
            raise InsufficientStaffingError(
                "Cannot schedule a 1-hour break for every staff member including "
                f"the floor lead ({', '.join(missing)}). Add staff or reduce "
                "HIGH-risk residents."
            )

    def _validate_high_one_to_one_coverage(self, schedule: list[DutyBlock]) -> None:
        """HIGH-risk residents must remain on 1:1 through break rewrites."""
        high_residents = {
            block.resident.id: block.resident
            for block in schedule
            if block.type == DutyType.ONE_TO_ONE
            and block.resident is not None
            and block.resident.risk_tier == RiskTier.HIGH
        }
        if not high_residents:
            return

        uncovered: list[str] = []
        for resident in high_residents.values():
            for parent_start, parent_end in _BREAK_PARENT_WINDOWS:
                start_dt = datetime.combine(date.min, parent_start)
                end_dt = datetime.combine(date.min, parent_end)
                cursor = start_dt
                while cursor < end_dt:
                    segment_end = min(cursor + timedelta(minutes=30), end_dt)
                    if not self._high_resident_covered(
                        schedule, resident.id, cursor.time(), segment_end.time()
                    ):
                        uncovered.append(
                            f"{resident.name} ({parent_start.strftime('%H:%M')}"
                            f"–{parent_end.strftime('%H:%M')})"
                        )
                        break
                    cursor = segment_end

        if uncovered:
            raise InsufficientStaffingError(
                "Cannot roster this shift — HIGH-risk residents must stay on 1:1 at "
                f"all times, including during breaks (gaps: {', '.join(uncovered)}). "
                "Add staff or reduce HIGH-risk residents."
            )

    @staticmethod
    def _high_resident_covered(
        schedule: list[DutyBlock],
        resident_id: str,
        segment_start: time,
        segment_end: time,
    ) -> bool:
        seg_start = datetime.combine(date.min, segment_start)
        seg_end = datetime.combine(date.min, segment_end)
        if seg_end <= seg_start:
            seg_end += timedelta(days=1)

        for block in schedule:
            if block.type != DutyType.ONE_TO_ONE or block.resident is None:
                continue
            if block.resident.id != resident_id:
                continue
            block_start = datetime.combine(date.min, block.start_time)
            block_end = datetime.combine(date.min, block.end_time)
            if block_end <= block_start:
                block_end += timedelta(days=1)
            if block_start <= seg_start and block_end >= seg_end:
                return True
        return False

    def _try_fixed_watcher_break(
        self,
        member: Staff,
        fixed_watcher_by_window: dict[tuple[time, time], str],
        floor_watch_by_staff_window: dict[tuple[str, time, time], DutyBlock],
        one_to_one_by_staff_window: dict[tuple[str, time, time], DutyBlock],
        remaining_capacity: dict[time, int],
        on_break_at_slot: dict[time, set[str]],
        cover_staff_at_slot: dict[time, set[str]],
    ) -> _BreakPlan | None:
        """Fixed floor watcher breaks; a 1:1 carer swaps onto floor for that hour."""
        for slot_start in _BREAK_SLOT_STARTS:
            if remaining_capacity[slot_start] <= 0:
                continue
            if member.id in cover_staff_at_slot[slot_start]:
                continue

            parent_start, parent_end = _PARENT_BY_BREAK_START[slot_start]
            if fixed_watcher_by_window.get((parent_start, parent_end)) != member.id:
                continue

            if (member.id, parent_start, parent_end) not in floor_watch_by_staff_window:
                continue

            busy = on_break_at_slot[slot_start] | cover_staff_at_slot[slot_start]
            swap_ids = sorted(
                staff_id
                for (staff_id, start, end), block in one_to_one_by_staff_window.items()
                if (
                    start == parent_start
                    and end == parent_end
                    and staff_id != member.id
                    and staff_id not in busy
                    and block.resident is not None
                )
            )
            for swap_id in swap_ids:
                cover = self._pick_break_cover(
                    parent_start=parent_start,
                    parent_end=parent_end,
                    slot_start=slot_start,
                    breaking_staff_id=swap_id,
                    floor_watch_by_staff_window=floor_watch_by_staff_window,
                    one_to_one_by_staff_window=one_to_one_by_staff_window,
                    fixed_watcher_by_window=fixed_watcher_by_window,
                    on_break_at_slot=on_break_at_slot,
                    cover_staff_at_slot=cover_staff_at_slot,
                )
                if cover is None:
                    continue
                swap_staff = one_to_one_by_staff_window[
                    (swap_id, parent_start, parent_end)
                ].staff
                return _BreakPlan(
                    slot_start=slot_start,
                    cover_staff=cover,
                    floor_swap_staff=swap_staff,
                )
        return None

    def _pick_break_cover(
        self,
        parent_start: time,
        parent_end: time,
        slot_start: time,
        breaking_staff_id: str,
        floor_watch_by_staff_window: dict[tuple[str, time, time], DutyBlock],
        one_to_one_by_staff_window: dict[tuple[str, time, time], DutyBlock],
        fixed_watcher_by_window: dict[tuple[time, time], str],
        on_break_at_slot: dict[time, set[str]],
        cover_staff_at_slot: dict[time, set[str]],
    ) -> Staff | None:
        """Floater covers 1:1 — from non-fixed floor watch or MONITORED 1:1 spare."""
        busy = on_break_at_slot[slot_start] | cover_staff_at_slot[slot_start]
        fixed_id = fixed_watcher_by_window.get((parent_start, parent_end))

        candidates: list[Staff] = []
        for (staff_id, start, end), block in floor_watch_by_staff_window.items():
            if (
                start == parent_start
                and end == parent_end
                and staff_id != breaking_staff_id
                and staff_id != fixed_id
                and staff_id not in busy
            ):
                candidates.append(block.staff)

        for (staff_id, start, end), block in one_to_one_by_staff_window.items():
            if (
                start == parent_start
                and end == parent_end
                and staff_id != breaking_staff_id
                and staff_id not in busy
                and block.resident is not None
                and block.resident.risk_tier == RiskTier.MONITORED
            ):
                candidates.append(block.staff)

        if not candidates:
            return None
        cover_counts = {
            staff_id: sum(
                1 for busy_set in cover_staff_at_slot.values() if staff_id in busy_set
            )
            for staff_id in {c.id for c in candidates}
        }
        return min(candidates, key=lambda s: (cover_counts.get(s.id, 0), s.id))

    def _rewrite_schedule_with_breaks(
        self,
        schedule: list[DutyBlock],
        break_plans: dict[str, _BreakPlan],
    ) -> list[DutyBlock]:
        cover_by_staff_window: dict[
            tuple[str, time, time], list[tuple[time, Resident]]
        ] = {}
        floor_swap_plan_by_staff: dict[str, _BreakPlan] = {
            plan.floor_swap_staff.id: plan
            for plan in break_plans.values()
            if plan.floor_swap_staff is not None
        }
        for staff_id, plan in break_plans.items():
            if plan.cover_staff is None:
                continue
            parent_start, parent_end = _PARENT_BY_BREAK_START[plan.slot_start]
            source_id = (
                plan.floor_swap_staff.id
                if plan.floor_swap_staff is not None
                else staff_id
            )
            oto_block = next(
                block
                for block in schedule
                if block.type == DutyType.ONE_TO_ONE
                and block.staff.id == source_id
                and block.start_time == parent_start
                and block.end_time == parent_end
            )
            key = (plan.cover_staff.id, parent_start, parent_end)
            cover_by_staff_window.setdefault(key, []).append(
                (plan.slot_start, oto_block.resident)
            )

        rewritten: list[DutyBlock] = []
        consumed_keys: set[tuple[str, time, time, DutyType]] = set()

        for block in schedule:
            key = (block.staff.id, block.start_time, block.end_time, block.type)
            if key in consumed_keys:
                continue

            plan = break_plans.get(block.staff.id)
            swap_plan = floor_swap_plan_by_staff.get(block.staff.id)
            cover_entries = cover_by_staff_window.get(
                (block.staff.id, block.start_time, block.end_time),
                [],
            )

            if block.type == DutyType.ONE_TO_ONE and swap_plan:
                parent_start, parent_end = _PARENT_BY_BREAK_START[swap_plan.slot_start]
                if block.start_time == parent_start and block.end_time == parent_end:
                    consumed_keys.add(key)
                    rewritten.extend(
                        self._split_one_to_one_for_floor_swap(
                            block, swap_plan.slot_start
                        )
                    )
                    continue

            if block.type == DutyType.ONE_TO_ONE:
                own_break: time | None = None
                if plan:
                    parent_start, parent_end = _PARENT_BY_BREAK_START[plan.slot_start]
                    if (
                        block.start_time == parent_start
                        and block.end_time == parent_end
                    ):
                        own_break = plan.slot_start
                if own_break or cover_entries:
                    consumed_keys.add(key)
                    rewritten.extend(
                        self._split_one_to_one_block(
                            block, own_break, cover_entries
                        )
                    )
                    continue

            if block.type == DutyType.FLOOR_WATCH:
                own_break: time | None = None
                if plan and plan.cover_staff is None:
                    parent_start, parent_end = _PARENT_BY_BREAK_START[plan.slot_start]
                    if block.start_time == parent_start and block.end_time == parent_end:
                        own_break = plan.slot_start
                if plan and plan.floor_swap_staff is not None:
                    parent_start, parent_end = _PARENT_BY_BREAK_START[plan.slot_start]
                    if block.start_time == parent_start and block.end_time == parent_end:
                        own_break = plan.slot_start
                if own_break or cover_entries:
                    consumed_keys.add(key)
                    rewritten.extend(
                        self._split_floor_watch_block(block, own_break, cover_entries)
                    )
                    continue

            rewritten.append(block)

        return rewritten

    def _split_floor_watch_block(
        self,
        block: DutyBlock,
        own_break: time | None,
        cover_entries: list[tuple[time, Resident]],
    ) -> list[DutyBlock]:
        """Rewrite a floor-watch block around cover swaps and/or an own break."""
        cover_by_start = {start: resident for start, resident in cover_entries}
        boundaries = {block.start_time, block.end_time}
        if own_break is not None:
            boundaries.add(own_break)
            boundaries.add(
                (datetime.combine(date.min, own_break) + timedelta(hours=1)).time()
            )
        for cover_start in cover_by_start:
            boundaries.add(cover_start)
            boundaries.add(
                (datetime.combine(date.min, cover_start) + timedelta(hours=1)).time()
            )
        times = sorted(boundaries)

        pieces: list[DutyBlock] = []
        for start, end in zip(times, times[1:]):
            if own_break is not None and start >= own_break and end <= (
                datetime.combine(date.min, own_break) + timedelta(hours=1)
            ).time():
                pieces.append(
                    block.model_copy(
                        update={
                            "type": DutyType.BREAK,
                            "start_time": start,
                            "end_time": end,
                            "resident": None,
                        }
                    )
                )
                continue

            resident = None
            for cover_start, cover_resident in cover_entries:
                cover_end = (
                    datetime.combine(date.min, cover_start) + timedelta(hours=1)
                ).time()
                if start >= cover_start and end <= cover_end:
                    resident = cover_resident
                    break

            if resident is not None:
                pieces.append(
                    block.model_copy(
                        update={
                            "type": DutyType.ONE_TO_ONE,
                            "start_time": start,
                            "end_time": end,
                            "resident": resident,
                        }
                    )
                )
            else:
                pieces.append(
                    block.model_copy(
                        update={
                            "type": DutyType.FLOOR_WATCH,
                            "start_time": start,
                            "end_time": end,
                            "resident": None,
                        }
                    )
                )

        return pieces

    def _split_one_to_one_for_floor_swap(
        self,
        block: DutyBlock,
        swap_start: time,
    ) -> list[DutyBlock]:
        """1:1 carer temporarily covers floor while the fixed watcher breaks."""
        swap_end = (
            datetime.combine(date.min, swap_start) + timedelta(hours=1)
        ).time()
        pieces: list[DutyBlock] = []

        if block.start_time != swap_start:
            pieces.append(
                block.model_copy(
                    update={
                        "type": DutyType.ONE_TO_ONE,
                        "start_time": block.start_time,
                        "end_time": swap_start,
                        "resident": block.resident,
                    }
                )
            )

        pieces.append(
            block.model_copy(
                update={
                    "type": DutyType.FLOOR_WATCH,
                    "start_time": swap_start,
                    "end_time": swap_end,
                    "resident": None,
                }
            )
        )

        if swap_end != block.end_time:
            pieces.append(
                block.model_copy(
                    update={
                        "type": DutyType.ONE_TO_ONE,
                        "start_time": swap_end,
                        "end_time": block.end_time,
                        "resident": block.resident,
                    }
                )
            )

        return pieces

    def _split_one_to_one_block(
        self,
        block: DutyBlock,
        own_break: time | None,
        cover_entries: list[tuple[time, Resident]],
    ) -> list[DutyBlock]:
        """Rewrite a 1:1 block around own break and/or cover swaps for others."""
        cover_by_start = {start: resident for start, resident in cover_entries}
        boundaries = {block.start_time, block.end_time}
        if own_break is not None:
            boundaries.add(own_break)
            boundaries.add(
                (datetime.combine(date.min, own_break) + timedelta(hours=1)).time()
            )
        for cover_start in cover_by_start:
            boundaries.add(cover_start)
            boundaries.add(
                (datetime.combine(date.min, cover_start) + timedelta(hours=1)).time()
            )
        times = sorted(boundaries)

        pieces: list[DutyBlock] = []
        for start, end in zip(times, times[1:]):
            if own_break is not None and start >= own_break and end <= (
                datetime.combine(date.min, own_break) + timedelta(hours=1)
            ).time():
                pieces.append(
                    block.model_copy(
                        update={
                            "type": DutyType.BREAK,
                            "start_time": start,
                            "end_time": end,
                            "resident": None,
                        }
                    )
                )
                continue

            resident = block.resident
            for cover_start, cover_resident in cover_entries:
                cover_end = (
                    datetime.combine(date.min, cover_start) + timedelta(hours=1)
                ).time()
                if start >= cover_start and end <= cover_end:
                    resident = cover_resident
                    break

            pieces.append(
                block.model_copy(
                    update={
                        "type": DutyType.ONE_TO_ONE,
                        "start_time": start,
                        "end_time": end,
                        "resident": resident,
                    }
                )
            )

        return pieces

    def _block_windows(self, shift_type: ShiftType) -> list[tuple[time, time]]:
        start = datetime.combine(date.min, _SHIFT_START[shift_type])
        windows: list[tuple[time, time]] = []
        for _ in range(BLOCKS_PER_SHIFT):
            end = start + timedelta(hours=BLOCK_HOURS)
            windows.append((start.time(), end.time()))
            start = end
        return windows

    def _pick_one_to_one_staff(
        self,
        staff: list[Staff],
        one_to_one_residents: list[Resident],
        one_to_one_hours: dict[str, int],
    ) -> list[Staff]:
        """Pick staff for 1:1 — lowest accumulated hours first (fair rotation).

        Floor Lead stays on floor watch when enough non-lead staff are present.
        """
        needed = len(one_to_one_residents)
        non_leads = [s for s in staff if not s.is_floor_lead]
        pool = non_leads if len(non_leads) >= needed else staff
        ranked = sorted(
            enumerate(pool),
            key=lambda item: (one_to_one_hours[item[1].id], item[0]),
        )
        return [s for _, s in ranked[:needed]]

    def _pair_staff_to_residents(
        self,
        assignees: list[Staff],
        residents: list[Resident],
        block_index: int,
        staff_rank: dict[str, int],
        last_resident_by_staff: dict[str, str | None],
    ) -> list[tuple[Staff, Resident]]:
        """Match assignees to residents — rotate each block, never repeat last pairing."""
        if not assignees or not residents:
            return []

        assignees_ordered = sorted(assignees, key=lambda s: staff_rank[s.id])
        n = len(residents)
        rotated = residents[block_index % n :] + residents[: block_index % n]

        pairs: list[tuple[Staff, Resident]] = []
        used_resident_ids: set[str] = set()

        for staff_member in assignees_ordered:
            resident = self._pick_resident_for_staff(
                rotated,
                used_resident_ids,
                last_resident_by_staff.get(staff_member.id),
            )
            used_resident_ids.add(resident.id)
            last_resident_by_staff[staff_member.id] = resident.id
            pairs.append((staff_member, resident))

        return pairs

    @staticmethod
    def _pick_resident_for_staff(
        rotated: list[Resident],
        used: set[str],
        last_id: str | None,
    ) -> Resident:
        for resident in rotated:
            if resident.id not in used and resident.id != last_id:
                return resident
        for resident in rotated:
            if resident.id not in used:
                return resident
        for resident in rotated:
            if resident.id != last_id:
                return resident
        return rotated[0]
