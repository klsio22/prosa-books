import json
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from audiobooks import writing
from audiobooks.config import Settings
from audiobooks.main import create_app
from audiobooks.titles import spoken_title

WRITE = {"X-Audiobooks": "1"}


@pytest.fixture
def client(tmp_path: Path, web_dir: Path, monkeypatch):
    books = tmp_path / "books"
    book = books / "livro-teste"
    (book / "text").mkdir(parents=True)
    chapters = [
        {"number": 1, "part": 1, "chapter": "I", "firstPage": 3, "lastPage": 10},
        {"number": 2, "part": 1, "chapter": "II", "firstPage": 11, "lastPage": 20},
        {"number": 3, "part": 2, "chapter": "I", "firstPage": 21, "lastPage": 40},
    ]
    meta = {
        "title": "Livro",
        "source": "livro-teste.pdf",
        "kind": "pdf-text",
        "pages": 40,
        "chapters": chapters,
    }
    (book / "book.json").write_text(json.dumps(meta), encoding="utf-8")
    (book / "source").mkdir()
    (book / "source" / "livro-teste.pdf").write_bytes(b"%PDF-1.1\n")
    (book / "text" / "chapter01.txt").write_text("Texto antigo do capítulo um.\n", encoding="utf-8")

    calls = []

    def fake_extractor(request, kind, source, entry, following, out, removed):
        first, last, title = entry.firstPage, entry.lastPage, spoken_title(entry.part, entry.chapter)
        calls.append((first, last, title))
        if first == 999:
            return 1, "Quase nenhum texto nessas páginas."
        out.write_text(f"{title}\nTexto extraído das páginas {first} a {last}.\n", encoding="utf-8")
        return 0, ""

    monkeypatch.setattr(writing, "_run_extractor", fake_extractor)
    app = create_app(Settings(database_url="", web_dir=web_dir, books_dir=books, samples_dir=tmp_path / "s"))
    with TestClient(app, base_url="http://127.0.0.1:8765") as c:
        yield c, book, calls


def test_extract_creates_and_skips(client):
    c, book, calls = client
    r = c.post("/api/books/livro-teste/chapters/extract", json={"chapters": [1, 2, 3]}, headers=WRITE)
    assert r.status_code == 200
    status = {x["number"]: x["status"] for x in r.json()}
    assert status == {1: "skipped", 2: "created", 3: "created"}
    assert (book / "text" / "chapter02.txt").read_text(encoding="utf-8").startswith("Capítulo dois.\n")
    assert (
        (book / "text" / "chapter03.txt")
        .read_text(encoding="utf-8")
        .startswith("Parte segunda. Capítulo um.")
    )
    assert calls == [(11, 20, "Capítulo dois."), (21, 40, "Parte segunda. Capítulo um.")]
    # The old text was not touched.
    assert (book / "text" / "chapter01.txt").read_text(encoding="utf-8") == "Texto antigo do capítulo um.\n"


def test_extract_overwrite_keeps_a_backup(client):
    c, book, _ = client
    r = c.post(
        "/api/books/livro-teste/chapters/extract", json={"chapters": [1], "overwrite": True}, headers=WRITE
    )
    assert r.json()[0]["status"] == "replaced"
    backups = list((book / "text" / "backup").glob("chapter01-*.txt"))
    assert len(backups) == 1
    assert backups[0].read_text(encoding="utf-8") == "Texto antigo do capítulo um.\n"


def test_failed_extraction_does_not_change_the_text(client, monkeypatch):
    c, book, _ = client
    meta = json.loads((book / "book.json").read_text())
    meta["chapters"][0]["firstPage"] = 999
    meta["chapters"][0]["lastPage"] = 999
    (book / "book.json").write_text(json.dumps(meta), encoding="utf-8")
    r = c.post(
        "/api/books/livro-teste/chapters/extract", json={"chapters": [1], "overwrite": True}, headers=WRITE
    )
    assert r.json()[0]["status"] == "failed"
    assert (book / "text" / "chapter01.txt").read_text(encoding="utf-8") == "Texto antigo do capítulo um.\n"
    assert not (book / "text" / "backup").exists()


def test_extract_unknown_chapter(client):
    c, _, _ = client
    r = c.post("/api/books/livro-teste/chapters/extract", json={"chapters": [7]}, headers=WRITE)
    assert r.json() == [
        {"number": 7, "status": "failed", "words": None, "message": "Chapter not in the map."}
    ]


