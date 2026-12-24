"""Add a book from the page and delete it (spec 022 T3, 018)."""

import json
import os
import time
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from audiobooks import adding
from audiobooks.config import Settings
from audiobooks.main import create_app

from .makers import make_epub, make_pdf
from .test_extractors import FILLER, page

WRITE = {"X-Audiobooks": "1"}
SCRIPTS = Path(__file__).resolve().parents[2] / "scripts"
PDF = make_pdf(
    [page("Capítulo I"), page(), page("Capítulo II"), page()],
    [("Capítulo I", 1), ("Capítulo II", 3)],
    "Meu Livro",
    "Ana",
)
EPUB = make_epub(
    [("a.xhtml", f"<h1>Um</h1><p>{FILLER}</p>"), ("b.xhtml", f"<h1>Dois</h1><p>{FILLER}</p>")],
    cover=b"\x89PNG\r\n\x1a\n" + b"0" * 20,
)


def start(tmp_path: Path, web_dir: Path, url: str = "") -> tuple[TestClient, Path]:
    books = tmp_path / "books"
    books.mkdir()
    settings = Settings(
        database_url=url, web_dir=web_dir, books_dir=books, samples_dir=tmp_path, scripts_dir=SCRIPTS
    )
    return TestClient(create_app(settings), base_url="http://127.0.0.1:8765"), books


@pytest.fixture
def app(tmp_path: Path, web_dir: Path):
    client, books = start(tmp_path, web_dir)
    with client:
        yield client, books


def send(c: TestClient, data: bytes) -> dict:
    r = c.post("/api/uploads", content=data, headers=WRITE)
    assert r.status_code == 201, r.text
    return r.json()


def new_book(draft: dict, **changes) -> dict:
    keep = ("title", "part", "firstPage", "lastPage", "item")
    chapters = [{k: x[k] for k in keep} for x in draft["chapters"]]
    return {
        "upload": draft["id"],
        "title": draft["title"],
        "author": draft["author"],
        "chapters": chapters,
        **changes,
    }


def test_add_a_pdf(app):
    c, books = app
    draft = send(c, PDF)
    assert (draft["kind"], draft["title"], draft["author"], draft["origin"]) == (
        "pdf-text",
        "Meu Livro",
        "Ana",
        "outline",
    )
    assert c.get("/api/books").json() == []  # not a book yet
    assert c.get(f"/api/uploads/{draft['id']}/pages/3.png").headers["content-type"] == "image/png"
    r = c.post("/api/books", json=new_book(draft), headers=WRITE)
    assert r.status_code == 201 and r.json() == {"slug": "meu-livro", "chapters": 2}
    assert (books / "meu-livro" / "source" / "meu-livro.pdf").read_bytes() == PDF
    assert not any((books / ".uploads").iterdir())
    r = c.post("/api/books/meu-livro/chapters/extract", json={"chapters": [1, 2]}, headers=WRITE)
    assert [x["status"] for x in r.json()] == ["created", "created"]
    text = c.get("/api/books/meu-livro/chapters/2/text").json()
    assert text["text"].startswith(f"Capítulo dois.\n{FILLER}") and text["removed"] == []
    assert c.get("/api/books/meu-livro/chapters").json()[1]["title"] == "Capítulo II"
    assert c.get("/api/books/meu-livro/audio").json() == []
    # The same title again gets another folder.
    assert c.post("/api/books", json=new_book(send(c, PDF)), headers=WRITE).json()["slug"] == "meu-livro-2"


def test_add_an_epub(app):
    c, _ = app
    draft = send(c, EPUB)
    assert draft["kind"] == "epub" and [x["title"] for x in draft["chapters"]] == ["Um", "Dois"]
    assert c.get(f"/api/uploads/{draft['id']}/pages/1.png").status_code == 404
    only_second = new_book(draft, title="Título: o épico!", chapters=[{"title": "Dois", "item": 1}])
    slug = c.post("/api/books", json=only_second, headers=WRITE).json()["slug"]
    assert slug == "titulo-o-epico"
    r = c.post(f"/api/books/{slug}/chapters/extract", json={"chapters": [1]}, headers=WRITE)
    assert r.json()[0]["status"] == "created"
    assert c.get(f"/api/books/{slug}/chapters/1/text").json()["text"] == f"Dois.\n{FILLER}\n"
    cover = c.get(f"/api/books/{slug}/cover.png")
    assert cover.status_code == 200 and cover.headers["content-type"] == "image/png"


def test_only_pdf_and_epub_by_content(app):
    c, books = app
    r = c.post("/api/uploads", content=b"<html>not a book</html>", headers=WRITE)
    assert r.status_code == 415 and "PDF" in r.json()["detail"]
    assert c.post("/api/uploads", content=b"%PDF-1.4 broken", headers=WRITE).status_code == 422
    assert c.post("/api/uploads", content=PDF).status_code == 403  # no write header
    assert not any((books / ".uploads").iterdir())


