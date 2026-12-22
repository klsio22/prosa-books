# 017: Text from a digital PDF

Status: DONE (2026-12-21). Chapter 1 of the new PDF extracted and checked.
Depends on: nothing
Where to run: project root

## Context
- 2026-12-21: the owner replaced `livros/o-idiota/o-idiota.pdf` with another edition, because the first translation used old and hard words. The first PDF no longer exists on disk.
- New PDF (checked with `pdfinfo`): "O Idiota", translation by Manuel Silveira from the English version of Eva Martin, 989 pages, made with Microsoft Word, page size 419.52 x 595.2 pt. It has a real text layer: `pdftotext` gives clean, readable text.
- With a text layer there is no need for page images or OCR, and the words are exact (no commas read as semicolons, no dropped words).
- The PDF license page says it is free on its platform and that sharing it elsewhere needs permission. It stays in `livros/` (git ignored), personal use only.
- Layout seen in `pdftotext -layout`: each paragraph starts with an indent of 4 spaces; running headers are written with spaced letters (`O   I D I O T A` on even pages, `P A R T E   P R I M E I R A · C A P Í T U L O   I` on odd pages); the page number is alone on a line; a chapter starts on a new page with `C A P Í T U L O` and a Roman number. The edition does not hyphenate words.
- Chapter 1 (Part One): PDF pages 20 to 36 (printed pages 13 to 29). Chapter 2 starts on PDF page 37. Book chapter index: PDF page 6 and 7 (printed page + 7 = PDF page, at least in Part One).

## Goal
A script that turns a page range of a text PDF into one clean chapter file, and chapter 1 made with it.

## Out of scope
Scanned PDFs (they keep using OCR, specs 005 to 007). Finding chapter boundaries automatically (spec 009).

## Owner decisions
- [x] D1. Redo chapter 1 from the new PDF (owner, 2026-12-21).
- [x] D2. Keep the old chapter 1 files (old text, raw OCR, old audio) in `livros/o-idiota/antigo/`, not deleted (owner "ok", 2026-12-21).

## Acceptance criteria
- `livros/o-idiota/texto/capitulo01.txt` starts with "Capítulo um." and "No fim de novembro, num dia de degelo" and ends with "resolveu tomar uma carruagem de aluguel."
- No header, page number or spaced letters left in the text.
- Number of paragraphs equals the number of indented text lines in the PDF range.

## Tasks
- [x] T1. Move the old chapter 1 files to `livros/o-idiota/antigo/`.
- [x] T2. Write `scripts/pdf_texto.py`.
- [x] T3. Extract chapter 1 and check it.
- [x] T4. Document it in `scripts/README.md`.

## Log
- 2026-12-21: spec created and done. `python3 -I scripts/pdf_texto.py livros/o-idiota/o-idiota.pdf --de 20 --ate 36 --saida livros/o-idiota/texto/capitulo01.txt --titulo "Capítulo um."` gave 88 lines (title plus 87 paragraphs), 4258 words. Checks: first and last sentences match the PDF; grep for spaced letters, double spaces, lone numbers and "word- word" found nothing; no paragraph starts with a lowercase letter; every paragraph ends with punctuation; 87 indented non header lines in `pdftotext -layout -f 20 -l 36` = 87 paragraphs. The text keeps the edition's punctuation, including em dashes in dialogue (source text, not changed). Old files moved: `antigo/texto/capitulo01.txt`, `antigo/ocr/capitulo01.bruto.txt`, `antigo/audio/capitulos/capitulo01.mp3`, `antigo/audio/o-idiota-completo.mp3`.
