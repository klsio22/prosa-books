# 001: Project folders and virtual environment

Status: DONE (2026-12-21)
Depends on: nothing
Where to run: project root

## Context
- The project folder was empty on 2026-12-21 (checked with `ls -la`).
- Python 3.14.4 and pip are installed (checked with `command -v`).
- The folder is not a git repository yet. The `.gitignore` is created anyway so it applies once it becomes one.
- Owner decision (2026-12-21): books may be under copyright, so PDF, text and audio live in a folder that git never tracks.
- Owner rule: temporary files go in `<root>/.tmp/<topic>/`.

## Goal
Folder structure created, `.gitignore` in place, and an empty Python virtual environment.

## Out of scope
Installing Piper (spec 002).

## Owner decisions
None.

## Proposal
Folders: `.tmp/venv`, `.tmp/vozes`, `.tmp/ocr`, `livros/o-idiota/`.
`.gitignore`: `livros/`, `.tmp/`, `*.pdf`, `*.wav`, `*.mp3` (safety net in case a file leaves `livros/`).

## Acceptance criteria
- Folders exist and `.gitignore` has the lines above.
- `.tmp/venv/bin/python --version` answers.

## Tasks
- [x] T1. Create the folders.
- [x] T2. Create `.gitignore`.
- [x] T3. Create the venv.
- [x] T4. Check the Python version.

## Risks
- Python 3.14 may break some dependencies (this showed up for Kokoro, see spec 011).

## Log
- 2026-12-21: spec created and executed.
