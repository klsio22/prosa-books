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
| Text from a digital PDF (no OCR) | working, chapter 1 of the first book done and approved |
| OCR and text cleanup (scanned PDFs) | working on one book, text needs human review |
| EPUB input | planned (`specs/018-text-extractors-and-epub`) |
| Piper as an optional alternative voice (`faber`) | installed, optional |
| New app: Angular, FastAPI, PostgreSQL in Docker (`./run.sh`, `specs/016-app-architecture`) | base running: containers, health check and a first page; books, jobs and panels come next |
| One command from PDF to audiobook | planned (`specs/009-reusable-script`) |

## Requirements

For the app (`./run.sh`): Linux and [Docker](https://docs.docker.com/engine/install/) with Compose v2. Everything else is inside the image (about 3 GB).

For the scripts from the terminal:
- Linux (only tested on Linux)
- [uv](https://docs.astral.sh/uv/) (installs a separate Python 3.12 for the engines)
- `ffmpeg`, `pdftoppm` (poppler) and `tesseract` with Portuguese data (`sudo apt install tesseract-ocr tesseract-ocr-por` on Ubuntu)
- About 3 GB of disk space for the engines and models

Engines, versions, sources and install commands: [scripts/ENGINES.md](scripts/ENGINES.md).

## Structure

```
run.sh                   starts the app with Docker Compose (./run.sh stop | logs | status)
Dockerfile               one image for the api and worker (Angular build stage + Python runtime)
docker-compose.yml       services api, worker and db (PostgreSQL); port only on 127.0.0.1
.env.example             settings; run.sh copies it to .env with a random database password
api/                     FastAPI app and job worker (Python package audiobooks/, tests/)
web/                     Angular page, built into the image
requirements/            pinned Python packages (api, dev, image, engines)
books/                   (git ignored) book files used by the app
livros/<book>/           (git ignored, copyright)
├── <book>.pdf           original PDF
├── ocr/                 raw OCR text
├── texto/               clean text, one .txt per chapter (capitulo01.txt, capitulo02.txt...)
└── audio/
    ├── capitulos/       one MP3 per chapter
    └── <book>-completo.mp3

scripts/                 reusable scripts and the interface server, all documented in scripts/README.md
specs/                   plans and record of what was done (start with specs/README.md)
.claude/                 reference files for Claude Code
.tmp/                    work files (git ignored)
```

## Basic run

The app: `./run.sh` builds the image (the first time takes several minutes), starts the containers and prints the address, `http://127.0.0.1:8765/` (only this computer can reach it). For now the page is a mockup of the library and the book panels (spec 022); what already works for real is playing and downloading the finished MP3 files and the voice samples. Stop it with `./run.sh stop`.

Settings in `.env`: `BOOKS_HOST_DIR` is the folder with the book folders (`./livros` until the rename to English, then `./books`). Voice samples are made once, offline, with `docker compose run --rm worker python -m audiobooks.samples` (the Kokoro voices must already be in the `models` volume; the first download needs `docker run --network host`, see `specs/HANDOFF.md`).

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

## Inspiration and related projects

Free software projects that solve the same problem and inspired ideas here. Nothing was copied from them; if code is ever reused, its license notice will be kept and recorded in `scripts/ENGINES.md`.

| Project | License | What inspired this project |
|---|---|---|
| [ebook2audiobook](https://github.com/DrewThomasson/ebook2audiobook) | Apache-2.0 | Checking the finished audio for misread sentences, sentence subtitles (`.vtt`), pause marks in the text, filtering text that should not be read, preloading models for offline use, CPU and GPU Docker variants, its `SECURITY.md` and repository practices |
| [Vellichor](https://github.com/VinewZ/Vellichor) | MIT | The interface: numbered panels, format badges, estimated audio length, chapter tracks, light and dark themes |

Other projects worth knowing, if you need a ready tool: [abogen](https://github.com/denizsafak/abogen) (MIT) and [audiblez](https://github.com/santinic/audiblez) (MIT), both with Kokoro.

## For whoever continues the work

Read `specs/README.md` (index and order of tasks) and `specs/HANDOFF.md` (where the work stopped).
