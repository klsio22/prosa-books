# 011 execution checklist (translation of the approved spec)

- [x] T1. `uv venv --python 3.12 .tmp/venv-kokoro`
- [x] T2. Install kokoro, soundfile and CPU torch into `.tmp/venv-kokoro`
- [x] T3. Generate one WAV per pt-BR voice (pf_dora, pm_alex, pm_santa) in `.tmp/vozes-kokoro/` from `.tmp/vozes/amostra.txt`
- [x] T4. Convert to MP3 with `scripts/wav_para_mp3.sh` into `.tmp/mp3-teste/`, check durations
- [x] T5. Owner listens and compares with faber
