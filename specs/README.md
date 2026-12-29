# Specs

Project: local, free audiobooks from PDFs, using local text to speech (Kokoro). First book: "O Idiota" (Dostoiévski). Since 2026-12-21 the source is a digital PDF (translation by Manuel Silveira from the English of Eva Martin, 989 pages, real text layer, no OCR needed); the first PDF (translation by José Geraldo Vieira, scanned) was replaced by the owner.

General flow: PDF or EPUB → text (straight from a digital PDF or EPUB, or OCR for a scanned PDF) → clean text (.txt, one per chapter) → Kokoro (voice `pm_santa`) → one MP3 per chapter → one MP3 for the whole book.

Chosen voice engine: Kokoro, voice `pm_santa` (2026-12-21). Piper, EasyOCR, the old `.tmp/venv-*` environments and the test audio were removed on 2026-12-22 (owner's decision); everything runs in the app image.

Book folders (git ignored, copyright): `books/<slug>/` with `book.json`, `source/`, `text/`, `audio/` and `ocr/` (spec 024; layout in `api/audiobooks/storage.py`).

Each spec is one task. Run them in order unless the table says otherwise.

| Spec | Subject | Status | Depends on |
|---|---|---|---|
| 001-folders-and-environment | Project folders and Python environment | DONE (2026-12-21) | nothing |
| 002-install-piper | Install piper-tts and test the command | DONE (2026-12-21) | 001 |
| 003-voice-samples | Download pt_BR voices and make samples | DONE (2026-12-21) | 002 |
| 004-choose-voice | Owner hears samples and picks the voice (`pm_santa`, Kokoro) | DONE (2026-12-21) | 003, 011 |
| 005-install-ocr | OCR engine: tesseract (EasyOCR removed 2026-12-22) | DONE (2026-12-21) | nothing |
| 006-ocr-chapter-1 | PDF → images → raw text of chapter 1 (PDF pages 2 to 12) | SUPERSEDED (2026-12-22), old translation | 005 |
| 007-clean-text | Clean the OCR text and review it with the owner | SUPERSEDED (2026-12-22), old translation; review in the app | 006 |
| 008-chapter-1-audio | Generate the MP3 of chapter 1 | DONE (2026-12-21), approved by the owner | 012, 017 |
| 009-reusable-script | One command for any book | SUPERSEDED (2026-12-22) by `./run.sh generate` and the job queue | 008 |
| 010-wav-to-mp3-script | Script to convert WAV to MP3 | DONE (2026-12-21) | nothing |
| 011-test-kokoro | Test Kokoro as a voice alternative | DONE (2026-12-21) | 003 |
| 012-generate-whole-book | Chapter by chapter, then join into one MP3 | DONE (2026-12-21) | 004, 010, 011 |
| 013-publish-on-github | Repository on GitHub (private now; public later) | IN PROGRESS (2026-12-29), docs and clean install checked; history cleanup and public settings remain | nothing |
| 014-engines-in-project | Engines inside the project | DONE (2026-12-22), replaced by the Docker image (016) | 002, 003, 011, 012 |
| 015-local-web-interface | Local web interface v1 (Python standard library, plain HTML) | REMOVED (2026-12-22), superseded by 016 | 009, 014 |
| 016-app-architecture | Angular, FastAPI, PostgreSQL, Docker Compose started by `run.sh` | IN PROGRESS (2026-12-23), only the upload (022 T3) left; NVIDIA not now | nothing |
| 017-text-from-digital-pdf | Chapter text straight from a PDF that has a text layer (`pdf_texto.py`, no OCR) | DONE (2026-12-21) | nothing |
| 018-text-extractors-and-epub | One extractor per format (digital PDF, scanned PDF, EPUB), chapter suggestions, non narratable filter | IN PROGRESS (2026-12-23), PDF, EPUB and EPUB export done; OCR job left | 016, 017 |
| 019-voice-choice | Pick one of the three pt-BR Kokoro voices per book, with samples | DONE (2026-12-22), saved per book; voice mixing later | 016, 022 |
| 020-audio-check-subtitles-pauses | Sentence timing for read along (Whisper), pause marks; the audio check was dropped (D3) | IN PROGRESS (2026-12-22), timing built, check dropped, pause marks later | 016, 019 |
| 021-repository-practices | `SECURITY.md`, `CONTRIBUTING.md`, CI, credits | IN PROGRESS (2026-12-21), license and security scans in CI done | 013, 016 |
| 022-angular-interface | Library, numbered panels, text review beside the page, player | IN PROGRESS (2026-12-22), panels and upload done, owner tries it | 016, 018, 019 |
| 023-playback-position | Resume audio where it stopped (database, with a local copy) | DONE (2026-12-22), owner to try it | 016, 022 |
| 024-books-storage-layout | `books/` with English names, one storage layer, move without generating again; CI image job on `develop` and `main` | DONE (2026-12-22) | 016, 022, 023 |
| 025-usability-and-accessibility | Actions next to the selection, player in place, delete with confirmation, readable review panel, WCAG 2.2 AA | DONE (2026-12-22), owner to try it | 022, 024 |
| 026-mark-as-reviewed | Mark a chapter text as reviewed (database, tied to the text by its hash) | DONE (2026-12-22), owner to try it | 022, 023, 025 |
| 027-reader-interface-redesign | Reader style interface (Apple Books reference): top bar, chapter panel, "Aa" menu, player bar | IN PROGRESS (2026-12-23), merged, owner tries it | 022, 025, 026 |
| 028-ui-components | Shared UI components: one button (`appButton`), back link, choice group, stepper; cascade layers | IN PROGRESS (2026-12-23), T6 on `feat/add-book` | 022, 025, 027 |
| 029-conversion-queue | Queue of chapters to convert: many at once, also while another is converting; one by one in order, percentage and time left, cancel, go on after a restart | PLANNED (2026-12-24) | 016, 027, 028 |

The `execucao.en.md` files in the spec folders are old English checklists from before the specs were translated. They are redundant now.

Order agreed with the owner (2026-12-21, updated the same day), one pull request each: (1) specs 016 to 022 and repository practices (merged), (2) `feat/docker-base-and-api` (Docker, API health, Angular project, CI), (3) `feat/backend-books-and-jobs`, (4) `feat/angular-library-and-panels`, (5) rename folders and scripts to English, then EPUB and voices. The handoff and spec updates go inside each of these PRs, never in a PR of their own. The audio check (020) is deferred. The full book is generated after the interface. Future idea, no spec yet: send the finished audiobook to an Audiobookshelf server (from ebook2audiobook).
