# Prosa Books (local audiobooks with Kokoro)

Project to make free audiobooks on the user's computer from PDFs (OCR + Kokoro).

## Language

- Chat with the owner: Brazilian Portuguese.
- Everything written in the repository is in English: `README.md`, `scripts/README.md`, `specs/`, `specs/HANDOFF.md`, code comments. This overrides the owner's global pt-BR default for docs (owner decision, 2026-12-21), to make the files easy for any AI to read.
- Dates in files: `YYYY-MM-DD`.

## Documentation rules

- The root `README.md` only has the main idea, status, structure and the basic run.
- Every script is documented in `scripts/README.md`. Third party tools and where they come from are in `scripts/ENGINES.md`. When you add or change a script, update those files.
- When a tool is taken from a Git repository, write its link in `scripts/ENGINES.md`.

## Code layout

- `run.sh`: starts the app with Docker Compose (`Dockerfile`, `docker-compose.yml`, `.env.example`).
- `api/`: FastAPI app and job worker (Python package `audiobooks/`, tests in `api/tests/`).
- `web/`: Angular front end, built in the Docker image and served by the API.
- `requirements/`: pinned Python packages with hashes (`*.in` are the inputs, `*.txt` are compiled with `uv pip compile`).
- `scripts/`: scripts (text extraction, OCR, narration, joining). Every script is documented in `scripts/README.md`.

## Copyright

Books (PDF, extracted text, audio) live only in `books/`, which git ignores. Never commit, send or publish them. Use is personal.

## Book folders

Each book has `books/<slug>/` with `book.json` (title, author, kind, pages, source file name, chapter map), `source/` (the original PDF or EPUB), `text/` (clean text, `chapterNN.txt`, backups in `text/backup/`), `audio/` (`chapters/chapterNN.mp3` and `<slug>-full.mp3`) and `ocr/` (raw OCR text, scanned books only). Only `api/audiobooks/storage.py` builds these paths (spec 024). Work files (page images, logs, tests) go in `.tmp/<topic>/`.

## Hand-off between agents

This project uses `specs/` for plans and `specs/HANDOFF.md` for hand-off between agents.
1. Before any work, read `specs/HANDOFF.md` (section "Now") and `specs/README.md`.
2. When you finish or stop a task, add an entry at the top of "Tasks" in `specs/HANDOFF.md`, in the format described in that file, and update "Now".
3. Tick the task in the spec (`specs/NNN-slug/spec.md`) and update its `Status:` line and the index.

## Skills

Project skills live in `.claude/skills/` (plain Markdown, readable by any AI). Use them:
- `owasp-security`: any code that touches input, files, paths, uploads, subprocesses, SQL, HTTP or dependencies.
- `python-fastapi-best-practices`: the API, the worker, migrations and Python scripts.
- `angular-best-practices`: the Angular front end in `web/` (official Angular guide plus project rules).
- `ux-accessibility`: any screen, panel, button, dialog or style in `web/` (WCAG 2.2 AA, actions next to what they act on, no dead buttons, confirm before deleting).
- `docker-best-practices`: Dockerfile, compose files, `.dockerignore`, `run.sh`.
- `dependency-versions-and-cves`: before adding or upgrading any image, runtime or package: latest stable version from the official source and a check for known vulnerabilities.
- `spec` and `handoff`: plans in `specs/` and the hand-off file. This project writes specs in English (see "Language" above), which overrides the Portuguese default inside those skills.
