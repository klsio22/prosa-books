# Specs

Project: local, free audiobooks from PDFs, using local text to speech (Kokoro, with Piper as an option). First book: "O Idiota" (Dostoiévski). Since 2026-12-21 the source is a digital PDF (translation by Manuel Silveira from the English of Eva Martin, 989 pages, real text layer, no OCR needed); the first PDF (translation by José Geraldo Vieira, scanned) was replaced by the owner, and its chapter 1 text and audio are kept in `livros/o-idiota/antigo/`.

General flow: PDF → page images → OCR → clean text (.txt, one per chapter) → Kokoro (voice `pm_santa`) → one MP3 per chapter → one MP3 for the whole book.

Chosen voice engine: Kokoro, voice `pm_santa` (2026-12-21). Piper (voice faber) stays installed and kept: the owner may use it at other times. All test audio (Piper and Kokoro) is kept. Do not delete `.tmp/vozes`, `.tmp/vozes-kokoro`, `.tmp/mp3-teste`, `.tmp/modelos`, `.tmp/venv`, `.tmp/venv-kokoro` or `.tmp/venv-ocr` (spec 014 moves them to the project later, with the owner's ok).

Book folders (git ignored, copyright): `livros/<slug>/` with `<slug>.pdf`, `ocr/` (raw text), `texto/` (reviewed chapters) and `audio/` (`capitulos/` and `<slug>-completo.mp3`). For "O Idiota": `livros/o-idiota/`.

Each spec is one task. Run them in order unless the table says otherwise.

| Spec | Subject | Status | Depends on |
|---|---|---|---|
| 001-folders-and-environment | Project folders and Python environment | DONE (2026-12-21) | nothing |
| 002-install-piper | Install piper-tts and test the command | DONE (2026-12-21) | 001 |
| 003-voice-samples | Download pt_BR voices and make samples | DONE (2026-12-21) | 002 |
| 004-choose-voice | Owner hears samples and picks the voice (`pm_santa`, Kokoro) | DONE (2026-12-21) | 003, 011 |
| 005-install-ocr | OCR engine (EasyOCR in use; tesseract needs the owner's sudo) | IN DECISION (2026-12-21) | nothing |
| 006-ocr-chapter-1 | PDF → images → raw text of chapter 1 (PDF pages 2 to 12) | IN PROGRESS (2026-12-21) | 005 |
| 007-clean-text | Clean the OCR text and review it with the owner | IN PROGRESS (2026-12-21) | 006 |
| 008-chapter-1-audio | Generate the MP3 of chapter 1 | DONE (2026-12-21), approved by the owner | 012, 017 |
| 009-reusable-script | One command for any book | DRAFT (2026-12-21) | 008 |
| 010-wav-to-mp3-script | Script to convert WAV to MP3 | DONE (2026-12-21) | nothing |
| 011-test-kokoro | Test Kokoro as a voice alternative | DONE (2026-12-21) | 003 |
| 012-generate-whole-book | Chapter by chapter, then join into one MP3 | DONE (2026-12-21) | 004, 010, 011 |
| 013-publish-on-github | Get the repository ready to open (nothing is published yet) | DRAFT (2026-12-21) | nothing |
| 014-engines-in-project | Kokoro, OCR and Piper installers and docs inside the project | READY (2026-12-21) | 002, 003, 011, 012 |
| 015-local-web-interface | Local web interface to run the whole flow in the browser | IN PROGRESS (2026-12-21), version 1 built | 009, 014 (not required for v1) |
| 017-text-from-digital-pdf | Chapter text straight from a PDF that has a text layer (`pdf_texto.py`, no OCR) | DONE (2026-12-21) | nothing |

The `execucao.en.md` files in the spec folders are old English checklists from before the specs were translated. They are redundant now.
