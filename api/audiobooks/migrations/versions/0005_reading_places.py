"""Where the reader stopped, per book: last chapter and the paragraph on screen (spec 027).

Revision ID: 0005_reading_places
Revises: 0004_chapter_reviews
Create Date: 2026-12-22
"""

import sqlalchemy as sa
from alembic import op

revision = "0005_reading_places"
down_revision = "0004_chapter_reviews"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "reading_places",
        sa.Column("book_slug", sa.String(64), primary_key=True),
        sa.Column("chapter", sa.Integer(), nullable=False),
        sa.Column("paragraph", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.CheckConstraint("chapter BETWEEN 1 AND 999", name="reading_places_chapter_range"),
        sa.CheckConstraint("paragraph BETWEEN 0 AND 100000", name="reading_places_paragraph_range"),
    )


def downgrade() -> None:
    op.drop_table("reading_places")
