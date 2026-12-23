"""Where the reader stopped (spec 027): the last chapter and the paragraph on screen, per book.

The database is the source of truth; the page keeps a local copy and the newer one wins,
as with the playback positions (spec 023).
"""

from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert

from .books import Slug, book_folder, read_book
from .jobs import Sessions
from .models import ReadingPlace
from .security import require_write_header

router = APIRouter(prefix="/api")


class PlaceIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    chapter: int = Field(ge=1, le=999)
    # Paragraph at the top of the screen, from 0 (not a page: pages change with the font size).
    paragraph: int = Field(default=0, ge=0, le=100_000)


class PlaceOut(BaseModel):
    chapter: int
    paragraph: int
    updatedAt: datetime  # noqa: N815 (JSON field name shared with the front end)


@router.get("/books/{slug}/reading", response_model=PlaceOut | None)
def get_place(request: Request, slug: Slug, factory: Sessions) -> PlaceOut | None:
    """The last chapter opened, or null when the book was never opened in the reader."""
    book_folder(request, slug)
    with factory() as session:
        row = session.scalar(select(ReadingPlace).where(ReadingPlace.book_slug == slug))
        return (
            PlaceOut(chapter=row.chapter, paragraph=row.paragraph, updatedAt=row.updated_at) if row else None
        )


@router.put("/books/{slug}/reading", response_model=PlaceOut, dependencies=[Depends(require_write_header)])
def save_place(request: Request, slug: Slug, body: PlaceIn, factory: Sessions) -> PlaceOut:
    book = book_folder(request, slug)
    if body.chapter not in {c.number for c in read_book(book).chapters}:
        raise HTTPException(status_code=404, detail="Not found.")
    with factory() as session:
        stmt = insert(ReadingPlace).values(book_slug=slug, chapter=body.chapter, paragraph=body.paragraph)
        stmt = stmt.on_conflict_do_update(
            index_elements=["book_slug"],
            set_={
                "chapter": stmt.excluded.chapter,
                "paragraph": stmt.excluded.paragraph,
                "updated_at": datetime.now().astimezone(),
            },
        )
        session.execute(stmt)
        session.commit()
        row = session.get(ReadingPlace, slug)
        assert row is not None  # noqa: S101 (just written)
        return PlaceOut(chapter=row.chapter, paragraph=row.paragraph, updatedAt=row.updated_at)
