"""Changes to chapter texts: extract from the PDF or EPUB and save after review.

Writes only inside `<book>/text/`; an existing text is copied to `<book>/text/backup/` first
(layout in storage.py, spec 024).
"""

import logging
import os
import subprocess
import sys
import tempfile
from datetime import UTC, datetime
from pathlib import Path
from typing import Annotated, Literal

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, ConfigDict, Field

from .books import ChapterNumber, Slug, book_folder, read_book
from .security import require_write_header
from .storage import MAX_SPEED, MIN_SPEED, BookFolder, ChapterEntry, Voice
from .titles import spoken_heading

log = logging.getLogger(__name__)

MAX_TEXT_CHARS = 2_000_000
EXTRACT_TIMEOUT = 120

router = APIRouter(prefix="/api", dependencies=[Depends(require_write_header)])


class ExtractRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    chapters: list[Annotated[int, Field(ge=1, le=999)]] = Field(min_length=1, max_length=200)
    overwrite: bool = False


class ExtractResult(BaseModel):
    number: int
    status: Literal["created", "replaced", "skipped", "failed"]
    words: int | None = None
    message: str = ""


class SaveRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    text: str = Field(max_length=MAX_TEXT_CHARS)


class SaveResult(BaseModel):
    number: int
    words: int
    backup: bool


def _backup(book: BookFolder, path: Path) -> bool:
    if not path.is_file():
        return False
    backups = book.backup_dir
    backups.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now(UTC).strftime("%Y%m%dT%H%M%S%f")
    (backups / f"{path.stem}-{stamp}.txt").write_bytes(path.read_bytes())
    return True


def _run_extractor(
    request: Request,
    kind: str,
    source: Path,
    entry: ChapterEntry,
    following: ChapterEntry | None,
    out: Path,
    removed: Path,
) -> tuple[int, str]:
    scripts = request.app.state.settings.scripts_dir
    spoken = spoken_heading(entry.part, entry.chapter, entry.title)
    if kind == "epub":
        cmd = [str(scripts / "epub_text.py"), str(source), "--item", str(entry.item)]
        cmd += [
            "--output",
            str(out),
            f"--title={spoken}",
            f"--heading={entry.title}",
            "--removed",
            str(removed),
        ]
    else:
        cmd = [
            str(scripts / "pdf_text.py"),
            str(source),
            "--from",
            str(entry.firstPage),
            "--to",
            str(entry.lastPage),
        ]
        cmd += ["--output", str(out), f"--title={spoken}", "--removed", str(removed), "--overwrite"]
        # Titles from the book may start with a hyphen: always "--option=value".
        if entry.title:
            cmd.append(f"--start-title={entry.title}")
        if following and following.title and following.firstPage == entry.lastPage:
            cmd.append(f"--stop-title={following.title}")
    result = subprocess.run(  # noqa: S603 (fixed script, argument list, no shell)
        [sys.executable, "-I", *cmd], capture_output=True, text=True, timeout=EXTRACT_TIMEOUT, check=False
    )
    # stderr holds short messages from the script (never book text).
    return result.returncode, result.stderr.strip().splitlines()[-1] if result.stderr.strip() else ""


@router.post("/books/{slug}/chapters/extract", response_model=list[ExtractResult])
def extract(request: Request, slug: Slug, body: ExtractRequest) -> list[ExtractResult]:
    book = book_folder(request, slug)
    meta = read_book(book)
    if meta.kind == "pdf-scan":
        raise HTTPException(status_code=409, detail="Scanned PDFs cannot be extracted yet.")
    source = book.source()
    if source is None:
        raise HTTPException(status_code=404, detail="Source file not found.")
    chapters = {c.number: c for c in meta.chapters}
    following = dict(zip((c.number for c in meta.chapters), meta.chapters[1:], strict=False))
    results: list[ExtractResult] = []
    book.text_dir.mkdir(exist_ok=True)
    for number in sorted(set(body.chapters)):
        entry = chapters.get(number)
        if entry is None:
            results.append(ExtractResult(number=number, status="failed", message="Chapter not in the map."))
            continue
        target = book.text_path(number)
        if target.exists() and book.existing(target) is None:
            results.append(ExtractResult(number=number, status="failed", message="Not a regular file."))
            continue
        existed = target.is_file()
        if existed and not body.overwrite:
            results.append(ExtractResult(number=number, status="skipped", message="Text already exists."))
            continue
        # Extract into a temporary file first, so a failure never damages the current text.
        with tempfile.TemporaryDirectory() as tmp:
            out, removed = Path(tmp) / target.name, Path(tmp) / "removed.txt"
            try:
                code, message = _run_extractor(
                    request, meta.kind, source, entry, following.get(number), out, removed
                )
            except (OSError, subprocess.TimeoutExpired, ValueError) as exc:
                code, message = 1, type(exc).__name__
            if code != 0 or not out.is_file():
                log.warning("extract failed for %s chapter %d (code %d)", slug, number, code)
                results.append(
                    ExtractResult(number=number, status="failed", message=message or "Extraction failed.")
                )
                continue
            if existed:
                _backup(book, target)
            text = out.read_text(encoding="utf-8")
            left_out = removed.read_text(encoding="utf-8") if removed.is_file() else ""
        _write_atomic(target, text)
        book.removed_path(number).parent.mkdir(exist_ok=True)
        _write_atomic(book.removed_path(number), left_out)
        results.append(
            ExtractResult(number=number, status="replaced" if existed else "created", words=len(text.split()))
        )
    return results


def _write_atomic(path: Path, text: str) -> None:
    tmp = path.with_suffix(".tmp")
    tmp.write_text(text, encoding="utf-8")
    os.replace(tmp, path)


@router.put("/books/{slug}/chapters/{number}/text", response_model=SaveResult)
def save_text(request: Request, slug: Slug, number: ChapterNumber, body: SaveRequest) -> SaveResult:
    book = book_folder(request, slug)
    if number not in {c.number for c in read_book(book).chapters}:
        raise HTTPException(status_code=404, detail="Not found.")
    target = book.text_path(number)
    if target.exists() and book.existing(target) is None:
        raise HTTPException(status_code=404, detail="Not found.")
    text = body.text.replace("\r\n", "\n")
    if not text.strip():
        raise HTTPException(status_code=400, detail="The text is empty.")
    if not text.endswith("\n"):
        text += "\n"
    book.text_dir.mkdir(exist_ok=True)
    had_backup = _backup(book, target)
    _write_atomic(target, text)
    return SaveResult(number=number, words=len(text.split()), backup=had_backup)


class VoiceChoice(BaseModel):
    model_config = ConfigDict(extra="forbid")
    voice: Voice
    speed: float = Field(ge=MIN_SPEED, le=MAX_SPEED)


@router.put("/books/{slug}/voice", response_model=VoiceChoice)
def save_voice(request: Request, slug: Slug, body: VoiceChoice) -> VoiceChoice:
    """Keep the voice and speed of this book in its book.json (spec 019 T2)."""
    book = book_folder(request, slug)
    meta = read_book(book)
    try:
        book.write_book(meta.model_copy(update={"voice": body.voice, "speed": round(body.speed, 2)}))
    except (OSError, ValueError) as exc:
        log.warning("could not save the voice of %s: %s", slug, type(exc).__name__)
        raise HTTPException(status_code=500, detail="Could not save.") from exc
    return VoiceChoice(voice=body.voice, speed=round(body.speed, 2))
