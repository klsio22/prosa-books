"""Playback position per audio file (spec 023).

Revision ID: 0002_playback_positions
Revises: 0001_jobs
Create Date: 2026-12-22
"""

import sqlalchemy as sa
from alembic import op

revision = "0002_playback_positions"
down_revision = "0001_jobs"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "playback_positions",
        sa.Column("book_slug", sa.String(64), primary_key=True),
        sa.Column("file_name", sa.String(100), primary_key=True),
        sa.Column("position_seconds", sa.Float(), nullable=False),
        sa.Column("duration_seconds", sa.Float(), nullable=True),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.CheckConstraint("position_seconds >= 0", name="positions_not_negative"),
    )


def downgrade() -> None:
    op.drop_table("playback_positions")
