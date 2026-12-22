# 024: Book storage layout in English, one storage layer, faster CI

Status: IN PROGRESS (2026-12-22). Code, tests, CI and docs done in the worktree; the move of the owner's files (T7) waits for the owner. Branch `feat/books-storage-layout` (worktree `.claude/worktrees/feat-books-storage-layout`), PR into `develop`.
Depends on: 016 (API, worker, Compose), 022 (book page), 023 (playback positions keyed by file name)
Where to run: `api/`, `scripts/`, `docker-compose.yml`, `.env.example`, `.github/workflows/`, docs; the owner's `livros/` folder (git ignored) for the one time move

## Context (checked 2026-12-22)
- Book files live in `livros/<slug>/` on the host, mounted at `/app/books` through `BOOKS_HOST_DIR=./livros` in `.env`. The Compose default is `./books`, which is why an empty `books/` folder exists in the project root (created 2026-12-21, never written to).
- Today's layout for "O Idiota" (`livros/o-idiota/`):
  - `livro.json` (title, author, source, kind, pages) and `capitulos.json` (50 chapters: number, part, roman chapter, first and last PDF page), side by side with `o-idiota.pdf`.
  - `texto/capitulo01.txt`, `texto/capitulo02.txt` (and `texto/backup/` when a text is saved from the page).
  - `audio/capitulos/capitulo01.mp3`, `capitulo02.mp3`, `audio/o-idiota-completo.mp3` (44 min 46 s).
  - `ocr/`: empty.
  - `antigo/` (27 MB): the first translation (scanned PDF, replaced on 2026-12-21): chapter 1 text, raw OCR, chapter 1 audio and a "full" file with only that chapter. The app does not use it.
- Portuguese folder and file names are spread over the code: `api/audiobooks/{books,media,worker,writing}.py`, `scripts/gerar_livro.sh`, `scripts/pdf_texto.py` (help text), `docker-compose.yml`, `.env.example`, tests and docs (about 150 references).
- The `playback_positions` table (spec 023) keys rows by audio file name (`capitulo01.mp3`, `o-idiota-completo.mp3`); the page keeps a `localStorage` copy under the same names. Renaming files without updating these rows loses "continue where it stopped".
- Download names given to the listener (`o_idiota_capitulo_01.mp3`, `o_idiota_completo.mp3`, owner's request 2026-12-22) are separate from file names on disk.
- CI (`.github/workflows/ci.yml`) runs five jobs on every PR and on pushes to `main` and `develop`, with no path filter. `checks`, `secrets`, `api` and `web` take 7 to 18 s; `image` builds the whole Docker image (PyTorch, Kokoro, `npm ci`) with no cache and runs Trivy, and is the slow one.

## Goal
1. One folder, `books/`, with one predictable layout per book, English names, the source kept apart from generated files.
2. Every path is built in one module (a storage layer), so the rest of the code never joins folder names by hand and a different backend (for example S3) could be added later in one place.
3. The two chapters and the full book already made are moved, not generated again; saved playback positions survive.
4. CI keeps the fast checks on every PR and runs the slow image job where it matters.

## Out of scope
- An S3 (or any remote) backend: only the interface that would make it possible.
- Renaming the script files (`pdf_texto.py`, `gerar_livro.sh`...) and their Portuguese options: later PR (spec 016 T1 keeps that part). Here only the paths they read and write change.
- Moving book metadata into PostgreSQL: the JSON file in the book folder stays the source of truth (a `books/` backup is complete on its own).
- Upload of new books (spec 022 T3), "Marcar como revisado", OCR and EPUB extractors (spec 018).

## Owner decisions
- [x] D1. Layout (owner, 2026-12-22): one folder per book under `books/`:
  ```
  books/<slug>/
    book.json                  title, author, kind, pages, source file, chapters (was livro.json + capitulos.json)
    source/<slug>.pdf          the original, never written by the app
    text/chapterNN.txt         clean text, one per chapter
    text/backup/               copies made before a save
    audio/chapters/chapterNN.mp3
    audio/<slug>-full.mp3
    ocr/                       raw OCR text, created only for scanned books
  ```
- [x] D2. Cleanup (owner, 2026-12-22): delete `livros/o-idiota/antigo/`, the empty `ocr/`, the empty `books/` in the project root, and `livros/` once it is empty. Nothing is generated again. The agent confirms with the owner right before deleting `antigo/`, because it is not in git and cannot be restored.
- [x] D3. Storage (owner, 2026-12-22): files stay on the local disk now; the code talks to a storage layer so a remote store such as S3 can be added later without touching the routes or the worker.
- [x] D4. CI (owner, 2026-12-22): `checks`, `secrets`, `api` and `web` on every PR; `image` only on pushes to `develop` and `main`.
- [x] D5. Yes (owner accepted the recommendations, 2026-12-22). Image job on PRs that change the image itself (`Dockerfile`, `.dockerignore`, `requirements/**`, the image workflow): without it, a broken image (for example a Dependabot bump) is only found after the merge into `develop`. Recommendation: yes, only for those paths.
- [x] D6. Yes (owner accepted the recommendations, 2026-12-22). Download names stay in Portuguese (`o_idiota_capitulo_01.mp3`, `o_idiota_completo.mp3`), because they are for the listener, not the code. Recommendation: yes, unchanged.

## Proposal

### Storage layer (`api/audiobooks/storage.py`)
- `BookLayout`: the only place that knows folder and file names (`book.json`, `source/`, `text/chapterNN.txt`, `text/backup/`, `audio/chapters/chapterNN.mp3`, `audio/<slug>-full.mp3`, `ocr/`).
- `BookStorage` (a `Protocol`): list books, read and write the book file, read and write chapter text (with backup), list and open audio, path of the source for page images, where the worker writes audio. `LocalBookStorage` implements it on `BOOKS_DIR` and keeps today's checks: slug pattern, every resolved path must stay inside the book folder, no symlinks out.
- `books.py`, `media.py`, `writing.py`, `worker.py` and `positions.py` use the storage instead of joining paths.
- `book.json` is validated with Pydantic (`extra="forbid"`, `version: 1`): the fields of today's `livro.json` plus `chapters` (today's `capitulos.json`); `source` is a plain file name inside `source/`.

