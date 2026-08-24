"""Add pin_hash to staff for PIN authentication.

Revision ID: 0003_staff_pin_hash
Revises: 0002_resident_risk_tier
Create Date: 2026-08-23
"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "0003_staff_pin_hash"
down_revision: Union[str, Sequence[str], None] = "0002_resident_risk_tier"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    with op.batch_alter_table("staff") as batch_op:
        batch_op.add_column(sa.Column("pin_hash", sa.String(length=255), nullable=True))


def downgrade() -> None:
    with op.batch_alter_table("staff") as batch_op:
        batch_op.drop_column("pin_hash")
