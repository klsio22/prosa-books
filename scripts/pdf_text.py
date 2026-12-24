#!/usr/bin/env python3
"""Text of one chapter of a PDF that already has text (no OCR), one paragraph per line, UTF-8.

Usage:
  python3 -I scripts/pdf_text.py <book.pdf> --from 20 --to 36 \
      --output books/<book>/text/chapter01.txt --title "Capítulo um."

Steps: `pdftotext -layout` on the pages, then out go running headers and footers, page numbers,
headings with spaced letters ("C A P Í T U L O"), the lone Roman number of a chapter, footnotes,
links and note markers (text_filter.py; --removed saves what was taken out). Paragraphs are split
by the indent of their first line or, in books without indents, by blank lines.
--start-title / --stop-title: the chapter starts or ends in the middle of a page, at this heading.
A scanned PDF (images only) needs OCR: ocr_pages.py and clean_ocr.py.
"""

import argparse
import re
import shutil
import subprocess
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))  # python -I leaves this folder out

import text_filter  # noqa: E402

PAGE_NUMBER = re.compile(r"^[-–—\s]*\d{1,4}[-–—\s]*$")
ROMAN = re.compile(r"^[IVXLC]{1,8}$")
INDENT = re.compile(r"^ {2,}\S")
CHAPTER_WORD = "CAPÍTULO"
# Pronouns after a verb: "disse-me" cut at the end of a line keeps its hyphen. "lo" and "la" only
# follow some endings ("vê-la", "amá-lo"), and so do "no" and "na" ("viram-no"): "jane-la" is a cut word.
CLITIC = re.compile(
    r"^(?:\w+-(?:me|te|se|nos|vos|lhes?|os?|as?|lhos?|lhas?)|\w*[áéêíiôúu]-l[oa]s?|\w*(?:m|ão|õe)-n[oa]s?)$"
)


def spaced_letters(text: str) -> bool:
    """'C A P Í T U L O': every piece is one character."""
    pieces = text.split()
    return len(pieces) >= 2 and all(len(p) == 1 for p in pieces)


def is_heading_noise(line: str) -> bool:
    s = line.strip()
    return not s or bool(PAGE_NUMBER.match(s) or ROMAN.match(s)) or spaced_letters(s)


def key(text: str) -> str:
    """Only letters and digits, no case: compares headings however they are spaced."""
    return "".join(re.findall(r"[^\W_]", text)).casefold()


def find_heading(lines: list[str], title: str) -> tuple[int, int] | None:
    """(first line, line after) of a heading, which may take up to four printed lines."""
    wanted = key(title)
    if not wanted:
        return None
    for i, line in enumerate(lines):
        if not key(line):
            continue
        joined, taken = "", 0
        for j in range(i, len(lines)):
            piece = key(lines[j])
            if not piece:
                continue
            joined += piece
            taken += 1
            if joined == wanted:
                return i, j + 1
            if taken == 4 or not wanted.startswith(joined):
                break
    return None


def read_pages(pdf: Path, first: int, last: int) -> list[list[str]]:
    cmd = ["pdftotext", "-layout", "-enc", "UTF-8", "-f", str(first), "-l", str(last), str(pdf), "-"]
    res = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace", check=False)
    if res.returncode != 0:
        raise SystemExit(f"pdftotext falhou ({res.returncode}).")
    pages = res.stdout.split("\f")
    if pages and not pages[-1].strip():
        pages.pop()
    return [page.splitlines() for page in pages]


def running_lines(pages: list[list[str]]) -> set[str]:
    """Headers and footers: short lines that come back at the top or bottom of many pages."""
    counts: Counter[str] = Counter()
    for lines in pages:
        filled = [line for line in lines if line.strip()]
        edge = {re.sub(r"\d+", "", key(line)) for line in filled[:2] + filled[-2:] if len(line.strip()) < 90}
        counts.update(edge - {""})
    needed = max(3, len(pages) * 0.3)
    return {line for line, n in counts.items() if n >= needed}


def drop_running(lines: list[str], running: set[str]) -> list[str]:
    filled = [i for i, line in enumerate(lines) if line.strip()]
    edge = {i for i in filled[:2] + filled[-2:] if re.sub(r"\d+", "", key(lines[i])) in running}
    return [line for i, line in enumerate(lines) if i not in edge]


def shift_left(lines: list[str]) -> list[str]:
    """Take out a margin shared by the whole page, so only real indents are left."""
    body = [line for line in lines if not is_heading_noise(line)]
    if len(body) < 8:
        return lines
    margin = min(len(line) - len(line.lstrip(" ")) for line in body)
    if not margin:
        return lines
    return [line[margin:] if line[:margin].isspace() else line.lstrip(" ") for line in lines]


def join_lines(lines: list[str], words: Counter[str] | None) -> str:
    """One paragraph from its lines. With `words`, a word cut at the end of a line is put together."""
    text = ""
    for line in lines:
        if not text:
            text = line
        elif re.search(r"\w-$", text):
            text = text[:-1] + line if words is not None and _cut_word(text, line, words) else text + line
        else:
            text += " " + line
    return re.sub(r"\s{2,}", " ", text).strip()


