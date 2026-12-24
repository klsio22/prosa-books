# 018: Text extractors by format (digital PDF, scanned PDF, EPUB)

Status: IN PROGRESS (2026-12-23) on branch `feat/add-book`. PDF with text and EPUB work from the page (committed, the owner tries it with real EPUBs); EPUB export (T6) done; left: OCR as a worker job (T4).
Depends on: 017 (digital PDF, DONE), 016 (the worker runs the extractors)
Where to run: project root, in `scripts/`

## Context
- Today there are two ways to get chapter text: `pdf_texto.py` for PDFs with a text layer (spec 017) and OCR (`ocr_paginas_tesseract.py` plus `limpar_ocr.py`) for scanned PDFs.
- Owner request (2026-12-21): accept EPUB too, and later other formats.
- An EPUB is a zip with XHTML files. The reading order is in the package file (`content.opf`, the "spine") and the chapter list is in the navigation file (`nav.xhtml` in EPUB 3, `toc.ncx` in EPUB 2). No OCR is needed and the text is exact.
- A PDF may hold an outline (bookmarks) with the chapters. The new "O Idiota" PDF also has a printed table of contents on PDF pages 6 and 7 (printed page + 7 = PDF page in Part One).
- Idea from ebook2audiobook (`lib/classes/non_text_filter.py`): drop content that is not prose before narrating (URLs, emoji, formulas, code). Here the cases that matter are footnote markers and notes, stray page numbers, URLs and references.
- Library licenses matter: PyMuPDF is AGPL, so it is avoided. `pypdf` (BSD) can read a PDF outline. EPUB can be read with the Python standard library (`zipfile`, `xml.etree`, `html.parser`), no new dependency.

## Goal
One extractor per input kind, all with the same output (one paragraph per line, UTF-8, the format `texto_para_mp3_kokoro.py` reads), plus a chapter list suggestion, so the rest of the app does not care about the format.

## Out of scope
Narration, voices, the screens. TXT, DOCX and ODT input (listed below as later). M4B output (later idea, spec 020 or its own).

## Owner decisions
- [x] D1. EPUB support (owner, 2026-12-21).
- [x] D2. Later formats (owner, 2026-12-23: TXT, DOCX and M4B stay out of this branch): input TXT and DOCX later; output M4B with chapter marks as a future idea.
- [x] D3. (Owner, 2026-12-23: yes.) Non narratable filter: remove footnote markers and notes by default, and show the removed lines in the review screen so nothing disappears silently. Recommendation: yes.

- [x] D4. Export to EPUB (owner, 2026-12-23): "Baixar em EPUB" on the book settings page builds an EPUB from the clean chapter texts (cover, contents, chapters that have text).

## Proposal
```
detect kind ──► pdf-text  : pdf_texto.py           (exists)
            ├─► pdf-scan  : ocr_paginas_tesseract.py + limpar_ocr.py (exist)
            ├─► epub      : epub_texto.py          (new)
            └─► later     : txt, docx
every extractor ──► filter (non narratable) ──► chapter .txt
```
- Detection: EPUB by content (zip with `mimetype` `application/epub+zip`). PDF: run `pdftotext` on a few pages; enough readable letters per page means `pdf-text`, else `pdf-scan`.
- `epub_texto.py`: reads the spine in order, maps chapters from the navigation file, turns XHTML into paragraphs (block elements `p`, `div`, headings), drops scripts, styles, images and footnote links. Security: entry count and total size limits, no absolute paths or `..`, read entries in memory, no extraction to disk; XML parsed without external entities.
- Chapter suggestions: EPUB from the navigation file; PDF from the outline (`pypdf`) and, if absent, from lines that look like chapter titles (`C A P Í T U L O`, `Capítulo I`). The owner confirms or edits the list in the interface (spec 022).
- Filter (in a shared module used by every extractor): footnote markers (superscript numbers, `[1]`, `*`), lines that are only a number, URLs, e-mail addresses, emoji. Each removal is logged in a side file `<chapter>.removed.txt` for the review screen.

## Acceptance criteria
- A public domain EPUB in Portuguese (for example from Project Gutenberg) gives the same chapters as its table of contents, with no HTML left in the text.
- A malicious zip (too many entries, huge uncompressed size, `../` names) is refused with a clear message.
- `pdf_texto.py` output for chapter 1 of "O Idiota" does not change (regression check: 87 paragraphs, 4258 words).
- A scanned PDF is detected as `pdf-scan`.

## Tasks
- [x] T1. (`scripts/text_filter.py`; the review shows `text/removed/chapterNN.txt`.) Shared filter module and its tests.
- [x] T2. `scripts/epub_text.py` with the security limits and tests (including malicious zip fixtures made in the test).
- [x] T3. (`scripts/pdf_chapters.py`.) Kind detection and chapter suggestions (EPUB navigation, PDF outline, title lines).
- [ ] T4. OCR of scanned PDFs as a worker job. (PDF with text and EPUB take about 0.1 s per chapter, so the API runs them directly.)
- [x] T6. (`api/audiobooks/exporting.py`, panel "Saída" of the settings page.) EPUB export (D4).
- [x] T5. Document in `scripts/README.md` (no `pypdf`: `pdftohtml` of poppler, already in the image, reads the outline).

## Risks
- EPUBs vary a lot (one file per chapter, or many chapters per file): chapter suggestions must be editable.
- Filters can remove real text: never silent, always listed for review.

## Log
- 2026-12-21: spec created from the owner's request.
- 2026-12-22: the digital PDF extractor (`pdf_texto.py`) is now called from the API for selected chapters (branch `feat/extract-and-save-text`); spoken titles follow the owner's rule (`audiobooks/titles.py`: "Capítulo dois.", "Parte segunda. Capítulo um."). Scanned PDF and EPUB extractors are still open.
- 2026-12-23: T1 to T3 built on `feat/add-book`, no new dependency. `pdf_text.py` rewritten for other books (running headers and footers, page margins, blocks without indent, words cut at line ends, chapters that start inside a page, footnotes); all 50 chapters of "O Idiota" extract exactly as before, with nothing filtered out. `pdf_chapters.py` suggests its 50 chapters with the right pages (the last one goes to the end of the PDF, over the translator's notes: the owner corrects the page) plus the introduction. `epub_text.py`: contents from EPUB 3 or 2, parts, cover, notes; refuses DRM, zip bombs, names with `..`, XML entities. Known limits: PDFs in two columns, and chapters without a title line or outline (the page offers one entry for the whole book to split by hand).
- 2026-12-23: T6 built, no new dependency: `GET /api/books/{slug}/export.epub` makes an EPUB 3 in memory (with `toc.ncx` for EPUB 2 readers): cover (the one kept with the book, or page 1 of the PDF), contents by part, one file per chapter with text. The first line said by the narrator is dropped when it is exactly the one the app wrote, because the printed title is already there. The settings page lists the chapters without text that stay out. Not run: `epubcheck` (needs Java, not on this machine).
