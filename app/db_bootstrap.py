"""Safe database bootstrap for local dev and Railway production."""

from __future__ import annotations

import logging

from alembic import command
from alembic.config import Config
from sqlalchemy import inspect, text
from sqlalchemy.engine import Engine

from app.config import settings
from app.database import Base, engine

logger = logging.getLogger(__name__)

HEAD_REVISION = "0003_staff_pin_hash"


def _alembic_config() -> Config:
    from pathlib import Path

    root = Path(__file__).resolve().parent.parent
    cfg = Config(str(root / "alembic.ini"))
    cfg.set_main_option("sqlalchemy.url", settings.database_url)
    return cfg


def _stamp_alembic_head() -> None:
    command.stamp(_alembic_config(), HEAD_REVISION)


def _add_missing_columns(db_engine: Engine) -> None:
    """Add columns that SQLAlchemy create_all will not add to existing tables."""
    inspector = inspect(db_engine)
    tables = set(inspector.get_table_names())
    is_postgres = db_engine.dialect.name == "postgresql"
    bool_default = "TRUE" if is_postgres else "1"

    with db_engine.begin() as conn:
        if "staff" in tables:
            staff_cols = {c["name"] for c in inspector.get_columns("staff")}
            if "pin_hash" not in staff_cols:
                conn.execute(
                    text("ALTER TABLE staff ADD COLUMN pin_hash VARCHAR(255)")
                )

        if "residents" in tables:
            resident_cols = {c["name"] for c in inspector.get_columns("residents")}
            if "risk_tier" not in resident_cols:
                conn.execute(
                    text(
                        "ALTER TABLE residents ADD COLUMN risk_tier VARCHAR(32) "
                        "NOT NULL DEFAULT 'HIGH'"
                    )
                )

        if "duty_blocks" in tables:
            block_cols = {c["name"] for c in inspector.get_columns("duty_blocks")}
            if "is_active" not in block_cols:
                conn.execute(
                    text(
                        "ALTER TABLE duty_blocks ADD COLUMN is_active BOOLEAN "
                        f"NOT NULL DEFAULT {bool_default}"
                    )
                )


def bootstrap_database() -> None:
    """
    Ensure schema exists without Alembic upgrade crashes on Railway.

    Uses create_all + additive column patches only. Alembic is stamped after
    reconcile so future migrations stay aligned.
    """
    from app.models.duty_block import DutyBlock  # noqa: F401
    from app.models.resident import Resident  # noqa: F401
    from app.models.staff import Staff  # noqa: F401

    dialect = engine.dialect.name
    logger.info("Bootstrapping database (dialect=%s)", dialect)

    Base.metadata.create_all(bind=engine)
    _add_missing_columns(engine)

    try:
        _stamp_alembic_head()
    except Exception as exc:
        logger.warning("Alembic stamp skipped (%s)", exc)

    logger.info("Database ready")
