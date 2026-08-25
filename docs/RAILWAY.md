# Railway deployment

## If you still get 502 — check these in the Railway dashboard

### 1. Clear custom Start Command (most common fix)
**Settings → Deploy → Custom Start Command** must be **empty**.  
If anything is set there (e.g. old `poetry run uvicorn...`), it **overrides** the Dockerfile and breaks the app.

### 2. Branch
**Settings → Source** → branch must be **`master`** (or `main` — both are pushed).

### 3. Root directory
**Settings → Source → Root Directory** must be **empty** (repo root, where `Dockerfile` lives).

### 4. Networking
**Settings → Networking → Public domain** → remove fixed **Target Port** (do not use 8000).

### 5. Variables
- Set `JWT_SECRET`
- **Delete `DATABASE_URL`** unless you use Railway Postgres

### 6. Confirm Docker build
Latest deploy log must show: **`Using detected Dockerfile!`**

## Verify

```bash
curl https://shift-rotation-backend-production.up.railway.app/health
```

Expected: `{"status":"ok","db_ready":true}`

Then seed in Railway Shell: `python scripts/seed_night_shift.py`
