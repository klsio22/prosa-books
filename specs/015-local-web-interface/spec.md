# 015: Local web interface

Status: REMOVED (2026-12-22). Superseded by 016; `scripts/interface.py` and `src/` deleted at the owner's request.
Depends on: 009 and 014 were planned as prerequisites, but the owner asked to start now (2026-12-21). It calls the scripts that exist today and the engines in `.tmp/`; paths will need an update when spec 014 moves the engines.
Where to run: project root

## Context
- Owner request (2026-12-21): an interface to run the application locally, in the browser, so it is easier to use than the terminal.
- Everything the interface needs already exists as scripts (`scripts/README.md`): OCR, text cleanup, narration, joining. The interface would call them, not replace them.
- Jobs are long (OCR about 28 s per page, narration 10 to 14 h for a book), so they must run in the background and survive closing the browser. Only one heavy job at a time (CPU).
- Reviewing the OCR text is the most important manual step. A page image beside the editable text makes it much faster.

## Goal
Run one command, open the browser on this computer, and do the whole flow with clicks: choose a book, pick the chapter pages, run OCR, review the text, choose the voice, generate, listen and download the MP3.

## Out of scope
Use over the internet, user accounts, other computers on the network, mobile app.

## Owner decisions
- [x] D1. ANSWER (default recommendation, owner said to go ahead): A, Python standard library. Options were: Backend language and technology. A web page cannot run OCR or the voice by itself, so a small backend is needed to start the scripts and report progress. A) Python standard library server plus plain HTML and JavaScript: no new dependencies, the engines and scripts are already Python. B) PHP (`php -S localhost`): needs PHP installed, harder to manage jobs that run for hours. C) Java (for example Spring Boot): needs a JDK, heavier, and it would only call the same Python scripts. D) Gradio or Streamlit: faster to build but heavy dependencies. Recommendation: A. B or C only if the owner wants to practice that language. The backend never does the heavy work itself; it starts the existing scripts. GitHub cannot host it (GitHub Pages is static only): people run it on their own computer.
- [x] D1b. Front end: plain HTML, CSS and JavaScript, no framework, no Node, no build step (owner decision, 2026-12-21). React was considered and left out for version 1. If the interface grows a lot, a move to React can be a later spec, because the backend does not change.
- [x] D1c. Answered by spec 016/022 (Angular, own CSS). Original: CSS. Plain handwritten CSS in `src/style.css` (no dependency, recommended), or a CSS library. The owner mentioned adding something "also, the most updated version"; the exact name was not clear in the message. To confirm with the owner before writing the spec as final (possibly Tailwind CSS, which would need a build step or a CDN script, against the no build rule).
- [x] D2. Scope of version 1 as recommended (done). Original text: First version scope. Recommendation: (1) list books and chapters, (2) OCR of a page range with progress, (3) side by side page image and editable text, (4) pick voice and speed, generate with progress, (5) audio player and download. Later: PDF upload from the page, chapter detection, queue.
- [x] D3. A, the owner copies the PDF into `livros/<book>/` (done). Original text: How the PDF gets in. A) the owner copies it into `livros/<book>/`; B) upload in the page. Recommendation: A for version 1.

## Proposal
- `scripts/interface.py` starts a server on `127.0.0.1` only (never `0.0.0.0`) and serves a single page.
- Jobs run as separate processes started with an argument list (no `shell=True`), writing their progress to a status file that the page reads every few seconds.
- Security (OWASP): bind to localhost, validate every path so it stays inside `livros/`, reject unexpected `Host` headers, accept only known actions, escape all text shown in the page, never run anything that comes from a PDF or a text file.
- Folder `src/` (standard project layout, owner request 2026-12-21) with `index.html`, `style.css` and `app.js`. Plain files, opened by the backend, no build step. Any library added must be loaded from a file inside the repository (no scripts loaded from the internet at run time), so the interface works offline.
- Start command: `./run.sh` at the project root (owner request), which checks the tools and prints the address.
- Documented in `scripts/README.md`.

## Acceptance criteria
- From a clean start, the owner can take one chapter from PDF pages to an MP3 using only the browser.
- Closing the browser does not stop a running job; reopening shows its progress.
- The server is not reachable from another computer.
- Paths outside `livros/` are refused.

## Tasks
- [x] T1. D1 to D3 answered (D1c still open).
- [x] T2. Server (`scripts/interface.py`) with the book list, chapters and one background job at a time.
- [x] T3. OCR form with the page range and chapter markers, and the progress panel.
- [x] T4. Review screen: page image beside editable text, save to `texto/` with backup.
- [x] T5. Generation form with progress, and the audio player with seeking.
- [x] T6. Security checks tested (see Log).
- [x] T7. Documented in `scripts/README.md`, `README.md` and `AGENTS.md`.
- [x] T8. The owner tried it (2026-12-21): the page was poor and it opened straight into a book instead of a library. Led to spec 016.

## Risks
- Long jobs and machine sleep: the job must be resumable (the scripts already skip finished chapters).
- Two jobs at once would slow both. Accept only one.
- Scope growth: keep version 1 small.

## Log
- 2026-12-21: spec created, not started.
- 2026-12-21: owner chose plain HTML, CSS and JavaScript for the front end (D1b). D1c (CSS library) waits for the owner to say what they meant. Spec only, nothing built.
- 2026-12-21: version 1 built. Files: `scripts/interface.py`, `run.sh` (first created as `scripts/interface.sh`, moved to the root at the owner's request), `src/index.html`, `src/style.css`, `src/app.js`; `scripts/limpar_ocr.py` got `--inicio N`. Tested with curl: pages served from `src/`; page image (200, image/png); wrong Host gives 403; POST without `X-Interface` gives 403; non JSON gives 415; `../` in book, file or text name gives 400; unknown book 404; page out of range 400; invalid voice 400; PUT 405; server listens only on 127.0.0.1. Real OCR job from the API on page 12 (marker 2 to 3) made the expected text; a second job at the same time got 409; overwriting without the box got 409; save through the API wrote the file and a backup (test files deleted afterwards). Audio generation job through the API on a fake book made 2 chapter MP3s and a joined MP3; Range requests gave 206 and an invalid range 416. NOT tested: clicking in a real browser (the assistant cannot open one here), cancel button, very long jobs.
- 2026-12-21: front end folder renamed from `interface/` to `src/` at the owner's request.
- 2026-12-21: superseded. The owner asked for a better interface; after discussing Spring Boot, the decision was Angular, FastAPI and PostgreSQL in Docker (spec 016, 022).
- 2026-12-22: owner asked to remove version 1. `scripts/interface.py` and `src/` deleted on branch `feat/docker-base-and-api`; the CI step `node --check src/app.js` removed. Its ideas live on in spec 022.
