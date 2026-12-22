"""Read only access to finished audio: chapter and book MP3 files, and voice samples.

Book folders follow the current layout (`<slug>/audio/capitulos/*.mp3` and `<slug>/audio/*.mp3`);
the English names come with the rename (spec 013 D5).
"""

import re
from pathlib import Path
from typing import Annotated, Literal

from fastapi import APIRouter, HTTPException, Request
from fastapi import Path as PathParam
from fastapi.responses import FileResponse
from pydantic import BaseModel

SLUG_PATTERN = r"^[a-z0-9](?:[a-z0-9-]{0,62}[a-z0-9])?$"
FILE_PATTERN = r"^[a-z0-9][a-z0-9-]{0,80}\.mp3$"
CHAPTERS_DIR = "capitulos"  # becomes "chapters" with the rename

Slug = Annotated[str, PathParam(pattern=SLUG_PATTERN)]
FileName = Annotated[str, PathParam(pattern=FILE_PATTERN)]
Voice = Literal["pf_dora", "pm_alex", "pm_santa"]


class AudioFile(BaseModel):
    name: str
    kind: Literal["chapter", "book"]
    size: int
    url: str


router = APIRouter(prefix="/api")


def _inside(root: Path, candidate: Path) -> Path | None:
    """Resolve symlinks and refuse anything outside root."""
    resolved = candidate.resolve()
    return resolved if resolved.is_relative_to(root) and resolved.is_file() else None


def _book_audio_dir(request: Request, slug: str) -> tuple[Path, Path]:
    root = request.app.state.settings.books_dir.resolve()
    audio = (root / slug / "audio").resolve()
    if not audio.is_relative_to(root) or not audio.is_dir():
        raise HTTPException(status_code=404, detail="Not found.")
    return root, audio


@router.get("/books/{slug}/audio", response_model=list[AudioFile])
def list_audio(request: Request, slug: Slug) -> list[AudioFile]:
    root, audio = _book_audio_dir(request, slug)
    found: list[AudioFile] = []
    for kind, folder in (("chapter", audio / CHAPTERS_DIR), ("book", audio)):
        if not folder.is_dir():
            continue
        for path in sorted(folder.glob("*.mp3")):
            safe = _inside(root, path)
            if safe is None or not re.fullmatch(FILE_PATTERN, path.name):
                continue
            found.append(
                AudioFile(
                    name=path.name,
                    kind=kind,  # type: ignore[arg-type]
                    size=safe.stat().st_size,
                    url=f"/api/books/{slug}/audio/{path.name}",
                )
            )
    return found


@router.get("/books/{slug}/audio/{name}")
def get_audio(request: Request, slug: Slug, name: FileName) -> FileResponse:
    root, audio = _book_audio_dir(request, slug)
    for folder in (audio / CHAPTERS_DIR, audio):
        safe = _inside(root, folder / name)
        if safe is not None:
            # FileResponse answers Range requests (206), so the player can seek.
            return FileResponse(safe, media_type="audio/mpeg", filename=name)
    raise HTTPException(status_code=404, detail="Not found.")


@router.get("/voices/{voice}/sample")
def voice_sample(request: Request, voice: Voice) -> FileResponse:
    root = request.app.state.settings.samples_dir.resolve()
    safe = _inside(root, root / f"{voice}.wav")
    if safe is None:
        raise HTTPException(status_code=404, detail="Sample not generated yet.")
    return FileResponse(safe, media_type="audio/wav")
