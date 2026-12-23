"""Job queue API: create narration jobs, follow them live (Server-Sent Events), cancel them."""

import asyncio
import json
import logging
from collections.abc import AsyncIterator
from datetime import UTC, datetime, timedelta
from typing import Annotated, Literal

from fastapi import APIRouter, Depends, HTTPException, Path, Query, Request
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import or_, select
from sqlalchemy.orm import Session, sessionmaker
from starlette.concurrency import run_in_threadpool

from .books import book_folder, read_book
from .fetch_models import WHISPER_SIZES, whisper_ready
from .models import ACTIVE_STATUSES, Job
from .security import require_write_header
from .storage import DEFAULT_VOICE, MAX_SPEED, MIN_SPEED, SLUG_PATTERN, Voice, WhisperSize

log = logging.getLogger(__name__)

VOICES = ("pf_dora", "pm_alex", "pm_santa")
EVENT_INTERVAL = 1.0
EVENT_KEEPALIVE = 15.0
RECENT = timedelta(minutes=30)

router = APIRouter(prefix="/api")


class NarrateRequest(BaseModel):
    """A narration ("narrate") or the Whisper timing of finished audio for read along.

    The timing job keeps its old name "check" (spec 020), so saved jobs need no migration;
    the check report itself was dropped (owner, 2026-12-22). Without a model, small is used,
    or medium when only medium is downloaded.
    """

    model_config = ConfigDict(extra="forbid")
    kind: Literal["narrate", "check"] = "narrate"
    model: WhisperSize | None = None
    book: str = Field(pattern=SLUG_PATTERN)
    chapters: list[Annotated[int, Field(ge=1, le=999)]] = Field(min_length=1, max_length=200)
    voice: Voice = DEFAULT_VOICE
    speed: float = Field(default=1.0, ge=MIN_SPEED, le=MAX_SPEED)


class JobOut(BaseModel):
    id: int
    kind: str
    book: str
    chapters: list[int]
    voice: str
    status: str
    progress: int
    message: str
    error: str
    cancelRequested: bool  # noqa: N815 (JSON field name shared with the front end)
    createdAt: datetime  # noqa: N815
    finishedAt: datetime | None  # noqa: N815


def to_out(job: Job) -> JobOut:
    return JobOut(
        id=job.id,
        kind=job.kind,
        book=job.book_slug,
        chapters=list(job.payload.get("chapters", [])),
        voice=str(job.payload.get("voice", "")),
        status=job.status,
        progress=job.progress,
        message=job.message,
        # Errors are short messages from the worker, never book text or paths.
        error=job.error,
        cancelRequested=job.cancel_requested,
        createdAt=job.created_at,
        finishedAt=job.finished_at,
    )


def get_sessions(request: Request) -> sessionmaker[Session]:
    factory = getattr(request.app.state, "sessions", None)
    if factory is None:
        raise HTTPException(status_code=503, detail="Database unavailable.")
    return factory


Sessions = Annotated[sessionmaker[Session], Depends(get_sessions)]


def recent_jobs(factory: sessionmaker[Session], book: str | None = None) -> list[JobOut]:
    since = datetime.now(UTC) - RECENT
    with factory() as session:
        query = select(Job).where(or_(Job.status.in_(ACTIVE_STATUSES), Job.updated_at >= since))
        if book:
            query = query.where(Job.book_slug == book)
        return [to_out(j) for j in session.scalars(query.order_by(Job.id.desc()).limit(50))]


@router.post("/jobs", response_model=JobOut, status_code=201, dependencies=[Depends(require_write_header)])
def create_job(request: Request, body: NarrateRequest, factory: Sessions) -> JobOut:
    book = book_folder(request, body.book)
    known = {c.number for c in read_book(book).chapters}
    chapters = sorted(set(body.chapters))
    missing = [n for n in chapters if n not in known or book.existing(book.text_path(n)) is None]
    if missing:
        raise HTTPException(status_code=409, detail=f"Chapters without text: {missing}.")
    if body.kind == "check":
        silent = [n for n in chapters if book.existing(book.audio_path(n)) is None]
        if silent:
            raise HTTPException(status_code=409, detail=f"Chapters without audio: {silent}.")
        model = body.model or next((s for s in WHISPER_SIZES if whisper_ready(s)), None)
        if model is None or not whisper_ready(model):
            raise HTTPException(status_code=409, detail="This Whisper model is not downloaded (./run.sh).")
    payload: dict[str, object] = (
        {"chapters": chapters, "model": model}
        if body.kind == "check"
        else {"chapters": chapters, "voice": body.voice, "speed": body.speed}
    )
    with factory() as session:
        active = session.scalar(
            select(Job).where(Job.book_slug == body.book, Job.status.in_(ACTIVE_STATUSES)).limit(1)
        )
        if active is not None:
            raise HTTPException(status_code=409, detail="This book already has a job in progress.")
        job = Job(
            kind=body.kind,
            book_slug=body.book,
            payload=payload,
            message="Na fila",
        )
        session.add(job)
        session.commit()
        session.refresh(job)
        log.info("job %d queued for %s (%d chapters)", job.id, body.book, len(chapters))
        return to_out(job)


@router.get("/jobs", response_model=list[JobOut])
def list_jobs(
    factory: Sessions, book: Annotated[str | None, Query(pattern=SLUG_PATTERN)] = None
) -> list[JobOut]:
    return recent_jobs(factory, book)


@router.get("/jobs/{job_id}", response_model=JobOut)
def get_job(job_id: Annotated[int, Path(ge=1)], factory: Sessions) -> JobOut:
    with factory() as session:
        job = session.get(Job, job_id)
        if job is None:
            raise HTTPException(status_code=404, detail="Not found.")
        return to_out(job)


@router.post("/jobs/{job_id}/cancel", response_model=JobOut, dependencies=[Depends(require_write_header)])
def cancel_job(job_id: Annotated[int, Path(ge=1)], factory: Sessions) -> JobOut:
    with factory() as session:
        job = session.get(Job, job_id, with_for_update=True)
        if job is None:
            raise HTTPException(status_code=404, detail="Not found.")
        if job.status == "queued":
            job.status = "cancelled"
            job.finished_at = datetime.now(UTC)
            job.message = "Cancelado"
        elif job.status == "running":
            job.cancel_requested = True
            job.message = "Cancelando..."
        session.commit()
        session.refresh(job)
        return to_out(job)


@router.get("/events")
async def events(request: Request, factory: Sessions) -> StreamingResponse:
    """Live job list: one `data:` event whenever something changes, a comment every 15 s."""

    async def stream() -> AsyncIterator[str]:
        last = ""
        idle = 0.0
        yield "retry: 3000\n\n"
        while not await request.is_disconnected():
            try:
                jobs = await run_in_threadpool(recent_jobs, factory)
                payload = json.dumps([j.model_dump(mode="json") for j in jobs], ensure_ascii=False)
            except Exception:  # noqa: BLE001 (keep the stream alive; details go to the log)
                log.exception("events query failed")
                payload = last
            if payload != last:
                last = payload
                idle = 0.0
                yield f"event: jobs\ndata: {payload}\n\n"
            else:
                idle += EVENT_INTERVAL
                if idle >= EVENT_KEEPALIVE:
                    idle = 0.0
                    yield ": keepalive\n\n"
            await asyncio.sleep(EVENT_INTERVAL)

    return StreamingResponse(
        stream(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-store", "X-Accel-Buffering": "no"},
    )
