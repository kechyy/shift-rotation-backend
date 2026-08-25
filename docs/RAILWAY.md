# Railway deployment

## Required service settings

1. **Root directory** — repo root (where `Procfile` and `requirements.txt` live).
2. **Networking → Public URL** — do **not** pin target port to `8000`. Let Railway use `$PORT`.
3. **Variables**
   - `JWT_SECRET` — set a long random string (required for production).
   - `DATABASE_URL` — optional. If unset, uses SQLite on the container disk (ephemeral).
   - If you added Railway Postgres, ensure `DATABASE_URL` is the **Postgres** plugin URL, not a stale value.

## After first successful deploy

Seed demo staff (PIN `1234` for all):

```bash
python scripts/seed_night_shift.py
```

Run via Railway **Shell** or one-off command in the service.

## Verify

```bash
curl https://YOUR-APP.up.railway.app/health
curl https://YOUR-APP.up.railway.app/auth/staff
```

## Deploy logs

Look for:

```
shift-rotation-backend starting
Bootstrapping database (dialect=...)
API startup complete
```

If deploy fails, check for `Database bootstrap failed` or `python: not found`.