def test_too_big_is_refused_and_leaves_nothing(app, monkeypatch):
    c, books = app
    monkeypatch.setattr(adding, "MAX_UPLOAD_BYTES", 1000)
    assert c.post("/api/uploads", content=PDF, headers=WRITE).status_code == 413
    # Without a declared size the limit is applied while the file arrives.
    parts = (PDF[i : i + 400] for i in range(0, len(PDF), 400))
    assert c.post("/api/uploads", content=parts, headers=WRITE).status_code == 413
    assert not any((books / ".uploads").iterdir())


def test_bad_books_are_refused(app):
    c, books = app
    draft = send(c, PDF)
    for bad in (
        {"chapters": []},
        {"title": "  "},
        {"chapters": [{"title": "X", "firstPage": 3, "lastPage": 2}]},
        {"chapters": [{"title": "X", "firstPage": 1, "lastPage": 5}]},
        {"chapters": [{"title": "X", "item": 0}]},
        {"upload": "../../etc"},
        {"slug": "x"},
    ):
        assert c.post("/api/books", json=new_book(draft, **bad), headers=WRITE).status_code == 422, bad
    assert c.post("/api/books", json=new_book(draft, upload="0" * 32), headers=WRITE).status_code == 404
    assert c.get("/api/uploads/..%2Fx/pages/1.png").status_code in (404, 422)
    assert c.get("/api/books").json() == []
    assert c.delete(f"/api/uploads/{draft['id']}", headers=WRITE).status_code == 204
    assert not any((books / ".uploads").iterdir())


def test_a_scanned_pdf_waits_for_the_ocr(app):
    c, _ = app
    draft = send(c, make_pdf([[], [], []]))
    assert draft["kind"] == "pdf-scan"
    body = new_book(draft, title="Livro", chapters=[{"title": "Tudo", "firstPage": 1, "lastPage": 3}])
    assert c.post("/api/books", json=body, headers=WRITE).status_code == 409


def test_old_uploads_are_cleaned(app):
    c, books = app
    old = books / ".uploads" / send(c, PDF)["id"]
    recent = books / ".uploads" / send(c, PDF)["id"]
    before = time.time() - 2 * adding.KEEP_SECONDS
    os.utime(old, (before, before))
    send(c, PDF)
    assert not old.exists() and recent.exists()


def test_delete_a_book(tmp_path, web_dir, pg_url):
    client, books = start(tmp_path, web_dir, pg_url)
    with client as c:
        slug = c.post("/api/books", json=new_book(send(c, PDF)), headers=WRITE).json()["slug"]
        c.post(f"/api/books/{slug}/chapters/extract", json={"chapters": [1]}, headers=WRITE)
        c.put(f"/api/books/{slug}/reading", json={"chapter": 2}, headers=WRITE)
        assert c.delete(f"/api/books/{slug}").status_code == 403
        job = c.post("/api/jobs", json={"book": slug, "chapters": [1]}, headers=WRITE).json()
        assert c.delete(f"/api/books/{slug}", headers=WRITE).status_code == 409  # narration waiting
        c.post(f"/api/jobs/{job['id']}/cancel", headers=WRITE)
        assert c.delete(f"/api/books/{slug}", headers=WRITE).status_code == 204
        assert not (books / slug).exists() and not any((books / ".uploads").iterdir())
        assert c.get("/api/books").json() == [] and c.get("/api/jobs").json() == []
        assert c.delete(f"/api/books/{slug}", headers=WRITE).status_code == 404
        # A new book with the same name starts clean.
        c.post("/api/books", json=new_book(send(c, PDF)), headers=WRITE)
        assert c.get(f"/api/books/{slug}/reading").json() is None


def test_book_json_of_before_still_loads(app):
    c, books = app
    book = books / "antigo"
    (book / "source").mkdir(parents=True)
    old = {"number": 1, "part": 1, "chapter": "I", "firstPage": 1, "lastPage": 2}
    meta = {"title": "Antigo", "kind": "pdf-text", "pages": 4, "source": "antigo.pdf", "chapters": [old]}
    (book / "book.json").write_text(json.dumps(meta), encoding="utf-8")
    (book / "source" / "antigo.pdf").write_bytes(PDF)
    r = c.post("/api/books/antigo/chapters/extract", json={"chapters": [1]}, headers=WRITE)
    assert r.json()[0]["status"] == "created"
    text = c.get("/api/books/antigo/chapters/1/text").json()["text"]
    assert text.splitlines()[0] == "Capítulo um."
