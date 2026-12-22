from pathlib import Path

from fastapi.testclient import TestClient

from audiobooks.config import Settings
from audiobooks.main import create_app


def test_root_serves_index(client):
    r = client.get("/")
    assert r.status_code == 200
    assert "Audiolivros" in r.text


def test_static_file(client):
    r = client.get("/main-ABC.js")
    assert r.status_code == 200
    assert "console.log" in r.text


def test_angular_route_falls_back_to_index(client):
    r = client.get("/books/o-idiota")
    assert r.status_code == 200
    assert "Audiolivros" in r.text


def test_unknown_api_path_is_json_404_not_the_page(client):
    r = client.get("/api/nothing-here")
    assert r.status_code == 404
    assert r.json() == {"detail": "Not found."}


def test_path_traversal_does_not_leave_web_dir(client):
    for path in ("/../secret.txt", "/%2e%2e/secret.txt", "/..%2fsecret.txt"):
        r = client.get(path)
        assert "do not serve" not in r.text


def test_no_web_build_gives_404(tmp_path: Path):
    app = create_app(Settings(database_url="", web_dir=tmp_path / "missing"))
    with TestClient(app, base_url="http://127.0.0.1") as c:
        assert c.get("/").status_code == 404
