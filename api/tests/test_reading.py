"""The last chapter opened in the reader (spec 027)."""

from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from audiobooks.config import Settings
from audiobooks.main import create_app

from .test_reviews import WRITE, make_book

URL = "/api/books/livro-teste/reading"


@pytest.fixture
def client(tmp_path: Path, web_dir: Path, pg_url: str):
    make_book(tmp_path / "books")
    settings = Settings(
        database_url=pg_url, web_dir=web_dir, books_dir=tmp_path / "books", samples_dir=tmp_path
    )
    with TestClient(create_app(settings), base_url="http://127.0.0.1:8765") as c:
        yield c


def test_saves_and_returns_the_last_chapter(client):
    assert client.get(URL).json() is None
    r = client.put(URL, json={"chapter": 2}, headers=WRITE)
    assert r.status_code == 200 and (r.json()["chapter"], r.json()["paragraph"]) == (2, 0)
    first = r.json()["updatedAt"]
    assert client.get(URL).json()["chapter"] == 2
    client.put(URL, json={"chapter": 1, "paragraph": 37}, headers=WRITE)
    again = client.get(URL).json()
    assert (again["chapter"], again["paragraph"]) == (1, 37) and again["updatedAt"] >= first


def test_rejects_bad_input(client):
    assert client.put(URL, json={"chapter": 2}).status_code == 403  # no write header
    assert client.put(URL, json={"chapter": 9}, headers=WRITE).status_code == 404  # not in the book
    assert client.put(URL, json={"chapter": 0}, headers=WRITE).status_code == 422
    assert client.put(URL, json={"chapter": 1, "paragraph": -1}, headers=WRITE).status_code == 422
    assert client.put(URL, json={"chapter": 1, "paragraph": 100_001}, headers=WRITE).status_code == 422
    assert client.put(URL, json={"chapter": 1, "x": 1}, headers=WRITE).status_code == 422
    assert client.get("/api/books/nao-existe/reading").status_code == 404
    assert client.get("/api/books/..%2Fetc/reading").status_code in (404, 422)
