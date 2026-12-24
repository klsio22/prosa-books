"""Download a book as an EPUB made from its clean texts (spec 018 D4).

The texts are the ones the narration reads (after the owner's review), so the file has no page
numbers, running headers or footnotes. Built in memory with the standard library, never written to
the book folder. EPUB 3, plus the older contents file (`toc.ncx`) that EPUB 2 readers look for.
"""

import io
import logging
import re
import uuid
import zipfile
from datetime import UTC, datetime
from html import escape as html_escape
from itertools import count, groupby
from pathlib import Path
from typing import NamedTuple

from fastapi import APIRouter, HTTPException, Request, Response

from .books import MAX_TEXT_BYTES, Slug, book_folder, read_book, render_pdf_page
from .naming import epub_download_name
from .storage import BookFile, BookFolder, ChapterEntry
from .titles import int_to_roman, spoken_heading

log = logging.getLogger(__name__)

EPUB_TYPE = "application/epub+zip"
COVER_PIXELS = 1200  # height of the first page of a PDF used as the cover
LABELS = {"contents": "Sumário", "cover": "Capa"}  # book text, in the language of the books

# Characters XML 1.0 does not accept, even escaped (a PDF may leave some in the text).
_NOT_XML = re.compile("[^\t\n\r\u0020-\ud7ff\ue000-\ufffd\U00010000-\U0010ffff]")

STYLE = """body { margin: 0 5%; line-height: 1.5; }
h1 { margin: 3em 0 2em; text-align: center; font-size: 1.4em; }
.part { margin: 3em 0 0; text-align: center; font-size: 1.1em; }
p { margin: 0; text-indent: 1.5em; }
h1 + p { text-indent: 0; }
.cover { margin: 0; text-align: center; }
.cover img { max-width: 100%; max-height: 100%; }
ol { list-style: none; padding-left: 1em; }
"""

router = APIRouter(prefix="/api")


class Section(NamedTuple):
    file: str
    part: int
    title: str
    paragraphs: list[str]


class Cover(NamedTuple):
    data: bytes
    media: str

    @property
    def file(self) -> str:
        return "cover.jpg" if self.media == "image/jpeg" else "cover.png"


def clean(text: str) -> str:
    return html_escape(_NOT_XML.sub("", text))


def part_title(part: int) -> str:
    return f"Parte {int_to_roman(part)}"


def section(entry: ChapterEntry, text: str) -> Section:
    """The chapter with its printed title; the first line said by the narrator is not repeated."""
    title = entry.title.strip() or f"Capítulo {entry.chapter}"
    lines = [line.strip() for line in text.split("\n") if line.strip()]
    if lines and lines[0] in (spoken_heading(entry.part, entry.chapter, entry.title), title):
        lines = lines[1:]
    return Section(f"chapter{entry.number:03d}.xhtml", entry.part, title, lines)


def _page(title: str, body: str) -> str:
    return (
        '<?xml version="1.0" encoding="utf-8"?>\n<!DOCTYPE html>\n'
        '<html xmlns="http://www.w3.org/1999/xhtml" xmlns:epub="http://www.idpf.org/2007/ops"'
        f' lang="pt-BR" xml:lang="pt-BR">\n<head><title>{clean(title)}</title>'
        f'<link rel="stylesheet" type="text/css" href="style.css"/></head>\n'
        f"<body>\n{body}\n</body>\n</html>\n"
    )


def _chapter_page(item: Section, opens_part: bool) -> str:
    part = f'<p class="part">{part_title(item.part)}</p>\n' if opens_part else ""
    text = "\n".join(f"<p>{clean(p)}</p>" for p in item.paragraphs)
    return _page(item.title, f"<section>\n{part}<h1>{clean(item.title)}</h1>\n{text}\n</section>")


def _nav(groups: list[tuple[int, list[Section]]], by_part: bool) -> str:
    def links(items: list[Section]) -> str:
        return "".join(f'<li><a href="{s.file}">{clean(s.title)}</a></li>\n' for s in items)

    rows = "".join(
        f'<li><a href="{items[0].file}">{part_title(part)}</a>\n<ol>\n{links(items)}</ol></li>\n'
        if by_part
        else links(items)
        for part, items in groups
    )
    label = LABELS["contents"]
    return _page(label, f'<nav epub:type="toc" id="toc">\n<h1>{label}</h1>\n<ol>\n{rows}</ol>\n</nav>')


def _ncx(book_id: str, title: str, groups: list[tuple[int, list[Section]]], by_part: bool) -> str:
    ids = count(1)

    def point(label: str, file: str, inside: str = "") -> str:
        return (
            f'<navPoint id="p{next(ids)}"><navLabel><text>{clean(label)}</text></navLabel>'
            f'<content src="{file}"/>{inside}</navPoint>'
        )

    rows = []
    for part, items in groups:
        inner = [point(s.title, s.file) for s in items]
        rows += [point(part_title(part), items[0].file, "\n".join(inner))] if by_part else inner
    return (
        '<?xml version="1.0" encoding="utf-8"?>\n'
        '<ncx xmlns="http://www.daisy.org/z3986/2005/ncx/" version="2005-1" xml:lang="pt-BR">'
        f'<head><meta name="dtb:uid" content="{book_id}"/></head>'
        f"<docTitle><text>{clean(title)}</text></docTitle>\n<navMap>\n"
        + "\n".join(rows)
        + "\n</navMap></ncx>\n"
    )


