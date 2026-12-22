"""Delete a chapter's audio or text (spec 025)."""

import json
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import text

from audiobooks.config import Settings
from audiobooks.database import engine_for
from audiobooks.main import create_app

WRITE = {"X-Audiobooks": "1"}
BASE = "/api/books/livro-teste/chapters"
# Fake join: writes the names of the chapter files it found, so the test can see what was joined.
FAKE_JOIN = '#!/bin/sh\nls "$1" | tr "\\n" " " > "$2"\n'


@pytest.fixture
def setup(tmp_path: Path, web_dir: Path, pg_url: str):
    book = tmp_path / "books" / "livro-teste"
    (book / "text").mkdir(parents=True)
    (book / "audio" / "chapters").mkdir(parents=True)
    chapters = [
        {"number": n, "part": 1, "chapter": r, "firstPage": n, "lastPage": n}
        for n, r in ((1, "I"), (2, "II"), (3, "III"))
    ]
    meta = {"title": "Livro", "source": "x.pdf", "kind": "pdf-text", "chapters": chapters}
    (book / "book.json").write_text(json.dumps(meta), encoding="utf-8")
    for n in (1, 2):
        (book / "text" / f"chapter0{n}.txt").write_text(f"Capítulo {n}.\n", encoding="utf-8")
        (book / "audio" / "chapters" / f"chapter0{n}.mp3").write_bytes(b"ID3")
    (book / "audio" / "livro-teste-full.mp3").write_bytes(b"ID3 old")
    scripts = tmp_path / "scripts"
    scripts.mkdir()
    join = scripts / "juntar_mp3.sh"
    join.write_text(FAKE_JOIN, encoding="utf-8")
    join.chmod(0o755)
    settings = Settings(
        database_url=pg_url, web_dir=web_dir, books_dir=tmp_path / "books", samples_dir=tmp_path,
        scripts_dir=scripts,
    )  # fmt: skip
    with TestClient(create_app(settings), base_url="http://127.0.0.1:8765") as c:
        yield c, book, pg_url


def _sql(url: str, statement: str) -> list:
    engine = engine_for(url)
    with engine.begin() as conn:
        result = conn.execute(text(statement))
        rows = result.all() if result.returns_rows else []
    engine.dispose()
    return rows


def test_delete_audio_rebuilds_the_book_and_clears_positions(setup):
    c, book, url = setup
    for name in ("chapter02.mp3", "livro-teste-full.mp3", "chapter01.mp3"):
        r = c.put(f"/api/books/livro-teste/positions/{name}", json={"positionSeconds": 5}, headers=WRITE)
        assert r.status_code == 200
    assert c.delete(f"{BASE}/2/audio", headers=WRITE).status_code == 204
    assert not (book / "audio" / "chapters" / "chapter02.mp3").exists()
    assert (book / "audio" / "livro-teste-full.mp3").read_text().split() == ["chapter01.mp3"]
    left = _sql(url, "SELECT file_name FROM playback_positions")
    assert [r[0] for r in left] == ["chapter01.mp3"]
    # The last chapter goes: no whole book file is left.
    assert c.delete(f"{BASE}/1/audio", headers=WRITE).status_code == 204
    assert not (book / "audio" / "livro-teste-full.mp3").exists()


def test_delete_text_moves_it_to_backup(setup):
    c, book, _ = setup
    assert c.delete(f"{BASE}/1/text", headers=WRITE).status_code == 204
    assert not (book / "text" / "chapter01.txt").exists()
    [backup] = (book / "text" / "backup").glob("chapter01-deleted-*.txt")
    assert backup.read_text(encoding="utf-8") == "Capítulo 1.\n"


@pytest.mark.parametrize(
    ("path", "status"),
    [
        (f"{BASE}/3/audio", 404),  # no audio yet
        (f"{BASE}/3/text", 404),  # no text yet
        (f"{BASE}/9/audio", 404),  # not in the map
        (f"{BASE}/0/audio", 422),
        ("/api/books/outro/chapters/1/audio", 404),
        ("/api/books/Livro/chapters/1/audio", 422),
    ],
)
def test_refused(setup, path, status):
    c, book, _ = setup
    assert c.delete(path, headers=WRITE).status_code == status
    assert (book / "audio" / "chapters" / "chapter01.mp3").exists()


def test_needs_the_write_header(setup):
    c, book, _ = setup
    assert c.delete(f"{BASE}/1/audio").status_code == 403
    assert c.delete(f"{BASE}/1/text").status_code == 403
    assert (book / "text" / "chapter01.txt").exists()


def test_symlink_out_is_not_deleted(setup, tmp_path):
    c, book, _ = setup
    secret = tmp_path / "secret.mp3"
    secret.write_bytes(b"ID3")
    target = book / "audio" / "chapters" / "chapter03.mp3"
    target.symlink_to(secret)
    assert c.delete(f"{BASE}/3/audio", headers=WRITE).status_code == 404
    assert secret.exists()


def test_refused_while_a_narration_runs(setup):
    c, book, url = setup
    _sql(
        url,
        "INSERT INTO jobs (kind, book_slug, status, payload, progress, message, cancel_requested) "
        "VALUES ('narrate', 'livro-teste', 'running', '{}', 0, '', false)",
    )
    assert c.delete(f"{BASE}/1/audio", headers=WRITE).status_code == 409
    assert c.delete(f"{BASE}/1/text", headers=WRITE).status_code == 409
    assert (book / "audio" / "chapters" / "chapter01.mp3").exists()
