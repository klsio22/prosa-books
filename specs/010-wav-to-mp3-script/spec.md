# 010: WAV to MP3 script

Status: DONE (2026-12-21)
Depends on: nothing (uses the installed ffmpeg)
Where to run: project root, script in `scripts/`

## Context
- Piper and Kokoro produce WAV. MP3 is smaller and plays on any phone (owner request).

## Goal
`scripts/wav_para_mp3.sh` converts one WAV, or every WAV in a folder, into an MP3 ready for a phone. Reusable for any book.

## Out of scope
Generating the WAV (spec 008) and the full PDF to MP3 flow (spec 009).

## Owner decisions
- [x] D1. Default quality: 64 kbps mono. Changeable with `-b`.

## Proposal
`scripts/wav_para_mp3.sh <file.wav or folder> [-o output] [-b 64k] [-t title] [-a author] [-l album] [-f]`. It does not overwrite existing MP3s unless `-f`. Safe quoting, `set -euo pipefail`, no `eval`.

## Acceptance criteria
- MP3 duration equals WAV duration (difference under 1 s).
- A folder gives one MP3 per WAV.
- No argument or a missing file prints the help and exits with an error.

## Tasks
- [x] T1. Write the script.
- [x] T2. Test with the WAV files in `.tmp/vozes/`.
- [x] T3. Check durations with `ffprobe`.

## Risks
- ffmpeg without `libmp3lame`. Did not happen.

## Log
- 2026-12-21: tested on the 4 sample WAVs: same duration, title tag written, existing files skipped, error without arguments.
