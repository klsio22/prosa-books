"""Download names for audio files: book title and chapter number, lowercase, no accents, underscores.

Examples: "O Idiota", chapter 1 -> "o_idiota_capitulo_01.mp3"; full book -> "o_idiota_completo.mp3".
The files on disk have English names (chapter01.mp3, <slug>-full.mp3, spec 024); the names offered
to the browser stay in Portuguese for the listener (spec 024 D6).
"""

import re
import unicodedata

_CHAPTER_FILE = re.compile(r"^chapter(\d{1,3})\.mp3$")


def slugify(text: str) -> str:
    """'Crime e Castigo: Edição' -> 'crime_e_castigo_edicao'."""
    plain = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode("ascii")
    words = re.findall(r"[a-z0-9]+", plain.lower())
    return "_".join(words) or "audiolivro"


def chapter_download_name(title: str, number: int) -> str:
    return f"{slugify(title)}_capitulo_{number:02d}.mp3"


def book_download_name(title: str) -> str:
    return f"{slugify(title)}_completo.mp3"


def epub_download_name(title: str) -> str:
    return f"{slugify(title)}.epub"


def download_name(title: str, file_name: str, kind: str) -> str:
    """Name for a file found in the book's audio folders."""
    if kind == "book":
        return book_download_name(title)
    match = _CHAPTER_FILE.match(file_name)
    if match:
        return chapter_download_name(title, int(match.group(1)))
    return f"{slugify(title)}_{slugify(file_name.removesuffix('.mp3'))}.mp3"
