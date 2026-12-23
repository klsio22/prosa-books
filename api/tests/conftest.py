from collections.abc import Iterator
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from audiobooks.config import Settings
from audiobooks.main import create_app


@pytest.fixture
def web_dir(tmp_path: Path) -> Path:
    root = tmp_path / "web"
    root.mkdir()
    (root / "index.html").write_text("<!doctype html><title>Audiolivros</title>", encoding="utf-8")
    (root / "main-ABC.js").write_text("console.log('ok')", encoding="utf-8")
    # A file outside the web folder, to prove it cannot be read.
    (tmp_path / "secret.txt").write_text("do not serve", encoding="utf-8")
    return root


def make_client(web_dir: Path, db_ok: bool = True) -> TestClient:
    app = create_app(Settings(database_url="", web_dir=web_dir))
    # Replace the real database check (no PostgreSQL in unit tests).
    route = next(r for r in app.routes if getattr(r, "path", "") == "/api/health")
    check = route.dependant.dependencies[0].call
    app.dependency_overrides[check] = lambda: db_ok
    return TestClient(app, base_url="http://127.0.0.1:8765")


@pytest.fixture
def client(web_dir: Path) -> Iterator[TestClient]:
    with make_client(web_dir) as c:
        yield c


@pytest.fixture
def pg_url() -> Iterator[str]:
    """A clean PostgreSQL database from TEST_DATABASE_URL (skipped when it is not set)."""
    import os

    from sqlalchemy import create_engine, text

    url = os.environ.get("TEST_DATABASE_URL")
    if not url:
        pytest.skip("TEST_DATABASE_URL not set")
    engine = create_engine(url.replace("postgresql://", "postgresql+psycopg://", 1))
    with engine.begin() as conn:
        conn.execute(
            text(
                "DROP TABLE IF EXISTS reading_places, chapter_reviews, playback_positions, jobs,"
                " alembic_version CASCADE"
            )
        )
    engine.dispose()
    yield url
