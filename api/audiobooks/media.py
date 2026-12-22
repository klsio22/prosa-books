"""Read only access to finished audio: chapter and book MP3 files, and voice samples.

Where the files are inside a book folder is decided by storage.py (spec 024).
"""

from pathlib import Path
from typing import Annotated, Literal

from fastapi import APIRouter, HTTPException, Request
from fastapi import Path as PathParam
from fastapi.responses import FileResponse
from pydantic import BaseModel

from .naming import download_name, slugify
from .storage import AUDIO_FILE_PATTERN, SLUG_PATTERN, BookFolder, LocalBookStorage

FILE_PATTERN = AUDIO_FILE_PATTERN

Slug = Annotated[str, PathParam(pattern=SLUG_PATTERN)]
FileName = Annotated[str, PathParam(pattern=FILE_PATTERN)]
Voice = Literal["pf_dora", "pm_alex", "pm_santa"]


class AudioFile(BaseModel):
    name: str
    kind: Literal["chapter", "book"]
    size: int
    url: str
    downloadName: str  # noqa: N815 (JSON field name shared with the front end)


router = APIRouter(prefix="/api")


def _inside(root: Path, candidate: Path) -> Path | None:
    """Resolve symlinks and refuse anything outside root."""
    resolved = candidate.resolve()
    return resolved if resolved.is_relative_to(root) and resolved.is_file() else None


def _title(book: BookFolder) -> str:
    """Book title from book.json, or the folder name when it cannot be read."""
    try:
        return book.read_book().title
    except (OSError, ValueError):
        return slugify(book.slug)


def audio_book(request: Request, slug: str) -> BookFolder:
    """The book, when it has an audio folder (404 otherwise)."""
    book = LocalBookStorage(request.app.state.settings.books_dir).book(slug)
    if book is None or not book.audio_dir.is_dir():
        raise HTTPException(status_code=404, detail="Not found.")
    return book


@router.get("/books/{slug}/audio", response_model=list[AudioFile])
def list_audio(request: Request, slug: Slug) -> list[AudioFile]:
    book = audio_book(request, slug)
    title = _title(book)
    return [
        AudioFile(
            name=path.name,
            kind=kind,
            size=path.stat().st_size,
            url=f"/api/books/{slug}/audio/{path.name}",
            downloadName=download_name(title, path.name, kind),
        )
        for kind, path in book.audio_files()
    ]


@router.get("/books/{slug}/audio/{name}")
def get_audio(request: Request, slug: Slug, name: FileName) -> FileResponse:
    book = audio_book(request, slug)
    found = book.find_audio(name)
    if found is None:
        raise HTTPException(status_code=404, detail="Not found.")
    kind, path = found
    # FileResponse answers Range requests (206), so the player can seek.
    # Inline, so the player can stream it; the name is used when the browser saves it.
    return FileResponse(
        path,
        media_type="audio/mpeg",
        filename=download_name(_title(book), name, kind),
        content_disposition_type="inline",
    )


@router.get("/voices/{voice}/sample")
def voice_sample(request: Request, voice: Voice) -> FileResponse:
    root = request.app.state.settings.samples_dir.resolve()
    safe = _inside(root, root / f"{voice}.wav")
    if safe is None:
        raise HTTPException(status_code=404, detail="Sample not generated yet.")
    return FileResponse(safe, media_type="audio/wav")
