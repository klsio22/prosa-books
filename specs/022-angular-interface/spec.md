# 022: Angular interface

Status: IN PROGRESS (2026-12-23). Upload (T3) built on `feat/add-book`; the owner tries it (T7).
Depends on: 016 (API), 018 (extractors and chapter suggestions), 019 (voices). Spec 020 (subtitles, pause marks, Whisper check) is deferred: the player and the review screen are built without it and get its parts later.
Where to run: `web/` (Angular project)

## Context
- Version 1 (spec 015, plain HTML/CSS/JS) opened straight into a book, stacked every step on one page, and the owner found it poor.
- Owner decision (2026-12-21): Angular. Version checked from the official source when the project is created.
- Design reference chosen by the owner (2026-12-21): [Vellichor](https://github.com/VinewZ/Vellichor) (MIT; React, Tailwind, Vite). Ideas only, no code or branding copied: numbered panels (01 source document, 02 chapter scope, 03 voice, 04 output and chapter tracks), badges for the detected format and the extracted table of contents, word count and estimated audio length before generating, chapter list with checkboxes, voice cards with preview and select, one track row per chapter with its state, light / dark / system theme, strong borders and offset shadow.
- What Vellichor does not have and this project needs most: reviewing the text beside the PDF page image before narrating.
- Measured numbers for estimates: about 188 words per minute of audio (chapter 1: 4258 words, 22 min 42 s) and Kokoro at about 1.4x real time on this CPU.

## Goal
A page that starts from a library, guides a book through numbered steps, makes the text review comfortable and shows long jobs clearly.

## Out of scope
A native mobile app, accounts, other languages for the interface text (Portuguese first; strings kept in one place so translation is possible later).

## Owner decisions
- [x] D1. Angular (2026-12-21).
- [ ] D2. Look: own identity inspired by Vellichor's style (different accent color and name), not a copy. Recommendation: yes.
- [x] D3. Static mockup first (owner agreed, 2026-12-22; built as Angular routes `/` and `/livro/:slug`, owner's request to use the real addresses) (HTML, no logic, with "O Idiota" and the three voices) for the owner to approve before wiring. Recommendation: yes.
- [ ] D4. Component library: none (own CSS) or Angular Material / CDK. Recommendation: own CSS plus Angular CDK where useful (a11y helpers), no heavy theme.

## Proposal
Screens:
1. **Library**: cards for each book (cover from the first page, title, author, chapters done / total, audio length). "Add book": upload PDF or EPUB.
2. **Book**, with numbered panels:
   - **01 Source**: cover, title, author, badge (`PDF with text`, `scanned PDF: OCR`, `EPUB`), chapters, words, estimated audio and generation time.
   - **02 Chapters**: suggested list (from the EPUB navigation, PDF outline or title lines), editable page ranges, checkboxes, words and minutes per chapter, text status (none, extracted, reviewed), "extract selected".
   - **03 Review**: PDF page image beside the editable text, page by page; removed lines from the filter shown aside (spec 018); (pause marks come with spec 020, later); save with backup; mark as reviewed.
   - **04 Voice**: three voice cards with sample and select; speed (spec 019).
   - **05 Output**: generate selected chapters, one track row per chapter (queued, running with progress, done, failed), player with seeking, download chapter and full book. (Sentence subtitles and the check report come with spec 020, later.)
3. **Job bar**: always visible while a job runs (SSE), with cancel.

Layout (owner, 2026-12-22): use the screen width on desktop (content up to about 1800 px, small side margins), mainly in the review panel, where the PDF page and the text sit side by side at reading size and the page image is sharp (150 dpi). Responsive: at 64rem and below the steps become a scrollable row above the panels; at 48rem and below everything is one column; the chapter table scrolls inside its panel and never widens the page. Checked at 1920, 1366, 768 and 390 px.

Quality: keyboard navigation, visible focus, `aria-live` for progress, contrast checked in both themes, no assets or fonts loaded from the internet at run time.

## Acceptance criteria
- The owner takes chapter 2 of "O Idiota" from the PDF to an MP3 using only the page, starting from the library.
- Closing and reopening the page shows the running job.
- Both themes pass a contrast check; every action works with the keyboard.

## Tasks
- [x] T1. Static mockup; owner review (D2, D3). Reviewed in PR 10; then replaced by real data. Mockup built on branch `feat/angular-mockup`; waiting for the owner's review.
- [x] T2. Angular project, routing, API client, SSE service (SSE and API clients done in PRs 11 to 13). Done: project (Angular 22.3, CLI 22.3.2, zoneless, Vitest, no SSR), router, `HttpClient` with `withFetch()`, health service, strings in `src/app/strings.ts`, `ng serve` proxy to the API. Missing: SSE service and the API clients for books and jobs (with the backend).
- [x] T3. Library and upload (`/adicionar`, 2026-12-23).
- [x] T4. Panels 01 and 02 (PRs 11, 12).
- [x] T5. Panel 03 (review, PR 12). "Marcar como revisado" is still missing.
- [x] T6. Panels 04 and 05 and the player (PRs 13 to 15).
- [ ] T7. Owner tries it in the browser.

## Log
- 2026-12-21: spec created from the owner's decisions and the Vellichor reference.
- 2026-12-21: Angular project created in `web/` (branch `feat/docker-base-and-api`). The first page only shows the server and database state from `/api/health`. Production build without critical CSS inlining, so the CSP needs no inline scripts. 4 unit tests (Vitest) pass; `npm audit`: 0 vulnerabilities.
- 2026-12-22: mockup built (branch `feat/angular-mockup`): library (book cards, add book), book page with side steps and panels 01 Source (badge, facts, estimates from 188 words per minute and Kokoro 1.3x), 02 Chapters (table with checkboxes, pages from the book map, text status), 03 Review (page image placeholder beside an editable text, page buttons, removed lines, save and mark reviewed), 04 Voice (three Kokoro voices, speed), 05 Output (track rows: done, running with progress, queued) and a sticky job bar with cancel. Light, dark and system theme switch (`ThemeService`, saved in localStorage). Own CSS: strong borders, offset shadows, accent `#b4410f` (dark theme `#ff8a50`). No book text is used: the review panel shows placeholder text. Checks: build without warnings, 10 Vitest tests pass, screenshots in both themes with headless Chrome (`.tmp/mockup/`).
- 2026-12-22: owner's review, round 1: the health and mockup messages were permanent boxes; now they are toasts (`ToastService`, `ToastStack`: bottom right, `role=status` or `role=alert`, close button and Esc, no animation with reduced motion). Health is checked every 15 s (`HealthMonitor`): a short success toast on the first ok and on recovery, a persistent alert with "Tentar agora" while the server or the database fails, and a status dot next to the app name. The mockup notice can be closed and stays closed for the tab session. The mockup moved from `/mockup` to `/` and `/livro/:slug` (owner's request). 15 Vitest tests pass; build without warnings.
- 2026-12-22: owner's review, round 2. Rule (owner): toasts only for results and problems (success, warning, error); plain information never goes in a toast. Removed the mockup notice and the start up "server working" toast; the header dot shows the state, an error alert stays while the server or database fails, and a success toast says when it is back. Play, voice sample and download buttons are disabled with the hint "Disponível na próxima etapa": audio needs the backend (an API route that serves the MP3 files from `books/` with Range requests, and voice samples made by the worker from a neutral sentence). The owner asked for working playback: do it first in the backend PR. 16 Vitest tests pass.
- 2026-12-22: owner's review, round 3: the mockup now plays real audio. `AudioService` lists the book's MP3 files from the API; chapter 1 play opens an `<audio controls>` player in panel 05 and its download works; the full book file plays and downloads; "Ouvir amostra" plays (and stops) each voice sample. Buttons stay disabled for files the API does not list. 17 Vitest tests pass.
- 2026-12-22: sample data removed (owner: keep only real data). `features/library` and `features/book` replace `mockup/`; `BooksService` reads the read only API. The job bar was removed until jobs exist. 26 Vitest tests pass; headless Chrome screenshot checked (50 chapters in 4 parts, chapter 1 text beside PDF page 20).
- 2026-12-22: download names (owner's request): `<book title>_capitulo_<NN>.mp3` and `<book title>_completo.mp3`, lowercase, no accents, underscores (`o_idiota_capitulo_01.mp3`). The server sends them in `Content-Disposition` (inline, so the player still streams) and in `downloadName` of the chapter and audio lists; the page uses them in the `download` attribute. Files on disk keep their names. Resuming playback moved to its own spec, 023.
- 2026-12-22: panel 02 "Extrair texto dos selecionados" and panel 03 "Salvar" work (branch `feat/extract-and-save-text`): option to replace existing texts (with a backup), success, warning and error toasts, the page reloads the chapter list without flashing. An HTTP interceptor adds the protection header to every changing request. "Marcar como revisado" still waits for a place to store the review state. 29 Vitest tests pass.
- 2026-12-22: panel 05 "Gerar áudio" works (branch `feat/narration-jobs`): it narrates the chapters selected in panel 02 that have text and no audio, with the voice and speed of panel 04; `JobsService` follows `/api/events` with `EventSource`; a sticky job bar shows the message ("Capítulo 2: parágrafo 4 de 86"), the percentage and a cancel button; toasts when a job ends, fails or is cancelled, and the chapter list reloads to show the new audio. 31 Vitest tests pass.
- 2026-12-22: wide and responsive layout (owner's request; branch `feat/wide-responsive-layout`): app width up to 112rem with fluid padding, steps column 12.5rem, review panel with the page and the text side by side at equal height, page image limited to the screen height and rendered at 150 dpi (cache name includes the dpi), larger text in the editor; breakpoints at 64rem (steps as a row) and 48rem (one column); fixed a page overflow on phones caused by the chapter table. Screenshots with puppeteer-core and the local Chrome at 1920, 1366, 768 and 390 px.
- 2026-12-23: T3 upload done on `feat/add-book`. Page `/adicionar` (choose or drop a file, title, author, editable chapters beside the PDF page, what to correct said next to the button), then the texts are extracted with progress and the reader opens. API `api/audiobooks/adding.py`: `POST /api/uploads` (raw body, 200 MB, kind by content), page previews, `POST /api/books`; unfinished uploads live in `books/.uploads/` and go after a day. "Excluir livro" on the settings page (`DELETE /api/books/{slug}`, with confirmation, refused during a job). `book.json` chapters gained `title` and `item`; pages are optional (EPUB). Fixed on the way: the confirmation dialog did not put the focus on "Cancelar" since spec 028; the app bar was 6 px too wide at 390 px.
