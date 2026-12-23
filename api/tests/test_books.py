import json
import shutil
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from audiobooks.config import Settings
from audiobooks.main import create_app

HAS_TOOLS = shutil.which("ffprobe") is not None and shutil.which("pdftoppm") is not None


def write_book(books: Path) -> Path:
    book = books / "livro-teste"
    (book / "text").mkdir(parents=True)
    (book / "audio" / "chapters").mkdir(parents=True)
    chapters = [
        {"number": 1, "part": 1, "chapter": "I", "firstPage": 3, "lastPage": 10},
        {"number": 2, "part": 1, "chapter": "II", "firstPage": 11, "lastPage": 20},
        {"number": 3, "part": 2, "chapter": "I", "firstPage": 21, "lastPage": 30},
    ]
    meta = {
        "version": 1,
        "title": "Livro de teste",
        "author": "Autora",
        "source": "livro-teste.pdf",
        "kind": "pdf-text",
        "pages": 30,
        "chapters": chapters,
    }
    (book / "book.json").write_text(json.dumps(meta), encoding="utf-8")
    (book / "text" / "chapter01.txt").write_text("Uma frase de teste com sete palavras.\n", encoding="utf-8")
    (book / "audio" / "chapters" / "chapter01.mp3").write_bytes(b"ID3" + bytes(100))
    return book


@pytest.fixture
def books_client(tmp_path: Path, web_dir: Path):
    books = tmp_path / "books"
    write_book(books)
    (books / "sem-dados").mkdir()  # folder without book.json: ignored
    (books / "Nome_Invalido").mkdir()
    app = create_app(Settings(database_url="", web_dir=web_dir, books_dir=books, samples_dir=tmp_path / "s"))
    with TestClient(app, base_url="http://127.0.0.1:8765") as c:
        yield c, books


def test_list_books(books_client):
    c, _ = books_client
    r = c.get("/api/books")
    assert r.status_code == 200
    [book] = r.json()
    assert book["slug"] == "livro-teste"
    assert book["title"] == "Livro de teste"
    assert book["chapters"] == 3
    assert book["chaptersWithText"] == 1
    assert book["words"] == 7


def test_chapters_with_real_status(books_client):
    c, _ = books_client
    chapters = c.get("/api/books/livro-teste/chapters").json()
    assert [ch["number"] for ch in chapters] == [1, 2, 3]
    assert chapters[0]["hasText"] is True and chapters[0]["words"] == 7
    assert chapters[0]["audioUrl"] == "/api/books/livro-teste/audio/chapter01.mp3"
    assert chapters[0]["downloadName"] == "livro_de_teste_capitulo_01.mp3"
    assert (
        chapters[1]["hasText"] is False and chapters[1]["words"] is None and chapters[1]["audioUrl"] is None
    )
    assert chapters[2]["part"] == 2


def test_chapter_text(books_client):
    c, _ = books_client
    r = c.get("/api/books/livro-teste/chapters/1/text")
    assert r.status_code == 200
    assert r.json() == {"number": 1, "text": "Uma frase de teste com sete palavras.\n", "removed": []}
    assert c.get("/api/books/livro-teste/chapters/2/text").status_code == 404
    assert c.get("/api/books/livro-teste/chapters/0/text").status_code == 422


def test_unknown_and_invalid_books(books_client):
    c, _ = books_client
    assert c.get("/api/books/sem-dados").status_code == 404
    assert c.get("/api/books/nada").status_code == 404
    assert c.get("/api/books/Nome_Invalido").status_code == 422


def test_invalid_book_data_gives_safe_error(books_client):
    c, books = books_client
    path = books / "livro-teste" / "book.json"
    meta = json.loads(path.read_text(encoding="utf-8"))
    meta["chapters"] = [{"number": "x"}]
    path.write_text(json.dumps(meta), encoding="utf-8")
    r = c.get("/api/books/livro-teste/chapters")
    assert r.status_code == 500
    assert r.json() == {"detail": "Book data is invalid."}


def test_text_symlink_outside_book_is_refused(books_client, tmp_path):
    c, books = books_client
    secret = tmp_path / "secret.txt"
    secret.write_text("do not serve", encoding="utf-8")
    (books / "livro-teste" / "text" / "chapter02.txt").symlink_to(secret)
    assert c.get("/api/books/livro-teste/chapters/2/text").status_code == 404


def test_page_out_of_range_or_missing_pdf(books_client):
    c, _ = books_client
    assert c.get("/api/books/livro-teste/pages/31.png").status_code == 404
    assert c.get("/api/books/livro-teste/pages/0.png").status_code == 422
    # The test book has no PDF file.
    assert c.get("/api/books/livro-teste/pages/3.png").status_code == 404
    assert c.get("/api/books/livro-teste/cover.png").status_code == 404


@pytest.mark.skipif(not HAS_TOOLS, reason="needs ffprobe and pdftoppm (present in the image)")
def test_page_image_rendered_from_pdf(books_client, tmp_path):
    c, books = books_client
    pdf = books / "livro-teste" / "source" / "livro-teste.pdf"
    pdf.parent.mkdir()
    # Minimal one page PDF written by hand (no book material in tests).
    pdf.write_bytes(
        b"%PDF-1.1\n1 0 obj<</Type/Catalog/Pages 2 0 R>>endobj "
        b"2 0 obj<</Type/Pages/Kids[3 0 R]/Count 1>>endobj "
        b"3 0 obj<</Type/Page/Parent 2 0 R/MediaBox[0 0 200 200]>>endobj\ntrailer<</Root 1 0 R>>\n%%EOF"
    )
    r = c.get("/api/books/livro-teste/pages/1.png")
    assert r.status_code == 200
    assert r.content.startswith(b"\x89PNG")
    cover = c.get("/api/books/livro-teste/cover.png")
    assert cover.status_code == 200
    assert cover.content.startswith(b"\x89PNG")
    # PNG header: height at bytes 20 to 24.
    assert int.from_bytes(cover.content[20:24], "big") == 480
