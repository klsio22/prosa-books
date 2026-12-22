import json
import stat
import textwrap
import threading
import time
from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import update

from audiobooks import worker
from audiobooks.config import Settings
from audiobooks.database import engine_for, migrate, session_factory
from audiobooks.main import create_app
from audiobooks.models import Job

WRITE = {"X-Audiobooks": "1"}

FAKE_NARRATOR = textwrap.dedent(
    """\
    import argparse, pathlib, sys, time, os
    ap = argparse.ArgumentParser()
    ap.add_argument("entrada"); ap.add_argument("--saida"); ap.add_argument("--voz")
    ap.add_argument("--velocidade"); ap.add_argument("--autor"); ap.add_argument("--livro")
    ap.add_argument("--progresso", action="store_true")
    a = ap.parse_args()
    files = sorted(pathlib.Path(a.entrada).glob("*.txt"))
    for i, f in enumerate(files, 1):
        out = pathlib.Path(a.saida) / (f.stem + ".mp3")
        if out.exists():
            print(f"[{i}/{len(files)}] pulando {f.stem} (já existe)", flush=True); continue
        for k in range(1, 4):
            print(f"@progresso {i} {len(files)} {k} 3", flush=True)
            time.sleep(float(os.environ.get("FAKE_DELAY", "0")))
        out.write_bytes(b"ID3" + a.voz.encode())
    """
)
FAKE_JOIN = '#!/bin/sh\nprintf joined > "$2"\n'


@pytest.fixture
def setup(tmp_path: Path, web_dir: Path, pg_url: str):
    books = tmp_path / "books"
    book = books / "livro-teste"
    (book / "texto").mkdir(parents=True)
    (book / "livro.json").write_text(
        json.dumps({"title": "Livro", "author": "Autora", "source": "x.pdf", "kind": "pdf-text"}),
        encoding="utf-8",
    )
    chapters = [
        {"number": n, "part": 1, "chapter": r, "firstPage": n, "lastPage": n}
        for n, r in ((1, "I"), (2, "II"))
    ]
    (book / "capitulos.json").write_text(json.dumps({"chapters": chapters}), encoding="utf-8")
    (book / "texto" / "capitulo01.txt").write_text("Capítulo um.\nUma frase.\n", encoding="utf-8")
    scripts = tmp_path / "scripts"
    scripts.mkdir()
    (scripts / "texto_para_mp3_kokoro.py").write_text(FAKE_NARRATOR, encoding="utf-8")
    join = scripts / "juntar_mp3.sh"
    join.write_text(FAKE_JOIN, encoding="utf-8")
    join.chmod(join.stat().st_mode | stat.S_IEXEC)
    settings = Settings(
        database_url=pg_url, web_dir=web_dir, books_dir=books, samples_dir=tmp_path / "s", scripts_dir=scripts
    )
    return settings, book


@pytest.fixture
def client(setup):
    settings, book = setup
    with TestClient(create_app(settings), base_url="http://127.0.0.1:8765") as c:
        yield c, settings, book


def factory_for(settings: Settings):
    engine = engine_for(settings.database_url)
    migrate(engine)
    return session_factory(engine)


def test_create_list_and_cancel_a_queued_job(client):
    c, _, _ = client
    r = c.post("/api/jobs", json={"book": "livro-teste", "chapters": [1], "voice": "pf_dora"}, headers=WRITE)
    assert r.status_code == 201
    job = r.json()
    assert job["status"] == "queued" and job["chapters"] == [1] and job["voice"] == "pf_dora"
    assert [j["id"] for j in c.get("/api/jobs?book=livro-teste").json()] == [job["id"]]
    # Only one active job per book.
    again = c.post("/api/jobs", json={"book": "livro-teste", "chapters": [1]}, headers=WRITE)
    assert again.status_code == 409
    cancelled = c.post(f"/api/jobs/{job['id']}/cancel", headers=WRITE).json()
    assert cancelled["status"] == "cancelled"


def test_job_needs_chapter_text_header_and_valid_input(client):
    c, _, _ = client
    assert (
        c.post("/api/jobs", json={"book": "livro-teste", "chapters": [2]}, headers=WRITE).status_code == 409
    )
    assert c.post("/api/jobs", json={"book": "livro-teste", "chapters": [1]}).status_code == 403
    bad = [
        {"book": "livro-teste", "chapters": [1], "voice": "outra"},
        {"book": "livro-teste", "chapters": [1], "speed": 9},
        {"book": "../x", "chapters": [1]},
        {"book": "livro-teste", "chapters": []},
        {"book": "livro-teste", "chapters": [1], "extra": True},
    ]
    for body in bad:
        assert c.post("/api/jobs", json=body, headers=WRITE).status_code == 422


