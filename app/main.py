from contextlib import asynccontextmanager
from pathlib import Path

from alembic import command
from alembic.config import Config
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from app.config import settings
from app.routes import auth_routes, resident_routes, rotation_routes, staff_routes
from app.services.rotation_generator import InsufficientStaffingError


def _run_migrations() -> None:
    """Apply Alembic migrations on startup so production DB matches models."""
    root = Path(__file__).resolve().parent.parent
    cfg = Config(str(root / "alembic.ini"))
    cfg.set_main_option("sqlalchemy.url", settings.database_url)
    command.upgrade(cfg, "head")


@asynccontextmanager
async def lifespan(_app: FastAPI):
    _run_migrations()
    yield


app = FastAPI(title="Shift Rotation API", lifespan=lifespan)

app.include_router(auth_routes.router)
app.include_router(staff_routes.router)
app.include_router(resident_routes.router)
app.include_router(rotation_routes.router)


@app.exception_handler(InsufficientStaffingError)
async def insufficient_staffing_handler(_request: Request, exc: InsufficientStaffingError):
    return JSONResponse(status_code=422, content={"detail": str(exc)})


@app.get("/health")
def health_check():
    return {"status": "ok"}
