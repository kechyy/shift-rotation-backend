# Railway deployment

Uses **Dockerfile** (`railway.toml` sets `builder = "DOCKERFILE"`).

## Checklist (do all of these)

1. **GitHub repo** — `kechyy/shift-rotation-backend`, branch **`master`**
2. **Variables** — set `JWT_SECRET`. **Delete `DATABASE_URL`** unless you use Railway Postgres.
3. **Networking** — public domain must **not** use a fixed target port (remove `8000` if set)
4. **Deploy settings** — clear any custom **Start Command** (Dockerfile entrypoint handles it)

## After deploy succeeds

```bash
curl https://shift-rotation-backend-production.up.railway.app/health
curl https://shift-rotation-backend-production.up.railway.app/ready
```

Railway Shell → seed:

```bash
python scripts/seed_night_shift.py
```

## Deploy logs should show

```
Starting uvicorn on 0.0.0.0:XXXX
API listening — database bootstrap running in background
```

If build says **nixpacks** instead of **Docker**, the Dockerfile is not being used — check `railway.toml` is on `master`.