### One time move (`scripts/migrate_books_layout.py`)
- Python standard library only, run on the host: `python3 -I scripts/migrate_books_layout.py livros books` shows the plan (dry run); `--apply` does it.
- Moves (rename on the same disk, instant; no copy, no narration): PDF to `source/`, `texto/` to `text/`, `capituloNN.*` to `chapterNN.*`, `audio/capitulos/` to `audio/chapters/`, `<slug>-completo.mp3` to `<slug>-full.mp3`; writes `book.json` from the two old files and removes them only after `book.json` is written and read back.
- Refuses to overwrite anything, skips symlinks, is safe to run twice, and does not touch `antigo/` (deleted separately, D2).
- Alembic migration `0003_english_audio_names`: renames `file_name` in `playback_positions` (`capituloNN.mp3` to `chapterNN.mp3`, `*-completo.mp3` to `*-full.mp3`); downgrade does the reverse. The page's `localStorage` copies under old names are simply ignored (the database wins).
- `.env` and `.env.example`: `BOOKS_HOST_DIR=./books` (the Compose default already is).

### CI
- `.github/workflows/ci.yml`: `checks`, `secrets`, `api`, `web`; on every PR and on pushes to `main` and `develop`; `paths-ignore` for `**/*.md` and `specs/**`; `concurrency` that cancels a run when a newer commit arrives on the same PR.
- `.github/workflows/image.yml`: the `image` job unchanged (build, UID 1000, no book files inside, Trivy); on pushes to `develop` and `main`, on PRs that change `Dockerfile`, `.dockerignore`, `requirements/**` or this workflow (D5), weekly on `develop` (new CVEs) and by hand (`workflow_dispatch`).

## Acceptance criteria
- After the move, `books/o-idiota/` matches D1; `livros/`, `antigo/`, the empty `ocr/` and the old root `books/` placeholder are gone (D2).
- The book page shows the same 50 chapters; chapters 1 and 2 show their text, both audio files and the full book play and download with the same names as before (D6).
- A position saved before the move (for example chapter 1 at 12:30) still comes back after the move and a reload.
- Extracting a new chapter writes `text/chapterNN.txt`; narrating it writes `audio/chapters/chapterNN.mp3` and rebuilds `audio/o-idiota-full.mp3`. No file is written outside `books/<slug>/`.
- `grep` finds no `livros`, `livro.json`, `capitulos`, `texto/` or `-completo` left in `api/`, `scripts/*.sh` paths, Compose or `.env.example` (the Portuguese download name and UI strings stay).
- The move script: dry run changes nothing; a second `--apply` changes nothing; it refuses when a target exists.
- pytest (including path traversal and symlink cases for the storage) and Vitest pass; on a PR that only changes `.md` files no CI job runs; on a PR that changes `web/` the `image` job does not run; on the push to `develop` it does.

## Tasks
- [x] T1. Owner reviews this spec and answers D5 and D6.
- [x] T2. `storage.py` (`BookLayout`, `BookStorage`, `LocalBookStorage`) and `book.json` model, with tests.
- [x] T3. Routes, worker and writing code use the storage; `scripts/gerar_livro.sh` and `scripts/pdf_texto.py` paths and help text; Compose, `.env.example`, Dockerfile comments.
- [x] T4. `scripts/migrate_books_layout.py` with tests (dry run, apply, second run, refuse to overwrite) and Alembic `0003_english_audio_names`.
- [x] T5. CI split (`ci.yml`, `image.yml`).
- [x] T6. Docs: `README.md`, `scripts/README.md`, `AGENTS.md` (book folders section), `CONTRIBUTING.md`, `specs/README.md`.
- [ ] T7. Run the move on the owner's `livros/o-idiota/` (dry run first, shown to the owner), set `.env`, confirm and delete the leftovers (D2), rebuild with `./run.sh`, check the acceptance criteria on the real page.
- [ ] T8. Handoff entry; PR into `develop`.

## Log
- 2026-12-22: built in the worktree. `api/audiobooks/storage.py` (`BookFolder`, `LocalBookStorage`, `BookStorage` protocol, `BookFile` model for `book.json`); `books.py`, `media.py`, `writing.py`, `worker.py`, `jobs.py`, `positions.py` use it; Alembic `0003_english_audio_names`; `scripts/migrate_books_layout.py`; `gerar_livro.sh` paths; CI split into `ci.yml` and `image.yml`; docs. pytest 128 passed (with PostgreSQL), Vitest 37 passed, including storage traversal and symlink cases, the move script (dry run, apply, second run, refuse to overwrite, symlinks) and the position rename. Dry run on the owner's `livros/o-idiota/`: 7 files plus `book.json`; `antigo/` (4 files) stays for deletion.
- 2026-12-22: spec written from the owner's requests: one `books/` folder with English names and generated files kept apart from the source, a storage layer with S3 in mind, move the existing files without generating them again, delete `antigo/` and empty folders; CI image job only on `develop` and `main`.
