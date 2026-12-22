"""Download the voice and speech models once into the models volume, and check them (spec 020).

Run by ./run.sh before the app starts:
    python -m audiobooks.fetch_models --whisper small,medium

Files come from Hugging Face at pinned revisions (model_files.json) and every file is checked
against the hash written there, so a changed or damaged file is refused. A model that is already
there and was checked is skipped without any network access. The app itself stays offline.

Layout in /models:
    huggingface/hub/...      Kokoro, in the Hugging Face cache that the kokoro package reads offline
    whisper/<size>/          faster-whisper model folders (small, medium)
"""

import argparse
import hashlib
import json
import os
import sys
from pathlib import Path

LOCK = Path(__file__).with_name("model_files.json")
WHISPER_SIZES = ("small", "medium")
CHUNK = 8 * 1024 * 1024


def models_dir() -> Path:
    return Path(os.environ.get("MODELS_DIR", "/models"))


def whisper_dir(size: str) -> Path:
    return models_dir() / "whisper" / size


def load_lock() -> dict:
    return json.loads(LOCK.read_text(encoding="utf-8"))


def file_ok(path: Path, expected: dict) -> bool:
    """Size and hash as pinned (sha256 for large files, git blob sha1 for small ones)."""
    if not path.is_file() or path.stat().st_size != expected["size"]:
        return False
    if "sha256" in expected:
        digest = hashlib.sha256()
        with path.open("rb") as f:
            while chunk := f.read(CHUNK):
                digest.update(chunk)
        return digest.hexdigest() == expected["sha256"]
    data = path.read_bytes()
    blob = hashlib.sha1(b"blob %d\0" % len(data) + data, usedforsecurity=False)
    return blob.hexdigest() == expected["git_sha1"]


def _marker(folder: Path, revision: str) -> Path:
    return folder / f".checked-{revision}"


def _kokoro_snapshot(entry: dict) -> Path:
    repo = entry["repo"].replace("/", "--")
    return models_dir() / "huggingface" / "hub" / f"models--{repo}" / "snapshots" / entry["revision"]


def target_folder(name: str, entry: dict) -> Path:
    return _kokoro_snapshot(entry) if name == "kokoro" else whisper_dir(name.removeprefix("whisper-"))


def present(name: str, entry: dict) -> bool:
    """Already downloaded and checked (no network needed)."""
    folder = target_folder(name, entry)
    return _marker(folder, entry["revision"]).is_file() and all(
        (folder / f).is_file() for f in entry["files"]
    )


def fetch(name: str, entry: dict) -> None:
    from huggingface_hub import hf_hub_download  # imported here: not needed when all is present

    folder = target_folder(name, entry)
    for filename, expected in entry["files"].items():
        if name == "kokoro":
            path = Path(
                hf_hub_download(
                    entry["repo"],
                    filename,
                    revision=entry["revision"],
                    cache_dir=models_dir() / "huggingface" / "hub",
                )
            )
        else:
            folder.mkdir(parents=True, exist_ok=True)
            path = Path(
                hf_hub_download(entry["repo"], filename, revision=entry["revision"], local_dir=folder)
            )
        if not file_ok(path.resolve(), expected):
            path.resolve().unlink(missing_ok=True)
            raise RuntimeError(
                f"{entry['repo']}/{filename}: the file does not match the pinned hash; removed."
            )
        print(f"  ok {filename}", flush=True)
    if name == "kokoro":
        # The kokoro package asks for the "main" revision; point it at the pinned one.
        refs = folder.parent.parent / "refs"
        refs.mkdir(parents=True, exist_ok=True)
        (refs / "main").write_text(entry["revision"], encoding="utf-8")
    _marker(folder, entry["revision"]).write_text("checked\n", encoding="utf-8")


def whisper_ready(size: str) -> bool:
    """The Whisper model of this size is downloaded and checked."""
    name = f"whisper-{size}"
    lock = load_lock()
    return name in lock and present(name, lock[name])


def wanted(whisper: str) -> list[str]:
    sizes = [s.strip() for s in whisper.split(",") if s.strip()]
    bad = [s for s in sizes if s not in WHISPER_SIZES]
    if bad:
        raise ValueError(f"unknown Whisper size(s): {', '.join(bad)} (use {', '.join(WHISPER_SIZES)})")
    return ["kokoro", *(f"whisper-{s}" for s in sizes)]


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Download and check the models (spec 020).")
    ap.add_argument(
        "--whisper", default="small,medium", help="Whisper sizes to have: small, medium (comma list)"
    )
    args = ap.parse_args(argv)
    lock = load_lock()
    try:
        names = wanted(args.whisper)
    except ValueError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 2
    missing = [n for n in names if not present(n, lock[n])]
    if not missing:
        print("Models: all present.")
        return 0
    os.environ["HF_HUB_OFFLINE"] = "0"
    os.environ.setdefault("HF_HUB_DISABLE_TELEMETRY", "1")
    for name in missing:
        entry = lock[name]
        size_mb = sum(f["size"] for f in entry["files"].values()) / 1_000_000
        print(f"Downloading {name} ({entry['repo']}, {size_mb:.0f} MB, {entry['license']})...", flush=True)
        try:
            fetch(name, entry)
        except Exception as exc:  # noqa: BLE001 (network or hash error: report and stop)
            print(f"Error: could not get {name}: {exc}", file=sys.stderr)
            return 1
    print("Models: ready.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
