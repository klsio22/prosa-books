# 012: Generate the whole book (chapter by chapter, then join into one MP3)

Status: DONE (2026-12-21). Tested on a fake book; the real book is waiting for the cleaned chapter texts.
Depends on: 004, 010, 011
Where to run: project root, scripts in `scripts/`

## Context
- Owner wants the whole book, generated chapter by chapter and joined at the end. All audio in MP3.
- Measured: Kokoro `pm_santa` runs 1.4x faster than real time. Estimate for the book: 15 to 20 h of audio, 10 to 14 h of generation. Chapter by chapter does not cut total time. It lets the owner listen while the rest generates, and resume after a failure.
- Format: plain MP3, which has no reliable chapter marks, so the per-chapter MP3s are kept too.

## Goal
One command reads `livros/<book>/texto/*.txt`, makes one MP3 per chapter in `livros/<book>/audio/capitulos/` (skipping finished ones) and joins them into `livros/<book>/audio/<book>-completo.mp3`.

## Out of scope
OCR and text cleanup (specs 005 to 007).

## Owner decisions
- [x] D1. Format: MP3 for everything.
- [x] D2. Generate per chapter and join at the end.

## Proposal
- `scripts/texto_para_mp3_kokoro.py`: one MP3 per `.txt`, in alphabetical order, one paragraph per line, pause between paragraphs. Writes `.parcial.mp3` and renames only when finished, so an interrupted chapter never looks done.
- `scripts/juntar_mp3.sh`: joins the MP3s of a folder without re-encoding.
- `scripts/gerar_livro.sh`: runs both for one book.
- File naming: `capitulo01.txt`, `capitulo02.txt`, with leading zeros.

## Acceptance criteria
- Fake book with 2 chapters gives 2 MP3s and 1 joined MP3 with matching duration.
- Running again does not redo finished chapters.
- A leftover `.parcial.mp3` is redone and ignored by the join.

## Tasks
- [x] T1. Write `scripts/texto_para_mp3_kokoro.py`.
- [x] T2. Write `scripts/juntar_mp3.sh`.
- [x] T3. Write `scripts/gerar_livro.sh`.
- [x] T4. Test with a fake book in `.tmp/teste-livro/`.
- [x] T5. Check durations and resume.

## Risks
- Hard-wrapped lines in the text create wrong pauses. Spec 007 must deliver one paragraph per line.
- 10 to 14 h of generation: run in the background, plugged in.

## Log
- 2026-12-21: executed. Fake book: chapters 6.5 s, 6.8 s and 2.95 s; joined file 16.39 s (sum 16.28 s). Resume skipped finished chapters and redid a chapter that had a leftover `.parcial.mp3`. The joined file decodes with no error. ffmpeg printed harmless dts warnings while joining.
