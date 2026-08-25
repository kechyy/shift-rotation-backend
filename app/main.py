from contextlib import asynccontextmanager
import asyncio
import logging
import sys

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from app.config import settings
from app.db_bootstrap import bootstrap_database
from app.routes import auth_routes, resident_routes, rotation_routes, staff_routes
from app.services.rotation_generator import InsufficientStaffingError

logging.basicConfig(
    level=logging.INFO,
    stream=sys.stdout,
    format="%(levelname)s %(name)s: %(message)s",
)
logger = logging.getLogger(__name__)

_db_ready = False
_db_error: str | None = None


def _log_startup_config() -> None:
    url = settings.database_url
    if url.startswith("sqlite"):
        db_label = url
    elif "@" in url:
        db_label = url.split("@", 1)[1]
    else:
        db_label = "(configured)"
    logger.info("DATABASE=%s", db_label)


async def _bootstrap_in_background() -> None:
    global _db_ready, _db_error
    try:
        await asyncio.to_thread(bootstrap_database)
        _db_ready = True
        _db_error = None
        logger.info("Database bootstrap complete")
    except Exception as exc:
        _db_ready = False
        _db_error = str(exc)
        logger.exception("Database bootstrap failed (API still serves /health)")


@asynccontextmanager
async def lifespan(_app: FastAPI):
    _log_startup_config()
    task = asyncio.create_task(_bootstrap_in_background())
    logger.info("API listening — database bootstrap running in background")
    yield
    task.cancel()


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
    """Always 200 so Railway health checks pass."""
    return {"status": "ok", "db_ready": _db_ready}


@app.get("/ready")
def ready_check():
    """503 until the database has been bootstrapped."""
    if not _db_ready:
        return JSONResponse(
            status_code=503,
            content={"status": "starting", "detail": _db_error or "database not ready"},
        )
    return {"status": "ready"}
