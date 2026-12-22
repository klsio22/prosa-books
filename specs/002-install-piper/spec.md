# 002: Install Piper

Status: DONE (2026-12-21)
Depends on: 001
Where to run: project root, using `.tmp/venv`

## Context
- Current repository: https://github.com/OHF-Voice/piper1-gpl (the old rhasspy/piper is archived). Given by the owner.
- The owner saw a failed merge on GitHub. It did not affect the published package.
- System Python is 3.14.4. Piper installed fine on it.

## Goal
`piper-tts` installed in the venv and `python -m piper_tts --help` working.

## Out of scope
Downloading voices (spec 003).

## Owner decisions
- [x] D1. If the install failed on Python 3.14, use an older Python. Not needed.

## Proposal
`pip install piper-tts` inside the venv, with the log in `.tmp/instalacao-piper.log`.

## Acceptance criteria
- `piper-tts` version shown by pip.
- `--help` runs without error.

## Tasks
- [x] T1. Install `piper-tts`.
- [x] T2. Run `--help` and check the flags.
- [x] T3. Not needed (only if the install failed).

## Risks
- Dependency failure on Python 3.14. Did not happen.

## Log
- 2026-12-21: executed. `piper-tts` 1.9.2 installed on Python 3.14 with no error. The command flags match the docs.
