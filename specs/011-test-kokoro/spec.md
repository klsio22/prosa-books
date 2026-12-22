# 011: Test Kokoro as a voice alternative

Status: DONE (2026-12-21)
Depends on: 003
Where to run: project root, separate environment `.tmp/venv-kokoro`

## Context
- The owner liked Piper's faber but wanted to hear Kokoro first (2026-12-21).
- Kokoro pt-BR voices: `pf_dora` (female), `pm_alex` and `pm_santa` (male), `lang_code="p"` (web search on 2026-12-21, third party example).
- Kokoro did not install on Python 3.14 (the pip version found pins `numpy==1.26.4`). `uv` created a Python 3.12 environment.

## Goal
One sample per Kokoro pt-BR voice, same text as the Piper samples.

## Out of scope
Changing the project engine (decided in spec 004).

## Owner decisions
- [x] D1. Test Kokoro in a separate environment.

## Acceptance criteria
- One WAV and one MP3 per voice, duration above zero, Piper untouched.

## Tasks
- [x] T1. Create `.tmp/venv-kokoro` with Python 3.12 via uv.
- [x] T2. Install kokoro, soundfile and CPU torch.
- [x] T3. Generate one sample per voice.
- [x] T4. Convert to MP3 and check durations.
- [x] T5. Owner listens and compares.

## Risks
- Large download. CPU torch keeps it smaller (the environment is 1.2 GB).

## Log
- 2026-12-21: executed. Samples: pf_dora 19.3 s, pm_alex 19.4 s, pm_santa 19.8 s. Measured speed: 55 words, 19.8 s of audio in 14.3 s (1.4x real time). Owner chose `pm_santa`.
