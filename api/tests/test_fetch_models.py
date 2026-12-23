"""Model download and check (spec 020): pinned hashes, skip when present, refuse a changed file."""

import hashlib
import json
import sys
import types
from pathlib import Path

import pytest

from audiobooks import fetch_models as fm

BIG = b"pretend model weights"
SMALL = b'{"a": 1}'


def git_sha1(data: bytes) -> str:
    return hashlib.sha1(b"blob %d\0" % len(data) + data, usedforsecurity=False).hexdigest()


def lock(big: bytes = BIG) -> dict:
    files = {
        "model.bin": {"size": len(big), "sha256": hashlib.sha256(BIG).hexdigest()},
        "config.json": {"size": len(SMALL), "git_sha1": git_sha1(SMALL)},
    }
    entry = {"revision": "abc123", "license": "mit", "files": files}
    return {
        "kokoro": {**entry, "repo": "hexgrad/Kokoro-82M", "files": {"config.json": files["config.json"]}},
        "whisper-small": {**entry, "repo": "Systran/faster-whisper-small"},
        "whisper-medium": {**entry, "repo": "Systran/faster-whisper-medium"},
    }


@pytest.fixture
def env(tmp_path: Path, monkeypatch):
    monkeypatch.setenv("MODELS_DIR", str(tmp_path))
    calls: list[str] = []
    content = {"model.bin": BIG, "config.json": SMALL}

    def fake_download(repo, filename, revision, cache_dir=None, local_dir=None):
        calls.append(f"{repo}/{filename}@{revision}")
        if local_dir is not None:
            path = Path(local_dir) / filename
        else:
            path = Path(cache_dir) / f"models--{repo.replace('/', '--')}" / "snapshots" / revision / filename
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(content[filename])
        return str(path)

    monkeypatch.setitem(sys.modules, "huggingface_hub", types.SimpleNamespace(hf_hub_download=fake_download))
    monkeypatch.setattr(fm, "load_lock", lambda: lock())
    return tmp_path, calls, content


def test_downloads_checks_and_then_skips(env):
    root, calls, _ = env
    assert fm.main(["--whisper", "small"]) == 0
    assert (root / "whisper" / "small" / "model.bin").read_bytes() == BIG
    assert (root / "whisper" / "small" / ".checked-abc123").is_file()
    refs = root / "huggingface" / "hub" / "models--hexgrad--Kokoro-82M" / "refs" / "main"
    assert refs.read_text() == "abc123"
    assert not (root / "whisper" / "medium").exists()
    first = len(calls)
    # Second run: everything is there, nothing is downloaded.
    assert fm.main(["--whisper", "small"]) == 0
    assert len(calls) == first


def test_changed_file_is_refused_and_removed(env):
    root, _, content = env
    content["model.bin"] = b"tampered weights!!!!!"  # same size as BIG, other content
    assert len(content["model.bin"]) == len(BIG)
    assert fm.main(["--whisper", "medium"]) == 1
    assert not (root / "whisper" / "medium" / "model.bin").exists()
    assert not (root / "whisper" / "medium" / ".checked-abc123").exists()


def test_unknown_size_is_refused(env):
    assert fm.main(["--whisper", "large"]) == 2


def test_empty_whisper_list_keeps_only_kokoro(env):
    root, calls, _ = env
    assert fm.main(["--whisper", ""]) == 0
    assert all("Kokoro" in c for c in calls)


def test_file_ok(tmp_path: Path):
    big = tmp_path / "big"
    big.write_bytes(BIG)
    assert fm.file_ok(big, {"size": len(BIG), "sha256": hashlib.sha256(BIG).hexdigest()})
    assert not fm.file_ok(big, {"size": len(BIG), "sha256": "0" * 64})
    assert not fm.file_ok(big, {"size": 1, "sha256": hashlib.sha256(BIG).hexdigest()})
    small = tmp_path / "small"
    small.write_bytes(SMALL)
    assert fm.file_ok(small, {"size": len(SMALL), "git_sha1": git_sha1(SMALL)})
    assert not fm.file_ok(tmp_path / "missing", {"size": 1, "git_sha1": "x"})


def test_real_lock_file_is_complete():
    data = json.loads(fm.LOCK.read_text(encoding="utf-8"))
    for name in ("kokoro", "whisper-small", "whisper-medium"):
        entry = data[name]
        assert len(entry["revision"]) == 40
        for spec in entry["files"].values():
            assert spec["size"] > 0
            assert len(spec.get("sha256", "")) == 64 or len(spec.get("git_sha1", "")) == 40
