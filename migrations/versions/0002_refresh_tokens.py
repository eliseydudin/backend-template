"""refresh tokens

Revision ID: 0002
Revises: 0001
Create Date: 2026-12-03 17:41:52.166820
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlmodel import AutoString, UTCDateTime

revision: str = "0002"
down_revision: str | None = "0001"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "refreshtoken",
        sa.Column("primary_key", sa.Integer(), nullable=False),
        sa.Column("token", AutoString(), nullable=False),
        sa.Column("expires_at", UTCDateTime(), nullable=False),
        sa.Column("user_id", sa.Integer(), nullable=True),
        sa.ForeignKeyConstraint(
            ["user_id"],
            ["user.primary_key"],
        ),
        sa.PrimaryKeyConstraint("primary_key"),
        sa.UniqueConstraint("token"),
    )


def downgrade() -> None:
    op.drop_table("refreshtoken")
