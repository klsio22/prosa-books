# 009: One command for any book

Status: SUPERSEDED (2026-12-22) by `scripts/gerar_livro.sh` (spec 012), run in the app image with `./run.sh generate <book>` (spec 016), and by the job queue of the app.
Depends on: 008
Where to run: project root, in `scripts/`

## Context
- Part of this is already done: `scripts/gerar_livro.sh` turns `texto/*.txt` into chapter MP3s and a joined MP3 (spec 012).
- What is still manual: PDF to images, OCR, cleanup, and finding the chapter page ranges.
- Security: Python scripts follow OWASP (no `shell=True`, validated paths, nothing from the PDF is executed).

## Goal
One command that takes a PDF and a chapter list and delivers the MP3s. Default engine: Kokoro `pm_santa` (spec 004).

## Out of scope
Graphical interface, publishing or distributing audio.

## Owner decisions
- [x] D1. DROPPED (2026-12-22), superseded. Language of the glue script. Recommendation: Python.
- [x] D2. DROPPED (2026-12-22), superseded. Process a whole book from a chapter index. Recommendation: later, in its own spec, after chapter 1 works.

## Proposal
`scripts/pdf_para_audiolivro.py --pdf ... --capitulos capitulos.json` with steps that can be skipped (for example, use an already reviewed `.txt`). It calls the existing scripts instead of duplicating them.

## Acceptance criteria
- Running it with the chapter 1 parameters gives the same result as the manual steps.
- `scripts/README.md` explains the use.

## Tasks
- [x] T1. DROPPED (2026-12-22), superseded. Write the script from the manual steps.
- [x] T2. DROPPED (2026-12-22), superseded. Test with chapter 1.
- [x] T3. DROPPED (2026-12-22), superseded. Update `scripts/README.md`.

## Risks
- Books with other layouts (two columns, footnotes) need cleanup changes.

## Log
- 2026-12-21: spec created.
