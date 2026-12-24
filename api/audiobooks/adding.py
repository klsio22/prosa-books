"""Add a book from the page (spec 022 T3, 018): send the file, look at the chapters, make the book.

1. POST /api/uploads: the raw file goes to `<books>/.uploads/<id>/`, its kind is read from its content
   (never from its name) and a script suggests title, author and chapters.
2. The owner corrects the list on the page, with the PDF pages beside it.
3. POST /api/books: the folder is prepared there and moved to `<books>/<slug>/` in one step.
Files that never became a book are deleted after a day.
"""

import json
import logging
import os
import re
import shutil
import subprocess
import sys
import time
import zipfile
from pathlib import Path
from typing import Annotated, Literal
from uuid import uuid4

from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi import Path as PathParam
from fastapi.responses import FileResponse
from pydantic import BaseModel, ConfigDict, Field, ValidationError
from starlette.concurrency import run_in_threadpool

from .books import PAGE_DPI, PageNumber, page_cache, render_pdf_page, storage
from .naming import slugify
from .security import require_write_header
from .storage import (
    AUDIO_DIR,
    CHAPTERS_DIR,
    SOURCE_DIR,
    TEXT_DIR,
    UPLOADS_DIR,
    BookFile,
    BookFolder,
    ChapterEntry,
)

log = logging.getLogger(__name__)

MAX_UPLOAD_BYTES = 200 * 1024 * 1024
MIN_FREE_BYTES = 500 * 1024 * 1024
INSPECT_TIMEOUT = 180
KEEP_SECONDS = 24 * 3600
UPLOAD_PATTERN = r"^[0-9a-f]{32}$"
SCRIPTS = {"pdf": ("pdf_chapters.py",), "epub": ("epub_text.py", "--list")}

router = APIRouter(prefix="/api")
write = [Depends(require_write_header)]
UploadId = Annotated[str, PathParam(pattern=UPLOAD_PATTERN)]


class Suggestion(BaseModel):
    title: str = Field(max_length=200)
    part: int = Field(ge=1)
    firstPage: int | None = None  # noqa: N815 (JSON field name shared with the front end)
    lastPage: int | None = None  # noqa: N815
    item: int | None = None
    words: int | None = None


class Upload(BaseModel):
    """What was found in the file, before it is a book."""

    id: str = ""
    kind: Literal["pdf-text", "pdf-scan", "epub"]
    title: str
    author: str
    pages: int
    # Where the chapters came from: the file's own table of contents, headings in the text, or nowhere.
    origin: Literal["outline", "contents", "headings", "files", "none"] = Field(validation_alias="from")
    chapters: list[Suggestion]


