"""Mark a chapter text as reviewed (spec 026)."""

import json
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from audiobooks.config import Settings
from audiobooks.main import create_app

WRITE = {"X-Audiobooks": "1"}
BASE = "/api/books/livro-teste/chapters"


def make_book(books: Path) -> Path:
    book = books / "livro-teste"
    (book / "text").mkdir(parents=True)
    chapters = [
        {"number": n, "part": 1, "chapter": r, "firstPage": n, "lastPage": n}
        for n, r in ((1, "I"), (2, "II"))
    ]
    meta = {"title": "Livro", "source": "x.pdf", "kind": "pdf-text", "chapters": chapters}
    (book / "book.json").write_text(json.dumps(meta), encoding="utf-8")
    (book / "text" / "chapter01.txt").write_text("Capítulo um.\n", encoding="utf-8")
    return book


@pytest.fixture
def setup(tmp_path: Path, web_dir: Path, pg_url: str):
    book = make_book(tmp_path / "books")
    settings = Settings(
        database_url=pg_url, web_dir=web_dir, books_dir=tmp_path / "books", samples_dir=tmp_path
    )
    with TestClient(create_app(settings), base_url="http://127.0.0.1:8765") as c:
        yield c, book


def states(c: TestClient) -> dict[int, str]:
    return {ch["number"]: ch["review"] for ch in c.get(f"{BASE}").json()}


def test_mark_change_and_unmark(setup):
    c, book = setup
    assert states(c) == {1: "none", 2: "none"}
    r = c.put(f"{BASE}/1/review", headers=WRITE)
    assert r.status_code == 200
    assert r.json() == {"number": 1, "review": "reviewed"}
    assert states(c)[1] == "reviewed"
    assert c.get("/api/books/livro-teste").json()["chaptersReviewed"] == 1
    # The text changes after the review (an edit saved from the page).
    assert c.put(f"{BASE}/1/text", json={"text": "Capítulo um, corrigido."}, headers=WRITE).status_code == 200
    assert states(c)[1] == "changed"
    assert c.get("/api/books/livro-teste").json()["chaptersReviewed"] == 0
    # Marking again brings it back; unmarking removes it.
    c.put(f"{BASE}/1/review", headers=WRITE)
    assert states(c)[1] == "reviewed"
    assert c.delete(f"{BASE}/1/review", headers=WRITE).status_code == 204
    assert states(c)[1] == "none"


def test_deleted_text_hides_the_review(setup):
    c, book = setup
    c.put(f"{BASE}/1/review", headers=WRITE)
    (book / "text" / "chapter01.txt").unlink()
    assert states(c)[1] == "none"


@pytest.mark.parametrize(
    ("path", "status"),
    [
        (f"{BASE}/2/review", 404),
        (f"{BASE}/9/review", 404),
        (f"{BASE}/0/review", 422),
        ("/api/books/x/chapters/1/review", 404),
    ],
)
def test_refused(setup, path, status):
    c, _ = setup
    assert c.put(path, headers=WRITE).status_code == status


def test_needs_the_write_header(setup):
    c, _ = setup
    assert c.put(f"{BASE}/1/review").status_code == 403
    assert c.delete(f"{BASE}/1/review").status_code == 403


def test_without_database(tmp_path: Path, web_dir: Path):
    make_book(tmp_path / "books")
    settings = Settings(database_url="", web_dir=web_dir, books_dir=tmp_path / "books", samples_dir=tmp_path)
    with TestClient(create_app(settings), base_url="http://127.0.0.1:8765") as c:
        assert states(c) == {1: "none", 2: "none"}
        assert c.put(f"{BASE}/1/review", headers=WRITE).status_code == 503
