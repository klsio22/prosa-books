"""Chapter texts marked as reviewed (spec 026).

Revision ID: 0004_chapter_reviews
Revises: 0003_english_audio_names
Create Date: 2026-12-22
"""

import sqlalchemy as sa
from alembic import op

revision = "0004_chapter_reviews"
down_revision = "0003_english_audio_names"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "chapter_reviews",
        sa.Column("book_slug", sa.String(64), primary_key=True),
        sa.Column("chapter", sa.Integer(), primary_key=True),
        sa.Column("text_sha256", sa.String(64), nullable=False),
        sa.Column("reviewed_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.CheckConstraint("chapter BETWEEN 1 AND 999", name="reviews_chapter_range"),
        sa.CheckConstraint("text_sha256 ~ '^[0-9a-f]{64}$'", name="reviews_hash_format"),
    )


def downgrade() -> None:
    op.drop_table("chapter_reviews")
