"""Join the chapter MP3 files of a book into its whole book file (scripts/juntar_mp3.sh)."""

import subprocess
from pathlib import Path

from .storage import BookFolder

JOIN_TIMEOUT = 1800


def join_full_book(scripts_dir: Path, book: BookFolder, title: str, author: str) -> bool:
    """Rebuild <slug>-full.mp3 from audio/chapters/. With no chapter left, remove it. True on success."""
    chapters = book.chapters_audio_dir
    if not chapters.is_dir() or not any(chapters.glob("chapter*.mp3")):
        book.full_audio.unlink(missing_ok=True)
        return True
    cmd = [
        str(scripts_dir / "juntar_mp3.sh"), str(chapters), str(book.full_audio),
        "-f", "-t", title, "-l", title,
    ]  # fmt: skip
    if author:
        cmd += ["-a", author]
    result = subprocess.run(cmd, capture_output=True, text=True, timeout=JOIN_TIMEOUT, check=False)  # noqa: S603
    return result.returncode == 0
