# Scripts

Every script of the project is documented here. The root `README.md` only covers the main idea, the structure and the basic run. Third party tools (Kokoro, Piper, EasyOCR) and where they come from are in [ENGINES.md](ENGINES.md).

All scripts print their options with `-h` (shell scripts) or `--help` (Python scripts). Examples assume you run them from the project root.

## The whole flow

```
PDF → page images → OCR → clean text → voice → MP3 per chapter → one MP3 for the book
      (pdftoppm)   (ocr_paginas_tesseract.py)  (limpar_ocr.py)  (texto_para_mp3_kokoro.py)  (juntar_mp3.sh)
```

If the PDF already has a good text layer (it was made from a text file, not scanned), skip the images and OCR:

```
PDF with text → clean text → voice → MP3 per chapter → one MP3 for the book
  (pdf_texto.py)
```

Check first: `pdftotext -f 20 -l 20 book.pdf -` prints readable text if the layer is good.

`gerar_livro.sh` runs the last two steps for a whole book. The first steps are still run one by one (spec 009 will join them into one command).

## What is OCR?

OCR (optical character recognition) reads the letters in an **image** and gives you **text**. It is needed here because the text layer of some PDFs is scrambled: copying text gives garbage even though the page looks fine. OCR ignores that layer and reads what is drawn on the page.

It works on any image with printed text (screenshots, scanned pages, photos of documents). It does not depend on this project. Quality depends on the image: it is good with sharp, high contrast printed text, and poor with handwriting, dark or tilted photos, tables and multi column pages. The reader needs the language: here it is set to Portuguese (`-l por` in `ocr_paginas_tesseract.py`).

OCR is never perfect. Typical errors seen in this project: commas read as semicolons, `0` instead of `o`, capital `I` instead of `l` (`Ihe` for `lhe`), and small words dropped. Always review the text before narrating.

## Web interface

Run the whole flow from the browser, on this computer only.

```bash
./run.sh          # at the project root; opens http://127.0.0.1:8765/
./run.sh 9000     # another port
```
`run.sh` (at the project root) checks that the tools are installed, warns about what is missing, and starts `interface.py`, a small server written with the Python standard library (no extra install). The page lives in `src/` (`index.html`, `style.css`, `app.js`: plain HTML, CSS and JavaScript, no build step). The page only starts the scripts below; the work is done by them.

What the page does:
1. **New chapter from the PDF:** type the chapter number and the PDF page range, optionally the markers where the chapter starts and ends inside the pages, and run OCR (`ocr_paginas_tesseract.py` and `limpar_ocr.py`). It refuses to overwrite an existing text unless you tick the box, and keeps a backup in `.tmp/interface/<book>/backup/`.
2. **Chapters with text:** list with word counts.
3. **Review:** the PDF page image beside the editable text. Save writes to `livros/<book>/texto/<name>.txt` (backup of the old version first).
4. **Generate audio:** voice, speed, author and title; runs `gerar_livro.sh`. Finished chapters are skipped.
5. **Listen:** player with seeking and download for every chapter MP3 and for the joined book.

Long jobs run in the background of the server, one at a time. Closing the browser does not stop them; reopening shows the progress. Stopping the server (Ctrl+C) cancels the running job, and the scripts resume where they stopped.

Safety: the server listens only on `127.0.0.1`; it refuses requests with another `Host`; changing requests need the header `X-Interface: 1` and a JSON body; book and file names are validated and never leave `livros/`; the only voices accepted are the three Kokoro pt-BR voices. The page text is Portuguese.

Test with a different books folder: `INTERFACE_LIVROS=/path/to/livros python3 -I scripts/interface.py --porta 8799`.

## Scripts

### `pdf_texto.py` (Python, pdftotext): text from a PDF that already has text
For PDFs with a real text layer (made from Word or similar, not scanned). No OCR, so the words are exact. Runs `pdftotext -layout` on a page range, drops running headers written with spaced letters (`O   I D I O T A`, `C A P Í T U L O`), page numbers and the lone Roman chapter number, splits paragraphs by the indent of their first line and joins the lines. Output: one paragraph per line, UTF-8, ready for `texto_para_mp3_kokoro.py`.

```bash
python3 -I scripts/pdf_texto.py livros/o-idiota/o-idiota.pdf --de 20 --ate 36 \
  --saida livros/o-idiota/texto/capitulo01.txt --titulo "Capítulo um."
```
Options: `--titulo` (first spoken line), `--sobrescrever` (replace an existing output). It warns when the range holds more than one chapter title and stops when the pages have almost no text (scanned PDF: use OCR). Requires `pdftotext` (package `poppler-utils`). Tuned to books whose paragraphs start with an indent; check the paragraph count against the PDF.

### `ocr_paginas_tesseract.py` (Python, tesseract): the OCR the project uses
Renders PDF pages to images (200 dpi) and runs tesseract in Portuguese. Saves one JSON per page in the same format as `ocr_paginas.py`, so `limpar_ocr.py` works with both. About 4 s per page.

```bash
python3 -I scripts/ocr_paginas_tesseract.py livros/o-idiota/o-idiota.pdf 2 12 .tmp/ocr/paginas .tmp/ocr/json-tesseract
```
Requires `tesseract` and `tesseract-ocr-por` (`sudo apt install tesseract-ocr tesseract-ocr-por`).

