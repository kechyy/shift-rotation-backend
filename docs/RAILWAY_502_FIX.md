# Fix Railway 502 / container exited

## "Container is not running (status: exited)"

The process **crashed on startup** (or never started). Open **Deployments → latest deploy → View logs** (runtime, not build).

Common causes:

| Log line | Fix |
|---|---|
| `poetry: not found` or `alembic upgrade` error | **Settings → Deploy → Custom Start Command** → **clear it** → Save. Use `python run.py` only. |
| `invalid literal for int() with base 10: '$PORT'` | Same — remove start command that passes literal `$PORT` to uvicorn. `run.py` reads `PORT` from the environment. |
| `Can't load plugin: sqlalchemy.dialects:postgres` | Railway Postgres URL uses `postgres://` — fixed in code; redeploy latest. Or remove broken `DATABASE_URL` to use SQLite. |
| `FATAL: server failed to start` | Full traceback is printed above this line in logs — paste it for debugging. |

This repo ships `railway.toml` with `builder = "DOCKERFILE"` and `startCommand = "python run.py"` so dashboard overrides are less likely to win.

---

## 502 (deploy OK but `x-railway-fallback: true`)

The app is running but Railway's proxy is pointing at the **wrong port**.

## Fix in Railway dashboard (2 minutes)

### Step 1 — Set PORT variable
**Variables** → add or edit:
```
PORT=8080
```

### Step 2 — Match the public domain target port
**Settings → Networking → Public Networking** → click **Edit** (pencil) on your domain

Set **Target port = `8080`**

(If target port was `8000` while the app listens on Railway's `$PORT`, you get 502.)

### Step 3 — Clear start command
**Settings → Deploy → Custom Start Command** → **empty** → Save

### Step 4 — Redeploy
**Deployments → Redeploy**

### Step 5 — Check runtime logs
You should see:
```
Starting Shift Rotation API on 0.0.0.0:8080
API listening — database bootstrap running in background
```

### Step 6 — Test
```bash
curl https://shift-rotation-backend-production.up.railway.app/health
```

---

## Still 502?

- **Billing**: inactive/hobby plan lapsed can block edge traffic even when deploy succeeds.
- **Delete & regenerate domain**: Networking → remove domain → Generate Domain → target port **8080**.
- Paste **HTTP Logs** (not build logs) — if no requests appear when you curl, it's still a port/routing issue.
