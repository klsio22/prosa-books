"""Job worker (spec 016): one heavy job at a time, taken from PostgreSQL with SKIP LOCKED.

A narration job copies the selected chapter texts to a temporary folder, runs
scripts/texto_para_mp3_kokoro.py on it (chapters that already have an MP3 are skipped by
the script), reads its paragraph progress, then joins the book MP3 with juntar_mp3.sh.
A job left "running" by a stopped worker goes back to the queue.
"""

import json
import logging
import os
import queue
import shutil
import signal
import subprocess
import sys
import tempfile
import threading
import time
from datetime import UTC, datetime, timedelta
from pathlib import Path

from sqlalchemy import select, text, update
from sqlalchemy.orm import Session, sessionmaker

from .config import Settings
from .database import engine_for, session_factory
from .db import database_ok
from .models import Job

log = logging.getLogger("audiobooks.worker")

STALE_AFTER = timedelta(minutes=3)
HEARTBEAT_SECONDS = 5.0
JOIN_TIMEOUT = 1800


class Cancelled(Exception):
    pass


class Interrupted(Exception):
    """The worker is stopping; the job goes back to the queue."""


def _now() -> datetime:
    return datetime.now(UTC)


def _set(factory: sessionmaker[Session], job_id: int, **fields: object) -> None:
    with factory() as session:
        session.execute(update(Job).where(Job.id == job_id).values(**fields))
        session.commit()


def requeue_stale(factory: sessionmaker[Session]) -> int:
    with factory() as session:
        result = session.execute(
            update(Job)
            .where(Job.status == "running", Job.heartbeat_at < _now() - STALE_AFTER)
            .values(status="queued", message="Retomado depois de uma interrupção")
        )
        session.commit()
        return result.rowcount or 0


def claim(factory: sessionmaker[Session]) -> int | None:
    with factory() as session:
        job = session.scalars(
            select(Job)
            .where(Job.status == "queued")
            .order_by(Job.id)
            .with_for_update(skip_locked=True)
            .limit(1)
        ).first()
        if job is None:
            return None
        job.status = "running"
        job.started_at = job.started_at or _now()
        job.heartbeat_at = _now()
        job.message = "Carregando a voz..."
        session.commit()
        return job.id


def _book_meta(folder: Path) -> tuple[str, str]:
    try:
        data = json.loads((folder / "livro.json").read_text(encoding="utf-8"))
        return str(data.get("title", folder.name)), str(data.get("author", ""))
    except (OSError, ValueError):
        return folder.name, ""


def _stop_process(proc: subprocess.Popen[str]) -> None:
    try:
        os.killpg(proc.pid, signal.SIGTERM)
        proc.wait(timeout=10)
    except (ProcessLookupError, subprocess.TimeoutExpired):
        try:
            os.killpg(proc.pid, signal.SIGKILL)
        except ProcessLookupError:
            pass
        proc.wait()