### `ocr_paginas.py` (Python, EasyOCR): fallback, kept until tesseract is proven
Renders PDF pages to images (200 dpi, through `pdftoppm`) and runs OCR on them. Saves one JSON file per page with every text box and its position.

```bash
.tmp/venv-ocr/bin/python -I scripts/ocr_paginas.py <book.pdf> <first page> <last page> <images folder> <json folder>
# example: pages 2 to 12 of the book
.tmp/venv-ocr/bin/python -I scripts/ocr_paginas.py livros/o-idiota/o-idiota.pdf 2 12 .tmp/ocr/paginas .tmp/ocr/json
```
Pages already done are skipped, so it can be run again after an interruption. About 28 s per page on CPU. Page numbers are the PDF page numbers, not the printed ones.

### `interface.py`
The server of the web interface. See "Web interface" above. Started by `run.sh` at the project root.

### `limpar_ocr.py` (Python, no extra packages)
Turns the OCR JSON into clean text, one paragraph per line: groups boxes into lines, drops page numbers, headers and footnotes, splits paragraphs by the indentation of the first line, joins lines, and fixes common OCR errors. It stops at the marker of the next chapter.

```bash
python3 -I scripts/limpar_ocr.py --json .tmp/ocr/json --de 2 --ate 12 \
  --bruto livros/o-idiota/ocr/capitulo01.bruto.txt \
  --saida livros/o-idiota/texto/capitulo01.txt \
  --titulo "Capítulo um." --fim 2
```
`--fim 2` means "stop at the marker `— 2 —`". `--inicio 2` means "ignore everything before the marker `— 2 —`" (a chapter that starts in the middle of a page). `--bruto` also saves the raw lines per page, to compare with the final text. This script is tuned to the layout of one book (A4, indented paragraphs); other layouts may need changes.

### `texto_para_mp3_kokoro.py` (Python, Kokoro)
Converts every `.txt` of a folder into an MP3, in alphabetical order. One paragraph per line; a short pause between paragraphs. Finished chapters are skipped. A chapter is written as `.parcial.mp3` and renamed only at the end, so an interrupted chapter never looks finished.

```bash
.tmp/venv-kokoro/bin/python -I scripts/texto_para_mp3_kokoro.py livros/o-idiota/texto \
  --saida livros/o-idiota/audio/capitulos --voz pm_santa --autor "Autor" --livro "Título"
```
Options: `--voz` (default `pm_santa`), `--velocidade` (1.0), `--pausa` (0.7 s), `--bitrate` (64k).

### `juntar_mp3.sh` (Bash, ffmpeg)
Joins all MP3 files of a folder, in alphabetical order, into one MP3 without re-encoding. Ignores `.parcial.mp3`.

```bash
scripts/juntar_mp3.sh livros/o-idiota/audio/capitulos livros/o-idiota/audio/o-idiota-completo.mp3 -f
```
Options: `-t` title, `-a` author, `-l` album, `-f` overwrite.

### `gerar_livro.sh` (Bash)
Runs `texto_para_mp3_kokoro.py` and then `juntar_mp3.sh` for one book. Accepts the book folder name inside `livros/` or a path. Resumes where it stopped.

```bash
mkdir -p .tmp/logs
nohup scripts/gerar_livro.sh o-idiota -a "Dostoiévski" -l "O Idiota" > .tmp/logs/o-idiota.log 2>&1 &
tail -f .tmp/logs/o-idiota.log
```
Options: `-v` voice, `-s` speed, `-a` author, `-l` book title, `-j` only join the chapters that exist.
Text folder: `livros/<book>/texto/` with `capitulo01.txt`, `capitulo02.txt`... (leading zeros). Output: `livros/<book>/audio/capitulos/` and `livros/<book>/audio/<book>-completo.mp3`.

### `wav_para_mp3.sh` (Bash, ffmpeg)
Converts one WAV, or every WAV of a folder, to MP3 (mono, 64 kbps by default).

```bash
scripts/wav_para_mp3.sh sample.wav -t "Title" -a "Author" -l "Book"
scripts/wav_para_mp3.sh some/folder -o other/folder -b 96k
```
Options: `-o` output, `-b` quality, `-t`/`-a`/`-l` tags, `-f` overwrite.

### `kokoro_amostra.py` (Python, Kokoro)
Makes one sample WAV per Kokoro pt-BR voice (`pf_dora`, `pm_alex`, `pm_santa`) from a text file, to compare voices.

```bash
.tmp/venv-kokoro/bin/python -I scripts/kokoro_amostra.py <text.txt> <output folder>
```

### `kokoro_tempo.py` (Python, Kokoro)
Measures how fast Kokoro runs on this machine (seconds of audio per second of work), to estimate how long a book takes.

```bash
.tmp/venv-kokoro/bin/python -I scripts/kokoro_tempo.py <text.txt>
```

## Notes
- The scripts that use an engine need its environment. For now the environments are in `.tmp/venv-kokoro`, `.tmp/venv-ocr` and `.tmp/venv` (spec 014 will move them and add an installer).
- Never put books in the repository. Book files live in `livros/`, which git ignores.
