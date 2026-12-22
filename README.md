# Local audiobooks

Turn a book in PDF into an audiobook (MP3), for free, on your own computer. After the voice models are downloaded, nothing is sent to the internet.

```
PDF → page images → OCR → clean text (one .txt per chapter)
    → synthetic voice (Kokoro) → one MP3 per chapter → one MP3 for the whole book
```

It started as a way to narrate "O Idiota" (Dostoiévski), but it works for any book.

## Copyright warning

This repository does **not** contain books, PDFs, extracted text or audio of books. The `livros/` folder is ignored by git on purpose. Use only books you have the right to use and keep the result for personal use. Do not publish audio made from protected works.

## Status

| Step | State |
|---|---|
| Text to speech (Kokoro, voice `pm_santa`) | working |
| Chapter by chapter generation and joining into one MP3 | working, tested on a fake book |
| OCR and text cleanup | working on chapter 1 of the first book, text still needs human review |
| Piper as an optional alternative voice (`faber`) | installed, optional |
| Local web interface (`./run.sh`) | first version working, tested through its API; not yet used by hand in a browser |
| One command from PDF to audiobook | planned (`specs/009-reusable-script`) |

## Requirements

- Linux (only tested on Linux)
- [uv](https://docs.astral.sh/uv/) (installs a separate Python 3.12 for the engines)
- `ffmpeg`, `pdftoppm` (poppler) and `tesseract` with Portuguese data (`sudo apt install tesseract-ocr tesseract-ocr-por` on Ubuntu)
- About 3 GB of disk space for the engines and models

Engines, versions, sources and install commands: [scripts/ENGINES.md](scripts/ENGINES.md).

## Structure

```
run.sh                   opens the local web interface
livros/<book>/           (git ignored, copyright)
├── <book>.pdf           original PDF
├── ocr/                 raw OCR text
├── texto/               clean text, one .txt per chapter (capitulo01.txt, capitulo02.txt...)
└── audio/
    ├── capitulos/       one MP3 per chapter
    └── <book>-completo.mp3

src/                     web page of the local interface (HTML, CSS, JavaScript)
scripts/                 reusable scripts and the interface server, all documented in scripts/README.md
specs/                   plans and record of what was done (start with specs/README.md)
.claude/                 reference files for Claude Code
.tmp/                    work files (git ignored)
```

## Basic run

The easiest way: `./run.sh` opens a local web page (only this computer can reach it) where you pick the PDF pages of a chapter, run the OCR, review the text next to the page image, generate the audio and listen. Details in [scripts/README.md](scripts/README.md).

From the terminal:

Text format: UTF-8, one paragraph per line, chapters named `capitulo01.txt`, `capitulo02.txt`... Then:

```bash
mkdir -p .tmp/logs
nohup scripts/gerar_livro.sh <book> -a "Author" -l "Book title" > .tmp/logs/<book>.log 2>&1 &
tail -f .tmp/logs/<book>.log
```

Finished chapters can be played while the next ones are being made. If it stops, run the same command again: chapters that already have an MP3 are skipped. How to get the text from a PDF (OCR), every script and every option: [scripts/README.md](scripts/README.md).

## Generation time

Measured on a 16 core CPU without GPU: Kokoro makes audio about 1.4 times faster than real time. A book of 15 to 20 hours of audio takes 10 to 14 hours to generate.

## For whoever continues the work

Read `specs/README.md` (index and order of tasks) and `specs/HANDOFF.md` (where the work stopped).