class NewChapter(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    title: str = Field(min_length=1, max_length=200)
    part: int = Field(default=1, ge=1, le=99)
    firstPage: int | None = Field(default=None, ge=1)  # noqa: N815
    lastPage: int | None = Field(default=None, ge=1)  # noqa: N815
    item: int | None = Field(default=None, ge=0, le=999)


class NewBook(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    upload: str = Field(pattern=UPLOAD_PATTERN)
    title: str = Field(min_length=1, max_length=300)
    author: str = Field(default="", max_length=300)
    chapters: list[NewChapter] = Field(min_length=1, max_length=999)


class Created(BaseModel):
    slug: str
    chapters: int


def _uploads(request: Request) -> Path:
    return storage(request).books_dir / UPLOADS_DIR


def _upload_folder(request: Request, upload: str) -> Path:
    folder = _uploads(request) / upload
    if folder.is_symlink() or not (folder / "upload.json").is_file():
        raise HTTPException(status_code=404, detail="Not found.")
    return folder


def _source(folder: Path) -> Path:
    return next(p for p in (folder / "book.pdf", folder / "book.epub") if p.is_file())


def _clean_old(root: Path) -> None:
    """Files sent and never made into a book, and what is left of deleted books."""
    for folder in root.iterdir():
        try:
            if folder.name.startswith("deleted-") or time.time() - folder.stat().st_mtime > KEEP_SECONDS:
                shutil.rmtree(folder, ignore_errors=True)
                shutil.rmtree(page_cache(folder.name), ignore_errors=True)
        except OSError:
            continue


def _file_type(path: Path) -> str | None:
    """'pdf' or 'epub', from the first bytes (and, for a zip, its declared type)."""
    with path.open("rb") as f:
        head = f.read(1024)
    if b"%PDF-" in head:
        return "pdf"
    if head.startswith(b"PK\x03\x04"):
        try:
            with zipfile.ZipFile(path) as z, z.open("mimetype") as f:
                return "epub" if f.read(100).strip() == b"application/epub+zip" else None
        except (zipfile.BadZipFile, KeyError, RuntimeError, NotImplementedError, OSError, ValueError):
            return None
    return None


def _inspect(scripts: Path, folder: Path, received: Path) -> Upload:
    """Runs in a thread. Raises HTTPException with a message for the owner (in Portuguese)."""
    kind = _file_type(received)
    if kind is None:
        raise HTTPException(status_code=415, detail="O arquivo não é um PDF nem um EPUB.")
    source = folder / f"book.{kind}"
    os.replace(received, source)
    script, *options = SCRIPTS[kind]
    cmd = [sys.executable, "-I", str(scripts / script), str(source), *options]
    if kind == "epub":
        cmd += ["--cover", str(folder / "cover")]
    try:
        result = subprocess.run(  # noqa: S603 (fixed script, argument list, no shell)
            cmd, capture_output=True, text=True, timeout=INSPECT_TIMEOUT, check=False
        )
    except subprocess.TimeoutExpired as exc:
        raise HTTPException(status_code=422, detail="O arquivo demorou demais para ser lido.") from exc
    if result.returncode != 0:
        # Exit code 1: a message of the script for the owner. Anything else is a crash: only in the log.
        lines = result.stderr.strip().splitlines()
        known = result.returncode == 1 and lines and not any(x.startswith("Traceback") for x in lines)
        if not known:
            log.error("%s failed (code %d): %s", script, result.returncode, lines[-1] if lines else "")
        raise HTTPException(status_code=422, detail=lines[-1] if known else "Não foi possível ler o arquivo.")
    try:
        found = Upload.model_validate(json.loads(result.stdout))
    except (ValueError, ValidationError) as exc:
        log.error("%s gave an invalid answer: %s", script, type(exc).__name__)
        raise HTTPException(status_code=422, detail="Não foi possível ler o arquivo.") from exc
    found.id = folder.name
    (folder / "upload.json").write_text(found.model_dump_json(), encoding="utf-8")
    return found


@router.post("/uploads", response_model=Upload, status_code=201, dependencies=write)
async def upload(request: Request) -> Upload:
    """The request body is the file itself, written to disk as it arrives."""
    too_big = HTTPException(status_code=413, detail="O arquivo passa do limite de 200 MB.")
    size = request.headers.get("content-length", "")
    if size.isdecimal() and int(size) > MAX_UPLOAD_BYTES:
        raise too_big
    root = _uploads(request)
    root.mkdir(exist_ok=True)
    await run_in_threadpool(_clean_old, root)
    if shutil.disk_usage(root).free < MIN_FREE_BYTES + MAX_UPLOAD_BYTES:
        raise HTTPException(status_code=507, detail="Não há espaço livre no disco dos livros.")
    folder = root / uuid4().hex
    folder.mkdir()
    try:
        received, total = folder / "received", 0
        with received.open("wb") as f:
            async for chunk in request.stream():
                total += len(chunk)
                if total > MAX_UPLOAD_BYTES:
                    raise too_big
                await run_in_threadpool(f.write, chunk)
        return await run_in_threadpool(_inspect, request.app.state.settings.scripts_dir, folder, received)
    except BaseException:  # also a client that gave up: nothing stays behind
        shutil.rmtree(folder, ignore_errors=True)
        raise


@router.delete("/uploads/{upload_id}", status_code=204, dependencies=write)
def discard(request: Request, upload_id: UploadId) -> None:
    folder = _upload_folder(request, upload_id)
    shutil.rmtree(folder)
    shutil.rmtree(page_cache(upload_id), ignore_errors=True)


@router.get("/uploads/{upload_id}/pages/{page}.png")
def upload_page(request: Request, upload_id: UploadId, page: PageNumber) -> FileResponse:
    """A page of the PDF being added, to check where a chapter starts."""
    source = _source(_upload_folder(request, upload_id))
    if source.suffix != ".pdf":
        raise HTTPException(status_code=404, detail="Not found.")
    return render_pdf_page(source, upload_id, page, f"p{page:04d}-{PAGE_DPI}", ["-r", str(PAGE_DPI)])


def _entries(found: Upload, body: NewBook) -> list[ChapterEntry]:
    entries = []
    for number, c in enumerate(body.chapters, 1):
        if found.kind == "epub":
            if c.item is None:
                raise HTTPException(status_code=422, detail=f"“{c.title}” não está no EPUB.")
            pages: dict[str, int | None] = {"item": c.item}
        else:
            if c.firstPage is None or c.lastPage is None or not c.firstPage <= c.lastPage <= found.pages:
                raise HTTPException(status_code=422, detail=f"Confira as páginas de “{c.title}”.")
            pages = {"firstPage": c.firstPage, "lastPage": c.lastPage}
        entries.append(ChapterEntry(number=number, part=c.part, chapter=str(number), title=c.title, **pages))
    return entries


def _free_slug(root: Path, title: str) -> str:
    base = slugify(title).replace("_", "-")[:56].strip("-")
    for n in range(1, 1000):
        slug = base if n == 1 else f"{base}-{n}"
        if not (root / slug).exists():
            return slug
    raise HTTPException(status_code=409, detail="Já existem livros demais com este título.")


@router.post("/books", response_model=Created, status_code=201, dependencies=write)
def create_book(request: Request, body: NewBook) -> Created:
    folder = _upload_folder(request, body.upload)
    found = Upload.model_validate({**json.loads((folder / "upload.json").read_text("utf-8")), "from": "none"})
    if found.kind == "pdf-scan":
        raise HTTPException(status_code=409, detail="PDF escaneado ainda não pode ser adicionado.")
    entries = _entries(found, body)
    root = storage(request).books_dir
    slug = _free_slug(root, body.title)
    source = _source(folder)
    name = f"{slug}{source.suffix}"
    meta = BookFile(
        title=re.sub(r"\s+", " ", body.title),
        author=body.author,
        kind=found.kind,
        pages=found.pages,
        source=name,
        chapters=entries,
    )
    # The upload folder becomes the book folder.
    (folder / SOURCE_DIR).mkdir(exist_ok=True)
    (folder / TEXT_DIR).mkdir(exist_ok=True)
    (folder / AUDIO_DIR / CHAPTERS_DIR).mkdir(parents=True, exist_ok=True)
    BookFolder(folder, slug).write_book(meta)
    os.replace(source, folder / SOURCE_DIR / name)
    (folder / "upload.json").unlink()
    os.replace(folder, root / slug)
    shutil.rmtree(page_cache(body.upload), ignore_errors=True)
    shutil.rmtree(page_cache(slug), ignore_errors=True)
    log.info("book %s added (%s, %d chapters)", slug, found.kind, len(entries))
    return Created(slug=slug, chapters=len(entries))
