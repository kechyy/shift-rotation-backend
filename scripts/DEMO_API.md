# Demo API — night shift with PIN + JWT auth

```bash
cd backend
poetry run alembic upgrade head
poetry run python scripts/seed_night_shift.py
poetry run uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

**Demo PIN for every seeded staff:** `1234`

## Login

```bash
curl -s -X POST http://localhost:8000/auth/login \
  -H "Content-Type: application/json" \
  -d '{"staff_id": "nkechi", "pin": "1234"}'
```

Save `access_token` from the response.

## Generate rota (Floor Lead)

```bash
TOKEN=... # from login

curl -X POST http://localhost:8000/shifts/generate \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer $TOKEN" \
  -d '{
    "shift_date": "2026-08-17",
    "shift_type": "NIGHT",
    "staff_ids": [
      "nkechi", "afeez", "kazeem", "azeezat", "kolapo",
      "bennie", "emma", "elijah", "nicholas"
    ]
  }'
```

## My duties (same logged-in staff)

```bash
curl "http://localhost:8000/staff/nkechi/duty-blocks?shift_date=2026-08-17&shift_type=NIGHT" \
  -H "Authorization: Bearer $TOKEN"
```

## Login picker (public)

```bash
curl http://localhost:8000/auth/staff
```
