"""Add reading_places.paragraph where it is missing.

0005 was changed after it had already run on a database (the column was added to it on 2026-12-22),
so that database has the table without the column and every save of the reading place failed.
Databases created by the final 0005 already have it: nothing changes there.

Revision ID: 0006_reading_places_paragraph
Revises: 0005_reading_places
Create Date: 2026-12-23
"""

import sqlalchemy as sa
from alembic import op

revision = "0006_reading_places_paragraph"
down_revision = "0005_reading_places"
branch_labels = None
depends_on = None


def upgrade() -> None:
    columns = {c["name"] for c in sa.inspect(op.get_bind()).get_columns("reading_places")}
    if "paragraph" in columns:
        return
    op.add_column("reading_places", sa.Column("paragraph", sa.Integer(), nullable=False, server_default="0"))
    op.create_check_constraint(
        "reading_places_paragraph_range", "reading_places", "paragraph BETWEEN 0 AND 100000"
    )


def downgrade() -> None:
    # The column belongs to 0005: nothing to undo.
    pass
