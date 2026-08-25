from contextlib import asynccontextmanager
import logging

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from app.db_bootstrap import bootstrap_database
from app.routes import auth_routes, resident_routes, rotation_routes, staff_routes
from app.services.rotation_generator import InsufficientStaffingError

logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(_app: FastAPI):
    try:
        bootstrap_database()
    except Exception:
        logger.exception("Database bootstrap failed — API cannot start")
        raise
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
