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
    (book / "audio" / "chapters").mkdir(parents=True)
    (book / "book.json").write_text(json.dumps({"title": "Livro", "source": "x.pdf", "kind": "pdf-text"}))
    (book / "audio" / "chapters" / "chapter01.mp3").write_bytes(b"ID3")
    (book / "audio" / "livro-teste-full.mp3").write_bytes(b"ID3")
    settings = Settings(
        database_url=pg_url, web_dir=web_dir, books_dir=tmp_path / "books", samples_dir=tmp_path
    )
    with TestClient(create_app(settings), base_url="http://127.0.0.1:8765") as c:
        yield c


def test_save_list_and_update(client):
    r = client.put(
        f"{BASE}/chapter01.mp3", json={"positionSeconds": 750.44, "durationSeconds": 1362.1}, headers=WRITE
    )
    assert r.status_code == 200
    assert r.json()["positionSeconds"] == 750.4
    client.put(f"{BASE}/livro-teste-full.mp3", json={"positionSeconds": 10}, headers=WRITE)
    client.put(
        f"{BASE}/chapter01.mp3", json={"positionSeconds": 800, "durationSeconds": 1362.1}, headers=WRITE
    )
    rows = client.get(BASE).json()
    newest_first = ["chapter01.mp3", "livro-teste-full.mp3"]  # gitleaks:allow (file names, not secrets)
    assert [r["file"] for r in rows] == newest_first
    assert rows[0]["positionSeconds"] == 800


def test_near_the_end_clears_the_position(client):
    client.put(
        f"{BASE}/chapter01.mp3", json={"positionSeconds": 100, "durationSeconds": 1362.1}, headers=WRITE
    )
    r = client.put(
        f"{BASE}/chapter01.mp3", json={"positionSeconds": 1360, "durationSeconds": 1362.1}, headers=WRITE
    )
    assert r.status_code == 200 and r.json() is None
    assert client.get(BASE).json() == []


def test_delete(client):
    client.put(f"{BASE}/chapter01.mp3", json={"positionSeconds": 100}, headers=WRITE)
    assert client.delete(f"{BASE}/chapter01.mp3", headers=WRITE).status_code == 204
    assert client.get(BASE).json() == []


@pytest.mark.parametrize(
    ("path", "body", "code"),
    [
        (f"{BASE}/chapter09.mp3", {"positionSeconds": 1}, 404),
        (f"{BASE}/notes.txt", {"positionSeconds": 1}, 422),
        ("/api/books/../positions/chapter01.mp3", {"positionSeconds": 1}, (404, 405)),
        (f"{BASE}/chapter01.mp3", {"positionSeconds": -1}, 422),
        (f"{BASE}/chapter01.mp3", {"positionSeconds": 2000, "durationSeconds": 100}, 422),
        (f"{BASE}/chapter01.mp3", {"positionSeconds": 1, "extra": 1}, 422),
    ],
)
def test_bad_input(client, path, body, code):
    expected = code if isinstance(code, tuple) else (code,)
    assert client.put(path, json=body, headers=WRITE).status_code in expected


def test_writes_need_the_header(client):
    assert client.put(f"{BASE}/chapter01.mp3", json={"positionSeconds": 1}).status_code == 403
    assert client.delete(f"{BASE}/chapter01.mp3").status_code == 403


def test_migration_renames_saved_positions(pg_url):
    from alembic import command
    from alembic.config import Config
    from sqlalchemy import text

    from audiobooks.database import MIGRATIONS, engine_for

    engine = engine_for(pg_url)
    config = Config()
    config.set_main_option("script_location", str(MIGRATIONS))

    def run(step, target):
        with engine.begin() as conn:
            config.attributes["connection"] = conn
            step(config, target)

    def names():
        with engine.begin() as conn:
            return sorted(conn.execute(text("SELECT book_slug, file_name FROM playback_positions")).all())

    run(command.upgrade, "0002_playback_positions")
    with engine.begin() as conn:
        conn.execute(
            text(
                "INSERT INTO playback_positions (book_slug, file_name, position_seconds) VALUES "
                "('o-idiota', 'capitulo01.mp3', 750), ('o-idiota', 'capitulo12.mp3', 5), "
                "('o-idiota', 'o-idiota-completo.mp3', 60), "
                "('outro', 'capitulo01.mp3', 1), ('outro', 'chapter01.mp3', 2)"
            )
        )
    run(command.upgrade, "head")
    assert names() == [
        ("o-idiota", "chapter01.mp3"),
        ("o-idiota", "chapter12.mp3"),
        ("o-idiota", "o-idiota-full.mp3"),
        ("outro", "chapter01.mp3"),
    ]
    with engine.begin() as conn:
        kept = conn.execute(
            text("SELECT position_seconds FROM playback_positions WHERE book_slug = 'outro'")
        ).scalar_one()
    assert kept == 2  # the row that already had the new name wins
    run(command.downgrade, "0002_playback_positions")
    assert ("o-idiota", "capitulo01.mp3") in names()
    assert ("o-idiota", "o-idiota-completo.mp3") in names()
    engine.dispose()
