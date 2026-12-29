# Prosa Books

Turn a book from a PDF or EPUB into an audiobook (MP3), for free, on your own computer. After the voice models are downloaded, nothing is sent to the internet.

```
Digital PDF or EPUB → chapter text
Scanned PDF → OCR → chapter text
    → clean text (one .txt per chapter)
    → synthetic voice (Kokoro) → one MP3 per chapter → one MP3 for the whole book
```

It started as a way to narrate "O Idiota" (Dostoiévski), but it works for any book.

## Copyright warning

This repository does **not** contain books, PDFs, extracted text or audio of books. The `books/` folder is ignored by git on purpose. Use only books you have the right to use and keep the result for personal use. Do not publish audio made from protected works.

## Status

| Step | State |
|---|---|
| Text to speech (Kokoro, voice `pm_santa`) | working |
| Chapter by chapter generation and joining into one MP3 | working |
| Text from a digital PDF (no OCR) | working |
| OCR and text cleanup (scanned PDFs) | scripts only, tuned to one book; in the app: in progress (`specs/018-text-extractors-and-epub`) |
| Adding a book from the page: PDF with text, EPUB without DRM | working |
| Downloading the clean text of a book as an EPUB | working |
| New app: Angular, FastAPI, PostgreSQL in Docker (`./run.sh`, `specs/016-app-architecture`) | working: bookcase, reader with read along, text review beside the PDF page, voices, narration queue |

## Screenshots

The interface is in Portuguese. The pictures use "Dom Casmurro" by Machado de Assis (public domain, from [Project Gutenberg](https://www.gutenberg.org/ebooks/55752)), narrated by Kokoro (voice `pm_santa`). No book of the owner appears in this repository.

| Bookcase | Add a book: title, author and chapters to correct (PDF or EPUB) |
|---|---|
| ![The bookcase with one book, its cover and the chapters that already have audio](docs/screenshots/library.png) | ![The add book page with the chapters suggested from the EPUB contents](docs/screenshots/add-book.png) |

| Reader with read along: the sentence being said is marked | A chapter being converted, with live progress |
|---|---|
| ![The reader with an open book, the player and a marked sentence](docs/screenshots/reader.png) | ![The reader with the narration progress bar above the player](docs/screenshots/converting.png) |

| Download the clean text as an EPUB | Dark theme |
|---|---|
| ![The output panel of the book settings with the audio files and the EPUB download](docs/screenshots/export-epub.png) | ![The reader in the dark theme](docs/screenshots/reader-dark.png) |

| On a phone: bookcase | On a phone: reader |
|---|---|
| ![The bookcase on a phone screen](docs/screenshots/phone-library.png) | ![The reader on a phone screen](docs/screenshots/phone-reader.png) |

## Requirements

Linux and [Docker](https://docs.docker.com/engine/install/) with Compose v2. Everything else (Kokoro, tesseract, poppler, ffmpeg) is inside the app image, about 3 GB, and every script runs in it (`./run.sh script`, `./run.sh generate`).

Engines, versions and sources: [scripts/ENGINES.md](scripts/ENGINES.md).

## Structure

```
run.sh                   starts the app (stop | logs | status | generate <book> | script <name>)
Dockerfile               one image for the api and worker (Angular build stage + Python runtime)
docker-compose.yml       services api, worker and db (PostgreSQL); port only on 127.0.0.1
.env.example             settings; run.sh copies it to .env with a random database password
api/                     FastAPI app and job worker (Python package audiobooks/, tests/)
web/                     Angular page, built into the image
requirements/            pinned Python packages (api, dev, image, engines)
books/                   (git ignored, copyright) book folders (BOOKS_HOST_DIR in .env); layout in api/audiobooks/storage.py
└── <book>/
    ├── book.json        title, author, kind, pages, source file name, chapter map
    ├── source/          the original PDF or EPUB (never written by the app)
    ├── text/            clean text, one file per chapter (chapter01.txt...), backups in text/backup/
    ├── audio/
    │   ├── chapters/    one MP3 per chapter (chapter01.mp3...)
    │   └── <book>-full.mp3
    └── ocr/             raw OCR text, only for scanned books

docs/screenshots/       pictures used in this README (made with a public domain book)
scripts/                 text extraction, OCR, narration and joining scripts, documented in scripts/README.md
specs/                   plans and record of what was done (start with specs/README.md)
.claude/                 reference files for Claude Code
.tmp/                    work files (git ignored), for example page images used while reviewing
```

## Basic run

The app: `./run.sh` builds the image (the first time takes several minutes), starts the containers and prints the address, `http://127.0.0.1:8765/` (only this computer can reach it). From the page you can extract chapter texts from the PDF, review them beside the page, choose a voice, narrate chapters through a job queue with live progress, and play or download the result (spec 022). Stop it with `./run.sh stop`.

Coming from the old name (until 2026-12-24 the project was called Audiolivros, with the Docker project `audiobooks`): the first `./run.sh` stops the old containers, copies the database and the models to the volumes of the new name (`prosa-books_db-data`, `prosa-books_models`) and starts the new app. It refuses to do this while a narration is running. The `books/` folder is not touched, and the old volumes stay until you delete them (`docker volume rm audiobooks_db-data audiobooks_models`). Details: `scripts/migrate_project_volumes.sh` in [scripts/README.md](scripts/README.md).

Settings in `.env`: `BOOKS_HOST_DIR` is the folder with the book folders (`./books`). Book folders made before spec 024 (`livros/`, Portuguese names) are moved with `python3 -I scripts/migrate_books_layout.py livros books` (shows the plan) and then `--apply` (moves; nothing is generated again). Models: the first `./run.sh` downloads Kokoro and the Whisper models listed in `WHISPER_MODELS` (`small,medium` by default, about 2.3 GB in all) into the `models` volume, at pinned revisions checked by hash; later runs download nothing and the app works offline. `./run.sh models` only downloads. `FETCH_NETWORK` picks the Docker network for that download (`host` on machines whose Docker has no default bridge). Voice samples are made once, offline, with `docker compose run --rm worker python -m audiobooks.samples`.

From the terminal (the narration runs in the app container, so only Docker is needed):

Text format: UTF-8, one paragraph per line, chapters named `chapter01.txt`, `chapter02.txt`... Then:

```bash
./run.sh generate <book> -a "Author" -l "Book title"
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
