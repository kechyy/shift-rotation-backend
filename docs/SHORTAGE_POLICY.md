# Shortage Policy — Rotation Generator

**Implemented in:** `backend/app/services/rotation_generator.py`  
**Source of truth for MONITORED reserve:** `MONITORED_RESERVE_FIX.pdf`

## Non-negotiable rules

1. **Every HIGH-risk resident** has real 1:1 coverage for the full shift — never dropped.
2. **Every staff member on a NIGHT shift** receives exactly **one 1-hour break**, including the Floor Lead.
3. If either rule cannot be met, the API **refuses** with `422 InsufficientStaffingError` — no partial rota.

## What MONITORED means

MONITORED residents are low-risk enough that **room sensors** (alarm on danger) are an
acceptable substitute for a dedicated 1:1 carer. Downgrading them to sensor-only does
**not** leave them unsupervised — it frees a staff member for floor watch or break cover.

MONITORED is a **reserve pool**, spent only when floor watch and breaks cannot otherwise
be satisfied. Real 1:1 for MONITORED is a nice-to-have upgrade only when there is
genuine surplus.

## Definitions

| Term | Meaning |
|------|---------|
| `total_staff` | All present staff, including Floor Lead |
| `HIGH_count` | Residents with `risk_tier == HIGH` |
| `MONITORED_count` | Residents with `risk_tier == MONITORED` |
| `spare` | `total_staff − HIGH_count` |
| `people_free_from_1to1` | `total_staff − len(active_residents)` after MONITORED decisions |
| `floaters_available` | `people_free_from_1to1 − 1` (one always on floor) |

## Step 1 — Refusal (422) for HIGH / empty floor

| Condition | Error |
|-----------|-------|
| `total_staff < HIGH_count` | Cannot cover N high-risk resident(s) with M staff present |
| `total_staff == HIGH_count` | Need at least N+1 staff… and keep floor watch |

## Step 2 — Reserve floor + breaks FIRST, then maybe upgrade MONITORED

1. `active_residents` starts as **HIGH only** (MONITORED starts out).
2. `reserve_needed`:
   - Always `1` fixed floor watcher
   - Night: plus `ceil(total_staff / 4)` floaters for full break coverage
3. `surplus = spare − reserve_needed`
4. If `surplus ≤ 0`: **all** MONITORED → sensor-only (`MONITORED_SENSOR_ONLY`)
5. Else: upgrade up to `surplus` MONITORED to real 1:1; rest sensor-only

Night refusal (before any MONITORED upgrade): if even with **all** MONITORED on sensors,
`max_breaks < total_staff`, refuse with shortfall message.

## Step 3 — Six 2-hour blocks

Fair 1:1 pairing for `active_residents`; everyone else is `FLOOR_WATCH`.

## Step 4 — Night breaks (mandatory for all)

Recalculated from the **final** active list:

```
people_free_from_1to1 = total_staff − len(active_residents)
floaters_available = people_free_from_1to1 − 1
max_breaks = floaters_available × 4   # 00:00–03:00
```

| Check | Result |
|-------|--------|
| Best-case (all MONITORED sensors) still short | **Refuse** — shortfall message |
| Break planner cannot place all staff | **Refuse** — names who could not break |

## Examples

### 6 staff, 3 HIGH, 2 MONITORED → succeeds

- `spare = 3`, night reserve = `1 + ceil(6/4) = 3`, surplus = 0
- Both MONITORED → sensor-only (warnings explain trade-off)
- Free people = 3 → floaters = 2 → capacity = 8 ≥ 6 → all break

### 6 staff, 4 HIGH, 2 MONITORED → refuses (correctly)

- Best-case free = 2 → floaters = 1 → capacity = 4 < 6
- Even with both MONITORED on sensors, not enough break cover
- Error states shortfall and that MONITORED sensors were already assumed

### Enough slack → MONITORED upgrade still works

- e.g. 9 staff, 4 HIGH, 2 MONITORED: surplus > 0 → at least one MONITORED gets real 1:1

## Proof script

```bash
poetry run python scripts/verify_shortage_logic.py
```
