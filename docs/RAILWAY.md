# Railway deployment

Uses **Dockerfile** (Railway auto-detects it).

## Required service settings

1. **Root directory** — repo root (where `Dockerfile` lives).
2. **Networking → Public URL** — remove any fixed target port (`8000`). Railway must route to `$PORT`.
3. **Variables**
   - `JWT_SECRET` — long random string (required).
   - `DATABASE_URL` — optional. Unset = SQLite on container disk (ephemeral).
   - **Deploy keeps failing?** Delete `DATABASE_URL` in Railway Variables and redeploy (broken Postgres URLs crash startup).

## After first successful deploy

Railway Shell → seed demo staff (PIN `1234`):

```bash
python scripts/seed_night_shift.py
```

## Verify

```bash
curl https://shift-rotation-backend-production.up.railway.app/health
curl https://shift-rotation-backend-production.up.railway.app/auth/staff
```

## Deploy logs should show

```
Bootstrapping database (dialect=...)
API startup complete
```

If build fails, open **Deployments → View logs** and paste the error.
