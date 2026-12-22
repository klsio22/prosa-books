# Engines and where they come from

The project uses three third party tools. None of their code is copied into this repository: they are installed with `pip` into separate Python environments and called as programs. Check each license before any use other than personal.

| Tool | What it is for | Required? | Source | Package license (read from the installed package) |
|---|---|---|---|---|
| Kokoro | Text to speech. Default voice `pm_santa` (pt-BR). | Required to make audio | Code: https://github.com/hexgrad/kokoro. Model: https://huggingface.co/hexgrad/Kokoro-82M | Package: Apache License. Model license: not checked. |
| tesseract | OCR, reads text from page images. **The OCR the project uses.** | Required for PDFs with a scrambled text layer | https://github.com/tesseract-ocr/tesseract (Debian package `tesseract-ocr`, data `tesseract-ocr-por`) | Apache License 2.0 |
| Piper | Text to speech, alternative. Voice `faber` (pt-BR). Faster, less natural. | Optional | https://github.com/OHF-Voice/piper1-gpl (the old `rhasspy/piper` is archived). Voices: https://huggingface.co/rhasspy/piper-voices | GPL-3.0-or-later (package). Voice licenses: not checked. |
| EasyOCR | Older OCR option, no admin rights needed. Worse on this book (more dropped words, commas read as semicolons) and slower. Kept as a fallback until tesseract is proven on more chapters (spec 014, D3). | Optional | https://github.com/JaidedAI/EasyOCR | Apache License 2.0 |
| ffmpeg, poppler (`pdftoppm`) | Audio conversion and PDF to image. | Required | System packages (`apt`) | System packages |

## Versions tested here (2026-12-21)
- Kokoro 0.9.4 on Python 3.12. It did not install on Python 3.14 (an older version pinned `numpy==1.26.4`), so it lives in its own environment created with `uv`.
- EasyOCR 1.7.2 on Python 3.12, CPU torch.
- Piper (`piper-tts`) 1.9.2 on Python 3.14.

## Install (current state)
Environments are in `.tmp/` for now (spec 014 will move them into the project with an installer and pinned `requirements/` files).

```bash
# Kokoro
uv venv --python 3.12 .tmp/venv-kokoro
uv pip install --python .tmp/venv-kokoro/bin/python kokoro soundfile torch --extra-index-url https://download.pytorch.org/whl/cpu

# EasyOCR
uv venv --python 3.12 .tmp/venv-ocr
uv pip install --python .tmp/venv-ocr/bin/python easyocr --extra-index-url https://download.pytorch.org/whl/cpu --index-strategy unsafe-best-match

# Piper (optional)
python3 -m venv .tmp/venv
.tmp/venv/bin/pip install piper-tts
.tmp/venv/bin/python -m piper_tts.download_voices pt_BR-faber-medium --data-dir .tmp/modelos
```
Each Python environment is about 1.2 to 1.3 GB. The Kokoro model is downloaded on first use into the Hugging Face cache of the user (outside the project).

## Notes on licenses
- Piper is GPL-3.0-or-later. This project only runs it as a separate program. Think about this before choosing the license of this repository (spec 013).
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
