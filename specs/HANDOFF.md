# Handoff

Updated 2026-12-29 by Copilot SDK in VS Code (branch `docs/public-readiness`). Next agent: read this file and specs/README.md.

> **How to use this file** (for any AI or person)
> - Read "Now" before starting. Do not redo a DONE task.
> - When you finish or stop a task: add a new entry at the top of "Tasks" in the format below, and update "Now" and the date above.
> - Status: DONE (finished and checked), PARTIAL (says what is missing), NOT DONE (says why).
> - Give enough detail to continue without asking: files, branch, commit, command and result. Checked facts only.
> - Tick the task in its spec (`specs/NNN-slug/spec.md`) too.

## Now
- **IN PROGRESS (2026-12-29). Public readiness is being prepared** on branch `docs/public-readiness`, based on `develop` at `810ee4b`. Documentation review, an isolated Docker installation, and current-file privacy scans passed. The repository `klsio22/prosa-books` remains private. The owner confirmed the Git author email is public and must remain unchanged. Do not alter author metadata. The private book title appears in four historical commits and the machine path in two (one of them with hyphens instead of slashes). Owner decision (2026-12-29): publish from a NEW repository with the same name and a clean history, because GitHub keeps the old commits in `refs/pull/*` (PRs 25 to 29) after a force push; the current repository is renamed and stays private as an archive. Steps in spec 013 T7; each GitHub step needs its own approval. Never push from the old local folder to the new repository. Done on 2026-12-29: history cleaned with git-filter-repo 2.47.0 (author, dates and messages kept, hashes in this file and in `.gitleaksignore` updated), old repository renamed to `klsio22/prosa-books-archive` (private), new private `klsio22/prosa-books` with `main`, `develop` and `docs/public-readiness`. PR numbers up to 29 refer to the archive. Missing: merge `docs/public-readiness`, final check, public-only settings, visibility. Other open work: scanned PDF OCR (spec 018 T4), the conversion queue (spec 029, D3 and D4 open), and spoken titles for chapters named only by a number.
- **Names after the rename (2026-12-24).** Changed: brand and page title \"Prosa Books\"; Docker Compose project `prosa-books` (`name:` in `docker-compose.yml`; the project folder name no longer matters to Docker); containers `prosa-books-api-1`, `-worker-1`, `-db-1`; image `prosa-books-app:local`; volumes `prosa-books_db-data` and `prosa-books_models`; GitHub repository `klsio22/prosa-books`, `origin` is `https://github.com/klsio22/prosa-books.git`. Deliberately NOT changed (the code and the data inside use them): Python package `audiobooks`, database name and user `audiobooks`, header `X-Audiobooks`, browser storage keys `audiobooks.*` (changing them would lose the owner's theme and text size), Angular project `audiobooks`. Specs and older handoff entries keep the old names on purpose: they are history.
- **The first `./run.sh` after the rename moves the data** (`scripts/migrate_project_volumes.sh`, called by `run.sh`): stops the old containers (`docker compose -p audiobooks down`), copies `audiobooks_db-data` (database: reading places, reviews, jobs, positions) and `audiobooks_models` (voices, 2.2 GB) to `prosa-books_db-data` and `prosa-books_models`, then starts the new app. Refuses while a narration runs. `books/` is a bind mount and is never touched. The OLD volumes and the old image `audiobooks-app:local` stay until the owner says they can go (`docker volume rm audiobooks_db-data audiobooks_models`). Rollback: `docker compose -p audiobooks up -d` with the files of a commit before the rename. Tested with made-up volumes (database copied and reopened, owners kept, refuses while running, never overwrites); NOT yet run on the owner's real volumes.
- **When the owner renames the project folder** (`.../www/audios-books` to something else): Docker keeps working (fixed project name); `books/` and `.env` move with the folder; a `docker compose` started from the new path after the move needs nothing else. Things that hold the old absolute path: Claude Code memory (copy `memory/` to the new project folder), `.claude/settings.local.json` (git ignored, may name the old path), the `bind` source of the running containers (it is `./books` resolved at start: run `./run.sh` again after moving), and the test scripts in `.tmp/` (relative, fine). Update this file first thing in the new folder.
- Everything of `feat/reader-interface` (specs 020, 027, 028) is merged into `develop` (PR 23) and `main` (PR 24). The old folder `livros/` is gone.
- Books mount (2026-12-23): `docker-compose.yml` uses the long bind syntax with `create_host_path: false`. The project is on an external disk; at boot Docker started the containers before it was mounted and created an empty mount point as root. Now the containers fail instead: mount the disk and run `./run.sh`. Checked with a throwaway project (missing folder on create and on start: error, no folder created).
- Browser checks: they must not press play or turn pages on the owner's book without putting the saved position back (table `playback_positions`).
- State (2026-12-22): PRs 1 to 15 are merged into `develop`, and `develop` was merged into `main` by the long-lived release PR 16 (merge commit). The app runs with `./run.sh` at http://127.0.0.1:8765/: Angular, FastAPI, PostgreSQL 18 and a worker in Docker.
- Works from the page: library and book page with real data only; 50 chapters by part; extract the text of selected chapters (`pdf_texto.py`); review beside the PDF page and save (backup in `text/backup/`); choose voice and speed; narration job queue in the database with live progress (SSE) and cancel; play and download (`o_idiota_capitulo_01.mp3`); resume where the audio stopped (spec 023); wide desktop layout, responsive on phones.
- Test book "O Idiota": chapters 1 and 2 have text and audio (22 min 42 s and 22 min 04 s), full book file 44 min 46 s. Chapter 2 was extracted and narrated by the app's own queue.
- Spec 026 "Marcar como revisado" DONE (2026-12-22), the owner tries it.
- Spec 019 T2 (voice and speed saved per book, in `book.json`) DONE (2026-12-22). New favicon (`web/public/favicon.svg`, open book with sound waves; the Angular default `favicon.ico` is gone).
- Branch flow (owner, 2026-12-22, updated the same day): work is committed straight on `develop` (no feature branches, no PRs per feature), with the spec and handoff updates in the same commits. A release PR `develop` into `main` stays open and is merged with a merge commit when `develop` is stable (PR 16 was the first; open a new one for the next cycle). Ruleset `protect-main-develop` (active) blocks deletion and force pushes on `main` and `develop`; the owner (repository admin) can bypass. Prefer `git revert` over rewriting `develop`.
- Owner rules: plan in Portuguese and wait for an explicit "ok" before acting; handoff and spec updates go in the same commits as the work; commits only with the owner's identity, no AI co-author; no em or en dashes; toasts only for success, warning and error.
- Git: `origin` is HTTPS without credentials. Fetch and push by SSH: `git fetch git@github.com:klsio22/prosa-books.git develop:refs/remotes/origin/develop`, `git push git@github.com:klsio22/prosa-books.git <branch>`. `gh pr edit` fails: use `gh api -X PATCH repos/klsio22/prosa-books/pulls/<n>`. Worktrees go in `.claude/worktrees/<branch-with-dashes>`, created with `--no-track` from `origin/develop`. Stacked PRs: rebase the next one with `git rebase --onto`.
- Docker on this machine: `/etc/docker/daemon.json` has `"bridge": "none"`, `"ip-forward": false`, `"iptables": false` (owner's setting, do not change). Builds use `build.network: host`; downloading models needs `docker run --network host`. The `audiobooks_models` volume has the Kokoro model, three voices and the samples.
- Tests: 92 pytest (against PostgreSQL) and 37 Vitest. Local PostgreSQL for tests: `docker network create audiobooks-test`, a `postgres:18.7-trixie` container with `--network audiobooks-test -p 127.0.0.1:55432:5432`, then `TEST_DATABASE_URL=postgresql://test:test@127.0.0.1:55432/test`. CI: gitleaks, ruff, pytest, pip-audit, Angular build and tests, `npm audit`, image build with Trivy, and a check that `requirements/image.in` still resolves.
- Dependabot targets `develop` and ignores majors. Dependabot only edits `requirements/kokoro.txt`: after merging its PRs, compile `image.txt`, `api.txt` and `dev.txt` again (commands in each `.in` header) or the image keeps the old versions. `curated-transformers`, `curated-tokenizers` and `spacy-curated-transformers` cannot move (PR 17 closed, see the top task); `mpmath` and `tokenizers` stay pinned to versions that `sympy` and `transformers` accept; Dependabot security updates are off in the GitHub settings. Alert #27 (Pillow, `requirements/ocr.txt`) closes by itself on the next scan of `main`: that file is gone since PR 16. Code scanning and secret scanning are off (paid on private repositories; spec 013 checklist).
- gitleaks: rule "generic-api-key" flags lists of file names in tests; add `# gitleaks:allow` on that line. Screenshots: headless Chrome `--screenshot` captures too early because of the SSE stream; use puppeteer-core waiting for a selector.
- Do not touch: the owner's book files (only the spec 024 move, as planned and confirmed), the Docker volumes `audiobooks_db-data`, `audiobooks_models`, `prosa-books_db-data` and `prosa-books_models` (the owner's data), and the page images in `.tmp/interface/` and `.tmp/ocr/`. Worktrees of PRs 12 to 15 and their local branches were removed on 2026-12-22.

