# Handoff

Updated 2026-12-22 by Claude Opus 5.5. Next agent: read this file and specs/README.md.

> **How to use this file** (for any AI or person)
> - Read "Now" before starting. Do not redo a DONE task.
> - When you finish or stop a task: add a new entry at the top of "Tasks" in the format below, and update "Now" and the date above.
> - Status: DONE (finished and checked), PARTIAL (says what is missing), NOT DONE (says why).
> - Give enough detail to continue without asking: files, branch, commit, command and result. Checked facts only.
> - Tick the task in its spec (`specs/NNN-slug/spec.md`) too.

## Now
- Architecture decided (2026-12-21, spec 016): Angular front end, Python FastAPI backend, PostgreSQL, Docker Compose started by `./run.sh`. Services `api` and `worker` share one Python 3.12 image; `db` is PostgreSQL. Java/Spring Boot was considered and dropped the same day: do not plan Java.
- Next steps, in this order (owner decision, 2026-12-21; it replaces the older order that started with the rename to English). Each is one branch, one worktree in `.claude/worktrees/`, one PR:
  1. `feat/docker-base-and-api`: DONE, PR open (see the task entry below). `./run.sh` brings up `api`, `worker` and `db`; the page only shows the health check.
  2. NEXT: `feat/backend-books-and-jobs`: database, upload, job queue and worker, live progress (SSE), text extraction and audio generation.
  3. `feat/angular-library-and-panels`: library and panels (a visual draft first, for the owner to approve), with text review beside the PDF page.
  4. After that: rename folders and scripts to English (`livros/` to `books/`, `texto/` to `text/`, `capitulos/` to `chapters/`, `antigo/` to `old/`, `-completo.mp3` to `-full.mp3`, `capituloNN` to `chapterNN`, script names too; assumed by the agent, owner to confirm in that PR's plan; add `__pycache__/` to `.gitignore` there), then EPUB and voices.
- PRs 1 (specs) and 2 (handoff) are merged. Owner rule (2026-12-21): never open a PR only for the handoff; handoff and spec updates go inside the PR that executes the work. The owner also wants the work done in the main checkout (switch it to the new branch) so they can see the changes in the editor, not in a hidden worktree.
- New specs (2026-12-21, written, nothing built): 016 architecture (READY), 018 extractors and EPUB, 019 voice choice, 020 audio check with Whisper, `.vtt` and pause marks, 021 repository practices (`SECURITY.md`, CI), 022 Angular interface (DRAFT). 015 is superseded; 014 is mostly covered by 016. Ideas taken (not code) from ebook2audiobook (Apache-2.0) and Vellichor (MIT), credited in `README.md`.
- Deferred by the owner (2026-12-21): spec 020 (sentence subtitles, pause marks, Whisper check). Concern recorded there: the recognizer must never change the book text. Focus now: 016 (architecture) and 022 (interface).
- Assumptions waiting for the owner's confirmation: one voice per book (019 D1); later formats TXT and DOCX in, M4B out (018 D2). Audiobookshelf upload is only a future idea.
- Done: spec 008, chapter 1 audio approved by the owner. No chapter is generated for now (owner's order, 2026-12-21): the interface comes first. Chapter 2 (PDF pages 37 to 52) will be the first test, made through the interface itself.
- Source (2026-12-21): `livros/o-idiota/o-idiota.pdf` is a digital edition (Manuel Silveira, 989 pages) with a real text layer. Use `scripts/pdf_texto.py` (spec 017), not OCR. Chapter 2 starts on PDF page 37.
- Git: the remote is `klsio22/audios-books` (private). The `origin` URL is HTTPS without credentials, so push with `git push git@github.com:klsio22/audios-books.git <branch>` (SSH) and fetch with `git fetch git@github.com:klsio22/audios-books.git main:refs/remotes/origin/main`. `gh pr edit` fails because of a GitHub CLI bug: use `gh api -X PATCH repos/klsio22/audios-books/pulls/<n>`. A PR title is the branch name. Each PR in English, no AI co-author; agent branches are created with `--no-track` from `origin/main` in `.claude/worktrees/`.
- OCR is tesseract (in the image). EasyOCR and Piper were removed on 2026-12-22 (owner's decision).
- Waiting for the owner: 013 D1 to D5 (license, name, visibility), 016 D6, 018 D2 and D3, 019 D1 to D3, 020 D1 and D2, 021 D1 and D2, 022 D2 to D4.
- Do not touch or delete: `livros/` (all book folders, including `livros/o-idiota/antigo/`, the old translation), the Docker volume `audiobooks_models` (Kokoro model, three voices, voice samples), and the page images the owner keeps in `.tmp/interface/o-idiota/{paginas,previa}` and `.tmp/ocr/{paginas,previa}`. Everything else in `.tmp/` was removed on 2026-12-22 at the owner's request.
- Versions checked on 2026-12-21 (re-check at build time, skill `dependency-versions-and-cves`): Python 3.12.16, Node 26.15.1 (LTS, build stage only), PostgreSQL 18.7, Angular 22.3.4, FastAPI 0.168.4. Images: `python:3.12-slim-trixie`, `node:26-slim`, `postgres:18-trixie`. Local tools: Docker 29.10, Compose 5.8, Node 26.13.1, npm 11.20.
- Branch `feat/chapters-map-and-docker-scripts` (worktree `.claude/worktrees/feat-chapters-map-and-docker-scripts`, because the owner is merging into `main` meanwhile): real data instead of the mockup, scripts in the container, EasyOCR and Piper removed, `.tmp/` emptied, Dependabot and CI guard. Built on top of PR 10; rebase on `main` after PR 10 is merged, then restore `tokenizers==0.23.3` and `mpmath==1.3.0` in `requirements/kokoro.txt` (Dependabot PRs #4 and #5 broke it).
- Branch flow (owner's decision, 2026-12-22): `develop` sits between feature branches and `main`. Every feature PR targets `develop`; the owner merges `develop` into `main` when it is stable. Dependabot version updates target `develop`; CI runs on pushes to `main` and `develop` and on every PR.
- Defaults accepted by the owner on 2026-12-21 ("continue" after the agent listed them): PostgreSQL 18 and Debian trixie; license MIT; one voice per book (019 D1); spoken title "Capítulo um." in chapter 1 and "Parte segunda. Capítulo um." only in the first chapter of each later part (apply when chapters are generated). Dependabot security updates is still off in the GitHub settings. Private vulnerability reporting only exists on public repositories: it is in the checklist of spec 013.
- Docker on this machine: `/etc/docker/daemon.json` has `"bridge": "none"`, `"ip-forward": false`, `"iptables": false` (owner's system setting, do not change it). Containers have no internet; builds use `build.network: host`; downloading models needs `docker run --network host`. The Kokoro model is already in the `audiobooks_models` volume.
- The old interface v1 (`scripts/interface.py`, `src/`) was removed on 2026-12-22 at the owner's request. Until the Angular panels land there is no screen to make chapters: the new page only shows the health check.
- Mockup of the panels (spec 022 T1) built on branch `feat/angular-mockup` (PR 10): open http://127.0.0.1:8765/ (library) and `/livro/o-idiota`. Owner's reviews: the mockup moved to `/`; toasts only for success, warning and error (no information toasts); real playback now works in the mockup: chapter 1, the full book file and the three voice samples, through read only API routes (see spec 016 log 2026-12-22). The app reads `livros/` through `BOOKS_HOST_DIR=./livros` in `.env`; nothing was moved (owner asked not to convert anything again). Waiting for the owner's review (D2 look, D4 no component library). Then the backend PR `feat/backend-books-and-jobs`.
- Book map: `.tmp/book-map/` has 50 chapters in 4 parts (16, 12, 10 and 12 chapters). Chapter 50 ends on PDF page 976; `ranges.json` says 974, which is wrong: fix it when the map is used.

## Tasks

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
- Commits/branch: `feat/angular-mockup` from `main` at `24b9900` (main checkout).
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
- Commits/branch: `docs/handoff-next-steps` (worktree `.claude/worktrees/docs-handoff-next-steps`), from `origin/main` at `99c03d5`.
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
