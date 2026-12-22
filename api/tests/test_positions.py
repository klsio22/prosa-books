import json
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from audiobooks.config import Settings
from audiobooks.main import create_app

WRITE = {"X-Audiobooks": "1"}
BASE = "/api/books/livro-teste/positions"


@pytest.fixture
def client(tmp_path: Path, web_dir: Path, pg_url: str):
    book = tmp_path / "books" / "livro-teste"
    (book / "audio" / "capitulos").mkdir(parents=True)
    (book / "livro.json").write_text(json.dumps({"title": "Livro", "source": "x.pdf", "kind": "pdf-text"}))
    (book / "audio" / "capitulos" / "capitulo01.mp3").write_bytes(b"ID3")
    (book / "audio" / "livro-teste-completo.mp3").write_bytes(b"ID3")
    settings = Settings(
        database_url=pg_url, web_dir=web_dir, books_dir=tmp_path / "books", samples_dir=tmp_path
    )
    with TestClient(create_app(settings), base_url="http://127.0.0.1:8765") as c:
        yield c


def test_save_list_and_update(client):
    r = client.put(
        f"{BASE}/capitulo01.mp3", json={"positionSeconds": 750.44, "durationSeconds": 1362.1}, headers=WRITE
    )
    assert r.status_code == 200
    assert r.json()["positionSeconds"] == 750.4
    client.put(f"{BASE}/livro-teste-completo.mp3", json={"positionSeconds": 10}, headers=WRITE)
    client.put(
        f"{BASE}/capitulo01.mp3", json={"positionSeconds": 800, "durationSeconds": 1362.1}, headers=WRITE
    )
    rows = client.get(BASE).json()
    newest_first = ["capitulo01.mp3", "livro-teste-completo.mp3"]  # gitleaks:allow (file names, not secrets)
    assert [r["file"] for r in rows] == newest_first
    assert rows[0]["positionSeconds"] == 800


def test_near_the_end_clears_the_position(client):
    client.put(
        f"{BASE}/capitulo01.mp3", json={"positionSeconds": 100, "durationSeconds": 1362.1}, headers=WRITE
    )
    r = client.put(
        f"{BASE}/capitulo01.mp3", json={"positionSeconds": 1360, "durationSeconds": 1362.1}, headers=WRITE
    )
    assert r.status_code == 200 and r.json() is None
    assert client.get(BASE).json() == []


def test_delete(client):
    client.put(f"{BASE}/capitulo01.mp3", json={"positionSeconds": 100}, headers=WRITE)
    assert client.delete(f"{BASE}/capitulo01.mp3", headers=WRITE).status_code == 204
    assert client.get(BASE).json() == []


@pytest.mark.parametrize(
    ("path", "body", "code"),
    [
        (f"{BASE}/capitulo09.mp3", {"positionSeconds": 1}, 404),
        (f"{BASE}/notes.txt", {"positionSeconds": 1}, 422),
        ("/api/books/../positions/capitulo01.mp3", {"positionSeconds": 1}, (404, 405)),
        (f"{BASE}/capitulo01.mp3", {"positionSeconds": -1}, 422),
        (f"{BASE}/capitulo01.mp3", {"positionSeconds": 2000, "durationSeconds": 100}, 422),
        (f"{BASE}/capitulo01.mp3", {"positionSeconds": 1, "extra": 1}, 422),
    ],
)
def test_bad_input(client, path, body, code):
    expected = code if isinstance(code, tuple) else (code,)
    assert client.put(path, json=body, headers=WRITE).status_code in expected


def test_writes_need_the_header(client):
    assert client.put(f"{BASE}/capitulo01.mp3", json={"positionSeconds": 1}).status_code == 403
    assert client.delete(f"{BASE}/capitulo01.mp3").status_code == 403
