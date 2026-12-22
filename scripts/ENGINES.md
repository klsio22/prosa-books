# Engines and where they come from

The project uses three third party tools. None of their code is copied into this repository: they are installed with `pip` into separate Python environments and called as programs. Check each license before any use other than personal.

| Tool | What it is for | Required? | Source | Package license (read from the installed package) |
|---|---|---|---|---|
| Kokoro | Text to speech. Default voice `pm_santa` (pt-BR). | Required to make audio | Code: https://github.com/hexgrad/kokoro. Model: https://huggingface.co/hexgrad/Kokoro-82M | Package: Apache License. Model license: not checked. |
| tesseract | OCR, reads text from page images. **The OCR the project uses.** | Required for PDFs with a scrambled text layer | https://github.com/JaidedAI/EasyOCR | Apache License 2.0 |
| Piper | Text to speech, alternative. Voice `faber` (pt-BR). Faster, less natural. | Optional | https://github.com/OHF-Voice/piper1-gpl (the old `rhasspy/piper` is archived). Voices: https://huggingface.co/rhasspy/piper-voices | GPL-3.0-or-later (package). Voice licenses: not checked. |
| EasyOCR | Older OCR option, no admin rights needed. Worse on this book (more dropped words, commas read as semicolons) and slower. Kept as a fallback until tesseract is proven on more chapters (spec 014, D3). | Optional | https://github.com/JaidedAI/EasyOCR | Apache License 2.0 |
| ffmpeg, poppler (`pdftoppm`) | Audio conversion and PDF to image. | Required | System packages (`apt`) | System packages |

## Versions tested here (2026-12-21)
- Kokoro 0.9.4 on Python 3.12. It did not install on Python 3.14 (an older version pinned `numpy==1.26.4`), so it lives in its own environment created with `uv`.
- EasyOCR 1.7.2 on Python 3.12, CPU torch.
- Piper (`piper-tts`) 1.9.2 on Python 3.14.

## Install (current state)
Environments are in `.tmp/` for now (spec 014 will move them into the project with an installer and pinned `requirements/` files).

```bash
# Kokoro
uv venv --python 3.12 .tmp/venv-kokoro
uv pip install --python .tmp/venv-kokoro/bin/python kokoro soundfile torch --extra-index-url https://download.pytorch.org/whl/cpu

# EasyOCR
uv venv --python 3.12 .tmp/venv-ocr
uv pip install --python .tmp/venv-ocr/bin/python easyocr --extra-index-url https://download.pytorch.org/whl/cpu --index-strategy unsafe-best-match

# Piper (optional)
python3 -m venv .tmp/venv
.tmp/venv/bin/pip install piper-tts
.tmp/venv/bin/python -m piper_tts.download_voices pt_BR-faber-medium --data-dir .tmp/modelos
```
Each Python environment is about 1.2 to 1.3 GB. The Kokoro model is downloaded on first use into the Hugging Face cache of the user (outside the project).

## Notes on licenses
- Piper is GPL-3.0-or-later. This project only runs it as a separate program. Think about this before choosing the license of this repository (spec 013).
- The voice models have their own licenses. They are not in this repository.
