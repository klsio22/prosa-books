# 008: Chapter 1 audio

Status: DONE (2026-12-21). Chapter 1 audio from the new digital PDF (spec 017) was heard and approved by the owner.
Depends on: 004 (DONE), 011 (DONE), 012 (DONE), 017 (DONE). Spec 007 (OCR review) no longer blocks it: the new text comes from the PDF text layer.
Where to run: project root. Input `livros/o-idiota/texto/`, output `livros/o-idiota/audio/`

## Context
- Voice chosen by the owner: `pm_santa` from Kokoro (spec 004). Engine: `.tmp/venv-kokoro` (Python 3.12), model `hexgrad/Kokoro-82M`, `lang_code="p"`, 24000 Hz.
- The generation script already exists: `scripts/gerar_livro.sh` (spec 012). It makes one MP3 per chapter and then a joined MP3.
- Backup plan: Piper with voice faber.
- Owner wants MP3 for every audio file.

## Goal
`capitulo01.mp3` generated with `pm_santa`, from the reviewed text.

## Out of scope
Other chapters and other books (spec 009).

## Owner decisions
- [x] D1. Format: MP3 only (2026-12-21).
- [x] D2. MP3 quality: 64 kbps mono (default of `wav_para_mp3.sh`).

## Proposal
Run `scripts/gerar_livro.sh o-idiota -a "Dostoiévski" -l "O Idiota"` once `texto/capitulo01.txt` exists. The owner listens from start to end to find reading errors.

## Acceptance criteria
- `livros/o-idiota/audio/capitulos/capitulo01.mp3` exists and its duration fits the text size (checked with `ffprobe`).
- The owner listened and approved, or listed fixes (which go back to spec 007).

## Tasks
- [x] T1. Generate chapter 1 (first run of the pipeline on the real book). Draft from the old PDF done; new run from the new PDF started.
- [x] T2. Check duration (22 min 42 s for 4258 words, about 188 words per minute: fits).
- [x] T3. Owner listens and approves (2026-12-21: "agora ficou bom").

## Risks
- Reading errors from abbreviations or OCR mistakes: fix the text and regenerate.
- Generation time: measure on chapter 1 (Kokoro runs about 1.4x faster than real time on this machine).

## Log
- 2026-12-21: spec created. Draft generation started with `scripts/gerar_livro.sh o-idiota` on the unreviewed text (118 paragraphs). It must be regenerated after the owner reviews the text: delete `livros/o-idiota/audio/capitulos/capitulo01.mp3` and run the command again.
- 2026-12-21: the draft from the old PDF finished at 21:05: 29 min 08 s of audio in 19 min 08 s (1.5x real time), log `.tmp/logs/o-idiota.log`. The owner listened and liked the voice, but found the old translation hard, and replaced the PDF (spec 017). Old audio moved to `livros/o-idiota/antigo/audio/`.
- 2026-12-21: new generation started from the new `texto/capitulo01.txt` (88 lines, 4258 words): `scripts/gerar_livro.sh o-idiota -a "Dostoiévski" -l "O Idiota"`, log `.tmp/logs/o-idiota-v2.log`.
- 2026-12-21: new generation finished: 22 min 42 s of audio in 15 min 43 s (1.4x real time). `ffprobe`: `capitulo01.mp3` and `o-idiota-completo.mp3` both 1362.0 s, 11 MB. Log `.tmp/logs/o-idiota-v2.log`, exit code 0.
- 2026-12-21: the owner approved chapter 1. The full book waits: the owner does the web interface first (spec 016), then the whole book is generated.
