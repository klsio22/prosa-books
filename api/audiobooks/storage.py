"""Book storage (spec 024): the only module that knows how a book folder is laid out.

Layout of one book, under BOOKS_DIR:
    <slug>/book.json                 title, author, kind, pages, source file name, chapter map
    <slug>/source/<file>             the original PDF or EPUB, never written by the app
    <slug>/text/chapterNN.txt        clean text, one file per chapter
    <slug>/text/backup/              copies made before a text is replaced
    <slug>/audio/chapters/chapterNN.mp3
    <slug>/audio/chapters/chapterNN.timing.json   start and end of each sentence (read along)
    <slug>/audio/<slug>-full.mp3     the whole book
    <slug>/ocr/                      raw OCR text, only for scanned books
    <slug>/text/removed/chapterNN.txt   what the extractor left out (footnotes, links), for the review
    <slug>/cover.jpg or cover.png    cover of an EPUB (a PDF uses its first page)
    .uploads/<id>/                   files being added, before they become a book (adding.py)

Files live on the local disk now (`LocalBookStorage`). Routes and the worker ask this module
for a `BookFolder` and never join folder names themselves, so a remote store (for example S3)
can be added later behind the same `BookStorage` interface.
"""

import json
import os
import re
from pathlib import Path
from typing import Literal, Protocol

from pydantic import BaseModel, ConfigDict, Field

SLUG_PATTERN = r"^[a-z0-9](?:[a-z0-9-]{0,62}[a-z0-9])?$"
AUDIO_FILE_PATTERN = r"^[a-z0-9][a-z0-9-]{0,80}\.mp3$"
SOURCE_FILE_PATTERN = r"^[A-Za-z0-9][A-Za-z0-9._-]{0,120}\.(pdf|epub)$"

BOOK_FILE = "book.json"
SOURCE_DIR = "source"
TEXT_DIR = "text"
BACKUP_DIR = "backup"
AUDIO_DIR = "audio"
CHAPTERS_DIR = "chapters"
OCR_DIR = "ocr"
REMOVED_DIR = "removed"
UPLOADS_DIR = ".uploads"
COVER_FILES = {"cover.jpg": "image/jpeg", "cover.png": "image/png"}

MAX_JSON_BYTES = 1_000_000

# Kokoro pt-BR voices (spec 019) and the speed range the narration accepts.
Voice = Literal["pf_dora", "pm_alex", "pm_santa"]
# Whisper sizes that time the sentences for read along (spec 020): small first, it is enough
# for timing and about four times faster than medium; medium only when small is not downloaded.
WhisperSize = Literal["small", "medium"]
DEFAULT_VOICE: Voice = "pm_santa"
MIN_SPEED = 0.5
MAX_SPEED = 2.0

_CHAPTER_AUDIO = re.compile(r"^chapter(\d{2,3})\.mp3$")


def chapter_text_name(number: int) -> str:
    return f"chapter{number:02d}.txt"


def chapter_audio_name(number: int) -> str:
    return f"chapter{number:02d}.mp3"


def full_audio_name(slug: str) -> str:
    return f"{slug}-full.mp3"


def chapter_number(audio_name: str) -> int | None:
    """'chapter07.mp3' -> 7; None for any other name."""
    match = _CHAPTER_AUDIO.match(audio_name)
    return int(match.group(1)) if match else None


class ChapterEntry(BaseModel):
    model_config = ConfigDict(extra="forbid")
    number: int = Field(ge=1, le=999)
    part: int = Field(ge=1, le=99)
    chapter: str = Field(min_length=1, max_length=20)
    # Printed title. Empty in books made before spec 018: their chapters are named by the numbers.
    title: str = Field(default="", max_length=200)
    # Pages of a PDF, or the entry of the table of contents of an EPUB (scripts/epub_text.py).
    firstPage: int | None = Field(default=None, ge=1)  # noqa: N815 (JSON name shared with the front end)
    lastPage: int | None = Field(default=None, ge=1)  # noqa: N815
    item: int | None = Field(default=None, ge=0)


class BookFile(BaseModel):
    """Contents of book.json."""

    model_config = ConfigDict(extra="forbid")
    version: Literal[1] = 1
    title: str = Field(min_length=1, max_length=300)
    author: str = Field(default="", max_length=300)
    kind: Literal["pdf-text", "pdf-scan", "epub"]
    pages: int = Field(default=0, ge=0)
    source: str = Field(pattern=SOURCE_FILE_PATTERN)
    chapters: list[ChapterEntry] = Field(default_factory=list, max_length=999)
    # Narration choice for this book (spec 019 T2), kept with the book so it travels with the folder.
    voice: Voice = DEFAULT_VOICE
    speed: float = Field(default=1.0, ge=MIN_SPEED, le=MAX_SPEED)


def _inside(root: Path, candidate: Path) -> Path | None:
    """The resolved file when it exists and stays inside root (symlinks out are refused)."""
    resolved = candidate.resolve()
    return resolved if resolved.is_relative_to(root) and resolved.is_file() else None


