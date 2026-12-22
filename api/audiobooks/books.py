"""Read only book data straight from the book folders (no database yet, spec 016 T3).

Folder layout (Portuguese names until the rename, spec 013 D5):
    <slug>/livro.json        title, author, source PDF, kind, pages
    <slug>/capitulos.json    chapter map: number, part, chapter (roman), first and last PDF page
    <slug>/texto/capituloNN.txt
    <slug>/audio/capitulos/capituloNN.mp3, <slug>/audio/<slug>-completo.mp3
"""

import json
import logging
import re
import shutil
import subprocess
import tempfile
from functools import lru_cache
from pathlib import Path
from typing import Annotated, Literal

from fastapi import APIRouter, HTTPException, Request
from fastapi import Path as PathParam
from fastapi.responses import FileResponse
from pydantic import BaseModel, ValidationError

from .media import SLUG_PATTERN
from .naming import chapter_download_name

log = logging.getLogger(__name__)

Slug = Annotated[str, PathParam(pattern=SLUG_PATTERN)]
ChapterNumber = Annotated[int, PathParam(ge=1, le=999)]
PageNumber = Annotated[int, PathParam(ge=1, le=100_000)]

MAX_JSON_BYTES = 1_000_000
MAX_TEXT_BYTES = 5_000_000
# Sharp enough for the review panel on large screens (the owner reads the page beside the text).
PAGE_DPI = 150
# Absolute paths of the external programs (present in the image).
FFPROBE = shutil.which("ffprobe") or "/usr/bin/ffprobe"
PDFTOPPM = shutil.which("pdftoppm") or "/usr/bin/pdftoppm"


class BookMeta(BaseModel):
    title: str
    author: str = ""
    source: str
    kind: Literal["pdf-text", "pdf-scan", "epub"]
    pages: int = 0


class ChapterEntry(BaseModel):
    number: int
    part: int
    chapter: str
    firstPage: int  # noqa: N815 (JSON field name shared with the front end)
    lastPage: int  # noqa: N815


class ChapterMap(BaseModel):
    chapters: list[ChapterEntry]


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


def _root(request: Request) -> Path:
    return request.app.state.settings.books_dir.resolve()


def _book_dir(request: Request, slug: str) -> Path:
    root = _root(request)
    folder = (root / slug).resolve()
    if not folder.is_relative_to(root) or not (folder / "livro.json").is_file():
        raise HTTPException(status_code=404, detail="Not found.")
    return folder


def _read_json(path: Path) -> object:
    if path.stat().st_size > MAX_JSON_BYTES:
        raise ValueError("file too large")
    return json.loads(path.read_text(encoding="utf-8"))


def _meta(folder: Path) -> BookMeta:
    try:
        return BookMeta.model_validate(_read_json(folder / "livro.json"))
    except (ValueError, ValidationError) as exc:
        log.warning("bad livro.json in %s: %s", folder.name, type(exc).__name__)
        raise HTTPException(status_code=500, detail="Book data is invalid.") from exc


def _chapter_map(folder: Path) -> list[ChapterEntry]:
    path = folder / "capitulos.json"
    if not path.is_file():
        return []
    try:
        return ChapterMap.model_validate(_read_json(path)).chapters
    except (ValueError, ValidationError) as exc:
        log.warning("bad capitulos.json in %s: %s", folder.name, type(exc).__name__)
        raise HTTPException(status_code=500, detail="Chapter data is invalid.") from exc


def _text_path(folder: Path, number: int) -> Path:
    return folder / "texto" / f"capitulo{number:02d}.txt"


def _audio_path(folder: Path, number: int) -> Path:
    return folder / "audio" / "capitulos" / f"capitulo{number:02d}.mp3"


def _inside_file(folder: Path, path: Path) -> Path | None:
    resolved = path.resolve()
    return resolved if resolved.is_relative_to(folder) and resolved.is_file() else None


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


def _chapters(slug: str, folder: Path, title: str) -> list[Chapter]:
    result = []
    for entry in _chapter_map(folder):
        text = _inside_file(folder, _text_path(folder, entry.number))
        audio = _inside_file(folder, _audio_path(folder, entry.number))
        result.append(
            Chapter(
                **entry.model_dump(),
                words=_word_count(*_stat_key(text)) if text else None,
                hasText=text is not None,
                audioSeconds=_duration(*_stat_key(audio)) if audio else None,
                audioUrl=f"/api/books/{slug}/audio/{audio.name}" if audio else None,
                downloadName=chapter_download_name(title, entry.number) if audio else None,
            )
        )
    return result


def _book(slug: str, folder: Path) -> Book:
    meta = _meta(folder)
    chapters = _chapters(slug, folder, meta.title)
    return Book(
        slug=slug,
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
    root = _root(request)
    if not root.is_dir():
        return []
    books = []
    for folder in sorted(p for p in root.iterdir() if p.is_dir()):
        if re.fullmatch(SLUG_PATTERN, folder.name) and (folder / "livro.json").is_file():
            try:
                books.append(_book(folder.name, folder.resolve()))
            except HTTPException:
                continue
    return books


@router.get("/books/{slug}", response_model=Book)
def get_book(request: Request, slug: Slug) -> Book:
    return _book(slug, _book_dir(request, slug))


@router.get("/books/{slug}/chapters", response_model=list[Chapter])
def list_chapters(request: Request, slug: Slug) -> list[Chapter]:
    folder = _book_dir(request, slug)
    return _chapters(slug, folder, _meta(folder).title)


@router.get("/books/{slug}/chapters/{number}/text", response_model=ChapterText)
def chapter_text(request: Request, slug: Slug, number: ChapterNumber) -> ChapterText:
    folder = _book_dir(request, slug)
    path = _inside_file(folder, _text_path(folder, number))
    if path is None or path.stat().st_size > MAX_TEXT_BYTES:
        raise HTTPException(status_code=404, detail="Not found.")
    return ChapterText(number=number, text=path.read_text(encoding="utf-8"))


@router.get("/books/{slug}/pages/{page}.png")
def page_image(request: Request, slug: Slug, page: PageNumber) -> FileResponse:
    folder = _book_dir(request, slug)
    meta = _meta(folder)
    pdf = _inside_file(folder, folder / meta.source)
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
