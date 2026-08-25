from contextlib import asynccontextmanager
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


def _log_startup_config() -> None:
    url = settings.database_url
    if url.startswith("sqlite"):
        db_label = url
    elif "@" in url:
        db_label = url.split("@", 1)[1]
    else:
        db_label = "(configured)"
    logger.info("DATABASE=%s", db_label)


@asynccontextmanager
async def lifespan(_app: FastAPI):
    _log_startup_config()
    try:
        bootstrap_database()
    except Exception:
        logger.exception("Database bootstrap failed — API cannot start")
        raise
    logger.info("API startup complete")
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