## Tasks

### 2026-12-29 · 013 · docs/public-readiness · Public repository readiness · PARTIAL · Copilot SDK in VS Code
- Done: updated the README flow to include EPUB; removed the obsolete first-interface security note; corrected CI documentation; removed the private book title and machine path from the current handoff and conversion-queue spec; updated spec 013, spec 029, the index, and this handoff. The owner confirmed that the Git author email is public and should stay unchanged.
- Files: `README.md`, `SECURITY.md`, `CONTRIBUTING.md`, `specs/013-publish-on-github/{spec.md,execucao.en.md}`, `specs/029-conversion-queue/spec.md`, `specs/README.md`, this file.
- Commits/branch: `docs/public-readiness`, one commit on top of `develop` (committed on 2026-12-29 at the owner's request).
- How I checked: `git diff --check` passed; current tracked-file search found no private book title, machine path, or email-shaped strings other than the SSH host syntax; `git ls-files` found no book or media files. Gitleaks v8.30.1, pinned to the CI digest, scanned 94 commits and reported no leaks. Clean installation from the `develop` clone with `./run.sh` succeeded; `curl -fsS http://127.0.0.1:8776/api/health` returned `{"status":"ok","database":"ok","version":"0.1.0"}`; API and database were healthy, worker was up, API ran as UID 1000, and the host port was bound only to `127.0.0.1`. The image contained no PDF, EPUB, MP3, WAV, or M4B files. Removed only the test clone, its containers, networks, volumes, and image.
- Missing: the new repository with the clean history (spec 013 T7). The Git author email remains unchanged. Public-only repository settings and the visibility change are still pending.

### 2026-12-24 · 013 · chore/rename-to-prosa-books · rename the project to Prosa Books · DONE (local branch, not pushed; the owner runs ./run.sh) · Claude Opus 5.6
- Done: new name in the page (brand, tab titles, favicon title), API title, README, AGENTS.md, CONTRIBUTING, compose (`name: prosa-books`, image `prosa-books-app:local`), `run.sh` (volume and image names), CI image job; new script `scripts/migrate_project_volumes.sh` and the step `migrate_old_project` in `run.sh`; GitHub repository renamed to `klsio22/prosa-books` (same repository, private) and `origin` changed; the 8 README pictures taken again with the new name.
- Files: `web/src/{index.html,app/strings.ts,app/app.routes.ts}`, `web/public/favicon.svg`, `api/audiobooks/main.py`, `api/tests/{conftest,test_page}.py`, `docker-compose.yml`, `run.sh`, `scripts/migrate_project_volumes.sh`, `scripts/README.md`, `README.md`, `AGENTS.md`, `CONTRIBUTING.md`, `.github/workflows/image.yml`, `.github/ISSUE_TEMPLATE/config.yml`, `docs/screenshots/*.png`, specs 013 and this file.
- Commits/branch: `chore/rename-to-prosa-books` (on top of `docs/readme-screenshots`).
- How I checked: ruff clean, pytest 208, Vitest 81, `ng build` with no warnings; `docker compose config` gives project `prosa-books`, image `prosa-books-app:local`, volumes `db-data` and `models`; the migration script and the `run.sh` step tested with made-up volumes and a made-up old project (copy, owners and modes kept, database reopened with its table, refuses while running containers or a running narration, never overwrites, second run does nothing, a failed copy removes the incomplete volume); a bug found by that test: the app image runs as user 1000, so the copy runs as root in a throwaway container. Screenshots: a copy of the new image served the page with the new title.
- Missing: the owner runs `./run.sh` (no narration running) and checks that the books, positions and reviews are as before; then, when the owner says so, delete the old volumes and the old image. Then rename the folder (see "Names after the rename"). The public repository step is still ahead.

### 2026-12-24 · 013, 021 · docs/readme-screenshots · README screenshots, chapters button above the job bar · DONE (PR into `develop`, the owner merges) · Claude Opus 5.6
- Done: section "Screenshots" in `README.md` with 8 pictures in `docs/screenshots/` (about 1.6 MB), all made with "Dom Casmurro" (public domain, Project Gutenberg 55752) in a separate copy of the app, never with the owner's books. Found and fixed while taking them: on desktop the floating "Capítulos" button covered the start of the job bar text (`--lift` on the button and its window, `reader.ts` `lift`, test in `reader.spec.ts`).
- Files: `README.md`, `docs/screenshots/*.png`, `web/src/app/features/reader/{reader.ts,reader.html,reader.css,reader.spec.ts}`.
- Commits/branch: `docs/readme-screenshots` from `develop`.
- How I checked: Vitest 81, `ng build` with no warnings; every picture looked at: no paths, no personal data, no owner books; the button is 38 px above the job bar at 1366 x 800.
- To take them again (for example after the project is renamed): the separate copy is the compose project `shots`: `BOOKS_HOST_DIR=$PWD/.tmp/screenshots/library AUDIOBOOKS_PORT=8771 docker compose -p shots -f docker-compose.yml -f .tmp/screenshots/override.yml up -d` (own database, image `audiobooks-app:shots`, the models volume read only; rebuild that image with `build api` after code changes), `ng serve --port 4302 --proxy-config .tmp/screenshots/proxy.json` in `web/`, then `node .tmp/ux-check/readme-shots-1.mjs` (while a narration runs) and `readme-shots-2.mjs`; pictures go to `.tmp/screenshots/final/`. Stop with `docker compose -p shots ... down`. None of this touches the `audiobooks-*` containers or volumes.
- Missing: nothing; the pictures were taken again with the new name on 2026-12-24 (see the rename task).

### 2026-12-23 · 029 · spec for the queue of chapters to convert · DONE (spec only, no code) · Claude Opus 5.6
- Done: `specs/029-conversion-queue/spec.md` from the owner's request, with real conversion times; line in the index.
- Commits/branch: `feat/add-book`, goes in its PR into `develop`.
- Missing: the owner answers D3 and D4. Build it on its own branch.

### 2026-12-23 · 018 T6 · feat/add-book, stage 3: download a book as an EPUB · DONE · Claude Opus 5.6
- Done: `GET /api/books/{slug}/export.epub` and "Baixar em EPUB" in the panel "Saída" of the settings page, with the list of chapters that stay out. Also fixed: on phones the top bar was 37 px too wide while it showed the database warning.
- Files: `api/audiobooks/{exporting,main,naming,titles}.py`, `api/tests/test_exporting.py`, `web/src/app/features/book/*`, `web/src/app/{app.css,strings.ts}`, `web/src/app/core/books.service.ts`, docs.
- Commits/branch: `feat/add-book`, the commits right after `551aaed`.
- How I checked: pytest 208, Vitest 80, ruff clean, `ng build` with no warnings; "O Idiota" exported from the isolated library: 51 chapters equal to the texts, and `epub_text.py` reads the file back; Playwright `.tmp/ux-check/stage3.mjs` (light, dark, phone): axe no violations, no overflow. Files in `.tmp/add-book/stage3/`.
- Missing: `epubcheck` was not run (needs Java). The owner has not tried the download yet: their app was built before it (they tried adding a real EPUB on 2026-12-23: fine).

### 2026-12-23 · 018, 022 T3 · feat/add-book, stage 2: add a book (PDF with text, EPUB), delete a book · DONE (owner reviews) · Claude Opus 5.6
- Done: page `/adicionar`, API `adding.py`, scripts `pdf_chapters.py`, `epub_text.py`, `text_filter.py`, `pdf_text.py` rewritten for other books, "Excluir livro", removed pieces shown in the review, EPUB books without page images in the settings page and the reader. Details in the logs of specs 018 and 022. No new dependency.
- Files: `api/audiobooks/{adding,books,deleting,main,storage,titles,writing}.py`, `api/tests/{makers,test_adding,test_extractors,test_books,test_titles,test_writing}.py`, `scripts/*`, `.github/workflows/ci.yml` (poppler for the tests), `web/src/app/features/{add,book,library,reader}/*`, `web/src/app/{app.css,app.routes.ts,strings.ts}`, `web/src/app/core/books.service.ts`, `web/src/app/shared/confirm-dialog.ts`, docs.
- Commits/branch: `feat/add-book`, the commits right after `12c732e`.
- How I checked: pytest 202, Vitest 79, ruff clean, `ng build` with no warnings; the 50 chapters of "O Idiota" identical to the old script (`.tmp/add-book/regress.py`); scripts also run in the app image; Playwright `.tmp/ux-check/stage2.mjs` (pdf, dark, phone) on an isolated library (uvicorn on 8770, `ng serve` on 4301, test database): axe no violations, screenshots in `.tmp/add-book/stage2/`.
- Missing: owner review with real EPUBs; `./run.sh` to put it in the running app; EPUB export; OCR.
- Watch out: a shared `appButton` with a template reference needs `{ read: ElementRef }` in `viewChild` (that is what broke the focus of the confirmation dialog).

### 2026-12-23 · 013, 016, 024, 027, 028 · feat/add-book, stage 1: small fixes · DONE (owner reviews) · Claude Opus 5.6
- Done: scripts and options renamed to English (messages stay in Portuguese); shared `[appMenu]`, `[appSidePanel]`, `app-status`, `[appCard]`; reader link "Ajustes do livro"; statuses, README and this file brought up to date. Found and fixed: `/api/books/{slug}/reading` answered 500 on the owner's database, because migration 0005 had run there before the `paragraph` column was added to it; migration `0006_reading_places_paragraph` adds it.
- Files: `scripts/*`, `run.sh`, `api/audiobooks/{config,joining,worker,writing}.py`, `api/audiobooks/migrations/versions/0006_reading_places_paragraph.py`, `api/tests/*`, `web/src/app/shared/{menu,side-panel,status-pill,card,panels.spec}.ts`, `web/src/app/{app.*,strings.ts}`, `web/src/app/features/{reader,book}/*`, `web/src/styles.css`, docs.
- Commits/branch: `7a3d6fe`, `2480d9a`, `a004e06`, `12c732e`, `feat/add-book`.
- How I checked: ruff clean; pytest 170; `ng build` with no warnings; Vitest 72; chapter 1 extracted with the old and the new script: identical; Playwright `.tmp/ux-check/stage1.mjs` and `stage1b.mjs`: axe no violations. Screenshots in `.tmp/add-book/stage1/`.
- Missing: owner review; `./run.sh` to put it in the running app and apply migration 0006.
- Watch out: never change a migration that may have run anywhere: write a new one.

### 2026-12-22 · 027 · Reader remembers the page (paragraph) inside the chapter · DONE (owner reviews) · Claude Opus 5.5
- Update: fixed a double page turn on play (read along followed the player's first 0 s before the resume seek). `audioTime` is `null` until the player reports, `setListening()` resets it, and `onTime` ignores players not yet settled (`settledPlayers`, set after `applySeek`) or seeking. Checked with `.tmp/ux-check/play-turn.mjs` (no turn when already on the page, one turn otherwise) and Vitest 69.
- Done: `paragraph` (0 to 100000, default 0) added to migration 0005 (not yet run on the owner's database, so changed in place), the model and the reading route. `ReadingPlaceService.save(book, chapter, paragraph)`: localStorage at once, API at most every 2 s (trailing send), `flush(true)` with keepalive on page hide; `load` returns `{chapter, paragraph}`. Reader: `trackParagraph()` after each spread change and finished turn (wide: first paragraph that starts on the spread) or 250 ms after scrolling (phone: first paragraph below the top bar); `measure(true)` now goes to the spread of `paragraphAt` (phone: scrolls to it) instead of spread 0, so the saved place opens once and font, spacing or window changes keep the paragraph; a chapter picked from the panel saves paragraph 0.
- Files: `api/audiobooks/{reading.py,models.py}`, `api/audiobooks/migrations/versions/0005_reading_places.py`, `api/tests/test_reading.py`, `web/src/app/core/reading-place.service{,.spec}.ts`, `web/src/app/features/reader/{reader.ts,reader.spec.ts}`, spec 027, this file.
- Commits/branch: none yet, `feat/reader-interface`.
- How I checked: ruff clean; pytest 169; `ng build` with no warnings; Vitest 69 (merge with old local copies without paragraph, throttled API saves); Playwright `.tmp/ux-check/page-place.mjs` (1366: same spread and paragraph after reload, bigger text keeps the paragraph on screen; 390: same paragraph after reload) and `opening.mjs` again (axe clean, no errors). Screenshots in `.tmp/reading-place/`.
- Missing: owner review; `./run.sh` so migration 0005 runs (until then only the local copy works).
- Watch out: if migration 0005 ever ran on a database before this change, it would lack the `paragraph` column; it has not run anywhere but the test database.

### 2026-12-22 · 027 / 023 · Reader resumes the chapter audio · DONE (owner reviews) · Claude Opus 5.5
- Update (owner): with a saved position the primary button reads "▶ Retomar de onde parou" plus the time and a secondary "Ouvir do início" (`playFromStart()`, pending seek 0) sits beside it; strings `reader.resume` and `reader.fromStart`. Checked: Vitest 68, `.tmp/ux-check/resume-button.mjs` at 1366 light and dark and 390 (axe no violations, start over at 0 s), screenshots in `.tmp/resume-button/`.
- Done: the reader's `<audio appResume>` saved positions but had no `[startAt]`, so it always started at 0. `reader.ts` now loads `PlaybackService.load(slug)` with the book (`Loaded.positions`), `resumeAt(chapter)` takes the newer of the loaded copy and the local copy (kept fresh by the player), the audio gets `[startAt]="resumeAt(c)"`, and the play button shows "· continuar de X" (`STRINGS.book.resumeFrom`) when there is a saved second. Sentence clicks and "Ouvir daqui" still seek after the restore (`applySeek`).
- Files: `web/src/app/features/reader/{reader.ts,reader.html,reader.spec.ts}`, spec 027, this file.
- Commits/branch: none yet, `feat/reader-interface`.
- How I checked: `ng build` with no warnings; Vitest 68 passed (new: button text and the player seeks to the saved 125 s on load; the clicked sentence test still passes); Playwright `.tmp/ux-check/resume.mjs`: play, move to 120 s, close, reload, button "continuar de 2 min 00 s", resumed at 121 s; the owner's saved position for chapter 1 (281.5 s) was read before and put back after.
- Missing: owner review.
- Watch out: browser checks that play audio change the owner's saved positions in the database; keep them aside and put them back, as `resume.mjs` does.

### 2026-12-22 · 027 · Reader remembers the last chapter opened · DONE (owner reviews) · Claude Opus 5.5
- Done: owner asked for the database and the browser. API: migration `0005_reading_places` (`book_slug` key, `chapter` 1 to 999, `updated_at`), model `ReadingPlace`, `api/audiobooks/reading.py` with `GET /api/books/{slug}/reading` (null when never opened) and `PUT` (`{"chapter": n}`, must be a chapter of the book, `X-Audiobooks` header, extra fields refused). Web: `ReadingPlaceService` (localStorage `audiobooks.reading.<slug>` plus the API, the newer wins, a failing API is ignored); the reader loads it with the book and opens it (falls back to the first chapter with text), and saves on every chapter picked in the panel.
- Files: `api/audiobooks/{reading.py,models.py,main.py}`, `api/audiobooks/migrations/versions/0005_reading_places.py`, `api/tests/{test_reading.py,conftest.py}` (the fixture drops the new table), `web/src/app/core/reading-place.service{,.spec}.ts`, `web/src/app/features/reader/{reader.ts,reader.spec.ts}`, spec 027, this file.
- Commits/branch: none yet, `feat/reader-interface`.
- How I checked: ruff clean; pytest 169 passed with `TEST_DATABASE_URL`; `ng build` with no warnings; Vitest 67 passed (service merge rules, reader saves and reopens chapter 2); Playwright `.tmp/ux-check/lastchapter.mjs`: chapter II picked, reload, chapter II again, no page errors (only the local copy, the Docker API is older).
- Missing: owner review; `./run.sh` to rebuild the app so the migration and the route exist (not during a narration). Until then the browser shows a 404 for `/reading` in the network log and only the local copy works.
- Watch out: reader tests clear `audiobooks.reading.livro-teste` before each test.

### 2026-12-22 · 027 T6 · Book opening animation from the shelf · DONE (owner reviews) · Claude Opus 5.5
- Done: own layer instead of View Transitions (the reader's chapter loads after the route opens). `BookOpening` service + `app-book-opening` layer in `app.html`; library intercepts plain clicks on `a[data-open]` (cover and "Ler") with a capture listener on the case, links keep `routerLink`/`href`. Open: cover from the shelf to the middle, turns on the spine, page fills the screen, navigate, fade when `app-reader article.book` shows (1.5 s max), then the reader's `.bar`, `.fab`, `.dock`, `.turn` fade in (hidden by `html[data-book-opening]`). Back: on `NavigationStart` from `/ler/<slug>` to `/`, a page covers the screen until the shelf calls `closeInto`; the book closes and lands on its place (measured from the cover as seen, perspective corrected; lands within 1 px at 1366). The slug from the URL is checked against the slug pattern before it goes into a selector.
- Files: `web/src/app/shared/book-opening{,.spec}.ts` (new), `web/src/app/app.{html,ts}`, `web/src/app/features/library/{library.html,library.ts}`, spec 027, this file.
- Commits/branch: none yet, `feat/reader-interface`.
- How I checked: `ng build` with no warnings; Vitest 63 passed (reduced motion not taken, modified clicks not taken, repeated clicks run once, waiting for the shelf after the reader); Playwright `.tmp/ux-check/opening.mjs` at 1920, 1366 light and dark, 390, reduced motion: reader opens (about 1.15 s, 0.22 s reduced), layer empty after, bar opacity 1, books visible again after the way back, axe no violations, no console errors; `.tmp/ux-check/closing.mjs` logs the landing frame by frame. Frames in `.tmp/book-opening/`.
- Missing: owner review.
- Watch out: the layer uses `ViewEncapsulation.None` with `bo-` classes (parts are made in code). If the reader stops rendering `article.book`, change `READER` in `book-opening.ts`.

### 2026-12-22 · 020 · Audio check removed, Whisper only for read along timing · DONE (owner reviews) · Claude Opus 5.5
- Done: owner decision spec 020 D3 (the check list was almost all Whisper spelling: digits, hyphens, words that sound alike). `scripts/check_audio.py` writes only `chapterNN.timing.json`. API: report route and `checkIssues` removed, `check_path` renamed `old_check_path` (only deleted with the audio), the job kind stays `check` (no migration) and the model is optional (small, or medium when only medium is downloaded); `/api/whisper-models` kept so the reader offers the job only with a model. Reader: report panel, "Conferência: N diferença(s)" and the model picker removed; the Áudio menu shows "Preparar o acompanhamento da leitura" with a note, only when the chapter has audio and no timing. Job strings renamed (`timing*`). Spec 027 D8 answered (align with Whisper).
- Files: `scripts/check_audio.py`, `api/audiobooks/{checks,jobs,worker,books,deleting,storage}.py`, `api/tests/test_checks.py`, `web/src/app/features/reader/{reader.ts,reader.html,reader.css,reader.spec.ts}`, `web/src/app/core/{books,jobs}.service.ts`, `web/src/app/strings.ts`, `web/src/app/shared/job-bar.ts`, `web/src/app/features/book/book.ts` (toasts), `scripts/README.md`, `scripts/ENGINES.md`, specs 020, 027, `specs/README.md`, this file.
- Commits/branch: none yet, `feat/reader-interface`.
- How I checked: ruff clean on the changed files; pytest 167 passed (with `TEST_DATABASE_URL` on the `audiobooks-test-db` container); `ng build` with no warnings; Vitest 59 passed; Playwright `.tmp/ux-check/nocheck.mjs` (chapters mocked without timing) at 1366 light and dark and 390 px: the button shows, no select, no check panel, axe no violations, no console errors; screenshots in `.tmp/no-check/`.
- Missing: owner review. The running Docker app still has the old API until `./run.sh` rebuilds it (do not run it during a narration). Old `chapterNN.check.json` files stay on disk until that chapter's audio is deleted.
- Watch out: `ruff check ../scripts` shows old errors in other scripts (not in CI); check only the changed files.

### 2026-12-22 · 028 · Shared UI components: every button is one component · DONE (owner reviews) · Claude Opus 5.5
- Done: `web/src/app/shared/button.ts` (`button[appButton], a[appButton]`, variants primary, secondary, danger, danger-outline, ghost; sizes sm, md, lg; `icon`; chosen look from `aria-pressed`/`aria-checked`; tint variables `--btn-fg/bg/border/hover`), `back-link.ts` (arrow and words, `compact`), `choice-group.ts` (fieldset with real radios as pills, `boxed`), `stepper.ts` (A− value A+ in a fieldset), `button.spec.ts`. Every button moved: reader (top bar, menus, page turn arrows, chapters button, panels, dock), settings page, bookcase, app bar, toast, job bar, confirm dialog, text size, theme choice. Old `.btn*` (styles.css), `.icon-btn`, `.tool` look, `.back`, `.danger-outline` and page `.btn` overrides removed. `styles.css`: `@layer base, components;` (shared styles in `components`, page CSS always wins), `output { display: block }`. Sonar: job bar output renamed `cancelJob`; `<output>`, `<dialog popover>` menus, dock `<section>`, fieldsets. Reader dock 76rem wide (open player fits one line), menus `box-sizing: border-box`, shared text size labeled "Tamanho do texto do site".
- Files: `web/src/app/shared/{button,back-link,choice-group,stepper,button.spec,text-size,theme-toggle,toast-stack,job-bar,confirm-dialog}.ts`, `web/src/app/features/{reader,book,library}/*.{html,ts,css}` and specs, `web/src/app/{app.html,app.ts,app.css,app.spec.ts,strings.ts}`, `web/src/styles.css`, spec 028 (new), `specs/README.md`, this file.
- Commits/branch: none yet, `feat/reader-interface`; mixed in the same files with the other chat's uncommitted work (bookcase, font, settings page), owner's choice.
- How I checked: `ng build` with no warnings; Vitest 59 passed; Playwright `.tmp/ux-check/ui.mjs` at 1920, 1366 light and dark, 390 px: axe no violations on library, theme menu, settings, reader, reader menu, audio menu; arrow keys change the font choice; no console errors. Screenshots `.tmp/ui-components/`. IDE diagnostics: no Sonar warnings left in `job-bar.ts`, `reader.html`, `book.html` as shown.
- Missing: owner review (spec 028 T5); next shared pieces (T6: popover window, side panel, status pill, panel card).
- Watch out: Angular compiles custom properties in component styles as `--%NS%name` (namespace placeholder, empty by default): the theme variables still resolve (checked on the page). Kept on purpose (Sonar may still flag them): `tabindex="0"` on the reader text and the sentence click without a key handler; reasons in spec 028 T3.

### 2026-12-22 · 027 · Reader dock buttons, one height and soft style · DONE · Claude Opus 5.5
- Done: the dock buttons ("Ouvir este capítulo", "Conferência", "Áudio", "Fechar player", "Narrar este capítulo") had three heights and the app wide hard shadow (`.btn` 3 px, `.btn.small` 2rem and 2 px). In the reader dock they now share one height (2.75rem, 50 px with the 18 px base; 2.5rem on phones), one font size and padding, pill shape like the chapters button, a thin `--muted` outline, no hard shadow; play is filled with the accent and a soft shadow; hover tints, click shrinks a little; reduced motion: no shrink. Phones: play takes the first row, the tools share the second (the dock was three rows, 195 px, and covered the chapters button; now 125 px). The global `.btn` in `web/src/styles.css` is unchanged. Duplicate selectors from the previous task merged and the reduced motion block shortened, so `reader.css` stays under the 10 kB component budget.
- Files: `web/src/app/features/reader/reader.css`, spec 027 log, this file.
- Commits/branch: none yet, `feat/reader-interface` (owner reviews first).
- How I checked: `ng build` with no warnings; Vitest 57 passed; Playwright `.tmp/ux-check/dock.mjs` (heights and rows at 1920, 1366 light and dark, 390 px; axe on the dock: no violations) and `.tmp/ux-check/window.mjs` again (all four runs, no console errors). Screenshots `.tmp/chapters-window/dock-*.png`, `390-page.png`.
- Missing: the owner tries it.
- Watch out: `reader.css` is close to the 10 kB warning budget in `web/angular.json` (10.0 kB): new reader styles may need a split file or a budget change.

### 2026-12-22 · 027 · Chapters window and popover animations in the reader · DONE · Claude Opus 5.5
- Done: the chapters panel (`#chapters-panel`) is a small window anchored to the "Capítulos" button (bottom left on wide screens; on phones above the button, on the right) instead of a full height drawer on the opposite side; it scales up out of the button with a small overshoot and fades back on close. Every reader popover animates with `@starting-style` and `transition-behavior: allow-discrete` (no script): top bar menus (`.menu`) drop from the top right, dock menus (`.dock-menu`) rise from the bottom right, the check report (`.side`) slides in from the right, backdrops fade. The button shows a pressed state while its window is open (`.fab:has(+ #chapters-panel:popover-open)`) and shrinks a little on click. Reduced motion: only a short fade.
- Files: `web/src/app/features/reader/reader.css`, spec 027 log, this file. `reader.ts` and `reader.html` untouched.
- Commits/branch: none yet, `feat/reader-interface` (owner reviews first).
- How I checked: `ng build` clean; Vitest 57 passed; Playwright `.tmp/ux-check/window.mjs` through `ng serve --port 4300` at 1920, 1366, 390 px and reduced motion: mid animation scale about 0.76, ends at `none`, close keeps the window shown while it fades, focus returns to the button, picking a chapter closes the window and opens it, axe no violations, no console errors. Screenshots in `.tmp/chapters-window/`.
- Missing: the owner tries it on http://127.0.0.1:4300/ler/o-idiota.
- Watch out: the window needs `box-sizing: border-box` (the popover padding pushed it off the left edge on phones). The "Aa" menu shows "Tamanho do texto" twice (the reader's own A−/A+ row and the new shared one from the other chat): not changed here.

### 2026-12-22 · 027 D6 · Page curl in the reader · DONE · Claude Opus 5.5
- Done: own page turn with a corner fold (owner chose option B over a library): `page-curl.ts` computes the fold (flat part, back of the leaf with a CSS matrix, shades, corner clamp); the reader draws two text copies over the book while a page turns; buttons, arrow keys and read along use it; an outer corner can be dragged with the mouse or a finger (past the spine turns, before lays back, tap turns); reduced motion stays instant. Library research recorded in spec 027 D6.
- Files: `web/src/app/features/reader/{page-curl.ts,page-curl.spec.ts,reader.ts,reader.html,reader.css}`, spec 027, this file.
- Commits/branch: `feat/reader-interface`.
- How I checked: `ng build` clean; Vitest 53 passed; Playwright script `.tmp/ux-check/flip.mjs` through `ng serve --port 4300`: turns, cancel, reduced motion, no console errors, axe no violations at 1920, 1366, 390 px; screenshots in `.tmp/page-flip/`.
- Then (same day): the turning leaf made the page scroll (owner's screenshot); `.stage` now clips it on wide screens (`overflow: clip`). PR from `feat/reader-interface` into `develop` opened at the owner's request.
- Missing: the owner tries it on http://127.0.0.1:4300/ler/o-idiota (or after `./run.sh` on 8765).
- Watch out: `reader.ts` and `reader.html` were already not Prettier formatted (Prettier is not in CI); only the new files were formatted.

### 2026-12-22 · deps · Dependabot PRs 17 to 21 and requirements compiled again · DONE · Claude Opus 5.5
- Done: PR 17 (`curated-transformers` 0.1.1 to 0.9.1) closed with a comment: Kokoro 0.9.4 pulls misaki, which pulls `spacy-curated-transformers` 0.3.1 (accepts only `curated-transformers` 0.1.x and `curated-tokenizers` 0.0.x); the 2.x line (`spacy-curated-transformers` 2.1.2, `curated-transformers` 2.0.1, `curated-tokenizers` 2.0.1) needs thinc 9.0 to 9.1, which spaCy 3.8.21 excludes (`thinc!=9.*`). The app narrates in Portuguese (espeak), so that plugin is installed but unused; no known advisory. The owner merged PRs 18 to 21 into `develop`; `origin/develop` merged into `feat/reader-interface` (`1f2f415`, no conflicts); `image.txt`, `api.txt` and `dev.txt` compiled again so the image really gets packaging 24.2, markupsafe 3.0.4, tqdm 4.70.2 and filelock 4.7.0 (no other version changed).
- Files: `requirements/{image,api,dev}.txt`, this file.
- Commits/branch: `1f2f415` (merge), `48ddbc3` (requirements), this handoff commit; all on `feat/reader-interface`, pushed.
- How I checked: `uv pip compile` tests without writing files for the 2.x line (conflict above); ruff clean and pytest 166 passed with the new pins in `.tmp/venv-api`; `./run.sh` rebuilt the image with no job queued (first run failed recreating the api container, "No such container", second run fine; volumes untouched); inside the worker the four packages have the new versions, faster-whisper 1.2.1, Kokoro 0.9.4, both Whisper models ready; Whisper small transcribed 20 s of chapter 1 through `check_audio.decode` (59 words, 9.4 s).
- Missing: optionally add an `ignore` for the three curated packages in `.github/dependabot.yml` (Dependabot reads it from `main`) if it opens them again.
- Watch out: `faster_whisper.decode_audio` still fails with the installed PyAV (`metadata_errors`); use `check_audio.decode` (ffmpeg), as since `471b68d`.

### 2026-12-22 · 020, 027 · Whisper check, read along and reader style · PARTIAL · Claude Opus 5.5
- Done (logged here from the previous chat's summary; that chat did not write this entry): Whisper check (`scripts/check_audio.py`, faster-whisper 1.2.1, alignment with difflib; worker job kind `check`; routes `GET .../chapters/{n}/check`, `.../timing` and `/api/whisper-models`; Small or Medium chosen in the page, default medium; models pinned by revision and hash in `api/audiobooks/model_files.json`, downloaded by `./run.sh` and `./run.sh models`; `.env` has `WHISPER_MODELS=small,medium` and `FETCH_NETWORK=host` on this machine). Read along: the spoken sentence is marked and the page turns by itself, from `audio/chapters/chapterNN.timing.json` (only chapter 1 has it). Reader at `/ler/:slug` in a reading app style: centered two column spread with arrows, "Aa" menu (size, font, spacing, page color auto, light, sepia, dark), floating chapters button with search, book info menu, bottom dock ("Ouvir este capítulo", "Conferência", "Áudio" menu with voice and Whisper model, job progress), simpler phone layout. Other pages: thin top bar (brand, server state, Biblioteca, Tema menu), hidden on `/ler/`.
- Commits/branch: `eec5130`, `471b68d`, `d02866c`, `5ffd5e0`, `b1a39cf` on `feat/reader-interface`.
- How I checked: pytest 166, Vitest 46, ruff clean; Playwright with `@axe-core/playwright` (WCAG 2.0 to 2.2 A and AA): no violations at 1920, 1366 (light and dark) and 390 px. Whisper on chapter 1 (22 min 42 s): Small 10 min 37 s, 92.6% words match, 232 differences; Medium 44 min 10 s, 94.3%, 179 differences; most are Whisper mistakes (Russian names, numbers, homophones, short articles). Probable real error found by both near 380 s: the audio says only "gener" where the text has "generala Iepántchina então a sua trouxa se torna de imediato um objeto de peso" (owner told). Reports: `.tmp/check-ch1-small.json`, `.tmp/check-ch1-medium.json` (medium is the one that counts).
- Missing: owner answers: default Whisper model (recommendation Small, Medium as second opinion); report that separates likely Whisper mistakes and shows multi word differences first; deleting `livros/o-idiota/antigo/` and empty `livros/`; upload with the PDF outline and a chapter editor; 027 D5, D6 (StPageFlip MIT or own CSS), D8 (align old chapters with Whisper, recommended). Next steps listed in "Now".
- Watch out: check the UI with Playwright and axe, not puppeteer. `ng serve --port 4300` (proxy to 8765) shows the newest code, log in `.tmp/ng-serve.log`.

### 2026-12-22 · 027 · Reader interface, first structure · PARTIAL · Claude Opus 5.5
- Done: release PR #22 (`develop` into `main`) opened; branch `feat/reader-interface` from `develop`, checked out in the main folder (owner's request, they work on it too); spec 027 got the owner's layout (D1 to D4) and references; first structure of the reader at `/ler/:slug` (see the spec 027 log).
- Files: `web/src/app/features/reader/{reader.ts,reader.html,reader.css,reader.spec.ts}`, `web/src/app/{app.ts,app.html,app.css,app.routes.ts,strings.ts}`, spec 027, `specs/README.md`, this file.
- Commits/branch: `feat/reader-interface` (not merged; PR into `develop` when the owner approves).
- How I checked: Vitest 44 passed; screenshots and axe with puppeteer-core through `ng serve --port 4300` (proxy to the app on 8765).
- Missing: owner's review; D5 to D8 (page flip animation, read along granularity, timing of old chapters); read along (T1b); review mode (PDF page beside the text) and the other per chapter actions in the panel; replacing `/livro/:slug` when approved.
- Watch out: chapter 3 was narrated by the owner from the page meanwhile (done). Do not run `./run.sh` while a narration runs: it recreates the worker. The open questions to the owner from the previous turn still wait: timing file in the narration now, upload with PDF outline and a chapter editor, deleting `livros/o-idiota/antigo/`.

### 2026-12-22 · 019 T2, 027, favicon · Voice per book, redesign spec, favicon · DONE · Claude Opus 5.5
- Done: `voice` and `speed` in `book.json` (`storage.py` `BookFile`, atomic `write_book`), `PUT /api/books/{slug}/voice`, shared `Voice` type in `storage.py` (jobs and media use it); the page starts from the book's choice and saves each change (status line, no toast). Spec 027 written as a draft from the owner's Apple Books reference. Favicon replaced by `web/public/favicon.svg`.
- Files: `api/audiobooks/{storage,books,writing,jobs,media}.py`, `api/tests/test_writing.py`, `web/src/app/core/books.service.ts`, `web/src/app/features/book/*`, `web/src/app/features/library/library.spec.ts`, `web/src/app/strings.ts`, `web/public/favicon.svg`, `web/src/index.html`, specs 019 and 027, `specs/README.md`, this file.
- Commits/branch: straight on `develop`.
- How I checked: pytest 153 and Vitest 41 passed; real app: book voice `pm_santa` 1.0, favicon served as `image/svg+xml` and rendered at 64, 32 and 16 px (`.tmp/ux-check/favicon.png`).
- Missing: the owner answers spec 027 D1 to D5.

### 2026-12-22 · 026 · Mark a chapter as reviewed · DONE · Claude Opus 5.5
- Done: table `chapter_reviews` (migration 0004), `PUT`/`DELETE .../chapters/{n}/review`, review state per chapter and count per book, panel 03 button and table pills. CI: `.gitleaksignore` marks a reviewed false positive (file names in a docstring of `migrate_books_layout.py`, commit 7a45683) that failed the `secrets` job on the spec 024 push.
- Files: `api/audiobooks/{reviews,books,models,main}.py`, `api/audiobooks/migrations/versions/0004_chapter_reviews.py`, `api/tests/{test_reviews,conftest}.py`, `web/src/app/core/books.service.ts`, `web/src/app/features/book/*`, `web/src/app/features/library/library.spec.ts`, `web/src/app/strings.ts`, `web/src/styles.css`, `.gitleaksignore`, spec 026, `specs/README.md`, this file.
- Commits/branch: straight on `develop`.
- How I checked: pytest 147 and Vitest 40 passed; gitleaks on the whole history: no leaks; real app: mark, table and panel 03, unmark.
- Missing: the owner tries it.

### 2026-12-22 · 025 · Usability and accessibility of the book page · DONE · Claude Opus 5.5
- Done: skill `.claude/skills/ux-accessibility/`; delete routes for chapter audio (rebuilds the whole book file, clears positions) and text (moved to `text/backup/`); selection bar with extract and generate plus the reason when a button cannot run; player inside its row with "Fechar player"; confirmation dialog; review panel aligned with a text size control; dead "Marcar como revisado" button removed.
- Files: `api/audiobooks/{deleting,joining,worker,main}.py`, `api/tests/test_deleting.py`, `web/src/app/shared/confirm-dialog.ts`, `web/src/app/features/book/*`, `web/src/app/core/books.service.ts`, `web/src/app/strings.ts`, `web/src/styles.css`, `web/angular.json` (component style budget 6 kB), `AGENTS.md`, spec 025, `specs/README.md`, this file.
- Commits/branch: straight on `develop`.
- How I checked: pytest 139 (with PostgreSQL) and Vitest 39 passed; on the real app, puppeteer-core screenshots and axe (WCAG 2.0 to 2.2 A and AA): no violations; no horizontal scroll at 390 px. Scripts and screenshots in `.tmp/ux-check/` (git ignored).
- Missing: the owner tries it (spec 025 T6). The library's "Adicionar livro" button is still disabled until the upload (022 T3).
- Watch out: the page restores the last played file inside its row on load, so the first row's button may read "Fechar player". The page's CSP blocks injected scripts: run axe with `page.evaluate(source)`, not `addScriptTag`.

### 2026-12-22 · 024 · Move of the owner's files · DONE · Claude Opus 5.5
- Done: committed spec 024 on `develop` (fast forward from the worktree, which was removed), ran `scripts/migrate_books_layout.py livros books --apply` (7 files and `book.json`), set `BOOKS_HOST_DIR=./books` in `.env`, rebuilt; migration 0003 renamed the saved positions.
- How I checked: API on the real stack: 50 chapters, 3 with text, 2 with audio, ranged audio 206, page image 200, positions on `chapter02.mp3` and `o-idiota-full.mp3`.
- Missing: delete `livros/o-idiota/antigo/` and the empty `livros/` (owner's ok).

### 2026-12-22 · 024, 006, 007, 009, 013, 014, 016, 019, 020, 022 · Spec 024 built, spec cleanup · PARTIAL · Claude Opus 5.5
- Done: spec 024 written (book folders in English under `books/`, storage layer, move without generating again, cleanup, CI split). Stale boxes updated: 006, 007 and 009 SUPERSEDED; 014 open boxes dropped; 016 status; 019 T1, T3 and D2 done (T2 partly); 022 T2, T4 to T6 done (T3 partly). "Now" rewritten (it still said the backend was next).
- Files: `specs/024-books-storage-layout/spec.md`, `specs/{006,007,009,014,016,019,022}-*/spec.md`, `specs/README.md`, this file.
- Commits/branch: `feat/books-storage-layout` (worktree `.claude/worktrees/feat-books-storage-layout`), not committed yet.
- How I checked: open boxes listed from every spec on `origin/develop` and compared with the code (`api/audiobooks/samples.py`, job payload with voice and speed, Angular panels) and the merged PRs 11 to 15.
- Then (same day): T1 to T6 built in the worktree (storage layer, routes and worker on it, migration `0003`, move script, CI split, docs); pytest 128 and Vitest 37 passed; dry run of the move on the owner's `livros/o-idiota/` shows 7 files plus `book.json`, `antigo/` stays. Owner decisions recorded: 016 T4 not now, 020 subtitles dropped, 013 last.
- Missing: T7 (owner's ok: stop the app, `--apply`, `.env` to `./books`, confirm and delete `antigo/` and empty folders, rebuild, check the page), T8 (commit, push, PR into `develop`). Then the usability spec (list in Now).
- Watch out: deleting `livros/o-idiota/antigo/` cannot be undone (not in git); confirm with the owner right before. Positions in `playback_positions` are keyed by file name: migration `0003` renames them.

### 2026-12-22 · 022 · Wide desktop layout and responsive review · DONE · Claude Opus 5.5
- Done: wider app on desktop, review panel with the PDF page and the text side by side at reading size, page image at 150 dpi, breakpoints for tablet and phone, fixed horizontal overflow on phones.
- Files: `web/src/app/app.css`, `web/src/styles.css`, `web/src/app/features/book/book.css`, `api/audiobooks/books.py` (dpi), spec 022, this file.
- Commits/branch: `feat/wide-responsive-layout` (worktree), stacked on `feat/playback-position` (PR 14), PR into `develop`.
- How I checked: pytest 92 and Vitest 37 passed; screenshots at 1920, 1366, 768 and 390 px (the 390 px page is exactly 390 px wide).
- Missing: the owner looks at it in the browser.
- Watch out: headless Chrome `--screenshot` captures too early on pages with an open event stream (SSE); use puppeteer-core waiting for a selector (script kept only in the worktree's `.tmp/shooter/`). Real narration test done the same day: chapter 2 generated through the job queue (22 min 04 s of audio in 24 min, machine busy), full book file 44 min 46 s.

### 2026-12-22 · 023 · Resume audio where it stopped · DONE · Claude Opus 5.5
- Done: table and routes for playback positions, local copy plus API on the page, the last played file comes back paused at its position after a reload.
- Files: `api/audiobooks/positions.py`, `api/audiobooks/migrations/versions/0002_playback_positions.py`, `api/audiobooks/models.py`, `api/tests/test_positions.py`, `web/src/app/core/playback.service.ts`, `web/src/app/shared/resume-playback.directive.ts`, `web/src/app/features/book/*`, spec 023, `specs/README.md`, this file.
- Commits/branch: `feat/playback-position` (worktree), stacked on `feat/narration-jobs` (PR 13), PR into `develop`.
- How I checked: pytest 92 passed against PostgreSQL; Vitest 37 passed (merge rule, API down, save and clear, seek on load, throttled saves).
- Missing: the owner tries it in the browser (spec 023 T5). D1 to D3 were assumed from the recommendations.
- Watch out: the owner also asked (2026-12-22) for a wider desktop layout, mainly for the review panel, still responsive: next branch `feat/wide-responsive-layout`.

### 2026-12-22 · 016 T3, 022 · Narration from the page with a job queue · DONE · Claude Opus 5.5
- Done: database layer (SQLAlchemy, Alembic, first migration), job routes and SSE, real worker with paragraph progress, cancel and requeue, generate button and job bar on the page, PostgreSQL service in CI.
- Files: `api/audiobooks/{models,database,jobs,worker}.py`, `api/audiobooks/migrations/`, `api/tests/test_jobs.py`, `scripts/texto_para_mp3_kokoro.py` (`--progresso`), `requirements/{api.in,api.txt,image.txt}`, `web/src/app/core/jobs.service.ts`, `web/src/app/shared/job-bar.ts`, `web/src/app/features/book/*`, `.github/workflows/ci.yml`, specs 016, 022, this file.
- Commits/branch: `feat/narration-jobs` (worktree), stacked on `feat/extract-and-save-text` (PR 12), PR into `develop`.
- How I checked: pytest 82 passed against PostgreSQL 18.7 (narrate and join with fake scripts, cancel while running, failure message, stale requeue, idempotent migration, 503 without database); Vitest 31 passed; on the real stack the api applied migration 0001, the worker took job 1 (chapter 2, 86 paragraphs) and reported paragraph progress through `/api/events`.
- Missing: upload of a new book from the page; "Marcar como revisado".
- Watch out: local tests need a PostgreSQL on a user network (this machine's Docker has no default bridge): `docker network create audiobooks-test` and run the container with `--network audiobooks-test -p 127.0.0.1:55432:5432`, then `TEST_DATABASE_URL=postgresql://test:test@127.0.0.1:55432/test`.

### 2026-12-22 · 016, 018, 022 · Extract and save chapter texts from the page · DONE · Claude Opus 5.5
- Done: extract selected chapters from the PDF and save the edited text, from the page; protection header for every changing request; spoken titles by the owner's rule; backups in `texto/backup/`.
- Files: `api/audiobooks/{writing,security,titles}.py`, `api/tests/test_{writing,titles}.py`, `web/src/app/core/write-header.interceptor.ts`, `web/src/app/features/book/*`, `docker-compose.yml` (api writes to the books folder), specs 016, 018, 022, this file.
- Commits/branch: `feat/extract-and-save-text` (worktree), stacked on `feat/chapters-map-and-docker-scripts` (PR 11), PR into `develop`.
- How I checked: pytest 74 passed; Vitest 29 passed; on the real stack chapter 2 extracted (4031 words, first and last lines match PDF pages 37 and 52), a request without the header got 403.
- Missing: "Marcar como revisado" (needs the database or a file to keep the state); narration from the page is the next PR (`feat/narration-jobs`).
- Watch out: `livros/o-idiota/texto/capitulo02.txt` now exists (the agreed test chapter); its audio is not generated yet.

### 2026-12-22 · 016 T3 (read only), 022, 014, 005, 021 · Real data, scripts in the container, cleanup · PARTIAL · Claude Opus 5.5
- Done: `livros/o-idiota/livro.json` and `capitulos.json` (git ignored); API routes for books, chapters, chapter text and PDF page images; Angular library and book page with real data only; `gerar_livro.sh` and every script run in the image (`./run.sh generate`, `./run.sh script`); EasyOCR and Piper removed; `.tmp/` emptied except page images; Dependabot ignores majors; CI checks that `requirements/image.in` still resolves; closed Dependabot PRs #6, #8, #9 with comments.
- Files: `api/audiobooks/books.py`, `api/tests/test_books.py`, `web/src/app/features/*`, `web/src/app/core/books.service.ts`, `Dockerfile`, `docker-compose.yml`, `run.sh`, `scripts/gerar_livro.sh`, `scripts/texto_para_mp3_kokoro.py`, docs, `.github/*`, specs 005, 014, 016, 021, 022, `specs/README.md`, this file.
- Commits/branch: `feat/chapters-map-and-docker-scripts` (worktree), on top of `feat/angular-mockup` (PR 10).
- How I checked: pytest 41 passed, ruff clean; Vitest 26 passed, build without warnings; ShellCheck clean; fake book narrated in the container (8.4 s + 7.9 s, joined 16.3 s, UID 1000, resume skipped); API on the real stack (50 chapters, chapter 1: 4258 words, 1362.1 s, page 37 PNG); headless Chrome screenshot of the real book page; the new CI step fails on `main`'s broken `kokoro.txt` and passes on the branch.
- Missing: rebase on `main` after PR 10, restore the two pins, push and open the PR. Owner's requests (2026-12-22): download names done in this branch (`o_idiota_capitulo_01.mp3`, lowercase, no accents, underscores); resuming playback after a reload is spec 023 (DRAFT, database with a local copy), not built yet.
- Watch out: the worktree has its own `.env` (git ignored) with `BOOKS_HOST_DIR` pointing to the main checkout's `livros/`; the running stack was built from the worktree.

### 2026-12-22 · 022 T1 · Static mockup of the interface · PARTIAL · Claude Opus 5.5
- Done: Angular routes `/` (library) and `/livro/:slug` (panels 01 to 05, job bar); health and mockup messages as toasts (`ToastService`, `HealthMonitor` polling every 15 s, status dot), theme switch (system, light, dark) in the header, shared CSS classes in `web/src/styles.css`, sample data in `web/src/app/mockup/mockup-data.ts` (page ranges from the book map, no book text).
- Files: `web/src/app/mockup/*`, `web/src/app/core/theme.service.ts` (and spec), `web/src/app/shared/theme-toggle.ts`, `web/src/app/app.*`, `web/src/app/strings.ts`, `web/src/styles.css`, spec 022, `specs/README.md`, this file.
- Commits/branch: `feat/angular-mockup` from `main` at `dc3d588` (main checkout).
- How I checked: `ng build` without warnings; 17 Vitest tests and 33 pytest tests pass; curl checks of the audio routes (list, 206 Range, samples, traversal 404, read only mount); stack rebuilt with `./run.sh`; screenshots of both pages in light and dark with headless Chrome in `.tmp/mockup/`.
- Missing: the owner's review of the look and the flow; changes the owner asks for; then the real screens after the backend.
- Watch out: the buttons do nothing on purpose; the chapter 2 word count (3900) and track times are sample values.

### 2026-12-21 · 016 T2, 021 T4 T5, 022 T2, 013 D1 · Docker base, API health, Angular project, CI · DONE · Claude Opus 5.5
- Done: `Dockerfile` (Angular build stage plus Python 3.12 runtime with Kokoro, tesseract, poppler, ffmpeg; UID 1000), `docker-compose.yml` (`api`, `worker`, `db` PostgreSQL 18.7; internal network; port only on 127.0.0.1; read only root file system), `.env.example`, `.dockerignore` (allow list), new `run.sh`. FastAPI package `api/audiobooks/` (`/api/health` with database check, security headers, CSP, trusted hosts, page fallback; idle worker). Angular project `web/` (health page in Portuguese). Pinned requirements with hashes: `requirements/api.txt`, `dev.txt`, `image.txt`; `kokoro.txt` network packages raised to fixed versions. CI jobs for secrets, API, web and image; `dependabot.yml`; `LICENSE` (MIT). Docs: `README.md`, `AGENTS.md`, `CONTRIBUTING.md`, `scripts/README.md`, `scripts/ENGINES.md` (versions, digests, licenses, checks; fixed the tesseract link).
- Files: those above, plus specs 013, 016, 021, 022, `specs/README.md` and this file.
- Commits/branch: `feat/docker-base-and-api` (main checkout), PR in English with the branch name as title.
- How I checked: pytest 19 passed, ruff clean; Angular build and 4 Vitest tests pass; `npm audit` 0; pip-audit clean on api, dev and image requirements; ShellCheck clean on `run.sh`; `docker compose config` valid; `./run.sh` brings the stack up and `/api/health` answers `{"status":"ok","database":"ok"}`; wrong Host gets 400; UID 1000; read only root; worker without internet; no book file in the image; Trivy 0.77.0: no HIGH or CRITICAL with a fix; gitleaks: no leaks; Kokoro 1.27x to 1.30x real time in the container against 1.20x locally (472 word test text).
- Missing: backend T3 (database models, Alembic, upload, queue, SSE, `gerar_livro.sh` reading the Python path from an environment variable, a `preload` command for the models). The CI has not run on GitHub yet: check the PR checks.
- Watch out: image size 2.95 GB on the system disk. Follow up on 2026-12-22 (owner's request): old interface removed (`scripts/interface.py`, `src/`, its CI step and docs), its running process stopped, `.env` back to port 8765, stack running on http://127.0.0.1:8765/.

### 2026-12-21 · docs · Handoff brought up to date for the next chat · DONE · Claude Sonnet 5.5
- Done: rewrote "Now" in this file: new order (Docker and API first, rename later), chapter generation on hold until the interface works, checked versions, PR title equal to the branch name, SSH push and `gh api` notes, owner questions still open, the `ranges.json` page error.
- Files: `specs/HANDOFF.md`.
- Commits/branch: `docs/handoff-next-steps` (worktree `.claude/worktrees/docs-handoff-next-steps`), from `origin/main` at `db1d150`.
- How I checked: read `specs/HANDOFF.md` and `specs/README.md`; `git fetch` over SSH showed PR 1 merged; `ranges.json` read (last entry ends at 974).
- Missing: nothing for this task. `specs/README.md` still lists the rename first in its last paragraph; fix it in the next docs change.
- Watch out: the main checkout may still be on the merged branch `docs/specs-016-022-and-skills`; it is safe to delete after confirming with the owner.

### 2026-12-21 · 013, 021 · GitHub security settings checked in the docs · DONE · Claude Opus 5.5
- Done: read the GitHub Docs: private vulnerability reporting, code scanning, secret scanning, push protection and dependency review are for public repositories (paid on private); Dependabot (alerts, security and version updates) works on private ones and the owner turned it on. Added a "before making it public" checklist to spec 013, a settings table and free CI alternatives (gitleaks, ruff `S`, pip-audit, npm audit, Trivy) to spec 021 (T5), and reworded `SECURITY.md` for the private phase.
- Files: `SECURITY.md`, `specs/013-publish-on-github/spec.md`, `specs/021-repository-practices/spec.md`, this file.
- Commits/branch: branch `docs/specs-016-022-and-skills` (PR 1).
- How I checked: pages fetched from docs.github.com on 2026-12-21 (supply chain security, configuring private vulnerability reporting, GitHub security features).
- Missing: gitleaks and the other scans are not in CI yet (spec 021 T5); `.github/dependabot.yml` waits for the manifests.
- Watch out: I said earlier that Secret Protection was free to turn on; that is only true for public repositories.

### 2026-12-21 · 021, 020 · Repository practices and deferral of the audio check · DONE · Claude Opus 5.5
- Done: `SECURITY.md`, `CONTRIBUTING.md`, `.github/` (issue templates, pull request template, `workflows/ci.yml`), `.gitignore` additions, small ShellCheck fix in `run.sh`. Spec 020 marked DEFERRED by the owner with the "never alter the book text" concern; 022 no longer depends on it.
- Files: those above, `specs/020-*`, `specs/021-*`, `specs/022-*`, `specs/README.md`, this file.
- Commits/branch: branch `docs/specs-016-022-and-skills` (see the PR).
- How I checked: ShellCheck (docker image) clean on all `.sh`; YAML files parse; the "no book material" CI check passes locally on `git ls-files`; action versions and SHAs read from GitHub on 2026-12-21.
- Missing: the owner enables private vulnerability reporting in the repository settings; license (013 D1); no code of conduct; CI will gain pytest, Angular tests, Docker build and Trivy when those exist.
- Watch out: CI runs `node --check src/app.js`, which goes away with the old interface (spec 016 T3): remove that step then.

### 2026-12-21 · skills, 013 · Project skills and GitHub status · DONE · Claude Opus 5.5
- Done: copied the owner's global skills `owasp-security`, `spec` and `handoff` into `.claude/skills/`; wrote `angular-best-practices` (with the official Angular guide in `references/`, copied from https://angular.dev/assets/context/best-practices.md, MIT), `python-fastapi-best-practices`, `docker-best-practices` and `dependency-versions-and-cves`. Listed them in `AGENTS.md`. Spec 013 updated: private repository `klsio22/audios-books` pushed by the owner (D2 to D5, T4 to T6 done; license and going public still open).
- Files: `.claude/skills/*`, `AGENTS.md`, `specs/013-publish-on-github/spec.md`, `specs/README.md`, this file.
- Commits/branch: none (uncommitted on `main`).
- How I checked: the OSV.dev query, the GitHub advisory query and the endoflife.date query in the version skill were run once (fastapi 0.65.1 returned its known advisories; PostgreSQL lines 19, 18, 17). Latest on 2026-12-21: `@angular/core` 22.3.4, `fastapi` 0.168.4.
- Missing: nothing for this task. Tests were requested by the owner (2026-12-21): plan a test spec next.
- Watch out: the copied skills are snapshots of the owner's global ones; if the owner updates a global skill, copy it again.

### 2026-12-21 · 016, 018 to 022 · New architecture and feature specs · DONE · Claude Opus 5.5
- Done: wrote specs 016 (Angular, FastAPI, PostgreSQL, Docker), 018 (extractors and EPUB), 019 (voice choice), 020 (audio check, `.vtt`, pause marks), 021 (repository practices), 022 (Angular interface). Marked 015 superseded and 014 mostly covered. Updated `specs/README.md` (index, flow, PR order) and `README.md` (credits section, status).
- Files: `specs/016-app-architecture/spec.md`, `specs/018-text-extractors-and-epub/spec.md`, `specs/019-voice-choice/spec.md`, `specs/020-audio-check-subtitles-pauses/spec.md`, `specs/021-repository-practices/spec.md`, `specs/022-angular-interface/spec.md`, `specs/014-engines-in-project/spec.md`, `specs/015-local-web-interface/spec.md`, `specs/README.md`, `README.md`, this file.
- Commits/branch: none (uncommitted on `main`; the owner commits and pushes).
- How I checked: facts in the specs come from this session: Docker and disk checks, chapter 1 measurements, repository reads with `gh api` (ebook2audiobook: Apache-2.0, Gradio, `SECURITY.md`; Vellichor: MIT, React, Tailwind, Vite; abogen MIT; audiblez MIT). Grep for em and en dashes in the new files.
- Missing: nothing for this task. Owner decisions listed in "Now".
- Watch out: versions of Angular, PostgreSQL and base images must be checked at build time, not taken from the specs.

### 2026-12-21 · 017, 008 · Chapter 1 from the new digital PDF · DONE · Claude Opus 5.5
- Done: old chapter 1 files moved to `livros/o-idiota/antigo/` (text, raw OCR, chapter MP3, joined MP3). New script `scripts/pdf_texto.py` (text PDF page range to one paragraph per line). New `livros/o-idiota/texto/capitulo01.txt` from PDF pages 20 to 36: 88 lines, 4258 words. Audio generation started.
- Files: `scripts/pdf_texto.py`, `scripts/README.md`, `specs/017-text-from-digital-pdf/spec.md`, `specs/008-chapter-1-audio/spec.md`, `specs/README.md`, this file.
- Commits/branch: none by the agent (owner commits).
- How I checked: see spec 017 log (first and last sentences, no headers left, 87 paragraphs = 87 indented lines). The old draft audio had finished at 21:05: 29 min 08 s in 19 min 08 s.
- Missing: nothing (the owner listened and approved). Audio done: 22 min 42 s in 15 min 43 s, checked with `ffprobe` (1362.0 s).
- Watch out: do not rename `livros/` while `gerar_livro.sh` runs.

### 2026-12-21 · 015 · Local web interface, version 1 · PARTIAL · Claude Sonnet 5.5
- Done: server `scripts/interface.py` (standard library, 127.0.0.1 only), launcher `run.sh` at the project root, page in `src/` (HTML, CSS, JavaScript). Flow: new chapter from PDF pages (OCR plus cleanup), list of texts, PDF page image beside the editable text, generate audio, player. `scripts/limpar_ocr.py` got `--inicio N`.
- Files: `scripts/interface.py`, `run.sh`, `src/index.html`, `src/style.css`, `src/app.js`, `scripts/limpar_ocr.py`, docs.
- Commits/branch: no git.
- How I checked: curl against the API (routes, security cases, OCR job, save with backup, generation job on a fake book, Range requests); `node --check` on `app.js`. Details in the spec 015 log.
- Missing: nobody has clicked through it in a real browser yet (the owner should try `./run.sh`). D1c (CSS library) is still open. The UI text is Portuguese.
- Watch out: the server calls `.tmp/venv-kokoro` and tesseract; spec 014 will change the engine paths. Only one heavy job at a time, so do not start a generation from the page while `gerar_livro.sh` is running in a terminal (they would compete for the CPU).

### 2026-12-21 · 005, 006, 007, 008 · OCR, text cleanup and draft audio of chapter 1 · PARTIAL · Claude Sonnet 5.5
- Done: found chapter 1 (PDF pages 2 to 12, ends before the "— 2 —" marker). OCR with EasyOCR (Portuguese) on pages 2 to 12. `scripts/limpar_ocr.py` produced `livros/o-idiota/texto/capitulo01.txt` (118 paragraphs, 5004 words). Draft narration started with `scripts/gerar_livro.sh`.
- Files: `livros/o-idiota/ocr/capitulo01.bruto.txt`, `livros/o-idiota/texto/capitulo01.txt`, `.tmp/ocr/json/p002..p012.json`, `scripts/limpar_ocr.py`, `scripts/ocr_paginas.py`.
- Commits/branch: no git.
- How I checked: read the page images 1 to 12 to find the chapter; the end of the cleaned text is "resolveu tomar um fiacre" (matches the page); sampled the start against the page image.
- Missing: human review of the text. Known OCR errors: commas read as semicolons, dropped small words (for example "O grupo barulhento" came out as "grupo barulhento"), page 7 has a telegram block of short lines. The cleanup also dropped the footnote on page 7 on purpose.
- Watch out: `sudo` needs a password, so tesseract could not be installed by the agent. EasyOCR reads the "— N —" marker as a bare number.

### 2026-12-21 · docs · Language, documentation and folders · DONE · Claude Sonnet 5.5
- Done: docs and specs translated to English (owner decision); spec folders renamed to English slugs; `README.md` (main idea only); `scripts/README.md` (every script, what OCR is) and `scripts/ENGINES.md` (tools, sources, licenses); `.claude/CLAUDE.md` imports `AGENTS.md`; PDF moved to `livros/o-idiota/o-idiota.pdf`.
- Files: `README.md`, `AGENTS.md`, `.claude/CLAUDE.md`, `.gitignore`, `scripts/README.md`, `scripts/ENGINES.md`, `specs/`.
- Commits/branch: no git.
- How I checked: `ls` of the tree; links and licenses read from the installed packages' metadata.
- Missing: nothing. Folder and script names in the repository are still Portuguese (`livros`, `gerar_livro.sh`); renaming is an owner decision (spec 013 D5).

### 2026-12-21 · 001 to 004, 010 to 012 · Environment, voices, scripts · DONE · Claude Sonnet 5.5
- Done: folders and `.gitignore`; Piper 1.9.2 and four pt_BR voices; Kokoro (Python 3.12 via uv) and its three pt-BR voices; owner chose `pm_santa`; scripts `wav_para_mp3.sh`, `juntar_mp3.sh`, `texto_para_mp3_kokoro.py`, `gerar_livro.sh`.
- Files: see `scripts/` and the specs.
- Commits/branch: no git.
- How I checked: `ffprobe` durations of every WAV and MP3; fake book of 3 chapters gave a joined MP3 with the right duration; resume skipped finished chapters and redid one with a leftover `.parcial.mp3`.
- Missing: nothing.
- Watch out: Kokoro does not install on Python 3.14, use `.tmp/venv-kokoro`. Speed measured: 1.4x real time for Kokoro, about 5x for Piper.
