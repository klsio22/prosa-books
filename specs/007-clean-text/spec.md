# 007: Clean and review the text

Status: SUPERSEDED (2026-12-22). It cleaned the OCR text of the first, scanned translation, replaced by the digital PDF (spec 017). Name spelling and punctuation are now reviewed per chapter in the review panel of the app (spec 022).
Depends on: 006
Where to run: project root, output in `livros/o-idiota/texto/capitulo01.txt`

## Context
- The TTS reads plain text (UTF-8) and uses punctuation for rhythm. Markdown is not interpreted.
- OCR leaves page numbers, running headers, line breaks inside sentences, and typical character errors.
- Page layout gives the paragraph breaks: the first line of a paragraph is indented (about 77 px at 200 dpi).

## Goal
`livros/o-idiota/texto/capitulo01.txt` clean, one paragraph per line, reviewed by the owner.

## Out of scope
Generating audio (spec 008).

## Owner decisions
- [x] D1. How to read the chapter title. Default: spoken line "Capítulo um." (recommended option). The owner can change it.
- [x] D2. DROPPED (2026-12-22), old translation; reviewed per chapter in the app. Spelling of proper names (Míchkin, Nastácia Filíppovna...). The owner confirms the translation's spelling.

## Proposal
`scripts/limpar_ocr.py` groups boxes into lines, drops page numbers and headers, splits paragraphs by indentation, joins lines, drops footnotes, and fixes common OCR errors ("0" to "o", "OS" to "os"). It stops at the marker of the next chapter.

## Acceptance criteria
- No page numbers, headers or line-break hyphens in the text.
- The owner reviewed and approved the file.

## Tasks
- [x] T1. Write `scripts/limpar_ocr.py`.
- [x] T2. Run it on chapter 1: 118 paragraphs, 5004 words, ends correctly at "resolveu tomar um fiacre".
- [x] T3. DROPPED (2026-12-22), old translation; reviewed per chapter in the app. Owner reviews names and commas/semicolons.

## Risks
- Automatic cleanup deleting good text: compare before and after on a sample.
- Commas read as semicolons by EasyOCR.

## Log
- 2026-12-21: spec created, cleanup script written and run on chapter 1. Fixes added after the first run: stop at the bare chapter number, "Ihe" to "lhe", "0" after a full stop to "O". Known remaining OCR errors: dropped small words, commas read as semicolons. The owner must review.
