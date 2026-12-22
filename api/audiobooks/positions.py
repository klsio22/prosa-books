"""Playback positions (spec 023): where the listener stopped, one row per audio file.

The database is the source of truth; the page keeps a local copy and the newer one wins.
"""

from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import delete, select
from sqlalchemy.dialects.postgresql import insert

from .jobs import Sessions
from .media import CHAPTERS_DIR, FileName, Slug, _book_audio_dir, _inside
from .models import PlaybackPosition
from .security import require_write_header

router = APIRouter(prefix="/api")

# A finished file (within this many seconds of the end) starts over next time.
END_MARGIN = 5.0


class PositionIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    positionSeconds: float = Field(ge=0, le=86_400)  # noqa: N815 (JSON field name shared with the front end)
    durationSeconds: float | None = Field(default=None, gt=0, le=86_400)  # noqa: N815


class PositionOut(BaseModel):
    file: str
    positionSeconds: float  # noqa: N815
    durationSeconds: float | None  # noqa: N815
    updatedAt: datetime  # noqa: N815


def _check_file(request: Request, slug: str, name: str) -> None:
    root, audio = _book_audio_dir(request, slug)
    if _inside(root, audio / CHAPTERS_DIR / name) is None and _inside(root, audio / name) is None:
        raise HTTPException(status_code=404, detail="Not found.")


def _out(row: PlaybackPosition) -> PositionOut:
    return PositionOut(
        file=row.file_name,
        positionSeconds=row.position_seconds,
        durationSeconds=row.duration_seconds,
        updatedAt=row.updated_at,
    )


@router.get("/books/{slug}/positions", response_model=list[PositionOut])
def list_positions(request: Request, slug: Slug, factory: Sessions) -> list[PositionOut]:
    _book_audio_dir(request, slug)
    with factory() as session:
        rows = session.scalars(
            select(PlaybackPosition)
            .where(PlaybackPosition.book_slug == slug)
            .order_by(PlaybackPosition.updated_at.desc())
        )
        return [_out(r) for r in rows]


@router.put(
    "/books/{slug}/positions/{name}",
    response_model=PositionOut | None,
    dependencies=[Depends(require_write_header)],
)
def save_position(
    request: Request, slug: Slug, name: FileName, body: PositionIn, factory: Sessions
) -> PositionOut | None:
    _check_file(request, slug, name)
    if body.durationSeconds is not None and body.positionSeconds > body.durationSeconds + END_MARGIN:
        raise HTTPException(status_code=422, detail="Position after the end of the file.")
    with factory() as session:
        if body.durationSeconds is not None and body.positionSeconds >= body.durationSeconds - END_MARGIN:
            session.execute(
                delete(PlaybackPosition).where(
                    PlaybackPosition.book_slug == slug, PlaybackPosition.file_name == name
                )
            )
            session.commit()
            return None
        stmt = insert(PlaybackPosition).values(
            book_slug=slug,
            file_name=name,
            position_seconds=round(body.positionSeconds, 1),
            duration_seconds=body.durationSeconds,
        )
        stmt = stmt.on_conflict_do_update(
            index_elements=["book_slug", "file_name"],
            set_={
                "position_seconds": stmt.excluded.position_seconds,
                "duration_seconds": stmt.excluded.duration_seconds,
                "updated_at": datetime.now().astimezone(),
            },
        )
        session.execute(stmt)
        session.commit()
        row = session.get(PlaybackPosition, (slug, name))
        assert row is not None  # noqa: S101 (just written)
        return _out(row)


@router.delete(
    "/books/{slug}/positions/{name}", status_code=204, dependencies=[Depends(require_write_header)]
)
def clear_position(slug: Slug, name: FileName, factory: Sessions) -> None:
    with factory() as session:
        session.execute(
            delete(PlaybackPosition).where(
                PlaybackPosition.book_slug == slug, PlaybackPosition.file_name == name
            )
        )
        session.commit()