def test_events_stream_sends_the_job_list(client):
    c, _, _ = client
    c.post("/api/jobs", json={"book": "livro-teste", "chapters": [1]}, headers=WRITE)
    with c.stream("GET", "/api/events") as r:
        assert r.headers["content-type"].startswith("text/event-stream")
        for line in r.iter_lines():
            if line.startswith("data: "):
                jobs = json.loads(line[6:])
                assert jobs[0]["book"] == "livro-teste"
                break


def test_worker_narrates_and_joins(setup):
    settings, book = setup
    factory = factory_for(settings)
    with factory() as s:
        s.add(
            Job(
                kind="narrate",
                book_slug="livro-teste",
                payload={"chapters": [1], "voice": "pm_santa", "speed": 1.0},
            )
        )
        s.commit()
    job_id = worker.claim(factory)
    worker.execute(settings, factory, job_id, threading.Event())
    with factory() as s:
        job = s.get(Job, job_id)
        assert (job.status, job.progress, job.message) == ("done", 100, "Pronto")
    assert (book / "audio" / "capitulos" / "capitulo01.mp3").read_bytes() == b"ID3pm_santa"
    assert (book / "audio" / "livro-teste-completo.mp3").read_bytes() == b"joined"


def test_worker_cancels_a_running_job(setup, monkeypatch):
    settings, book = setup
    monkeypatch.setenv("FAKE_DELAY", "1")
    monkeypatch.setattr(worker, "HEARTBEAT_SECONDS", 0.2)
    factory = factory_for(settings)
    with factory() as s:
        s.add(
            Job(
                kind="narrate",
                book_slug="livro-teste",
                payload={"chapters": [1], "voice": "pm_santa", "speed": 1.0},
            )
        )
        s.commit()
    job_id = worker.claim(factory)
    t = threading.Thread(target=worker.execute, args=(settings, factory, job_id, threading.Event()))
    t.start()
    time.sleep(1.2)
    with factory() as s:
        s.execute(update(Job).where(Job.id == job_id).values(cancel_requested=True))
        s.commit()
    t.join(timeout=20)
    with factory() as s:
        assert s.get(Job, job_id).status == "cancelled"
    assert not (book / "audio" / "capitulos" / "capitulo01.mp3").exists()


def test_failed_narration_is_reported(setup):
    settings, _ = setup
    (settings.scripts_dir / "texto_para_mp3_kokoro.py").write_text(
        "import sys; print('motor quebrou', file=sys.stderr); sys.exit(3)", encoding="utf-8"
    )
    factory = factory_for(settings)
    with factory() as s:
        s.add(
            Job(
                kind="narrate",
                book_slug="livro-teste",
                payload={"chapters": [1], "voice": "pm_santa", "speed": 1.0},
            )
        )
        s.commit()
    job_id = worker.claim(factory)
    worker.execute(settings, factory, job_id, threading.Event())
    with factory() as s:
        job = s.get(Job, job_id)
        assert job.status == "failed"
        assert "código 3" in job.error and "motor quebrou" in job.error


def test_stale_running_job_goes_back_to_the_queue(setup):
    settings, _ = setup
    factory = factory_for(settings)
    with factory() as s:
        s.add(
            Job(
                kind="narrate",
                book_slug="livro-teste",
                payload={"chapters": [1], "voice": "pm_santa", "speed": 1.0},
                status="running",
                heartbeat_at=datetime.now(UTC) - timedelta(minutes=10),
            )
        )
        s.commit()
    assert worker.requeue_stale(factory) == 1
    assert worker.claim(factory) is not None


def test_migrations_are_idempotent(setup):
    settings, _ = setup
    engine = engine_for(settings.database_url)
    migrate(engine)
    migrate(engine)
    engine.dispose()


def test_jobs_answer_503_without_database(tmp_path, web_dir):
    app = create_app(Settings(database_url="", web_dir=web_dir, books_dir=tmp_path))
    with TestClient(app, base_url="http://127.0.0.1") as c:
        assert c.get("/api/jobs").status_code == 503
