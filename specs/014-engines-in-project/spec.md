# 014: Engines (Kokoro, OCR, Piper) as part of the project

Status: DONE (2026-12-22), replaced by spec 016: the Docker image installs Kokoro, tesseract, ffmpeg and poppler, every script runs in it (`./run.sh script`, `./run.sh generate`), and the old `.tmp/venv-*` environments, Piper and EasyOCR were removed at the owner's request.
Depends on: 002, 003, 011, 012
Where to run: project root

## Context
- The engines live in `.tmp/` today (the temporary folder): `.tmp/venv` (Piper), `.tmp/venv-kokoro` (Kokoro), `.tmp/venv-ocr` (EasyOCR), `.tmp/modelos` (Piper voices). Helper scripts were moved to `scripts/` on 2026-12-21 (`ocr_paginas.py`, `kokoro_amostra.py`, `kokoro_tempo.py`).
- Owner request (2026-12-21): engine installation must be documented, available in the project (not in temporary files) and optional.
- Python environments cannot be moved (paths are stored inside) and weigh about 1.2 to 1.3 GB each. They do not go to git. What goes to git is the recipe to recreate them.
- `uv` caches downloaded packages, so recreating an environment is fast.
- tesseract needs sudo and is not installed. EasyOCR works without sudo but turns some commas into semicolons.

## Goal
Each engine has pinned versions in the repository, an installer and a document saying what it is, what it is for, whether it is required or optional, its size and how to install it. Nothing essential stays in `.tmp/`.

## Out of scope
Choosing another voice or OCR engine.

## Owner decisions
- [x] D1. DROPPED (2026-12-22), replaced by the Docker image. Environment folder. A) `.venv/<engine>/`; B) `engines/<engine>/`. Recommendation: A (Python convention, ignored by git).
- [x] D2. DROPPED (2026-12-22), the old environments were removed on 2026-12-22. After testing the new environments, delete the old ones in `.tmp/`? Recommendation: yes, only with the owner's "ok" at that moment, after checking Piper (faber) and Kokoro (pm_santa) work in the new places.
- [x] D3. OCR engines. ANSWER (2026-12-21): option B for now. Use tesseract first and test it on the real chapters; keep EasyOCR (script, `requirements/ocr.txt`, `.tmp/venv-ocr`) as a fallback and do not delete it yet. If tesseract works well on the next chapters and in the clean install test (T9), the owner can later choose to drop EasyOCR. Original options: A) tesseract only; drop EasyOCR (script, `requirements/ocr.txt`, 1.3 GB environment). B) keep both, tesseract first. Recommendation: A. Evidence (chapter 1, pages 2 to 12): tesseract found 5177 words against 5004 and had 38 semicolons against 173 (EasyOCR turned commas into semicolons and dropped small words), and it takes about 4 s per page against 28 s. tesseract is a small system package, EasyOCR is a 1.3 GB environment. The cost of A: tesseract needs `apt` (or the equivalent on another system), which needs admin rights.

## Proposal
```
requirements/kokoro.txt   pinned versions (from uv pip freeze of the current environments)
requirements/ocr.txt
requirements/piper.txt
scripts/instalar.sh       usage: scripts/instalar.sh kokoro | ocr | piper | all
.venv/<engine>/           environments (git ignored)
modelos/piper/            Piper voices (git ignored)
scripts/ENGINES.md           what each engine is, required or optional, size, license to check
```
- Required to make audio: Kokoro.
- Required for PDFs with a scrambled text layer: one OCR (EasyOCR or tesseract).
- Optional: Piper (voice faber, faster, less natural).
- Helper scripts already moved to `scripts/` (2026-12-21).
- All scripts find engines in one place, with no loose paths.
- `.gitignore` gets `.venv/` and `modelos/`. README and AGENTS.md point to `scripts/ENGINES.md`.

## Acceptance criteria
- `scripts/instalar.sh kokoro`, `ocr` and `piper` build the environments from scratch and each passes a short test.
- `scripts/gerar_livro.sh` works with the new environment.
- `scripts/ENGINES.md` says, for each engine, whether it is required or optional.
- No path in the project points to `.tmp/venv*`.
- Old environments are deleted only with the owner's ok (D2).

## Tasks
- [x] T1. DROPPED (2026-12-22). Owner answers D1 to D3.
- [x] T2. Generate `requirements/*.txt` (done 2026-12-21: kokoro 94 lines, ocr 27, piper 8; no personal paths inside).
- [x] T3. DROPPED (2026-12-22), the image installs everything. Write `scripts/instalar.sh`.
- [x] T4. Move helper scripts to `scripts/` (done 2026-12-21). Still to do: fix environment paths after the move to `.venv/`.
- [x] T5. Write `scripts/ENGINES.md` and update README and AGENTS.md (done 2026-12-21; update again after the move to `.venv/`).
- [x] T6. DROPPED (2026-12-22). Build the new environments and run the short tests.
- [x] T7. Ask the owner and delete the old environments (done 2026-12-22: the owner asked to remove all of them, Piper and EasyOCR included). Do NOT delete `.tmp/venv-ocr` (EasyOCR) while it is the fallback (D3). Standing permission from the owner (2026-12-21): when the owner says they are going ahead with tesseract (after hearing chapter 1 and testing it), the EasyOCR leftovers may be deleted: `.tmp/venv-ocr`, `scripts/ocr_paginas.py`, `requirements/ocr.txt`, `.tmp/ocr/json`, `.tmp/ocr/capitulo01-easyocr.txt`, `.tmp/ocr/capitulo01.bruto-easyocr.txt`, `.tmp/instalacao-ocr.log`. Tell the owner what will be removed right before doing it, and update the docs that mention EasyOCR.
- [x] T8. DROPPED (2026-12-22), the image and its health check cover it. Write `scripts/verificar.sh`: checks that every required tool is present (uv, ffmpeg, pdftoppm, tesseract with `por`, the Kokoro environment) and prints what is missing and how to install it.
- [x] T9. DROPPED (2026-12-22); the clean install check is in the spec 013 checklist. Validate the install on a clean copy: clone or copy the repository to an empty folder, follow only the README and `scripts/ENGINES.md`, run `scripts/verificar.sh` and then a short fake book end to end. Fix every step where the instructions were not enough. This must pass before the repository is made public (spec 013).

## Risks
- Pinned versions may disappear in the future.
- Big downloads (about 1.3 GB per Python engine plus models). The uv cache helps.
- The Kokoro model downloads to the Hugging Face cache outside the project. The document must say where.

## Log
- 2026-12-21: spec created, not executed.
- 2026-12-21: T2 done: `requirements/{kokoro,ocr,piper}.txt` saved with exact versions (kokoro 0.9.4, easyocr 1.7.2, piper-tts 1.9.2). Rest waits for the chapter 1 generation to finish.
- 2026-12-21: the owner chose Docker (spec 016). The image is the installer, so T3 (`instalar.sh`), T8 (`verificar.sh`) and T9 (clean install test) move into 016 as `run.sh` checks and the image build.
- 2026-12-22: closed. `gerar_livro.sh` reads `KOKORO_PYTHON` and `BOOKS_DIR` (set in the image); `./run.sh generate` narrates in the container, tested on a fake 2 chapter book (8.4 s and 7.9 s, joined 16.3 s, files owned by UID 1000, resume skipped both chapters). `.tmp/` emptied except the page image folders the owner wants to keep (3.1 GB to 8.9 MB).
