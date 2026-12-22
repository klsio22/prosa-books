from pathlib import Path

from audiobooks import __version__
from tests.conftest import make_client


def test_health_ok(client):
    r = client.get("/api/health")
    assert r.status_code == 200
    assert r.json() == {"status": "ok", "database": "ok", "version": __version__}
    assert r.headers["cache-control"] == "no-store"


def test_health_degraded_when_database_is_down(web_dir: Path):
    with make_client(web_dir, db_ok=False) as c:
        r = c.get("/api/health")
    assert r.status_code == 200
    assert r.json()["status"] == "degraded"
    assert r.json()["database"] == "unavailable"


def test_database_check_without_url_is_false():
    from audiobooks.db import database_ok

    assert database_ok("") is False


def test_database_check_unreachable_is_false():
    from audiobooks.db import database_ok

    # Port 9 on localhost: nothing listens there, so the connection is refused fast.
    assert database_ok("postgresql://u:p@127.0.0.1:9/db", timeout_seconds=1) is False
