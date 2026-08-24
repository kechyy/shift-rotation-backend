# Authentication — Problem Statement & Requirements

**Status:** Approved · **Version:** 1.0  
**Scope:** Define *why* auth is needed and *what* it must do — before implementation.

---

## Problem statement

Today the app **does not know who is using it**. Identity is faked:

- Screens hardcode who they are acting as (`nkechi` when generating, `afeez` for My duties).
- The API trusts a demo header `X-Staff-Id` with no password, PIN, or session.
- Role checks (`is_floor_lead`) work on the backend, but the **frontend can impersonate anyone**.

That breaks the real-world model: **a Floor Lead logs in once, generates the rota, and must see their own duties under the same identity**. Rotating staff must see **their** timeline, not someone else’s.

**Problem:** Without authentication, we cannot safely tie actions (generate rota, view My duties, view floor rota) to a real staff member, enforce Floor Lead–only generate, or prepare for create staff / create resident.

---

## Why we need it

| Need | Without auth (today) | With auth |
|------|----------------------|-----------|
| **One identity** | Generate as Nkechi, My duties as Afeez | Same logged-in person for both |
| **Role enforcement** | Anyone who sets `X-Staff-Id: nkechi` can generate | Only a verified Floor Lead can generate |
| **Privacy / fairness** | Staff can open another person’s duties by changing an ID | Staff see own duties; Lead may view others if allowed |
| **Audit readiness** | Cannot say who generated a rota | Generation tied to authenticated Floor Lead |
| **Next features** | Create staff/resident has no “who changed this” | Auth is the foundation for profiles and permissions |

This is not “enterprise SSO for day one” — it is **knowing who is on the phone/tablet on the floor**.

---

## Who will use it

| Actor | Example (demo) | What they need after login |
|-------|----------------|----------------------------|
| **Floor Lead** | Nkechi | Generate rota, view full floor rota, view **own** My duties; optionally view another staff’s duties |
| **Rotating staff** | Afeez, Emma, … | View floor rota, view **own** My duties; **cannot** generate |
| **Home Manager** (later) | Not in app yet | May need oversight / sign-off; out of scope for first auth unless we add a manager role later |

**Out of scope for first auth (unless you expand later):** residents, relatives, external agencies, SSO/IdP.

---

## Functional requirements

### Must have (v1)

1. **Sign in** — User proves identity before using protected screens (Generate, Floor rota, My duties).
2. **Session** — After sign-in, the app remembers who is logged in across navigation (and ideally app restart).
3. **Sign out** — User can clear session; next use requires sign-in again.
4. **Current user** — All API calls and “My duties” use the **logged-in staff ID**, not hardcoded `afeez` / `nkechi`.
5. **Role-based access**
   - Floor Lead: can call generate + view any duties (existing backend rules).
   - Non–Floor Lead: cannot generate (403); can view own duties and floor rota.
6. **Generate gated in UI** — Non-leads do not see a working Generate flow (or see a clear “Floor Lead only” state).
7. **Replace demo header trust** — Backend verifies a real credential/token; forging `X-Staff-Id` alone is not enough.
8. **Demo seed** — Seeded staff (including Nkechi as Floor Lead) can sign in for testing after migration.

### Should have (v1 or immediate follow-up)

9. **Staff list for login** — Pick from known staff (care-home friendly) rather than typing opaque IDs.
10. **Failed login feedback** — Clear message for wrong PIN/password / unknown staff.
11. **401 handling** — Expired/missing session sends user back to login.

### Nice to have (later)

12. Change own PIN/password.
13. Manager resets another staff’s PIN.
14. Audit log: who generated which shift.
15. Device lock / auto-logout after idle.

### Non-goals (v1)

- OAuth / Google / Apple Sign-In
- Email magic links
- Multi-home / multi-tenant org structure
- Biometrics (Face ID) as the only factor (optional later)

---

## Success criteria

- Floor Lead logs in → Generate works → **My duties shows that Lead’s blocks**.
- Rotating staff logs in → My duties shows **their** blocks → Generate is blocked.
- No screen hardcodes `staffId: 'afeez'` or silently switches to `nkechi` except via the auth session.
- Manager guide statement holds: “Floor Lead is one staff member, one ID.”

---

## Related docs

- Implementation plan (mechanism + tasks): [`AUTH_IMPLEMENTATION_PLAN.md`](./AUTH_IMPLEMENTATION_PLAN.md)
- Shortage / rota policy: [`SHORTAGE_POLICY.md`](./SHORTAGE_POLICY.md)
- Manager rota guide: [`MANAGER_ROTA_GUIDE.md`](./MANAGER_ROTA_GUIDE.md)
