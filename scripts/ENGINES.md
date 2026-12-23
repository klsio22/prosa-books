# Engines and where they come from

The project uses these third party tools. None of their code is copied into this repository: they are installed in the app image (`Dockerfile`) and called as programs or libraries. Check each license before any use other than personal.

| Tool | What it is for | Source | License |
|---|---|---|---|
| Kokoro | Text to speech. Default voice `pm_santa` (pt-BR); also `pf_dora` and `pm_alex`. | Code: https://github.com/hexgrad/kokoro. Model: https://huggingface.co/hexgrad/Kokoro-82M | Package: Apache License. Model: Apache-2.0 (Hugging Face card, checked 2026-12-22). |
| faster-whisper | Sentence timing for read along (spec 020): listens to a finished chapter. (The audio check report was dropped on 2026-12-22.) | Code: https://github.com/SYSTRAN/faster-whisper. Models: https://huggingface.co/Systran/faster-whisper-small and https://huggingface.co/Systran/faster-whisper-medium | MIT (package and both models) |
| tesseract | OCR for scanned PDFs (Portuguese data). | https://github.com/tesseract-ocr/tesseract (Debian packages `tesseract-ocr`, `tesseract-ocr-por`) | Apache License 2.0 |
| poppler (`pdftotext`, `pdftoppm`, `pdfinfo`) | Text from digital PDFs, page images. | Debian package `poppler-utils` | GPL-2.0 or later (run as a separate program) |
| ffmpeg (`ffmpeg`, `ffprobe`) | MP3 encoding, joining, durations. | Debian package `ffmpeg` | LGPL / GPL (run as a separate program) |

Models (spec 020): `./run.sh` downloads them once into the `models` volume (`api/audiobooks/fetch_models.py`) at the revisions pinned in `api/audiobooks/model_files.json`, and checks every file (SHA-256 for the large files, git blob SHA-1 for the small ones); a file that does not match is removed and the start stops. Kokoro (about 330 MB) always; Whisper `small` (about 490 MB) and `medium` (about 1.5 GB) as listed in `WHISPER_MODELS` in `.env`. Only this step uses the network; the app runs with `HF_HUB_OFFLINE=1`. Pinned on 2026-12-22: Kokoro-82M `f3ff3571`, faster-whisper-small `536b0662`, faster-whisper-medium `08e178d4`. New packages for faster-whisper (2026-12-22, no OSV entries): `faster-whisper` 1.2.1, `ctranslate2` 4.9.4, `onnxruntime` 1.32.0, `av` 19.1.0, `protobuf` 7.37.1, `flatbuffers` 26.12.11.

Removed on 2026-12-22 (owner's decision): EasyOCR (old OCR fallback) and Piper (alternative voice `faber`), with their environments and `requirements/ocr.txt`, `requirements/piper.txt`. The old `.tmp/venv-*` environments are gone: everything runs in the app image.

## Versions
- Kokoro 0.9.4 on Python 3.12 (it does not install on Python 3.14). Pinned in `requirements/kokoro.txt` and, with hashes, in `requirements/image.txt`.
- The model and voices are downloaded once into the `models` Docker volume (`HF_HOME=/models/huggingface`); after that, generation needs no internet (`HF_HUB_OFFLINE=1`).

## Notes on licenses
- The voice models have their own licenses. They are not in this repository.

## App image and its dependencies (spec 016, checked 2026-12-21)

The app (`./run.sh`) runs in Docker. Base images are Docker Official Images pinned by tag and digest in `Dockerfile` and `docker-compose.yml`. Python packages are pinned with hashes in `requirements/*.txt` (compiled from `requirements/*.in` with `uv pip compile`). Version sources and checks follow `.claude/skills/dependency-versions-and-cves`.

| Item | Version | License | Source | Check on 2026-12-21 |
|---|---|---|---|---|
| `python` image | `3.12.16-slim-trixie`, `sha256:d348349087e79cfc52b4a3eda389c62ff9cee8f71f01cafb9e0f4e3e7eb70c14` | PSF (Python), Debian packages | https://hub.docker.com/_/python | Trivy, see below |
| `node` image (build stage only) | `26.15.1-trixie-slim`, `sha256:a74d637856659a6f5bb7e8e815a0c9c0be1901711ae0d0279c1e8a53e8d0c27e` | MIT (Node.js) | https://hub.docker.com/_/node | Node 26 is LTS until 2029-04-30 |
| `postgres` image | `18.7-trixie`, `sha256:5bf055c7e002b432aea71501b03b09c53097f68e4456a87529efb48637fae579` | PostgreSQL License | https://hub.docker.com/_/postgres | line 18 supported until 2030-11-14; 19.0 not chosen yet (new major) |
| FastAPI | 0.168.4 | MIT | https://github.com/fastapi/fastapi | pip-audit: no known issues |
| Uvicorn | 0.58.0 | BSD-3-Clause | https://github.com/encode/uvicorn | pip-audit: no known issues |
| psycopg (and psycopg-binary) | 3.3.10 | LGPL-3.0-only (used as a library, unmodified) | https://github.com/psycopg/psycopg | pip-audit: no known issues |
| Angular | 22.3.x (CLI 22.3.2) | MIT | https://github.com/angular/angular | `npm audit`: 0 vulnerabilities |
| pytest, httpx2, ruff (tests only) | 9.2.0, 2.18.1, 0.17.8 | MIT, BSD-3-Clause, MIT | PyPI | pip-audit: no known issues |
| gitleaks (CI) | v8.30.1, `sha256:c00b6bd0aeb3071cbcb79009cb16a60dd9e0a7c60e2be9ab65d25e6bc8abbb7f` | MIT | https://github.com/gitleaks/gitleaks | |
| Trivy (CI) | 0.77.0, `sha256:6c905f47039ccead7e05e9c452b9a880e02d5a410d7eb6b70fa71fd9f7f54a36` | Apache-2.0 | https://github.com/aquasecurity/trivy | |

Notes:
- FastAPI depends on `opentelemetry-api`. It is only the interface: with no SDK or exporter configured it sends nothing. The image also sets `HF_HUB_DISABLE_TELEMETRY=1` and `DO_NOT_TRACK=1`.
- `requirements/kokoro.txt` (the freeze of the Kokoro environment) had old network packages with known vulnerabilities. Raised on 2026-12-21 to the fixed versions, leaving Kokoro, misaki and torch untouched: `certifi` 2026.11.20, `charset-normalizer` 3.5.3, `httpcore2` and `httpx2` 2.18.1, `idna` 3.22, `requests` 2.34.2, `setuptools` 84.2.1, `urllib3` 2.8.1. After that, pip-audit found no known issue in `requirements/image.txt` (torch 2.16.0 has no OSV entry).
- The image runs as UID 1000 and holds no book material (`.dockerignore` is an allow list).
