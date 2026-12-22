"""Whisper check (spec 020): alignment, the check job, the result routes."""

import importlib.util
import json
import stat
import textwrap
import threading
from pathlib import Path

import pytest

from audiobooks import fetch_models, worker
from audiobooks.models import Job

from .test_jobs import WRITE, factory_for, setup  # noqa: F401 (fixtures)
from .test_jobs import client as jobs_client  # noqa: F401

SCRIPT = Path(__file__).resolve().parents[2] / "scripts" / "check_audio.py"
spec = importlib.util.spec_from_file_location("check_audio", SCRIPT)
assert spec and spec.loader
ca = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ca)

FAKE_CHECK = textwrap.dedent(
    """\
    import argparse, json, pathlib
    ap = argparse.ArgumentParser()
    ap.add_argument("audio"); ap.add_argument("text"); ap.add_argument("--model")
    ap.add_argument("--report"); ap.add_argument("--timing")
    ap.add_argument("--progress", action="store_true")
    a = ap.parse_args()
    for p in (10, 60, 99):
        print(f"@progresso {p}", flush=True)
    issue = {"kind": "missing", "text": "um", "heard": "", "start": 1.0, "sentence": 0}
    report = {"version": 1, "model": pathlib.Path(a.model).name, "issues": [issue]}
    pathlib.Path(a.report).write_text(json.dumps(report))
    sentence = {"p": 0, "s": 0, "text": "x", "start": 0, "end": 1}
    pathlib.Path(a.timing).write_text(json.dumps({"version": 1, "sentences": [sentence]}))
    """
)


def heard(words: str, step: float = 0.5) -> list[dict]:
    return [{"w": w, "start": i * step, "end": i * step + 0.4} for i, w in enumerate(words.split())]


def test_split_text_into_sentences_and_words():
    sentences, words = ca.split_text("Capítulo um.\nEle disse: — Está frio? Sim. Muito frio!\n\n")
    assert [s["text"] for s in sentences] == [
        "Capítulo um.",
        "Ele disse: — Está frio?",
        "Sim.",
        "Muito frio!",
    ]
    assert [(s["p"], s["s"]) for s in sentences] == [(0, 0), (1, 0), (1, 1), (1, 2)]
    assert [w for _, w in words][:4] == ["Capítulo", "um", "Ele", "disse"]


def test_align_finds_differences_and_times_sentences():
    sentences, words = ca.split_text("Capítulo um.\nO príncipe Míchkin chegou cedo. Fazia frio.")
    # Heard: "cedo" missing, "frio" heard as "rio", accents and case do not count.
    issues, timing = ca.align(sentences, words, heard("capitulo um o principe michkin chegou fazia rio"))
    kinds = {(i["kind"], i["text"], i["heard"]) for i in issues}
    assert ("missing", "cedo", "") in kinds
    assert ("changed", "frio", "rio") in kinds
    assert [t["start"] for t in timing] == [0.0, 1.0, 3.0]
    assert all(t["end"] >= t["start"] for t in timing)
    assert timing[-1]["end"] == pytest.approx(3.9)


def test_align_gives_unheard_sentences_a_time_between_neighbours():
    sentences, words = ca.split_text("Primeira frase. Segunda frase sumiu. Terceira frase.")
    issues, timing = ca.align(sentences, words, heard("primeira frase terceira frase"))
    assert timing[1]["start"] == timing[0]["end"]
    assert timing[2]["start"] >= timing[1]["start"]
    assert issues and issues[0]["kind"] == "missing"


def _with_audio(book: Path) -> None:
    (book / "audio" / "chapters").mkdir(parents=True, exist_ok=True)
    (book / "audio" / "chapters" / "chapter01.mp3").write_bytes(b"ID3")


def test_check_job_needs_audio_and_a_downloaded_model(jobs_client, monkeypatch):  # noqa: F811
    c, _, book = jobs_client
    body = {"kind": "check", "book": "livro-teste", "chapters": [1], "model": "small"}
    r = c.post("/api/jobs", json=body, headers=WRITE)
    assert r.status_code == 409 and "without audio" in r.json()["detail"]
    _with_audio(book)
    monkeypatch.setattr("audiobooks.jobs.whisper_ready", lambda size: False)
    r = c.post("/api/jobs", json=body, headers=WRITE)
    assert r.status_code == 409 and "not downloaded" in r.json()["detail"]
    monkeypatch.setattr("audiobooks.jobs.whisper_ready", lambda size: True)
    r = c.post("/api/jobs", json=body, headers=WRITE)
    assert r.status_code == 201
    assert r.json()["kind"] == "check"
    assert c.post("/api/jobs", json={**body, "model": "large"}, headers=WRITE).status_code == 422


def test_worker_checks_and_the_results_are_served(jobs_client):  # noqa: F811
    c, settings, book = jobs_client
    _with_audio(book)
    script = settings.scripts_dir / "check_audio.py"
    script.write_text(FAKE_CHECK, encoding="utf-8")
    script.chmod(script.stat().st_mode | stat.S_IEXEC)
    factory = factory_for(settings)
    with factory() as s:
        s.add(Job(kind="check", book_slug="livro-teste", payload={"chapters": [1], "model": "small"}))
        s.commit()
    job_id = worker.claim(factory)
    worker.execute(settings, factory, job_id, threading.Event())
    with factory() as s:
        assert s.get(Job, job_id).status == "done"
    report = c.get("/api/books/livro-teste/chapters/1/check").json()
    assert report["model"] == "small"
    assert report["issues"][0]["text"] == "um"
    assert c.get("/api/books/livro-teste/chapters/1/timing").json()["sentences"][0]["end"] == 1
    chapter = c.get("/api/books/livro-teste/chapters").json()[0]
    assert (chapter["checkIssues"], chapter["hasTiming"]) == (1, True)
    assert c.get("/api/books/livro-teste/chapters/2/check").status_code == 404
    # Deleting the audio removes its check results too.
    assert c.delete("/api/books/livro-teste/chapters/1/audio", headers=WRITE).status_code == 204
    assert c.get("/api/books/livro-teste/chapters/1/timing").status_code == 404


def test_whisper_models_route(jobs_client, monkeypatch, tmp_path):  # noqa: F811
    c, _, _ = jobs_client
    monkeypatch.setenv("MODELS_DIR", str(tmp_path / "none"))
    assert c.get("/api/whisper-models").json() == [
        {"size": "small", "ready": False},
        {"size": "medium", "ready": False},
    ]
    assert fetch_models.whisper_ready("large") is False


def test_bad_model_in_payload_fails_the_job(setup):  # noqa: F811
    settings, book = setup
    factory = factory_for(settings)
    with factory() as s:
        s.add(Job(kind="check", book_slug="livro-teste", payload={"chapters": [1], "model": "../x"}))
        s.commit()
    job_id = worker.claim(factory)
    worker.execute(settings, factory, job_id, threading.Event())
    with factory() as s:
        job = s.get(Job, job_id)
        assert job.status == "failed" and "inválido" in job.error
    assert json  # json is used by the fake script text
