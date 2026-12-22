from fastapi.testclient import TestClient

from audiobooks.config import Settings
from audiobooks.main import create_app


def test_unknown_host_is_rejected(client):
    r = client.get("/api/health", headers={"Host": "evil.example"})
    assert r.status_code == 400


def test_network_address_host_is_rejected(client):
    r = client.get("/api/health", headers={"Host": "192.168.0.10:8765"})
    assert r.status_code == 400


def test_localhost_is_accepted(client):
    assert client.get("/api/health", headers={"Host": "localhost:8765"}).status_code == 200


def test_security_headers(client):
    h = client.get("/api/health").headers
    assert "default-src 'self'" in h["content-security-policy"]
    assert "frame-ancestors 'none'" in h["content-security-policy"]
    assert "script-src 'self'" in h["content-security-policy"]
    assert h["x-content-type-options"] == "nosniff"
    assert h["x-frame-options"] == "DENY"
    assert h["referrer-policy"] == "no-referrer"


def test_no_cors_headers(client):
    r = client.get("/api/health", headers={"Origin": "http://evil.example"})
    assert "access-control-allow-origin" not in r.headers


def test_docs_pages_are_off(client):
    # /docs and /redoc would load scripts from a CDN; they fall through to the page or 404.
    assert client.get("/api/docs").status_code == 404
    assert client.get("/api/openapi.json").status_code == 200


def test_unexpected_error_has_no_stack_trace(web_dir):
    app = create_app(Settings(database_url="", web_dir=web_dir))

    @app.get("/api/boom")
    def boom() -> None:
        raise RuntimeError("secret detail")

    # The catch all API route is registered first; move the test route ahead of it.
    app.router.routes.insert(0, app.router.routes.pop())
    with TestClient(app, base_url="http://127.0.0.1", raise_server_exceptions=False) as c:
        r = c.get("/api/boom")
    assert r.status_code == 500
    assert r.json() == {"detail": "Internal error."}
    assert "secret" not in r.text
