# Scripts

Every script of the project is documented here. The root `README.md` only covers the main idea, the structure and the basic run. Third party tools (Kokoro, tesseract, poppler, ffmpeg) and where they come from are in [ENGINES.md](ENGINES.md).

All scripts print their options with `-h` (shell scripts) or `--help` (Python scripts). Examples run them in the app container from the project root with `./run.sh script` (see Notes).

## The whole flow

```
PDF → page images → OCR → clean text → voice → MP3 per chapter → one MP3 for the book
      (pdftoppm)   (ocr_pages.py)  (clean_ocr.py)  (narrate_kokoro.py)  (join_mp3.sh)
```

If the PDF already has a good text layer (it was made from a text file, not scanned), skip the images and OCR:

```
PDF with text → clean text → voice → MP3 per chapter → one MP3 for the book
  (pdf_text.py)
```

Check first: `pdftotext -f 20 -l 20 book.pdf -` prints readable text if the layer is good.

`generate_book.sh` runs the last two steps for a whole book. The first steps are run one by one, or from the page.

## What is OCR?

OCR (optical character recognition) reads the letters in an **image** and gives you **text**. It is needed here because the text layer of some PDFs is scrambled: copying text gives garbage even though the page looks fine. OCR ignores that layer and reads what is drawn on the page.

It works on any image with printed text (screenshots, scanned pages, photos of documents). It does not depend on this project. Quality depends on the image: it is good with sharp, high contrast printed text, and poor with handwriting, dark or tilted photos, tables and multi column pages. The reader needs the language: here it is set to Portuguese (`-l por` in `ocr_pages.py`).

OCR is never perfect. Typical errors seen in this project: commas read as semicolons, `0` instead of `o`, capital `I` instead of `l` (`Ihe` for `lhe`), and small words dropped. Always review the text before narrating.

## Web interface

The app (Angular, FastAPI, PostgreSQL) is started by `./run.sh` with Docker (spec 016, see the root `README.md`). It calls the scripts below; the work is done by them. The old interface v1 (`interface.py` and `src/`, spec 015) was removed on 2026-12-22 at the owner's request.

## Scripts

### `pdf_text.py` (Python, pdftotext): text from a PDF that already has text
For PDFs with a real text layer (made from Word or similar, not scanned). No OCR, so the words are exact. Runs `pdftotext -layout` on a page range; drops running headers and footers, page numbers, headings with spaced letters (`C A P Í T U L O`), footnotes, links and note markers; joins words cut at the end of lines; splits paragraphs by the indent of their first line or, in books without indents, by blank lines. Output: one paragraph per line, UTF-8, ready for `narrate_kokoro.py`.

```bash
./run.sh script pdf_text.py /app/books/o-idiota/source/o-idiota.pdf --from 20 --to 36 \
  --output /app/books/o-idiota/text/chapter01.txt --title "Capítulo um."
```
Options: `--title` (first spoken line), `--start-title` and `--stop-title` (the chapter starts or ends inside a page, at this printed heading), `--removed` (file with what was taken out), `--overwrite`. It stops when the pages have almost no text (scanned PDF: use OCR). Not made for pages in two columns.

### `pdf_chapters.py` (Python, poppler): suggest the chapters of a PDF
Prints JSON with the kind (`pdf-text` or `pdf-scan`), title, author, pages and chapters with their page ranges. The chapters come from the outline of the PDF or, without one, from the lines that look like headings. The page "Adicionar livro" runs it.

```bash
./run.sh script pdf_chapters.py /app/books/o-idiota/source/o-idiota.pdf
```

### `epub_text.py` (Python, no extra packages): chapters and text of an EPUB
`--list` prints JSON with title, author and the entries of the table of contents; `--item N` writes the text of one entry. The file is untrusted: read in memory, with limits on entries and sizes, no XML entities, never unpacked to disk. Books with DRM are refused.

