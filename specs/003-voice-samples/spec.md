# 003: pt_BR voice samples

Status: DONE (2026-12-21)
Depends on: 002
Where to run: project root

## Context
- Voice list command: `python -m piper_tts.download_voices`. Download: same command with the voice name and `--data-dir`.
- Voices come from the Hugging Face repository `rhasspy/piper-voices` (checked in `piper_tts/download_voices.py`).
- pt_BR voices available: cadu, edresson, faber, jeff (all `medium`). Also pt_PT-tugão (European Portuguese).
- The assistant cannot hear audio. Choosing the voice is the owner's job.

## Goal
One WAV per pt_BR voice, same text, in `.tmp/vozes/`.

## Out of scope
Choosing the voice (spec 004).

## Owner decisions
- [x] D1. Sample text: the assistant's own test paragraph (option B), because the book text was not pasted yet.

## Acceptance criteria
- One `.wav` per voice, duration above zero (checked with `ffprobe`).

## Tasks
- [x] T1. List voices.
- [x] T2. Download the four pt_BR voices to `.tmp/modelos`.
- [x] T3. Save the sample text in `.tmp/vozes/amostra.txt`.
- [x] T4. Generate one WAV per voice.
- [x] T5. Check durations.

## Risks
- Download needs internet.

## Log
- 2026-12-21: executed. Samples: cadu 22 s, edresson 25 s, faber 20 s, jeff 22 s. Models in `.tmp/modelos`.
