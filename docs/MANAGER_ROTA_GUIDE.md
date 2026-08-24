# Night Shift Rota — Manager Guide

**Shift Rotation App · Version 1.0**  
**Shift length:** 12 hours (night: 20:00–08:00)  
**Planning blocks:** 6 × 2 hours

This document explains how the app builds a duty rota for **any** floor: whoever is present tonight, and whichever residents currently need 1:1. Staff and residents are not fixed — they come from your records (seed today; create staff / create resident / login soon). The **rules** below stay the same regardless of names or counts.

---

## 1. Purpose

When a Floor Lead generates a shift, the app assigns every **present** staff member to **1:1**, **floor watch**, or **break** across the night.

The app returns a **best-effort rota** plus **warnings** when rules are stretched. It only **refuses** to generate when HIGH-risk 1:1 residents cannot all be covered.

---

## 2. Who is who (roles, not fixed people)

| Role | Meaning |
|------|---------|
| **Floor Lead** | A staff member with the Floor Lead flag — **same person, same ID** as any other staff. Can generate, view the floor, and open **My duties** for themselves. |
| **Rotating staff** | Everyone else present on the shift |
| **HIGH-risk resident** | Needs 1:1 every block — **never** dropped under shortage |
| **MONITORED resident** | Needs 1:1 when spare staff allow; may drop to **sensor-only** with a warning |

Resident **1:1 status** and **risk tier** are set on each resident's care record (create/update), not ticked per shift on the generate screen.

**Floor Lead capabilities:**

- Generate tonight's rota (select who is present)
- View the full floor rota
- View **their own** duties (same logged-in staff ID)

---

## 3. Three types of duty

| Duty | Meaning |
|------|---------|
| **1:1** | Dedicated to one resident for that time period |
| **Floor watch** | Walking the floor; can cover a 1:1 during someone's break |
| **Break** | 1 hour off (night shifts: break start between 00:00 and 03:00) |

---

## 4. How generation works — three passes

```
PASS 1 — CORE ROTA (all six 2-hour blocks)
         Who is on 1:1? Who is on floor? Residents rotate each block.

PASS 2 — BREAKS (night only, inside 00:00–04:00)
         Up to one 1-hour break per staff; cover swaps where needed.

PASS 3 — WARNINGS
         Shortage actions listed for manager review (sensor-only, partial breaks, etc.)
```

---

## 5. The six 2-hour blocks (night shift)

| Block | Time | Notes |
|-------|------|-------|
| 1 | 20:00–22:00 | Full duties — no breaks |
| 2 | 22:00–00:00 | Full duties — no breaks |
| 3 | 00:00–02:00 | Duties + break hour(s) may be carved inside this block |
| 4 | 02:00–04:00 | Duties + break hour(s) may be carved inside this block |
| 5 | 04:00–06:00 | Full duties — break window finished |
| 6 | 06:00–08:00 | Full duties — end of shift |

After breaks are applied, one 2-hour block may appear as **2–3 shorter rows** (e.g. 1h 1:1 + 1h break + 1h 1:1).

---

## 6. Rules applied every 2-hour block

**Step A — Who must be on 1:1?**

- All **HIGH-risk** residents needing 1:1 → **always** every block.
- **MONITORED** residents → only if spare capacity allows; otherwise **sensor monitoring only** (warning).

**Step B — How many 1:1 slots?**

- If spare staff exist beyond HIGH count: reserve **one person for floor watch**.
- Maximum 1:1 slots = **staff present minus 1**.
- Fill order: **HIGH first**, then MONITORED until slots run out.

**Step C — Which staff do 1:1?**

- Prefer **non–Floor Lead** staff when enough are available.
- Choose staff with **fewest 1:1 hours over the last ~14 days** (fairness).
- Floor Lead stays on **floor watch** when enough rotators can cover all 1:1 slots.

**Step D — Resident rotation**

- Each staff on 1:1 gets a **different resident than the previous block** when possible.
- No one should stay with the same resident for the whole 12 hours.

**Step E — Remaining staff**

- Everyone not on 1:1 → **floor watch** for that block.

---

## 7. Staffing scenarios (any counts)