```bash
./run.sh script epub_text.py /app/books/<book>/source/<book>.epub --list
./run.sh script epub_text.py /app/books/<book>/source/<book>.epub --item 3 --output /tmp/a.txt --title "Capítulo um."
```

### `text_filter.py` (Python module)
What the two extractors take out of the text (links, e-mail addresses, emoji, note markers, footnotes). Every piece is returned, and the review page lists it.

### `ocr_pages.py` (Python, tesseract): the OCR the project uses
Renders PDF pages to images (200 dpi) and runs tesseract in Portuguese. Saves one JSON per page (text boxes with positions) for `clean_ocr.py`. About 4 s per page. Pages already done are skipped.

```bash
./run.sh script ocr_pages.py /app/books/<book>/source/<book>.pdf 2 12 /tmp/paginas /app/books/<book>/ocr/json
```
Tesseract with Portuguese data is in the image.

### `clean_ocr.py` (Python, no extra packages)
Turns the OCR JSON into clean text, one paragraph per line: groups boxes into lines, drops page numbers, headers and footnotes, splits paragraphs by the indentation of the first line, joins lines, and fixes common OCR errors. It stops at the marker of the next chapter.

```bash
./run.sh script clean_ocr.py --json /app/books/<book>/ocr/json --from 2 --to 12 \
  --raw /app/books/<book>/ocr/capitulo01.bruto.txt \
  --output /app/books/<book>/text/chapter01.txt \
  --title "Capítulo um." --stop-marker 2
```
`--stop-marker 2` means "stop at the marker `— 2 —`". `--start-marker 2` means "ignore everything before the marker `— 2 —`" (a chapter that starts in the middle of a page). `--raw` also saves the raw lines per page, to compare with the final text. This script is tuned to the layout of one book (A4, indented paragraphs); other layouts may need changes.

### `narrate_kokoro.py` (Python, Kokoro)
Converts every `.txt` of a folder into an MP3, in alphabetical order. One paragraph per line; a short pause between paragraphs. Finished chapters are skipped. A chapter is written as `.parcial.mp3` and renamed only at the end, so an interrupted chapter never looks finished.

```bash
./run.sh script narrate_kokoro.py /app/books/o-idiota/text \
  --output /app/books/o-idiota/audio/chapters --voice pm_santa --author "Autor" --book "Título"
```
Options: `--voice` (default `pm_santa`), `--speed` (1.0), `--pause` (0.7 s), `--bitrate` (64k).

### `join_mp3.sh` (Bash, ffmpeg)
Joins all MP3 files of a folder, in alphabetical order, into one MP3 without re-encoding. Ignores `.parcial.mp3`.

```bash
./run.sh script join_mp3.sh /app/books/o-idiota/audio/chapters /app/books/o-idiota/audio/o-idiota-full.mp3 -f
```
Options: `-t` title, `-a` author, `-l` album, `-f` overwrite.

### `generate_book.sh` (Bash)
Runs `narrate_kokoro.py` and then `join_mp3.sh` for one book. Accepts the book folder name inside the books folder (`BOOKS_DIR`, `/app/books` in the image) or a path. Resumes where it stopped.

```bash
./run.sh generate o-idiota -a "Dostoiévski" -l "O Idiota"
```
The progress is printed in the terminal. It needs `KOKORO_PYTHON` (set in the image).
Options: `-v` voice, `-s` speed, `-a` author, `-l` book title, `-j` only join the chapters that exist.
Text folder: `<books folder>/<book>/text/` with `chapter01.txt`, `chapter02.txt`... (leading zeros). Output: `<book>/audio/chapters/` and `<book>/audio/<book>-full.mp3`.

### `migrate_project_volumes.sh` (Bash, Docker)
Copies the Docker volumes `db-data` (database) and `models` (voices) of an old project name to the new one, once. `./run.sh` calls it by itself after the project was renamed from `audiobooks` to `prosa-books` (2026-12-24).

```bash
scripts/migrate_project_volumes.sh --check audiobooks prosa-books   # exit 0 when there is something to copy
scripts/migrate_project_volumes.sh audiobooks prosa-books prosa-books-app:local
```