class BookFolder:
    """One book on the local disk. Every path it returns stays inside the book folder."""

    def __init__(self, root: Path, slug: str) -> None:
        self.slug = slug
        self.root = root

    # Paths (may not exist yet).
    @property
    def book_file(self) -> Path:
        return self.root / BOOK_FILE

    @property
    def text_dir(self) -> Path:
        return self.root / TEXT_DIR

    @property
    def backup_dir(self) -> Path:
        return self.root / TEXT_DIR / BACKUP_DIR

    @property
    def audio_dir(self) -> Path:
        return self.root / AUDIO_DIR

    @property
    def chapters_audio_dir(self) -> Path:
        return self.root / AUDIO_DIR / CHAPTERS_DIR

    @property
    def full_audio(self) -> Path:
        return self.audio_dir / full_audio_name(self.slug)

    def text_path(self, number: int) -> Path:
        return self.text_dir / chapter_text_name(number)

    def removed_path(self, number: int) -> Path:
        return self.text_dir / REMOVED_DIR / chapter_text_name(number)

    def cover(self) -> tuple[Path, str] | None:
        """(file, media type) of the cover kept with the book."""
        for name, media in COVER_FILES.items():
            path = self.existing(self.root / name)
            if path is not None:
                return path, media
        return None

    def audio_path(self, number: int) -> Path:
        return self.chapters_audio_dir / chapter_audio_name(number)

    def old_check_path(self, number: int) -> Path:
        """Report of the dropped Whisper check (spec 020); only removed when the audio goes."""
        return self.chapters_audio_dir / f"chapter{number:02d}.check.json"

    def timing_path(self, number: int) -> Path:
        return self.chapters_audio_dir / f"chapter{number:02d}.timing.json"

    def source_path(self, name: str) -> Path:
        return self.root / SOURCE_DIR / name

    # Checked access.
    def existing(self, path: Path) -> Path | None:
        """The file, if it exists and does not leave the book folder."""
        return _inside(self.root, path)

    def read_book(self) -> BookFile:
        """Parse book.json. Raises ValueError (including pydantic's ValidationError) when invalid."""
        path = self.existing(self.book_file)
        if path is None:
            raise ValueError("book.json missing")
        if path.stat().st_size > MAX_JSON_BYTES:
            raise ValueError("book.json too large")
        return BookFile.model_validate(json.loads(path.read_text(encoding="utf-8")))

    def write_book(self, meta: BookFile) -> None:
        """Replace book.json atomically (a crash leaves the old file, never half of one)."""
        target = self.book_file
        if target.is_symlink():
            raise ValueError("book.json is a symlink")
        tmp = target.with_suffix(".tmp")
        data = meta.model_dump()
        # Only what a chapter has: pages or an entry of an EPUB, and no title in older books.
        data["chapters"] = [{k: v for k, v in c.items() if v not in (None, "")} for c in data["chapters"]]
        tmp.write_text(json.dumps(data, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
        os.replace(tmp, target)

    def source(self) -> Path | None:
        """The source file named in book.json, if it is there."""
        try:
            return self.existing(self.source_path(self.read_book().source))
        except ValueError:
            return None

    def audio_files(self) -> list[tuple[Literal["chapter", "book"], Path]]:
        """Chapter MP3 files, then the whole book file(s), each checked."""
        found: list[tuple[Literal["chapter", "book"], Path]] = []
        for kind, folder in (("chapter", self.chapters_audio_dir), ("book", self.audio_dir)):
            if not folder.is_dir():
                continue
            for path in sorted(folder.glob("*.mp3")):
                if re.fullmatch(AUDIO_FILE_PATTERN, path.name) and self.existing(path):
                    found.append((kind, path))  # type: ignore[arg-type]
        return found

    def find_audio(self, name: str) -> tuple[Literal["chapter", "book"], Path] | None:
        """An audio file by name, in the chapters folder or the book's audio folder."""
        if not re.fullmatch(AUDIO_FILE_PATTERN, name):
            return None
        for kind, folder in (("chapter", self.chapters_audio_dir), ("book", self.audio_dir)):
            safe = self.existing(folder / name)
            if safe is not None:
                return kind, safe  # type: ignore[return-value]
        return None


class BookStorage(Protocol):
    def book(self, slug: str) -> BookFolder | None: ...

    def slugs(self) -> list[str]: ...


class LocalBookStorage:
    """Book folders under one directory on the local disk (the BOOKS_DIR bind mount)."""

    def __init__(self, books_dir: Path) -> None:
        self.books_dir = books_dir

    def _root(self) -> Path:
        return self.books_dir.resolve()

    def book(self, slug: str) -> BookFolder | None:
        """The book folder, or None when the slug is invalid, leaves BOOKS_DIR or has no book.json."""
        if not re.fullmatch(SLUG_PATTERN, slug):
            return None
        root = self._root()
        folder = (root / slug).resolve()
        if folder.parent != root or not (folder / BOOK_FILE).is_file():
            return None
        return BookFolder(folder, slug)

    def slugs(self) -> list[str]:
        root = self._root()
        if not root.is_dir():
            return []
        return sorted(p.name for p in root.iterdir() if p.is_dir() and self.book(p.name) is not None)
