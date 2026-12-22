"""Read the Whisper check results (spec 020): report, sentence timing and available models."""

import json

from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import JSONResponse

from .books import ChapterNumber, Slug, book_folder
from .fetch_models import WHISPER_SIZES, whisper_ready

router = APIRouter(prefix="/api")

MAX_RESULT_BYTES = 20_000_000


def _json_file(request: Request, slug: str, number: int, what: str) -> JSONResponse:
    book = book_folder(request, slug)
    path = book.existing(book.check_path(number) if what == "check" else book.timing_path(number))
    if path is None or path.stat().st_size > MAX_RESULT_BYTES:
        raise HTTPException(status_code=404, detail="Not found.")
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except ValueError as exc:
        raise HTTPException(status_code=500, detail="The result file is invalid.") from exc
    return JSONResponse(data)


@router.get("/books/{slug}/chapters/{number}/check")
def chapter_check(request: Request, slug: Slug, number: ChapterNumber) -> JSONResponse:
    return _json_file(request, slug, number, "check")


@router.get("/books/{slug}/chapters/{number}/timing")
def chapter_timing(request: Request, slug: Slug, number: ChapterNumber) -> JSONResponse:
    return _json_file(request, slug, number, "timing")


@router.get("/whisper-models")
def whisper_models() -> list[dict[str, object]]:
    """Whisper sizes the page can offer, and whether each one is downloaded."""
    return [{"size": size, "ready": whisper_ready(size)} for size in WHISPER_SIZES]