Use these patterns with **whatever** staff and residents are on duty.  
*Example mix for intuition only: 4 HIGH + 2 MONITORED needing 1:1.*

### Over-staffed (many more staff than HIGH 1:1 needs)

- Up to **staff − 1** on 1:1 (one reserved for floor); HIGH filled first, then MONITORED.
- Several staff on floor across the night.
- Floor Lead usually on floor watch.
- Best chance of breaks; may still be partial due to break-window limits.
- Strong resident rotation every 2 hours.

### Just enough (e.g. roughly HIGH + 1 or 2 spare)

- Typically **one** dedicated floor person + 1:1 for HIGH and as many MONITORED as slots allow.
- Remaining MONITORED → sensor-only warning.
- Some breaks possible; floor covers 1:1 during break hours.

### Short-staffed (only enough for HIGH + floor)

- HIGH on 1:1 only; all MONITORED → sensor-only.
- Breaks limited or skipped — warnings issued.

### Critical (staff present **fewer than** HIGH count)

- **Generate fails** — unsafe. Add staff or change care plans before generating.

### No spare (staff count equals HIGH 1:1 count)

- No dedicated floor watch — warning issued.
- Floor Lead may be on 1:1 like everyone else.
- Breaks usually impossible without breaking 1:1 coverage.

---

## 8. Floor Lead — summary

| Situation | Floor Lead's role |
|-----------|-------------------|
| **Enough staff** | Floor watch (default) |
| **Short staff** | May take 1:1 duties |
| **Breaks** | Entitled to 1 hour like all staff |
| **During others' breaks** | May cover 1:1 (logged as warning if lead covers) |
| **Generate rota** | Floor Lead only |
| **My duties** | Same person, same ID — their timeline only |

---

## 9. Breaks (night shift)

- **When:** Night shift only.
- **Window:** Break may **start** at 00:00, 01:00, 02:00, or 03:00.
- **Rule:** Up to **one 1-hour break per staff** — not guaranteed if capacity is tight.
- **Cover:** If someone on 1:1 breaks, a floor watch colleague (including Floor Lead) covers that resident for that hour.
- **If not everyone gets a break:** Rota still saves; warnings explain who missed out.

---

## 10. Warnings managers may see

| Warning | Meaning |
|---------|---------|
| STAFFING_TIER_TIGHT | Tier 3 — one spare; floor fixed; breaks limited |
| MONITORED_SENSOR_ONLY | Monitored resident on sensors only tonight |
| LEAD_ON_1TO1 | Floor Lead on 1:1 due to shortage |
| LEAD_COVERS_1TO1 | Floor Lead covering 1:1 during a break |
| BREAKS_LIMITED_BY_FLOOR_COVERAGE | Breaks blocked to keep floor covered |
| BREAKS_PARTIAL | Only some breaks could be scheduled |
| BREAKS_SKIPPED | No break slot without breaking coverage |

---

## 11. Non-negotiable rules (rota refused)

Generation is **refused** (unsafe):

1. **Tier 1 — Critical:** staff present **< HIGH count**
2. **Tier 2 — Severe:** staff present **== HIGH count** (floor would be empty all shift)

---

## 12. Staffing tiers (when generation is allowed)

`spare = staff − HIGH count`

| Tier | spare | What happens |
|------|-------|----------------|
| 3 — Tight | 1 | Floor watcher stays fixed; MONITORED on sensors; breaks limited |
| 4 — Workable | ≥ 2 | Floor covered; floaters cover breaks (including Floor Lead’s) |

Within those tiers the app may still warn (MONITORED sensors, partial breaks, Lead on 1:1).
---

## 13. What stays the same when you add create staff / resident / login

| Changes | Stays the same |
|---------|----------------|
| How names enter the system (create forms, login) | Allocation rules in this guide |
| Who is “present” (selected staff IDs) | HIGH vs MONITORED behaviour |
| Auth instead of demo header | 6 × 2h blocks, breaks, warnings |

---

## 14. Sign-off

| Role | Name | Date | Signature |
|------|------|------|-----------|
| Home Manager | | | |
| Floor Lead | | | |

---

*Shift Rotation App · Technical reference: `SHORTAGE_POLICY.md`*