def _cut_word(text: str, line: str, words: Counter[str]) -> bool:
    left = re.search(r"([^\W\d_]+)-$", text)
    right = re.match(r"[^\W\d_]+", line)
    if not left or not right or right.group(0)[0].isupper():
        return False
    a, b = left.group(1).casefold(), right.group(0).casefold()
    if words[a + b] != words[f"{a}-{b}"]:
        return words[a + b] > words[f"{a}-{b}"]
    return not CLITIC.match(f"{a}-{b}")


def paragraphs(pages: list[list[str]]) -> list[str]:
    body = [line for lines in pages for line in lines if not is_heading_noise(line)]
    if not body:
        return []
    indented = sum(1 for line in body if INDENT.match(line))
    by_indent = indented >= max(1, len(body) * 0.02)
    # A book that cuts words at the end of lines does it often; one that never does keeps every hyphen.
    cuts = sum(1 for line in body if re.search(r"[^\W\d_]-$", line.rstrip()))
    words = None
    if cuts > len(body) * 0.03:
        words = Counter(re.findall(r"[^\W\d_]+(?:-[^\W\d_]+)*", " ".join(body).casefold()))

    result: list[str] = []
    current: list[str] = []

    def close() -> None:
        if current:
            result.append(join_lines(current, words))
            current.clear()

    for lines in pages:
        for line in lines:
            if key(line) == key(CHAPTER_WORD):
                close()
                continue
            if not line.strip():
                if not by_indent:
                    close()
                continue
            if is_heading_noise(line):
                continue
            if by_indent and INDENT.match(line):
                close()
            current.append(line.strip())
        if not by_indent and current and re.search(r"[.!?…”\"»]$", current[-1]):
            close()
    close()
    return result


def extract(
    pdf: Path, first: int, last: int, start_title: str = "", stop_title: str = ""
) -> tuple[list[str], list[str]]:
    """(paragraphs, what was removed: 'página N: ...')."""
    pages = read_pages(pdf, first, last)
    running = running_lines(pages)
    clean: list[list[str]] = []
    removed: list[str] = []
    for i, lines in enumerate(pages):
        # The last page first: on a chapter of one page both headings are there.
        if stop_title and i == len(pages) - 1:
            found = find_heading(lines, stop_title)
            if found and (i or not start_title or found[0] > (find_heading(lines, start_title) or (0, 0))[0]):
                lines = lines[: found[0]]
        if start_title and i == 0:
            found = find_heading(lines, start_title)
            if found:
                lines = lines[found[1] :]
        lines = shift_left(drop_running(lines, running))
        while lines and is_heading_noise(lines[-1]):
            lines = lines[:-1]
        lines, notes = text_filter.split_footnotes(lines)
        if notes:
            removed.append(f"página {first + i}: {' '.join(notes)}")
        clean.append(lines)
    result = []
    for paragraph in paragraphs(clean):
        text, pieces = text_filter.clean_paragraph(paragraph)
        removed.extend(pieces)
        if text:
            result.append(text)
    return result, removed


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("pdf", type=Path)
    ap.add_argument("--from", dest="first", type=int, required=True, help="primeira página do PDF")
    ap.add_argument("--to", dest="last", type=int, required=True, help="última página do PDF")
    ap.add_argument("--output", type=Path, required=True)
    ap.add_argument("--title", default="", help='primeira linha falada, por exemplo "Capítulo um."')
    ap.add_argument("--start-title", default="", help="título em que o capítulo começa, na primeira página")
    ap.add_argument("--stop-title", default="", help="título do capítulo seguinte, na última página")
    ap.add_argument("--removed", type=Path, help="arquivo com o que foi retirado do texto")
    ap.add_argument("--overwrite", action="store_true", help="substituir a saída se já existir")
    args = ap.parse_args()

    if shutil.which("pdftotext") is None:
        print("pdftotext não encontrado (pacote poppler-utils).", file=sys.stderr)
        return 1
    if not args.pdf.is_file():
        print("PDF não encontrado.", file=sys.stderr)
        return 1
    if args.first < 1 or args.last < args.first:
        print("Faixa de páginas inválida.", file=sys.stderr)
        return 1
    if args.output.exists() and not args.overwrite:
        print("A saída já existe (use --overwrite).", file=sys.stderr)
        return 1

    result, removed = extract(args.pdf, args.first, args.last, args.start_title, args.stop_title)
    if sum(map(len, result)) < 50:
        print("Quase nenhum texto nessas páginas: o PDF pode ser escaneado (use OCR).", file=sys.stderr)
        return 1
    if args.title:
        result.insert(0, args.title.strip())
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text("\n".join(result) + "\n", encoding="utf-8")
    if args.removed:
        args.removed.write_text("".join(line + "\n" for line in removed), encoding="utf-8")
    print(f"OK: {len(result)} parágrafos, {sum(len(p.split()) for p in result)} palavras")
    return 0


if __name__ == "__main__":
    sys.exit(main())
