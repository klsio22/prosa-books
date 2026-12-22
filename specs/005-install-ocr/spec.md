# 005: Install an OCR engine

Status: DONE (2026-12-21). tesseract is the OCR. EasyOCR was removed on 2026-12-22 (owner's decision), with its environment and `scripts/ocr_paginas.py`.
Depends on: nothing
Where to run: system (needs sudo for tesseract)

## Context
- The PDF text layer is scrambled (checked: `pdftotext` on page 2 returns garbage). OCR is required.
- System is Ubuntu (checked in `/etc/os-release`).
- `tesseract` is not installed. `sudo` asks for a password, so the assistant cannot install it (checked with `sudo -n true`).
- EasyOCR (Portuguese) works without sudo in `.tmp/venv-ocr` (about 1.3 GB). Its quality is good (average confidence 0.84 on page 2) but it often turns commas into semicolons and reads some "o" as "0" or "OS" as "os".

## Goal
An OCR engine that reads the book pages well enough for narration.

## Out of scope
Running the OCR (spec 006). Making the engines part of the project (spec 014).

## Owner decisions
- [x] D1. Install tesseract? ANSWER: installed. Command for the owner to run: `sudo apt install tesseract-ocr tesseract-ocr-por`. Recommendation: yes, it usually reads punctuation better. Until then EasyOCR is used.

## Acceptance criteria
- `tesseract --list-langs` lists `por` (if D1 is yes), or EasyOCR output is accepted by the owner after review.

## Tasks
- [x] T1. Check the distribution (Ubuntu).
- [x] T2. Install EasyOCR as a fallback, without sudo.
- [x] T3. Owner installed tesseract (5.5.0) with the Portuguese language data.
- [x] T4. Compared on chapter 1 (pages 2 to 12): tesseract is better (see Log).

## Risks
- EasyOCR punctuation errors change pauses in the narration. The owner reviews the text (spec 007).

## Log
- 2026-12-21: spec created. EasyOCR installed in `.tmp/venv-ocr` because sudo needs a password.
- 2026-12-21: owner installed tesseract 5.5.0 (`por` available). Comparison on chapter 1: tesseract 5177 words and 38 semicolons, EasyOCR 5004 words and 173 semicolons; 4 s per page against 28 s. Tesseract recovered words EasyOCR dropped. Text for chapter 1 now comes from tesseract (`scripts/ocr_paginas_tesseract.py`).
- 2026-12-22: EasyOCR removed at the owner's request (`scripts/ocr_paginas.py`, `requirements/ocr.txt`, `.tmp/venv-ocr`). tesseract runs in the app image.
