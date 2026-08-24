"""Add risk_tier to residents for shortage policy.

Revision ID: 0002_resident_risk_tier
Revises: 0001_duty_block_is_active
Create Date: 2026-08-19
"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "0002_resident_risk_tier"
down_revision: Union[str, Sequence[str], None] = "0001_duty_block_is_active"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    with op.batch_alter_table("residents") as batch_op:
        batch_op.add_column(
            sa.Column(
                "risk_tier",
                sa.String(length=32),
                nullable=False,
                server_default="HIGH",
            )
        )


def downgrade() -> None:
    with op.batch_alter_table("residents") as batch_op:
        batch_op.drop_column("risk_tier")
