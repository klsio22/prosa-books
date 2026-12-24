"""Download a book as an EPUB (spec 018 D4)."""

import io
import json
import subprocess
import sys
import zipfile
from pathlib import Path
from xml.etree import ElementTree as ET

import pytest
from fastapi.testclient import TestClient

from audiobooks.titles import int_to_roman, roman_to_int

from .makers import make_pdf
from .test_adding import SCRIPTS, start

PNG = b"\x89PNG\r\n\x1a\n" + b"0" * 20
CHAPTERS = [
    {"number": 1, "part": 1, "chapter": "I", "firstPage": 1, "lastPage": 1},
    {"number": 2, "part": 1, "chapter": "II", "firstPage": 1, "lastPage": 1},
    {"number": 3, "part": 2, "chapter": "I", "title": "A festa & o <baile>", "firstPage": 1, "lastPage": 1},
]
TEXTS = {
    1: "Capítulo um.\nPrimeiro parágrafo do livro.\n\nSegundo, com < e & e \x0c no meio.\n",
    3: "Parte segunda. Capítulo um.\nTerceiro.\n",
}


def add_book(books: Path, chapters: list[dict], texts: dict[int, str], pdf: bytes | None = None) -> Path:
    folder = books / "livro"
    (folder / "text").mkdir(parents=True)
    (folder / "source").mkdir()
    if pdf:
        (folder / "source" / "livro.pdf").write_bytes(pdf)
    meta = {"title": "Ação & Reação", "author": "Ana <A>", "kind": "pdf-text", "source": "livro.pdf"}
    (folder / "book.json").write_text(json.dumps({**meta, "chapters": chapters}), encoding="utf-8")
    for number, text in texts.items():
        (folder / "text" / f"chapter{number:02d}.txt").write_text(text, encoding="utf-8")
    return folder


@pytest.fixture
def app(tmp_path: Path, web_dir: Path):
    client, books = start(tmp_path, web_dir)
    with client:
        yield client, books


def export(c: TestClient) -> zipfile.ZipFile:
    r = c.get("/api/books/livro/export.epub")
    assert r.status_code == 200, r.text
    assert r.headers["content-type"] == "application/epub+zip"
    assert r.headers["content-disposition"] == 'attachment; filename="acao_reacao.epub"'
    return zipfile.ZipFile(io.BytesIO(r.content))


def test_epub_structure(app):
    c, books = app
    (add_book(books, CHAPTERS, TEXTS) / "cover.png").write_bytes(PNG)
    z = export(c)
    first = z.infolist()[0]
    assert (first.filename, first.compress_type, first.extra) == ("mimetype", zipfile.ZIP_STORED, b"")
    names = set(z.namelist())
    for name in names:
        if name.endswith((".xhtml", ".opf", ".ncx", ".xml")):
            ET.fromstring(z.read(name))  # noqa: S314 (made by this app) well formed, escapes included
    opf = ET.fromstring(z.read("OEBPS/content.opf"))  # noqa: S314
    ns = {"o": "http://www.idpf.org/2007/opf"}
    items = {i.get("id"): i.get("href") for i in opf.findall(".//o:item", ns)}
    # Every file is in the manifest, every manifest entry exists, and the spine points at the manifest.
    assert {f"OEBPS/{href}" for href in items.values()} | {
        "mimetype", "META-INF/container.xml", "OEBPS/content.opf",
    } == names  # fmt: skip
    spine = [items[i.get("idref")] for i in opf.findall(".//o:itemref", ns)]
    # Chapter 2 has no text: it stays out.
    assert spine == ["cover.xhtml", "nav.xhtml", "chapter001.xhtml", "chapter003.xhtml"]
    assert z.read("OEBPS/cover.png") == PNG


def test_epub_text_and_contents(app):
    c, books = app
    add_book(books, CHAPTERS, TEXTS)
    z = export(c)
    one = z.read("OEBPS/chapter001.xhtml").decode()
    assert "<h1>Capítulo I</h1>" in one and '<p class="part">Parte I</p>' in one
    assert "Capítulo um." not in one  # said by the narrator, already printed as the title
    assert "<p>Segundo, com &lt; e &amp; e  no meio.</p>" in one
    assert "<h1>A festa &amp; o &lt;baile&gt;</h1>" in z.read("OEBPS/chapter003.xhtml").decode()
    nav = z.read("OEBPS/nav.xhtml").decode()
    assert nav.index("Parte I<") < nav.index("Capítulo I<") < nav.index("Parte II<") < nav.index("A festa")
    # The first line of chapter 3 is not the one the narrator says for this title: it is kept.
    assert "<p>Parte segunda. Capítulo um.</p>" in z.read("OEBPS/chapter003.xhtml").decode()


def test_the_app_reads_its_own_epub(app, tmp_path: Path):
    c, books = app
    pdf = make_pdf([["Capa"]])
    add_book(books, CHAPTERS, TEXTS, pdf)
    out = tmp_path / "x.epub"
    out.write_bytes(c.get("/api/books/livro/export.epub").content)
    listed = subprocess.run(  # noqa: S603
        [sys.executable, "-I", str(SCRIPTS / "epub_text.py"), str(out), "--list"],
        capture_output=True, text=True, check=True,
    )  # fmt: skip
    found = json.loads(listed.stdout)
    assert (found["title"], found["author"]) == ("Ação & Reação", "Ana <A>")
    assert [(x["title"], x["part"]) for x in found["chapters"]] == [
        ("Capítulo I", 1),
        ("A festa & o <baile>", 2),
    ]
    assert zipfile.ZipFile(out).read("OEBPS/cover.png").startswith(b"\x89PNG")  # first page of the PDF


def test_one_part_has_a_flat_contents_and_no_cover_is_fine(app):
    c, books = app
    add_book(books, CHAPTERS[:2], TEXTS)
    z = export(c)
    assert "Parte" not in z.read("OEBPS/nav.xhtml").decode()
    assert "OEBPS/cover.xhtml" not in z.namelist()


def test_nothing_to_export(app):
    c, books = app
    assert c.get("/api/books/livro/export.epub").status_code == 404
    add_book(books, CHAPTERS, {})
    assert c.get("/api/books/livro/export.epub").status_code == 409


def test_int_to_roman():
    assert all(roman_to_int(int_to_roman(n)) == n for n in range(1, 100) if len(int_to_roman(n)) <= 8)