def narrate(settings: Settings, factory: sessionmaker[Session], job: Job, stop: threading.Event) -> None:
    root = settings.books_dir.resolve()
    folder = (root / job.book_slug).resolve()
    if not folder.is_relative_to(root) or not folder.is_dir():
        raise RuntimeError("Livro não encontrado.")
    chapters = [int(n) for n in job.payload["chapters"]]
    title, author = _book_meta(folder)
    out_dir = folder / "audio" / "capitulos"
    out_dir.mkdir(parents=True, exist_ok=True)
    python = os.environ.get("KOKORO_PYTHON") or sys.executable

    with tempfile.TemporaryDirectory(prefix="narrate-") as tmp:
        for n in chapters:
            src = (folder / "texto" / f"capitulo{n:02d}.txt").resolve()
            if not src.is_relative_to(folder) or not src.is_file():
                raise RuntimeError(f"Capítulo {n} sem texto.")
            shutil.copyfile(src, Path(tmp) / src.name)
        cmd = [
            python, "-I", str(settings.scripts_dir / "texto_para_mp3_kokoro.py"), tmp,
            "--saida", str(out_dir), "--voz", str(job.payload["voice"]),
            "--velocidade", str(job.payload["speed"]), "--autor", author, "--livro", title, "--progresso",
        ]  # fmt: skip
        proc = subprocess.Popen(  # noqa: S603 (fixed script, argument list, no shell)
            cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, start_new_session=True
        )
        lines: queue.Queue[str] = queue.Queue()
        errors: list[str] = []
        threading.Thread(target=lambda: [lines.put(x) for x in proc.stdout], daemon=True).start()  # type: ignore[union-attr]
        threading.Thread(target=lambda: errors.extend(proc.stderr), daemon=True).start()  # type: ignore[arg-type]
        last_beat = 0.0
        progress, message = 0, "Carregando a voz..."
        while True:
            try:
                line = lines.get(timeout=0.5)
            except queue.Empty:
                line = None
            if line is not None:
                parts = line.split()
                if parts[:1] == ["@progresso"] and len(parts) == 5:
                    i, total_ch, k, total_p = (int(p) for p in parts[1:])
                    progress = min(99, int(((i - 1) + k / max(total_p, 1)) / max(total_ch, 1) * 100))
                    message = f"Capítulo {chapters[i - 1]}: parágrafo {k} de {total_p}"
                elif "pulando" in line:
                    message = "Pulando capítulos que já têm áudio"
            if time.monotonic() - last_beat >= HEARTBEAT_SECONDS or line is not None:
                if time.monotonic() - last_beat >= 1.0:
                    last_beat = time.monotonic()
                    with factory() as session:
                        cancel = session.scalar(select(Job.cancel_requested).where(Job.id == job.id))
                        session.execute(
                            update(Job)
                            .where(Job.id == job.id)
                            .values(progress=progress, message=message, heartbeat_at=_now())
                        )
                        session.commit()
                    if cancel:
                        _stop_process(proc)
                        raise Cancelled
            if stop.is_set():
                _stop_process(proc)
                raise Interrupted
            if line is None and proc.poll() is not None and lines.empty():
                break
        if proc.returncode != 0:
            detail = errors[-1].strip() if errors else ""
            raise RuntimeError(f"A narração falhou (código {proc.returncode}). {detail}".strip())

    _set(factory, job.id, progress=99, message="Juntando o livro completo...", heartbeat_at=_now())
    join = [
        str(settings.scripts_dir / "juntar_mp3.sh"), str(out_dir),
        str(folder / "audio" / f"{folder.name}-completo.mp3"), "-f", "-t", title, "-l", title,
    ]  # fmt: skip
    if author:
        join += ["-a", author]
    result = subprocess.run(join, capture_output=True, text=True, timeout=JOIN_TIMEOUT, check=False)  # noqa: S603
    if result.returncode != 0:
        raise RuntimeError("Não foi possível juntar o livro completo.")


def execute(settings: Settings, factory: sessionmaker[Session], job_id: int, stop: threading.Event) -> None:
    with factory() as session:
        job = session.get(Job, job_id)
        if job is None:
            return
        session.expunge(job)
    log.info("job %d started (%s, %s)", job.id, job.kind, job.book_slug)
    try:
        if job.kind != "narrate":
            raise RuntimeError(f"Tipo de trabalho desconhecido: {job.kind}")
        narrate(settings, factory, job, stop)
    except Cancelled:
        _set(factory, job_id, status="cancelled", message="Cancelado", finished_at=_now())
        log.info("job %d cancelled", job_id)
    except Interrupted:
        _set(factory, job_id, status="queued", message="Retomado depois de uma interrupção")
        log.info("job %d back to the queue (worker stopping)", job_id)
    except Exception as exc:  # noqa: BLE001 (any failure ends the job, details go to the log)
        log.exception("job %d failed", job_id)
        _set(factory, job_id, status="failed", message="Falhou", error=str(exc)[:500], finished_at=_now())
    else:
        _set(factory, job_id, status="done", progress=100, message="Pronto", finished_at=_now())
        log.info("job %d done", job_id)


def _tables_ready(factory: sessionmaker[Session]) -> bool:
    try:
        with factory() as session:
            session.execute(text("SELECT 1 FROM jobs LIMIT 1"))
        return True
    except Exception:  # noqa: BLE001
        return False


def run(
    settings: Settings, stop: threading.Event, retry_seconds: float = 2.0, poll_seconds: float = 2.0
) -> None:
    while not stop.is_set() and not database_ok(settings.database_url):
        log.info("waiting for the database")
        stop.wait(retry_seconds)
    if stop.is_set():
        return
    engine = engine_for(settings.database_url)
    factory = session_factory(engine)
    while not stop.is_set() and not _tables_ready(factory):
        log.info("waiting for the database migrations (started by the api)")
        stop.wait(retry_seconds)
    if not stop.is_set():
        log.info("worker ready")
    while not stop.is_set():
        if requeue_stale(factory):
            log.info("stale jobs back in the queue")
        job_id = claim(factory)
        if job_id is None:
            stop.wait(poll_seconds)
            continue
        execute(settings, factory, job_id, stop)
    engine.dispose()
    log.info("worker stopped")


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
    stop = threading.Event()
    for sig in (signal.SIGTERM, signal.SIGINT):
        signal.signal(sig, lambda *_: stop.set())
    run(Settings.from_env(), stop)


if __name__ == "__main__":
    main()
