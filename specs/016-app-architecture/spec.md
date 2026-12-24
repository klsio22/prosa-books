# 016: App architecture (Angular, FastAPI, PostgreSQL, Docker)

Status: IN PROGRESS (2026-12-23). Left: upload of a new book (spec 022 T3, on `feat/add-book`), T4 (NVIDIA, not now).
Depends on: nothing. The owner changed the order on 2026-12-21: Docker and API first, the rename to English (spec 013 D5) after the interface. The new code already uses `books/`; the old scripts keep `livros/` until the rename.
Supersedes: 015 (local web interface v1, Python standard library server). Covers most of 014 (the Docker images become the installer).
Where to run: project root

## Context
- Version 1 of the interface (spec 015: `scripts/interface.py`, `src/`) works through its API, but the owner found the page poor and it loads a book straight away instead of starting from a library.
- Options discussed with the owner on 2026-12-21 (in order): Spring Boot 4.2 on Java 25 with a Python worker; then the owner noticed the Java layer would only sit between the page and the Python scripts. Decision: drop Java. The browser cannot run Kokoro, tesseract, ffmpeg or pdftotext, keep files on disk or keep a 15 hour job running after the tab closes, so a backend is still needed; it is Python, the language of the engines.
- Docker on this machine (checked 2026-12-21): Docker Engine 29.10.2 (native, not Docker Desktop, no VM), Compose v5.8.1, owner in the `docker` group, so nothing needs `sudo`. Docker root is `/var/lib/docker` on the system disk (41 GB free at that date). CPU: 16 cores, 18 GB RAM, no GPU in use.
- Running Kokoro inside a container on Linux costs no measurable speed (same kernel and CPU). The cost is disk: the image with CPU only PyTorch is expected at about 2.5 to 3 GB.
- Projects studied for ideas (2026-12-21, read from their repositories, nothing copied): [ebook2audiobook](https://github.com/DrewThomasson/ebook2audiobook) (Apache-2.0: Python, Gradio on port 7860, one container, folders as volumes, no database; its `SECURITY.md`), [Vellichor](https://github.com/VinewZ/Vellichor) (MIT: React, Tailwind, Vite web front end that sends text to a Kokoro container; numbered panel layout). Credits in `README.md`.

## Goal
`./run.sh` starts the whole app with Docker Compose. The owner opens `http://127.0.0.1:8765/`, adds a book (PDF or EPUB), gets chapter texts, reviews them, picks a voice and gets the audiobook, without installing anything but Docker.

## Out of scope
Use over the internet or by other computers, user accounts, mobile app, Java. The screens themselves are spec 022; extractors 018; voices 019; audio checks 020; repository practices 021.

## Owner decisions
- [x] D1. Backend: Python with FastAPI (owner, 2026-12-21). Java/Spring Boot was considered and dropped.
- [x] D2. Front end: Angular (owner, 2026-12-21). React and Vue were considered. Plain HTML/CSS/JS (old D1b of spec 015) is dropped. The exact Angular version is read from the official source when the project is created, not from memory.
- [x] D3. Database: PostgreSQL (owner, 2026-12-21). Holds metadata and the job queue only; book files stay on disk.
- [x] D4. Docker Compose started by `./run.sh` (owner, 2026-12-21).
- [x] D5. Order (owner, 2026-12-21): Docker and backend first, then the interface (022), then the full book.
- [x] D6. Port on the host: `8765` by default (recommendation followed, 2026-12-21), changeable with `AUDIOBOOKS_PORT` in `.env`.

## Proposal

### Services
| Service | Image | Role |
|---|---|---|
| `api` | project image (Python 3.12) | FastAPI: upload, books, chapters, texts, voices, jobs, progress (Server-Sent Events), serves the built Angular files and the MP3 files (with Range requests) |
| `worker` | same project image, other command | Takes the next job from PostgreSQL and runs the scripts in `scripts/` (text extraction, OCR, Kokoro, ffmpeg). One heavy job at a time |
| `db` | official `postgres` image (current stable major, checked when written) | Books, chapters, chosen voice, jobs, progress |

### Image (one Dockerfile, multi stage)
1. Stage `web`: Node (official image), `npm ci`, `ng build`. Only used to build; no Node at run time.
2. Stage `app`: `python:3.12-slim` (Kokoro does not install on Python 3.14). System packages: `ffmpeg`, `poppler-utils`, `tesseract-ocr`, `tesseract-ocr-por`, and what Kokoro needs for `lang_code="p"` (the current environment uses `misaki==0.9.4` and `espeakng-loader==0.2.4`, which bundles espeak-ng; check in the image whether the system `espeak-ng` package is still needed). Python packages pinned in `requirements/` (CPU only PyTorch wheel, to avoid several GB of CUDA). Copies `scripts/`, the app package and the `web` build output.
3. Runs as UID 1000 (the owner), not root.
4. Variant for NVIDIA GPUs (idea from ebook2audiobook): `docker-compose.nvidia.yml` override with the CUDA wheel and `gpus: all`. CPU stays the default.

### Volumes
| Volume | Kind | Content |
|---|---|---|
| `./books` → `/app/books` | bind mount | PDFs, EPUBs, texts, MP3s: visible on the host, git ignored |
| `db-data` | named | PostgreSQL data |
| `models` | named | Kokoro model and voices (and Whisper, spec 020), downloaded once (idea from ebook2audiobook `preload_models.py`); a `preload` command fills it so generation never needs the internet |
| `./scripts` | bind mount in development only | edit scripts without rebuilding |

### Job queue in PostgreSQL
- Table `jobs`: id, kind (`extract`, `ocr`, `narrate`, `join`, `check`), book, chapter, payload (JSON, validated), status (`queued`, `running`, `done`, `failed`, `cancelled`), progress (0 to 100 and a message), timestamps, error, worker heartbeat.
- The worker claims a job with `SELECT ... FOR UPDATE SKIP LOCKED`. A job left `running` with an old heartbeat (machine slept or the container stopped) goes back to `queued`; the scripts already skip finished chapters.
- The API streams progress to the page with Server-Sent Events.
- Python stack: FastAPI, Pydantic (validation), SQLAlchemy 2 with psycopg 3, Alembic (migrations), pytest.

### Data model (first sketch, refined in the backend PR)
`books` (slug, title, author, source file, source kind: `pdf-text`, `pdf-scan`, `epub`, voice, speed, created), `chapters` (book, number, name, page range or EPUB item, word count, text status: `none`, `extracted`, `reviewed`; audio status, duration), `jobs` (above).

### API (first sketch)
`GET /api/books`, `POST /api/books` (upload), `GET /api/books/{slug}`, `GET/PUT /api/books/{slug}/chapters/{n}/text`, `GET /api/books/{slug}/pages/{p}.png`, `POST /api/jobs`, `GET /api/jobs/{id}`, `GET /api/events` (SSE), `GET /api/voices`, `GET /api/books/{slug}/audio/{file}`.

### Security (OWASP, plus the "Security considerations" of ebook2audiobook's `SECURITY.md`)
- Published port only on `127.0.0.1` (`"127.0.0.1:8765:8000"`); `db` and `worker` publish nothing and live on an internal network.
- `TrustedHostMiddleware` (only `127.0.0.1` and `localhost`), no open CORS, a header token on every request that changes something.
- Upload: size limit, type checked by content (PDF magic bytes, EPUB zip with `mimetype` = `application/epub+zip`), never by file name; stored under a generated name.
- EPUB is a zip: limit the number of entries and the total uncompressed size (zip bomb), reject absolute paths and `..` (zip slip), never extract to disk outside a temp folder.
- Every path resolved and checked to stay inside `books/`.
- Scripts run with argument lists, never `shell=True`; nothing from a book is executed.
- No telemetry and no crash reports sent anywhere (ebook2audiobook sends them by default; with copyrighted books that is not acceptable here). Logs do not hold book text.
- Models only from pinned sources (Kokoro, Whisper); the page cannot upload models (model files can hold pickled code).
- Database password in `.env` (git ignored), with a `.env.example` in the repository.

### Start
- `./run.sh`: checks Docker and Compose, creates `.env` from `.env.example` on the first run (random password), runs `docker compose up --build -d`, waits for the health check and prints the address.
- `./run.sh stop`, `./run.sh logs`.
- The scripts also run in the container: `docker compose run --rm worker scripts/<script> ...` (documented in `scripts/README.md`).
- `scripts/gerar_livro.sh` (after the rename, its English name) reads the Python path from an environment variable, so it works inside and outside the container.

### What happens to version 1
`scripts/interface.py` and `src/` (spec 015) were deleted on 2026-12-22 (owner's request, in the T2 PR), before the new API covers their routes. The old `.tmp/venv-*` environments stay until the owner says so (spec 014 D2).

## Acceptance criteria
- On a machine with only Docker, `./run.sh` brings the app up; nothing else needs installing.
- The page and API answer on `127.0.0.1:8765` and not on the machine's network address; `db` has no published port.
- A job survives closing the browser and `docker compose restart worker` (it resumes).
- Kokoro speed in the container is within 5% of the speed measured outside (1.4x to 1.5x real time on chapter 1).
- Files created in `books/` belong to the owner's user.
- Generating audio needs no internet once the `models` volume is filled.

## Tasks
- [x] T1. PR: rename folders and scripts to English (spec 013 D5). Book folders and file names: spec 024. Script names and options: a later PR.
- [x] T2. PR: Dockerfile, `docker-compose.yml`, `.dockerignore` (keeps `books/`, `.tmp/` and `.env` out of the image), `.env.example`, new `run.sh`; reproduce Kokoro, tesseract and pdftotext in the image; measure speed.
- [x] T3. PR: FastAPI app, models, Alembic migration, worker loop, SSE, upload, tests. Done except upload (adding a new book from the page), which stays open for a later PR. (`scripts/interface.py` and `src/` already deleted in the T2 PR.)
- [ ] T4. NOT NOW (owner, 2026-12-22: no NVIDIA GPU use for now). NVIDIA override file, documented, tested only if a GPU is available.
- [x] T5. Docs (partly done in the T2 PR: `README.md`, `scripts/README.md`, `scripts/ENGINES.md`, `AGENTS.md`, `CONTRIBUTING.md`; finish with T3): `README.md`, `scripts/README.md`, `scripts/ENGINES.md` (Docker, FastAPI, PostgreSQL, Angular: links and licenses), `AGENTS.md` (code layout).

## Risks
- Image size and the system disk (41 GB free): prune old images; keep the CPU wheel.
- Long jobs and sleep: heartbeat and requeue; scripts are resumable.
- Two heavy jobs at once would slow both: one worker, one job at a time.
- Angular adds Node to development: only on the owner's machine or in the build stage.

## Log
- 2026-12-21: spec created from the owner's decisions (D1 to D5). Spring Boot plan dropped the same day.
- 2026-12-21: T2 done (branch `feat/docker-base-and-api`). `Dockerfile` (stage `web`: Node 26.15.1 builds Angular; stage `app`: Python 3.12.16 slim trixie with ffmpeg, poppler-utils, tesseract `por`, Kokoro and CPU torch from `requirements/image.txt` with hashes; UID 1000), `docker-compose.yml` (`api`, `worker`, `db` PostgreSQL 18.7; `db` and `worker` on an internal network without internet; only `127.0.0.1` published; read only root file system, `cap_drop: ALL`, `no-new-privileges` for `api` and `worker`), `.env.example`, allow list `.dockerignore`, new `run.sh` (`start`, `stop`, `logs`, `status`; creates `.env` with a random password, mode 600). FastAPI `/api/health` (checks PostgreSQL), security headers and CSP, trusted hosts, page fallback for Angular routes; worker waits for the database and stays idle until T3. Checks: image 2.95 GB; Trivy 0.77.0 found no HIGH or CRITICAL issue with a fix; UID 1000; no book file in the image; port only on 127.0.0.1; worker has no internet; Kokoro speed on a 472 word test text: 1.27x to 1.30x real time in the container against 1.20x in `.tmp/venv-kokoro` (same audio length, 143.2 s), and the second run worked with `--network none` from the `models` volume.
- 2026-12-21: this machine's Docker daemon has `"bridge": "none"`, `"ip-forward": false`, `"iptables": false` in `/etc/docker/daemon.json`. Containers have no internet (fine for the app), and the build needs `build.network: host` (set in `docker-compose.yml`). Downloading the Kokoro model into the `models` volume needs `--network host` too; the backend PR adds a `preload` command for it.
- 2026-12-22: first slice of T3, read only (owner wanted to hear the approved chapter 1 now; branch `feat/angular-mockup`): `GET /api/books/{slug}/audio` (list), `GET /api/books/{slug}/audio/{file}` (MP3 with Range, 206), `GET /api/voices/{voice}/sample` (WAV). Slug and file name checked by pattern, voice by a fixed list, every path resolved (symlinks too) and kept inside the books folder. Compose mounts `${BOOKS_HOST_DIR:-./books}` read only (the owner's `.env` points to `./livros`, nothing moved or converted again); `HF_HUB_OFFLINE=1`; `/tmp` tmpfs with `exec` because espeakng-loader loads its library from there. `python -m audiobooks.samples` makes the three samples from a neutral sentence into `/models/samples`; `pf_dora` and `pm_alex` voice files were downloaded once with `--network host`. 33 pytest tests pass.
- 2026-12-22: second read only slice of T3 (branch `feat/chapters-map-and-docker-scripts`): book folders gain `livro.json` (title, author, source, kind, pages) and `capitulos.json` (chapter map from the old `.tmp/book-map`, chapter 50 ends on page 976). Routes: `GET /api/books`, `GET /api/books/{slug}`, `GET /api/books/{slug}/chapters` (real text and audio status, word counts, ffprobe durations), `GET /api/books/{slug}/chapters/{n}/text`, `GET /api/books/{slug}/pages/{p}.png` (pdftoppm on demand into the container's `/tmp`, a work folder). Scripts run in the image (`./run.sh generate`, `./run.sh script`); the worker mounts the books folder with write access, the api read only. 41 pytest tests pass.
- 2026-12-22: first write routes (branch `feat/extract-and-save-text`): `POST /api/books/{slug}/chapters/extract` (runs `scripts/pdf_texto.py` per selected chapter with the page range from `capitulos.json`, into a temporary file first; skips existing texts unless `overwrite`; backup in `texto/backup/` before replacing) and `PUT /api/books/{slug}/chapters/{n}/text` (atomic write, backup first, refuses symlinks). Every changing request needs the header `X-Audiobooks: 1` and, when present, an allowed `Origin` (CSRF protection; no CORS). The api mounts the books folder with write access. Real check: chapter 2 of O Idiota (pages 37 to 52) extracted, 4031 words, starts with "Capítulo dois." and matches the first and last lines of the PDF pages.
- 2026-12-22: T3 job queue done (branch `feat/narration-jobs`): SQLAlchemy 2.1.10 and Alembic 1.20.1 (MIT, no known issues); first migration `0001_jobs` applied by the api at start under an advisory lock; table `jobs` (kind, book, JSON payload, status, progress, message, error, cancel flag, timestamps, heartbeat). Routes: `POST /api/jobs` (narrate selected chapters that have text; one active job per book; voice from the three Kokoro voices; speed 0.5 to 2.0), `GET /api/jobs`, `GET /api/jobs/{id}`, `POST /api/jobs/{id}/cancel`, `GET /api/events` (SSE, one event per change, keepalive every 15 s). Worker: `SELECT ... FOR UPDATE SKIP LOCKED`, copies the chosen chapter texts to a temporary folder, runs `texto_para_mp3_kokoro.py --progresso` (new flag: one `@progresso` line per paragraph), heartbeat and cancel check, kills the process group on cancel, requeues stale jobs (no heartbeat for 3 min) and jobs interrupted by a worker stop, then joins the book MP3. CI `api` job gets a PostgreSQL 18.7 service; 82 pytest tests pass against a real PostgreSQL.
- 2026-12-23: T1 done on `feat/add-book`: scripts and their options in English (`pdf_text.py`, `ocr_pages.py`, `clean_ocr.py`, `narrate_kokoro.py`, `join_mp3.sh`, `wav_to_mp3.sh`, `generate_book.sh`, `kokoro_sample.py`, `kokoro_benchmark.py`; `--output`, `--title`, `--from`, `--to`, `--voice`...). Their messages stay in Portuguese: the page shows them. Chapter 1 of "O Idiota" extracts byte for byte the same.
