# 006: OCR of chapter 1

Status: SUPERSEDED (2026-12-22). It covered the first, scanned translation, replaced on 2026-12-21 by the digital PDF (spec 017); the open review task no longer applies.
Depends on: 005
Where to run: project root, output in `livros/o-idiota/ocr/`

## Context
- PDF: `livros/o-idiota/o-idiota.pdf`, 516 pages, A4, made by Ghostscript from a .doc (checked with `pdfinfo`). Translation by José Geraldo Vieira.
- Layout (checked by looking at pages 1 to 12): PDF page 1 is the cover and index; "PRIMEIRA PARTE" and "— 1 —" start on page 2; chapter 1 ends at the top of page 12, right before "— 2 —". So chapter 1 is PDF pages 2 to 12.
- Page 7 has a footnote ("* Nota: Iurôdivii...") and a block of short lines (a telegram). Review it by hand.

## Goal
Raw OCR text of chapter 1 in `livros/o-idiota/ocr/capitulo01.bruto.txt`. Page images stay in `.tmp/ocr/paginas/` (temporary).

## Out of scope
Cleaning and reviewing the text (spec 007).

## Owner decisions
- [x] D1. PDF path: `livros/o-idiota/o-idiota.pdf`.
- [x] D2. Chapter 1 pages: found by the assistant by looking at the pages (2 to 12). The owner can correct this.

## Proposal
`scripts/ocr_paginas.py` renders each page at 200 dpi and runs EasyOCR (Portuguese). It saves one JSON per page with the text boxes and their positions in `.tmp/ocr/json/`.

## Acceptance criteria
- JSON for pages 2 to 12 exists.
- A sample of lines was read and is legible Portuguese.

## Tasks
- [x] T1. Find the chapter 1 pages.
- [x] T2. Test OCR on one page.
- [x] T3. Run OCR on pages 2 to 12.
- [x] T4. DROPPED (2026-12-22), old translation. Check a sample against the page image (the assistant spotted dropped words, for example "O grupo barulhento" came out as "grupo barulhento").

## Risks
- OCR errors in Russian names and accents. Reviewed in spec 007.

## Log
- 2026-12-21: pages 2 to 12 located. OCR of the 11 pages done (about 28 s per page on CPU). Chapter 1 ends at the top of page 12, before the "— 2 —" marker, which the OCR read as a bare "2".
