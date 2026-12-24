"""FastAPI application: the API under /api and the built Angular page for every other path."""

import logging
from collections.abc import AsyncIterator, Awaitable, Callable
from contextlib import asynccontextmanager
from typing import Annotated, Literal

from fastapi import Depends, FastAPI, HTTPException, Request, Response
from fastapi.responses import FileResponse, JSONResponse
from pydantic import BaseModel
from starlette.middleware.trustedhost import TrustedHostMiddleware

from . import __version__
from .adding import router as adding_router
from .books import router as books_router
from .checks import router as checks_router
from .config import Settings
from .database import engine_for, migrate, session_factory
from .db import database_ok
from .deleting import router as deleting_router
from .exporting import router as exporting_router
from .jobs import router as jobs_router
from .media import router as media_router
from .positions import router as positions_router
from .reading import router as reading_router
from .reviews import router as reviews_router
from .writing import router as writing_router

log = logging.getLogger(__name__)

# The page loads nothing from the internet (offline rule, skill angular-best-practices).
# Angular component styles are injected as <style> tags, hence 'unsafe-inline' for styles only.
CONTENT_SECURITY_POLICY = "; ".join(
    [
        "default-src 'self'",
        "script-src 'self'",
        "style-src 'self' 'unsafe-inline'",
        "img-src 'self' data: blob:",
        "media-src 'self' blob:",
        "font-src 'self'",
        "connect-src 'self'",
        "object-src 'none'",
        "base-uri 'self'",
        "form-action 'self'",
        "frame-ancestors 'none'",
    ]
)

SECURITY_HEADERS = {
    "Content-Security-Policy": CONTENT_SECURITY_POLICY,
    "X-Content-Type-Options": "nosniff",
    "X-Frame-Options": "DENY",
    "Referrer-Policy": "no-referrer",
    "Cross-Origin-Opener-Policy": "same-origin",
    "Cross-Origin-Resource-Policy": "same-origin",
    "Permissions-Policy": "camera=(), microphone=(), geolocation=(), payment=(), usb=()",
}


class Health(BaseModel):
    status: Literal["ok", "degraded"]
    database: Literal["ok", "unavailable"]
    version: str


def create_app(settings: Settings | None = None) -> FastAPI:
    settings = settings or Settings.from_env()

    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
        app.state.sessions = None
        if settings.database_url:
            engine = engine_for(settings.database_url)
            try:
                migrate(engine)
                app.state.sessions = session_factory(engine)
            except Exception:  # noqa: BLE001 (the page still works; job routes answer 503)
                log.exception("database setup failed")
            yield
            engine.dispose()
        else:
            yield

    # No /docs or /redoc: their pages load scripts from a CDN. The schema stays available.
    app = FastAPI(
        title="Prosa Books",
        version=__version__,
        docs_url=None,
        redoc_url=None,
        openapi_url="/api/openapi.json",
        lifespan=lifespan,
    )
    app.state.settings = settings

    app.add_middleware(TrustedHostMiddleware, allowed_hosts=settings.allowed_hosts)

    @app.middleware("http")
    async def security_headers(
        request: Request, call_next: Callable[[Request], Awaitable[Response]]
    ) -> Response:
        response = await call_next(request)
        for name, value in SECURITY_HEADERS.items():
            response.headers.setdefault(name, value)
        if request.url.path.startswith("/api/"):
            response.headers.setdefault("Cache-Control", "no-store")
        return response

    @app.exception_handler(Exception)
    async def unexpected_error(request: Request, exc: Exception) -> JSONResponse:
        # Details stay in the server log; the client gets no stack trace.
        log.exception("unexpected error on %s %s", request.method, request.url.path)
        return JSONResponse({"detail": "Internal error."}, status_code=500)

    def database_check() -> bool:
        return database_ok(settings.database_url)

    @app.get("/api/health", response_model=Health)
    def health(db_ok: Annotated[bool, Depends(database_check)]) -> Health:
        return Health(
            status="ok" if db_ok else "degraded",
            database="ok" if db_ok else "unavailable",
            version=__version__,
        )

    app.include_router(books_router)
    app.include_router(adding_router)
    app.include_router(media_router)
    app.include_router(writing_router)
    app.include_router(jobs_router)
    app.include_router(positions_router)
    app.include_router(reading_router)
    app.include_router(deleting_router)
    app.include_router(exporting_router)
    app.include_router(reviews_router)
    app.include_router(checks_router)

    @app.get("/api/{rest:path}", include_in_schema=False)
    def unknown_api(rest: str) -> None:
        raise HTTPException(status_code=404, detail="Not found.")

    web_root = settings.web_dir.resolve()

    @app.get("/{path:path}", include_in_schema=False)
    def page(path: str) -> FileResponse:
        index = web_root / "index.html"
        if not index.is_file():
            raise HTTPException(status_code=404, detail="Not found.")
        candidate = (web_root / path).resolve()
        if path and candidate.is_relative_to(web_root) and candidate.is_file():
            return FileResponse(candidate)
        # Angular routes (for example /books/o-idiota) are answered with the page itself.
        return FileResponse(index, headers={"Cache-Control": "no-cache"})

    return app


def _configure_logging() -> None:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")


def build() -> FastAPI:
    """Factory used by uvicorn (`--factory audiobooks.main:build`)."""
    _configure_logging()
    return create_app()
