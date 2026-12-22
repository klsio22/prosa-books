# Handoff

Updated 2026-12-21 by Claude Opus 5.5. Next agent: read this file and specs/README.md.

> **How to use this file** (for any AI or person)
> - Read "Now" before starting. Do not redo a DONE task.
> - When you finish or stop a task: add a new entry at the top of "Tasks" in the format below, and update "Now" and the date above.
> - Status: DONE (finished and checked), PARTIAL (says what is missing), NOT DONE (says why).
> - Give enough detail to continue without asking: files, branch, commit, command and result. Checked facts only.
> - Tick the task in its spec (`specs/NNN-slug/spec.md`) too.

## Now
- Done: spec 008. The owner approved the chapter 1 audio (2026-12-21). Order decided by the owner: build the web interface first (spec 016, Spring Boot, Docker), and only then generate the full book (chapters 2 onward).
- Source changed (2026-12-21): the owner replaced `livros/o-idiota/o-idiota.pdf` with a digital edition (Manuel Silveira, 989 pages) that has a real text layer. Use `scripts/pdf_texto.py` (spec 017), not OCR, for this book. Chapter 2 starts on PDF page 37.
- Next after the audio: spec 016, not written yet. Owner decisions (2026-12-21): Spring Boot 4.2 on Java 25 replaces `scripts/interface.py`; Docker Compose started by `./run.sh` with three containers: `app` (Java, `eclipse-temurin:25`), `worker` (`python:3.12-slim` with Kokoro on CPU torch, tesseract, ffmpeg, poppler; runs the same `scripts/`), `db` (PostgreSQL, metadata and job queue only; files stay on disk). Books folder bound as a volume, named volumes for the database and the Kokoro model. Port only on 127.0.0.1. Container user UID 1000. No sudo needed (Docker 29.10 and Compose v5.8 installed, owner in the `docker` group). New UI: library screen first (add a book by PDF upload), then steps Chapters, Text, Review, Generate, Listen; handwritten CSS. Spec 015 becomes superseded by 016. Spec 014 is mostly covered by the Docker images.
- Pending owner request (2026-12-21): rename Portuguese folders to English, starting with `livros/` to `books/` (spec 013 D5). Not done: plan waiting for the owner's "ok". The audio job has finished, so it can be done now. Open question: rename scripts too, or only folders.
- Owner workflow (2026-12-21): the owner commits on `main` and wants the next architecture steps split into PRs (PRs in English, no AI co-author).
- Decision (2026-12-21): OCR is tesseract for scanned PDFs; EasyOCR is kept as a fallback and must not be deleted yet. Standing permission: once the owner says they are going ahead with tesseract, delete the EasyOCR leftovers listed in spec 014 T7 (tell the owner first).
- Waiting for the owner: 013 D1 to D5 (GitHub), 015 D1c is answered by spec 016 (handwritten CSS).
- Do not touch or delete: `livros/o-idiota/antigo/` (old translation, kept), `.tmp/venv-kokoro` (Kokoro, chosen engine), `.tmp/venv-ocr` (EasyOCR), `.tmp/venv` and `.tmp/modelos` (Piper, kept at the owner's request), `.tmp/vozes`, `.tmp/vozes-kokoro`, `.tmp/mp3-teste` (all test audio, kept at the owner's request), `.tmp/ocr/json` (OCR output of the old PDF).

## Tasks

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