def test_save_text_with_backup(client):
    c, book, _ = client
    r = c.put(
        "/api/books/livro-teste/chapters/1/text",
        json={"text": "Texto revisado.\r\nSegunda linha"},
        headers=WRITE,
    )
    assert r.status_code == 200
    assert r.json() == {"number": 1, "words": 4, "backup": True}
    assert (book / "text" / "chapter01.txt").read_text(encoding="utf-8") == "Texto revisado.\nSegunda linha\n"
    assert len(list((book / "text" / "backup").glob("*.txt"))) == 1


def test_save_rejects_empty_unknown_and_extra_fields(client):
    c, _, _ = client
    assert (
        c.put("/api/books/livro-teste/chapters/1/text", json={"text": "  "}, headers=WRITE).status_code == 400
    )
    assert (
        c.put("/api/books/livro-teste/chapters/9/text", json={"text": "x"}, headers=WRITE).status_code == 404
    )
    r = c.put("/api/books/livro-teste/chapters/1/text", json={"text": "x", "path": "../x"}, headers=WRITE)
    assert r.status_code == 422


@pytest.mark.parametrize(
    "headers",
    [{}, {"X-Audiobooks": "0"}, {"X-Audiobooks": "1", "Origin": "http://evil.example"}],
)
def test_writes_need_the_protection_header_and_same_origin(client, headers):
    c, book, _ = client
    r = c.put("/api/books/livro-teste/chapters/1/text", json={"text": "hack"}, headers=headers)
    assert r.status_code == 403
    r = c.post("/api/books/livro-teste/chapters/extract", json={"chapters": [2]}, headers=headers)
    assert r.status_code == 403
    assert not (book / "text" / "chapter02.txt").exists()


def test_same_origin_is_accepted(client):
    c, _, _ = client
    headers = {**WRITE, "Origin": "http://127.0.0.1:8765"}
    assert (
        c.put("/api/books/livro-teste/chapters/1/text", json={"text": "ok"}, headers=headers).status_code
        == 200
    )


def test_symlinked_text_is_not_written(client, tmp_path):
    c, book, _ = client
    outside = tmp_path / "outside.txt"
    outside.write_text("keep", encoding="utf-8")
    target = book / "text" / "chapter02.txt"
    target.symlink_to(outside)
    r = c.put("/api/books/livro-teste/chapters/2/text", json={"text": "hack"}, headers=WRITE)
    assert r.status_code == 404
    assert outside.read_text(encoding="utf-8") == "keep"


def test_voice_and_speed_are_kept_in_the_book(client):
    c, book, _ = client
    before = json.loads((book / "book.json").read_text(encoding="utf-8"))
    assert c.get("/api/books/livro-teste").json()["voice"] == "pm_santa"
    r = c.put("/api/books/livro-teste/voice", json={"voice": "pf_dora", "speed": 1.15}, headers=WRITE)
    assert r.status_code == 200
    assert r.json() == {"voice": "pf_dora", "speed": 1.15}
    after = json.loads((book / "book.json").read_text(encoding="utf-8"))
    assert (after["voice"], after["speed"]) == ("pf_dora", 1.15)
    # Everything else in book.json is kept.
    assert {k: v for k, v in after.items() if k not in ("voice", "speed")} == {
        k: v
        for k, v in {**before, "version": 1, "author": "", "pages": 40}.items()
        if k not in ("voice", "speed")
    }
    data = c.get("/api/books/livro-teste").json()
    assert (data["voice"], data["speed"]) == ("pf_dora", 1.15)


@pytest.mark.parametrize(
    "body",
    [
        {"voice": "outra", "speed": 1},
        {"voice": "pf_dora", "speed": 9},
        {"voice": "pf_dora"},
        {"voice": "pf_dora", "speed": 1, "x": 1},
    ],
)
def test_bad_voice_choice(client, body):
    c, book, _ = client
    assert c.put("/api/books/livro-teste/voice", json=body, headers=WRITE).status_code == 422
    assert "voice" not in json.loads((book / "book.json").read_text(encoding="utf-8"))


def test_voice_needs_the_write_header(client):
    c, _, _ = client
    assert c.put("/api/books/livro-teste/voice", json={"voice": "pf_dora", "speed": 1}).status_code == 403
