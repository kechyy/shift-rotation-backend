# Authentication — Implementation Plan (v1)

**Status:** Ready to build · **Mechanism:** Staff picker + PIN + JWT  
**Depends on:** [`AUTH_PROBLEM_STATEMENT.md`](./AUTH_PROBLEM_STATEMENT.md)

---

## Who creates staff and residents

**Home Manager** should own **create staff** and **create resident** (care-plan / roster setup).  
**Floor Lead** owns **generate rota** and day-of operations.

Until a Home Manager role exists in the app, **Floor Lead** is temporarily allowed to create staff/residents via the API so the demo is usable. That permission should move to Home Manager when that role is added.

---

## Chosen mechanism

| Decision | Choice | Why |
|----------|--------|-----|
| Sign-in UX | **Pick staff from list → enter PIN** | Care-home friendly; no opaque IDs to type |
| Credential | **4–6 digit PIN** per staff (hashed at rest) | Fast on a shared tablet |
| Session | **JWT** (`Authorization: Bearer …`) | Replaces `X-Staff-Id` trust |
| Who can log in | **All staff** | Rotators get My duties; Lead gets Generate |

---

## Target flow

```
App launch
    │
    ├─ No valid token ──► LoginScreen (staff list + PIN)
    │                          │
    │                          ▼
    │                    POST /auth/login → JWT + staff profile
    │                          │
    └─ Valid token ────────────┤
                               ▼
                    AuthContext (currentStaff)
                               │
         ┌─────────────────────┼─────────────────────┐
         ▼                     ▼                     ▼
   Generate*            Floor rota             My duties
   (Lead only)          (any staff)            (logged-in ID)
```

\* Non-leads: hide Generate or show “Floor Lead only”; backend still returns 403.

---

## Backend tasks

### 1. Staff credentials

- Add `pin_hash` (nullable string) on [`Staff`](../app/models/staff.py).
- Alembic migration (e.g. `0003_staff_pin_hash`).
- Seed script: set a known demo PIN for all roster staff (e.g. `1234`) via bcrypt/argon2 hash — document in `DEMO_API.md`.

### 2. Config

- Extend [`config.py`](../app/config.py): `jwt_secret`, `jwt_algorithm` (HS256), `jwt_expire_minutes` (e.g. 12 hours for a shift).
- Load from `.env` (never commit secrets).

### 3. Auth API

New routes (e.g. `routes/auth_routes.py`):

| Method | Path | Auth | Behaviour |
|--------|------|------|-----------|
| GET | `/auth/staff` | Public | List `{ id, name, is_floor_lead }` for login picker (no secrets) |
| POST | `/auth/login` | Public | Body `{ staff_id, pin }` → `{ access_token, token_type, staff }` or 401 |
| GET | `/auth/me` | Bearer | Current staff profile |

### 4. Replace demo identity

- Rewrite [`auth.py`](../app/auth.py):
  - `get_current_staff` reads `Authorization: Bearer <jwt>`, validates, loads staff by `sub` claim.
  - Keep `require_floor_lead` as today.
- Remove reliance on `X-Staff-Id` for protected routes (optional: accept it only in tests behind a flag — default **off**).

### 5. Dependencies

- Poetry: `PyJWT`, `passlib[bcrypt]` (or `bcrypt` directly).

### 6. Wire app

- Register auth router in [`main.py`](../app/main.py).
- Update [`DEMO_API.md`](../scripts/DEMO_API.md) with login + Bearer examples.

---

## Frontend tasks

### 1. Auth session layer

- Replace module-level `setStaffId` in [`api.ts`](../../frontend/src/services/api.ts) with:
  - Store JWT (and optionally staff JSON) in AsyncStorage (or secure store).
  - `apiFetch` sends `Authorization: Bearer <token>`.
  - On 401 → clear session and navigate to Login.

### 2. Auth context / hook

- `AuthProvider` wrapping the app: `{ staff, token, login, logout, loading }`.
- `staff` drives Generate gating and My duties `staffId`.

### 3. Login screen

- New `LoginScreen`: fetch `GET /auth/staff`, pick name, enter PIN, call login.
- Clear error on wrong PIN.

### 4. Navigation

- [`AppNavigator.tsx`](../../frontend/src/navigation/AppNavigator.tsx):
  - Unauthenticated → Login only.
  - Authenticated → existing stack.
  - **My duties** uses `staff.id` from auth — **remove hardcoded `afeez`**.
  - Remove `setStaffId(FLOOR_LEAD_ID)` / `setStaffId(staffId)` from Generate / Rota / MyDuties screens.
  - Header: Sign out; Generate entry only if `staff.is_floor_lead` (or show disabled + message).

### 5. Services

- `authService.ts`: `listLoginStaff`, `login`, `getMe`.
- Update rotation/staff services comments to say Bearer JWT.

---

## Acceptance checklist (maps to problem statement)

- [ ] Floor Lead (Nkechi) logs in with PIN → Generate works → My duties shows Nkechi.
- [ ] Rotator (Afeez) logs in → My duties shows Afeez → Generate blocked (UI + 403).
- [ ] No hardcoded `afeez` / silent switch to `nkechi`.
- [ ] Forging former `X-Staff-Id` without JWT fails with 401.
- [ ] Seeded demo PIN works after migrate + seed.
- [ ] Sign out clears token; next launch requires login.

---

## Out of scope for this implementation pass

- Change PIN / manager reset PIN
- Audit log of who generated a shift
- Idle auto-logout / biometrics
- OAuth / magic links

---

## Suggested build order

1. Migration + PIN hash + seed demo PINs  
2. Login + JWT + rewrite `get_current_staff`  
3. Frontend AuthProvider + LoginScreen + Bearer  
4. Wire My duties / Generate to current user; remove demo headers  
5. Manual smoke test with Nkechi and Afeez  

When ready to code, switch to Agent mode and say **implement auth**.
