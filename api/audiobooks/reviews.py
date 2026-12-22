"""Mark a chapter text as reviewed, or remove the mark (spec 026).

The mark keeps the SHA-256 of the text at that moment, so a later change shows as "changed".
"""

from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel
from sqlalchemy import delete
from sqlalchemy.dialects.postgresql import insert

from .books import ChapterNumber, Slug, _stat_key, book_folder, read_book, text_sha256
from .jobs import Sessions
from .models import ChapterReview
from .security import require_write_header

router = APIRouter(prefix="/api", dependencies=[Depends(require_write_header)])


class ReviewOut(BaseModel):
    number: int
    review: str


@router.put("/books/{slug}/chapters/{number}/review", response_model=ReviewOut)
def mark_reviewed(request: Request, slug: Slug, number: ChapterNumber, factory: Sessions) -> ReviewOut:
    book = book_folder(request, slug)
    if number not in {c.number for c in read_book(book).chapters}:
        raise HTTPException(status_code=404, detail="Not found.")
    text = book.existing(book.text_path(number))
    if text is None:
        raise HTTPException(status_code=404, detail="The chapter has no text yet.")
    digest = text_sha256(*_stat_key(text))
    stmt = insert(ChapterReview).values(book_slug=slug, chapter=number, text_sha256=digest)
    stmt = stmt.on_conflict_do_update(
        index_elements=["book_slug", "chapter"],
        set_={"text_sha256": stmt.excluded.text_sha256, "reviewed_at": datetime.now().astimezone()},
    )
    with factory() as session:
        session.execute(stmt)
        session.commit()
    return ReviewOut(number=number, review="reviewed")


@router.delete("/books/{slug}/chapters/{number}/review", status_code=204)
def unmark_reviewed(request: Request, slug: Slug, number: ChapterNumber, factory: Sessions) -> None:
    book_folder(request, slug)
    with factory() as session:
        session.execute(
            delete(ChapterReview).where(ChapterReview.book_slug == slug, ChapterReview.chapter == number)
        )
        session.commit()
