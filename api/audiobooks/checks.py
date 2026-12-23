"""Sentence timing made by Whisper, for read along (spec 020 and 027).

The Whisper check report was dropped by the owner on 2026-12-22: only the timing is served.
"""

import json

from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import JSONResponse

from .books import ChapterNumber, Slug, book_folder
from .fetch_models import WHISPER_SIZES, whisper_ready

router = APIRouter(prefix="/api")

MAX_RESULT_BYTES = 20_000_000


@router.get("/books/{slug}/chapters/{number}/timing")
def chapter_timing(request: Request, slug: Slug, number: ChapterNumber) -> JSONResponse:
    book = book_folder(request, slug)
    path = book.existing(book.timing_path(number))
    if path is None or path.stat().st_size > MAX_RESULT_BYTES:
        raise HTTPException(status_code=404, detail="Not found.")
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except ValueError as exc:
        raise HTTPException(status_code=500, detail="The result file is invalid.") from exc
    return JSONResponse(data)


@router.get("/whisper-models")
def whisper_models() -> list[dict[str, object]]:
    """Whisper sizes and whether each one is downloaded: the reader offers the timing job only then."""
    return [{"size": size, "ready": whisper_ready(size)} for size in WHISPER_SIZES]
