from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from audiobooks.config import Settings
from audiobooks.main import create_app

MP3 = b"ID3" + bytes(997)  # 1000 bytes, enough for range tests


@pytest.fixture
def media_client(tmp_path: Path, web_dir: Path):
    books = tmp_path / "books"
    chapters = books / "o-idiota" / "audio" / "capitulos"
    chapters.mkdir(parents=True)
    (chapters / "capitulo01.mp3").write_bytes(MP3)
    (chapters / "notes.txt").write_text("not audio", encoding="utf-8")
    (books / "o-idiota" / "audio" / "o-idiota-completo.mp3").write_bytes(MP3)
    # A file outside the books folder and a symlink pointing to it.
    outside = tmp_path / "outside.mp3"
    outside.write_bytes(MP3)
    (chapters / "escape.mp3").symlink_to(outside)
    samples = tmp_path / "samples"
    samples.mkdir()
    (samples / "pm_santa.wav").write_bytes(b"RIFF" + bytes(100))
    app = create_app(Settings(database_url="", web_dir=web_dir, books_dir=books, samples_dir=samples))
    with TestClient(app, base_url="http://127.0.0.1:8765") as c:
        yield c


def test_list_audio(media_client):
    r = media_client.get("/api/books/o-idiota/audio")
    assert r.status_code == 200
    names = {(f["name"], f["kind"]) for f in r.json()}
    assert names == {("capitulo01.mp3", "chapter"), ("o-idiota-completo.mp3", "book")}
    assert all(f["size"] == 1000 for f in r.json())


def test_get_chapter_audio(media_client):
    r = media_client.get("/api/books/o-idiota/audio/capitulo01.mp3")
    assert r.status_code == 200
    assert r.headers["content-type"] == "audio/mpeg"
    assert r.content == MP3
    # No livro.json in this fixture: the folder name gives the download name.
    assert r.headers["content-disposition"] == 'inline; filename="o_idiota_capitulo_01.mp3"'


def test_download_names_in_list(media_client):
    files = media_client.get("/api/books/o-idiota/audio").json()
    pairs = sorted((f["name"], f["downloadName"]) for f in files)
    expected = [
        ("capitulo01.mp3", "o_idiota_capitulo_01.mp3"),  # gitleaks:allow (file name, not a secret)
        ("o-idiota-completo.mp3", "o_idiota_completo.mp3"),
    ]
    assert pairs == expected


def test_range_request_for_seeking(media_client):
    r = media_client.get("/api/books/o-idiota/audio/capitulo01.mp3", headers={"Range": "bytes=10-19"})
    assert r.status_code == 206
    assert r.headers["content-range"] == "bytes 10-19/1000"
    assert len(r.content) == 10


def test_book_file(media_client):
    assert media_client.get("/api/books/o-idiota/audio/o-idiota-completo.mp3").status_code == 200


def test_unknown_book_and_file(media_client):
    assert media_client.get("/api/books/outro/audio").status_code == 404
    assert media_client.get("/api/books/o-idiota/audio/capitulo99.mp3").status_code == 404


def test_symlink_outside_books_is_refused(media_client):
    assert media_client.get("/api/books/o-idiota/audio/escape.mp3").status_code == 404
    assert "escape.mp3" not in media_client.get("/api/books/o-idiota/audio").text


@pytest.mark.parametrize(
    "path",
    [
        "/api/books/../audio",
        "/api/books/%2e%2e/audio",
        "/api/books/O_Idiota/audio",
        "/api/books/o-idiota/audio/notes.txt",
        "/api/books/o-idiota/audio/..%2fo-idiota-completo.mp3",
        "/api/books/o-idiota/audio/%2e%2e%2f%2e%2e%2foutside.mp3",
    ],
)
def test_bad_names_are_refused(media_client, path):
    r = media_client.get(path)
    assert r.status_code in (404, 422)
    assert r.content != MP3


def test_voice_sample(media_client):
    r = media_client.get("/api/voices/pm_santa/sample")
    assert r.status_code == 200
    assert r.headers["content-type"] == "audio/wav"


def test_voice_sample_not_generated_and_unknown_voice(media_client):
    assert media_client.get("/api/voices/pf_dora/sample").status_code == 404
    assert media_client.get("/api/voices/evil/sample").status_code == 422
