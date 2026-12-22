"""Saved playback positions follow the English audio file names (spec 024).

capituloNN.mp3 -> chapterNN.mp3 and <slug>-completo.mp3 -> <slug>-full.mp3. When a row with the
new name already exists, it is newer than the move and wins; the old row is dropped.

Revision ID: 0003_english_audio_names
Revises: 0002_playback_positions
Create Date: 2026-12-22
"""

from alembic import op

revision = "0003_english_audio_names"
down_revision = "0002_playback_positions"
branch_labels = None
depends_on = None

# (pattern of the old name, replacement), as PostgreSQL regular expressions.
FORWARD = ((r"^capitulo([0-9]{2,3})\.mp3$", r"chapter\1.mp3"), (r"^(.+)-completo\.mp3$", r"\1-full.mp3"))
BACKWARD = ((r"^chapter([0-9]{2,3})\.mp3$", r"capitulo\1.mp3"), (r"^(.+)-full\.mp3$", r"\1-completo.mp3"))


def _rename(rules: tuple[tuple[str, str], ...]) -> None:
    for pattern, replacement in rules:
        # Fixed patterns from this file, passed as bound parameters.
        params = {"pattern": pattern, "replacement": replacement}
        op.get_bind().exec_driver_sql(
            """
            DELETE FROM playback_positions AS old
            WHERE old.file_name ~ %(pattern)s
              AND EXISTS (
                SELECT 1 FROM playback_positions AS new
                WHERE new.book_slug = old.book_slug
                  AND new.file_name = regexp_replace(old.file_name, %(pattern)s, %(replacement)s)
              )
            """,
            params,
        )
        op.get_bind().exec_driver_sql(
            """
            UPDATE playback_positions
            SET file_name = regexp_replace(file_name, %(pattern)s, %(replacement)s)
            WHERE file_name ~ %(pattern)s
            """,
            params,
        )


def upgrade() -> None:
    _rename(FORWARD)


def downgrade() -> None:
    _rename(BACKWARD)
