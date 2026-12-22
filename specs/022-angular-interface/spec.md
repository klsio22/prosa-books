# 022: Angular interface

Status: IN PROGRESS (2026-12-21). Angular project created in `web/` (part of T2); the screens wait for the mockup (T1).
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
Mobile layout beyond basic responsiveness, accounts, other languages for the interface text (Portuguese first; strings kept in one place so translation is possible later).

## Owner decisions
- [x] D1. Angular (2026-12-21).
- [ ] D2. Look: own identity inspired by Vellichor's style (different accent color and name), not a copy. Recommendation: yes.
- [ ] D3. Static mockup first (HTML, no logic, with "O Idiota" and the three voices) for the owner to approve before wiring. Recommendation: yes.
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

Quality: keyboard navigation, visible focus, `aria-live` for progress, contrast checked in both themes, no assets or fonts loaded from the internet at run time.

## Acceptance criteria
- The owner takes chapter 2 of "O Idiota" from the PDF to an MP3 using only the page, starting from the library.
- Closing and reopening the page shows the running job.
- Both themes pass a contrast check; every action works with the keyboard.

## Tasks
- [ ] T1. Static mockup; owner review (D2, D3).
- [ ] T2. Angular project, routing, API client, SSE service. Done: project (Angular 22.3, CLI 22.3.2, zoneless, Vitest, no SSR), router, `HttpClient` with `withFetch()`, health service, strings in `src/app/strings.ts`, `ng serve` proxy to the API. Missing: SSE service and the API clients for books and jobs (with the backend).
- [ ] T3. Library and upload.
- [ ] T4. Panels 01 and 02.
- [ ] T5. Panel 03 (review).
- [ ] T6. Panels 04 and 05 and the player.
- [ ] T7. Owner tries it in the browser.

## Log
- 2026-12-21: spec created from the owner's decisions and the Vellichor reference.
- 2026-12-21: Angular project created in `web/` (branch `feat/docker-base-and-api`). The first page only shows the server and database state from `/api/health`. Production build without critical CSS inlining, so the CSP needs no inline scripts. 4 unit tests (Vitest) pass; `npm audit`: 0 vulnerabilities.