The old volumes are never changed or deleted, and a new volume that already exists is never overwritten. It refuses to run while the old project has running containers (the database must not be in use). If a copy fails, the incomplete new volume is removed and the next run tries again. The copy runs as root in a throwaway container with no network, only to keep the owners of the files (the database user). It checks that both volumes have the same number of entries.

### `migrate_books_layout.py` (Python, no extra packages)
Moves book folders from the old Portuguese layout (`livros/<slug>/` with `livro.json`, `capitulos.json`, `texto/`, `audio/capitulos/`, `-completo.mp3`) to the English one of spec 024 (`books/<slug>/` with `book.json`, `source/`, `text/`, `audio/chapters/`, `-full.mp3`). Run it on the host, from the project root, with the app stopped:
```bash
python3 -I scripts/migrate_books_layout.py livros books           # shows the plan, changes nothing
python3 -I scripts/migrate_books_layout.py livros books --apply   # moves
```
Files are renamed on the same disk (no copy, no new narration). It never overwrites a file, skips symlinks, leaves unknown files (for example `antigo/`) in the old folder and lists them, and does nothing on a second run. Saved playback positions are renamed by the database migration `0003_english_audio_names` when the app starts. Then set `BOOKS_HOST_DIR=./books` in `.env`.

### `check_audio.py` (Python, faster-whisper)
Times each sentence of a narrated chapter, for read along (spec 020 and 027). Whisper listens to the MP3 (Portuguese, time of each word); the words heard are aligned with the words of the text (lowercase, no accents, no punctuation), and the script writes the start and end of every sentence (`chapterNN.timing.json`). The text is never changed. It no longer writes a report of the differences: the owner dropped the audio check on 2026-12-22, because nearly every difference was Whisper's own spelling. The app runs it from the reader page ("Preparar o acompanhamento da leitura" in the Áudio menu, job kind `check`, model small, or medium when only medium is downloaded); by hand:
```bash
./run.sh script check_audio.py /app/books/o-idiota/audio/chapters/chapter01.mp3 /app/books/o-idiota/text/chapter01.txt \
  --model /models/whisper/small --timing /tmp/t.json
```
`--model` is a folder downloaded by `./run.sh` (`/models/whisper/small` or `/models/whisper/medium`).

### `wav_to_mp3.sh` (Bash, ffmpeg)
Converts one WAV, or every WAV of a folder, to MP3 (mono, 64 kbps by default).

```bash
scripts/wav_to_mp3.sh sample.wav -t "Title" -a "Author" -l "Book"
scripts/wav_to_mp3.sh some/folder -o other/folder -b 96k
```
Options: `-o` output, `-b` quality, `-t`/`-a`/`-l` tags, `-f` overwrite.

### `kokoro_sample.py` (Python, Kokoro)
Makes one sample WAV per Kokoro pt-BR voice (`pf_dora`, `pm_alex`, `pm_santa`) from a text file, to compare voices.

```bash
./run.sh script kokoro_sample.py <text.txt> <output folder>
```

### `kokoro_benchmark.py` (Python, Kokoro)
Measures how fast Kokoro runs on this machine (seconds of audio per second of work), to estimate how long a book takes.

```bash
./run.sh script kokoro_benchmark.py <text.txt>
```

## Notes
- Every script runs inside the app image, which has Kokoro, tesseract, poppler and ffmpeg: `./run.sh script <name> [args]` (or `./run.sh generate` for a whole book). Inside the container the scripts are in `/app/scripts` and the books folder (`BOOKS_HOST_DIR` in `.env`) is `/app/books`. Paths given to a script are container paths. `/tmp` is temporary: it is gone when the command ends.
- EasyOCR (its script) and Piper were removed on 2026-12-22 (owner's decision): tesseract is the OCR and Kokoro the only voice engine.
- Never put books in the repository. Book files live in the books folder (`books/`), which git ignores.
