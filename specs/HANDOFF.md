# Handoff

Updated 2026-12-21 by Claude Opus 5.5. Next agent: read this file and specs/README.md.

> **How to use this file** (for any AI or person)
> - Read "Now" before starting. Do not redo a DONE task.
> - When you finish or stop a task: add a new entry at the top of "Tasks" in the format below, and update "Now" and the date above.
> - Status: DONE (finished and checked), PARTIAL (says what is missing), NOT DONE (says why).
> - Give enough detail to continue without asking: files, branch, commit, command and result. Checked facts only.
> - Tick the task in its spec (`specs/NNN-slug/spec.md`) too.

## Now
- Architecture decided (2026-12-21, spec 016): Angular front end, Python FastAPI backend, PostgreSQL, Docker Compose started by `./run.sh`. Services `api` and `worker` share one Python 3.12 image; `db` is PostgreSQL. Java/Spring Boot was considered and dropped the same day: do not plan Java.
- Next step: pull request 1, rename folders and scripts to English (`livros/` to `books/`, `texto/` to `text/`, `capitulos/` to `chapters/`, `antigo/` to `old/`, `-completo.mp3` to `-full.mp3`, `capituloNN` to `chapterNN`, script names too; assumed by the agent, owner to confirm in that PR's plan). Add `__pycache__/` to `.gitignore` there. Then the PRs listed at the end of `specs/README.md`.
- New specs (2026-12-21, written, nothing built): 016 architecture (READY), 018 extractors and EPUB, 019 voice choice, 020 audio check with Whisper, `.vtt` and pause marks, 021 repository practices (`SECURITY.md`, CI), 022 Angular interface (DRAFT). 015 is superseded; 014 is mostly covered by 016. Ideas taken (not code) from ebook2audiobook (Apache-2.0) and Vellichor (MIT), credited in `README.md`.
- Deferred by the owner (2026-12-21): spec 020 (sentence subtitles, pause marks, Whisper check). Concern recorded there: the recognizer must never change the book text. Focus now: 016 (architecture) and 022 (interface).
- Assumptions waiting for the owner's confirmation: one voice per book (019 D1); later formats TXT and DOCX in, M4B out (018 D2). Audiobookshelf upload is only a future idea.
- Done: spec 008, chapter 1 audio approved by the owner. The full book (chapters 2 onward) waits until the interface works (owner's order).
- Source (2026-12-21): `livros/o-idiota/o-idiota.pdf` is a digital edition (Manuel Silveira, 989 pages) with a real text layer. Use `scripts/pdf_texto.py` (spec 017), not OCR. Chapter 2 starts on PDF page 37.
- Git: `main` has 6 commits by the owner (2026-12-21, no remote yet; the owner pushes). Agent changes after those commits are uncommitted: the owner decides how they become PRs. Each PR in English, no AI co-author; agent branches in `.claude/worktrees/`.
- Decision (2026-12-21): OCR is tesseract for scanned PDFs; EasyOCR is kept as a fallback and must not be deleted yet. Standing permission: once the owner says they are going ahead with tesseract, delete the EasyOCR leftovers listed in spec 014 T7 (tell the owner first).
- Waiting for the owner: 013 D1 to D5 (license, name, visibility), 016 D6, 018 D2 and D3, 019 D1 to D3, 020 D1 and D2, 021 D1 and D2, 022 D2 to D4.
- Do not touch or delete: `livros/o-idiota/antigo/` (old translation, kept), `.tmp/venv-kokoro` (Kokoro, chosen engine), `.tmp/venv-ocr` (EasyOCR), `.tmp/venv` and `.tmp/modelos` (Piper, kept at the owner's request), `.tmp/vozes`, `.tmp/vozes-kokoro`, `.tmp/mp3-teste` (all test audio, kept at the owner's request), `.tmp/ocr/json` (OCR output of the old PDF).

## Tasks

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
