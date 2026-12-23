"""Delete a chapter's audio or text from the page, to make it again (spec 025).

Audio: the MP3 is deleted, its saved playback position is cleared and the whole book file is
rebuilt from the chapters that are left. Text: the file is moved to text/backup/, so it can be
restored by hand. Both are refused while a narration job of the book is queued or running.
"""

import logging
import os
from datetime import UTC, datetime

from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy import delete, select

from .books import ChapterNumber, Slug, book_folder, read_book
from .jobs import Sessions
from .joining import join_full_book
from .models import ACTIVE_STATUSES, Job, PlaybackPosition
from .security import require_write_header
from .storage import BookFolder

log = logging.getLogger(__name__)

router = APIRouter(prefix="/api", dependencies=[Depends(require_write_header)])


def _no_active_job(factory: Sessions, slug: str) -> None:
    with factory() as session:
        busy = session.scalar(
            select(Job.id).where(Job.book_slug == slug, Job.status.in_(ACTIVE_STATUSES)).limit(1)
        )
    if busy is not None:
        raise HTTPException(status_code=409, detail="A narration of this book is in progress.")


def _chapter(book: BookFolder, number: int) -> None:
    if number not in {c.number for c in read_book(book).chapters}:
        raise HTTPException(status_code=404, detail="Not found.")


@router.delete("/books/{slug}/chapters/{number}/audio", status_code=204)
def delete_audio(request: Request, slug: Slug, number: ChapterNumber, factory: Sessions) -> None:
    book = book_folder(request, slug)
    _chapter(book, number)
    _no_active_job(factory, slug)
    target = book.audio_path(number)
    if book.existing(target) is None:
        raise HTTPException(status_code=404, detail="Not found.")
    target.unlink()
    # The sentence timing (and an old check report, if one is left) belong to the deleted audio.
    book.old_check_path(number).unlink(missing_ok=True)
    book.timing_path(number).unlink(missing_ok=True)
    with factory() as session:
        session.execute(
            delete(PlaybackPosition).where(
                PlaybackPosition.book_slug == slug,
                PlaybackPosition.file_name.in_([target.name, book.full_audio.name]),
            )
        )
        session.commit()
    meta = read_book(book)
    if not join_full_book(request.app.state.settings.scripts_dir, book, meta.title, meta.author):
        # The chapter is gone; a stale whole book file would still play it, so remove it.
        log.warning("could not rebuild the whole book of %s", slug)
        book.full_audio.unlink(missing_ok=True)


@router.delete("/books/{slug}/chapters/{number}/text", status_code=204)
def delete_text(request: Request, slug: Slug, number: ChapterNumber, factory: Sessions) -> None:
    book = book_folder(request, slug)
    _chapter(book, number)
    _no_active_job(factory, slug)
    target = book.text_path(number)
    if book.existing(target) is None:
        raise HTTPException(status_code=404, detail="Not found.")
    book.backup_dir.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now(UTC).strftime("%Y%m%dT%H%M%S%f")
    os.replace(target, book.backup_dir / f"{target.stem}-deleted-{stamp}.txt")
