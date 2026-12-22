"""Read only book data from the book folders (layout in storage.py, spec 024)."""

import logging
import shutil
import subprocess
import tempfile
from functools import lru_cache
from pathlib import Path
from typing import Annotated

from fastapi import APIRouter, HTTPException, Request
from fastapi import Path as PathParam
from fastapi.responses import FileResponse
from pydantic import BaseModel, ValidationError

from .naming import chapter_download_name
from .storage import SLUG_PATTERN, BookFile, BookFolder, ChapterEntry, LocalBookStorage

log = logging.getLogger(__name__)

Slug = Annotated[str, PathParam(pattern=SLUG_PATTERN)]
ChapterNumber = Annotated[int, PathParam(ge=1, le=999)]
PageNumber = Annotated[int, PathParam(ge=1, le=100_000)]

MAX_TEXT_BYTES = 5_000_000
# Sharp enough for the review panel on large screens (the owner reads the page beside the text).
PAGE_DPI = 150
# Absolute paths of the external programs (present in the image).
FFPROBE = shutil.which("ffprobe") or "/usr/bin/ffprobe"
PDFTOPPM = shutil.which("pdftoppm") or "/usr/bin/pdftoppm"


class Book(BaseModel):
    slug: str
    title: str
    author: str
    kind: str
    pages: int
    chapters: int
    chaptersWithText: int  # noqa: N815
    chaptersWithAudio: int  # noqa: N815
    words: int
    audioSeconds: float  # noqa: N815


class Chapter(ChapterEntry):
    words: int | None
    hasText: bool  # noqa: N815
    audioSeconds: float | None  # noqa: N815
    audioUrl: str | None  # noqa: N815
    downloadName: str | None  # noqa: N815


class ChapterText(BaseModel):
    number: int
    text: str


router = APIRouter(prefix="/api")


def storage(request: Request) -> LocalBookStorage:
    return LocalBookStorage(request.app.state.settings.books_dir)


def book_folder(request: Request, slug: str) -> BookFolder:
    book = storage(request).book(slug)
    if book is None:
        raise HTTPException(status_code=404, detail="Not found.")
    return book


def read_book(book: BookFolder) -> BookFile:
    try:
        return book.read_book()
    except (ValueError, ValidationError) as exc:
        log.warning("bad book.json in %s: %s", book.slug, type(exc).__name__)
        raise HTTPException(status_code=500, detail="Book data is invalid.") from exc


@lru_cache(maxsize=512)
def _word_count(path: str, mtime: float, size: int) -> int:
    if size > MAX_TEXT_BYTES:
        return 0
    return len(Path(path).read_text(encoding="utf-8").split())


@lru_cache(maxsize=512)
def _duration(path: str, mtime: float, size: int) -> float | None:
    try:
        out = subprocess.run(  # noqa: S603 (fixed program, argument list, no shell)
            [FFPROBE, "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", path],
            capture_output=True,
            text=True,
            timeout=20,
            check=False,
        )
        return round(float(out.stdout.strip()), 1) if out.returncode == 0 else None
    except (OSError, ValueError, subprocess.TimeoutExpired):
        return None


def _stat_key(path: Path) -> tuple[str, float, int]:
    st = path.stat()
    return str(path), st.st_mtime, st.st_size


def _chapters(book: BookFolder, meta: BookFile) -> list[Chapter]:
    result = []
    for entry in meta.chapters:
        text = book.existing(book.text_path(entry.number))
        audio = book.existing(book.audio_path(entry.number))
        result.append(
            Chapter(
                **entry.model_dump(),
                words=_word_count(*_stat_key(text)) if text else None,
                hasText=text is not None,
                audioSeconds=_duration(*_stat_key(audio)) if audio else None,
                audioUrl=f"/api/books/{book.slug}/audio/{audio.name}" if audio else None,
                downloadName=chapter_download_name(meta.title, entry.number) if audio else None,
            )
        )
    return result


def _book(book: BookFolder) -> Book:
    meta = read_book(book)
    chapters = _chapters(book, meta)
    return Book(
        slug=book.slug,
        title=meta.title,
        author=meta.author,
        kind=meta.kind,
        pages=meta.pages,
        chapters=len(chapters),
        chaptersWithText=sum(c.hasText for c in chapters),
        chaptersWithAudio=sum(c.audioSeconds is not None for c in chapters),
        words=sum(c.words or 0 for c in chapters),
        audioSeconds=round(sum(c.audioSeconds or 0 for c in chapters), 1),
    )


@router.get("/books", response_model=list[Book])
def list_books(request: Request) -> list[Book]:
    store = storage(request)
    books = []
    for slug in store.slugs():
        book = store.book(slug)
        if book is None:
            continue
        try:
            books.append(_book(book))
        except HTTPException:
            continue
    return books


@router.get("/books/{slug}", response_model=Book)
def get_book(request: Request, slug: Slug) -> Book:
    return _book(book_folder(request, slug))


@router.get("/books/{slug}/chapters", response_model=list[Chapter])
def list_chapters(request: Request, slug: Slug) -> list[Chapter]:
    book = book_folder(request, slug)
    return _chapters(book, read_book(book))


@router.get("/books/{slug}/chapters/{number}/text", response_model=ChapterText)
def chapter_text(request: Request, slug: Slug, number: ChapterNumber) -> ChapterText:
    book = book_folder(request, slug)
    path = book.existing(book.text_path(number))
    if path is None or path.stat().st_size > MAX_TEXT_BYTES:
        raise HTTPException(status_code=404, detail="Not found.")
    return ChapterText(number=number, text=path.read_text(encoding="utf-8"))


@router.get("/books/{slug}/pages/{page}.png")
def page_image(request: Request, slug: Slug, page: PageNumber) -> FileResponse:
    book = book_folder(request, slug)
    meta = read_book(book)
    pdf = book.source()
    if pdf is None or meta.kind == "epub" or (meta.pages and page > meta.pages):
        raise HTTPException(status_code=404, detail="Not found.")
    # Work files only: rendered on demand into the container's temporary folder.
    cache = Path(tempfile.gettempdir()) / "pages" / slug
    cache.mkdir(parents=True, exist_ok=True)
    target = cache / f"p{page:04d}-{PAGE_DPI}.png"
    if not target.is_file():
        prefix = cache / f"p{page:04d}-{PAGE_DPI}"
        result = subprocess.run(  # noqa: S603 (fixed program, argument list, no shell)
            [
                PDFTOPPM,
                "-png",
                "-r",
                str(PAGE_DPI),
                "-f",
                str(page),
                "-l",
                str(page),
                "-singlefile",
                str(pdf),
                str(prefix),
            ],
            capture_output=True,
            timeout=60,
            check=False,
        )
        if result.returncode != 0 or not target.is_file():
            log.warning("pdftoppm failed for %s page %d (code %d)", slug, page, result.returncode)
            raise HTTPException(status_code=404, detail="Not found.")
    return FileResponse(target, media_type="image/png")
