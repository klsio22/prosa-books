# 019: Voice choice

Status: DONE (2026-12-22) except T4 (voice mixing, later, owner's call).
Depends on: 016 (API and database), 022 (screen)
Where to run: project root

## Context
- Kokoro has three Brazilian Portuguese voices: `pf_dora` (female), `pm_alex` (male), `pm_santa` (male). The owner chose `pm_santa` for "O Idiota" (spec 004) and approved chapter 1 with it (spec 008).
- Owner request (2026-12-21): be able to pick the voice, not only one fixed voice.
- `texto_para_mp3_kokoro.py` already takes `--voz` and `--velocidade`; `gerar_livro.sh` passes `-v` and `-s`.
- Test samples of the three voices exist in `.tmp/vozes-kokoro/` (`pf_dora.wav`, `pm_alex.wav`, `pm_santa.wav`), but they were made from book text, so they cannot go to the repository.
- Idea from Vellichor: voice cards with "listen to a sample" and "select".

## Goal
Each book has a chosen voice and speed, picked on a screen after listening to short samples.

## Out of scope
Voice cloning, voices of other languages, other engines (Piper stays optional and outside the app for now).

## Owner decisions
- [ ] D1. Voice per book, with a per chapter override as a later improvement. Assumed (2026-12-21), owner to confirm.
- [x] D2. Done (2026-12-22): a neutral sentence, samples generated into the `models` volume (`api/audiobooks/samples.py`). Sample sentence: a short text written for the project (not from a book), so the samples can be generated in the image or committed. Recommendation: generate them on the first run into the `models` volume (no audio files in git).
- [ ] D3. Mixing two voices (Kokoro can average voice tensors). Not promised: test first, later.

## Proposal
- `GET /api/voices`: the three voices with name, gender label and sample URL. The list is fixed in code (allow list): the API refuses any other voice name.
- Book settings: `voice` (default `pm_santa`), `speed` (0.8 to 1.3, default 1.0), stored in `books`.
- Samples: a `samples` job renders one sentence per voice once, into the `models` volume, MP3.
- The narrate job reads voice and speed from the book.
- Changing the voice after chapters exist: the screen warns that finished chapters keep the old voice, and offers to redo them.

## Acceptance criteria
- The three samples play on the voice screen.
- A book narrated with `pf_dora` has that voice in every chapter MP3, and the choice survives a restart.
- An unknown voice name in the API gives 400.

## Tasks
- [x] T1. Sample sentence and `samples` job (`api/audiobooks/samples.py`, 2026-12-22).
- [x] T2. Voice and speed in the book model and API, with validation. Done (2026-12-22): `voice` and `speed` in `book.json` (defaults `pm_santa` and 1.0), `PUT /api/books/{slug}/voice` (write header, voice from the three Kokoro voices, speed 0.5 to 2.0, atomic write of `book.json`), returned with the book; the page loads them and saves each choice, with a status line instead of a toast.
- [x] T3. Voice cards in the interface (spec 022), with sample playback and a speed control (2026-12-22).
- [ ] T4. Test D3 (mixing) and record the result, later.

## Log
- 2026-12-21: spec created from the owner's request.
- 2026-12-22: T2 done; the choice lives in `book.json` so it travels with the book folder. pytest 153 and Vitest 41 passed; on the real app the book shows `pm_santa`, 1.0 until the owner picks another voice.