def _package(book_id: str, meta: BookFile, sections: list[Section], cover: Cover | None) -> str:
    author = f"<dc:creator>{clean(meta.author)}</dc:creator>" if meta.author.strip() else ""
    now = datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")
    manifest = [
        '<item id="nav" href="nav.xhtml" media-type="application/xhtml+xml" properties="nav"/>',
        '<item id="ncx" href="toc.ncx" media-type="application/x-dtbncx+xml"/>',
        '<item id="style" href="style.css" media-type="text/css"/>',
    ]
    spine = []
    old_cover = ""
    if cover:
        manifest.append(
            f'<item id="cover-image" href="{cover.file}" media-type="{cover.media}"'
            ' properties="cover-image"/>'
        )
        manifest.append('<item id="cover" href="cover.xhtml" media-type="application/xhtml+xml"/>')
        spine.append('<itemref idref="cover"/>')
        old_cover = '<meta name="cover" content="cover-image"/>'
    spine.append('<itemref idref="nav"/>')
    for i, s in enumerate(sections, 1):
        manifest.append(f'<item id="c{i}" href="{s.file}" media-type="application/xhtml+xml"/>')
        spine.append(f'<itemref idref="c{i}"/>')
    return (
        '<?xml version="1.0" encoding="utf-8"?>\n'
        '<package xmlns="http://www.idpf.org/2007/opf" version="3.0" unique-identifier="id"'
        ' xml:lang="pt-BR">\n'
        '<metadata xmlns:dc="http://purl.org/dc/elements/1.1/">'
        f'<dc:identifier id="id">{book_id}</dc:identifier><dc:title>{clean(meta.title)}</dc:title>{author}'
        f'<dc:language>pt-BR</dc:language><meta property="dcterms:modified">{now}</meta>'
        f"{old_cover}</metadata>\n"
        "<manifest>\n"
        + "\n".join(manifest)
        + '\n</manifest>\n<spine toc="ncx">\n'
        + "\n".join(spine)
        + "\n</spine>\n</package>\n"
    )


def build_epub(slug: str, meta: BookFile, sections: list[Section], cover: Cover | None) -> bytes:
    # The same book always has the same id, so a reader app replaces it instead of keeping two.
    book_id = uuid.uuid5(uuid.NAMESPACE_URL, f"audiobooks:{slug}").urn
    by_part = len({c.part for c in meta.chapters}) > 1
    groups = [(part, list(items)) for part, items in groupby(sections, key=lambda s: s.part)]
    out = io.BytesIO()
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("mimetype", EPUB_TYPE, zipfile.ZIP_STORED)  # first and not compressed (EPUB rule)
        z.writestr(
            "META-INF/container.xml",
            '<?xml version="1.0" encoding="utf-8"?>\n'
            '<container xmlns="urn:oasis:names:tc:opendocument:xmlns:container" version="1.0"><rootfiles>'
            '<rootfile full-path="OEBPS/content.opf" media-type="application/oebps-package+xml"/>'
            "</rootfiles></container>\n",
        )
        z.writestr("OEBPS/content.opf", _package(book_id, meta, sections, cover))
        z.writestr("OEBPS/nav.xhtml", _nav(groups, by_part))
        z.writestr("OEBPS/toc.ncx", _ncx(book_id, meta.title, groups, by_part))
        z.writestr("OEBPS/style.css", STYLE)
        if cover:
            z.writestr(f"OEBPS/{cover.file}", cover.data, zipfile.ZIP_STORED)
            image = f'<div class="cover"><img src="{cover.file}" alt="{LABELS["cover"]}"/></div>'
            z.writestr("OEBPS/cover.xhtml", _page(LABELS["cover"], image))
        for _, items in groups:
            for i, s in enumerate(items):
                z.writestr(f"OEBPS/{s.file}", _chapter_page(s, by_part and i == 0))
    return out.getvalue()


def _cover(book: BookFolder, meta: BookFile) -> Cover | None:
    """The cover kept with the book, or the first page of the PDF; a book without one still exports."""
    kept = book.cover()
    if kept is not None:
        return Cover(kept[0].read_bytes(), kept[1])
    source = book.source()
    if source is None or meta.kind == "epub":
        return None
    size = ["-scale-to-x", "-1", "-scale-to-y", str(COVER_PIXELS)]
    try:
        page = render_pdf_page(source, book.slug, 1, f"cover-{COVER_PIXELS}", size)
        return Cover(Path(page.path).read_bytes(), "image/png")
    except (HTTPException, OSError):
        log.warning("no cover for the EPUB of %s", book.slug)
        return None


@router.get("/books/{slug}/export.epub")
def export_epub(request: Request, slug: Slug) -> Response:
    """The chapters that have text, in order; the page says which ones stay out."""
    book = book_folder(request, slug)
    meta = read_book(book)
    sections = []
    for entry in meta.chapters:
        path = book.existing(book.text_path(entry.number))
        if path is not None and path.stat().st_size <= MAX_TEXT_BYTES:
            sections.append(section(entry, path.read_text(encoding="utf-8")))
    if not sections:
        raise HTTPException(status_code=409, detail="Nenhum capítulo tem texto ainda.")
    data = build_epub(slug, meta, sections, _cover(book, meta))
    name = epub_download_name(meta.title)  # only a-z, 0-9 and underscores
    return Response(
        data, media_type=EPUB_TYPE, headers={"Content-Disposition": f'attachment; filename="{name}"'}
    )
