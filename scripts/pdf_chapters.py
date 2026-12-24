#!/usr/bin/env python3
"""Look at a PDF and suggest its chapters, as JSON (spec 018): used when a book is added.

Usage: python3 -I scripts/pdf_chapters.py <book.pdf>
Output: {"kind", "title", "author", "pages", "from": "outline" | "headings" | "none",
         "chapters": [{"title", "part", "firstPage", "lastPage"}]}

The chapters come from the outline (bookmarks) of the PDF or, without one, from the lines that look
like headings ("Capítulo I", "C A P Í T U L O", "Prólogo", or lone numbers 1, 2, 3...).
kind is "pdf-scan" when the pages have almost no text.
"""

import json
import re
import subprocess
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))  # python -I leaves this folder out

from pdf_text import find_heading, is_heading_noise, key, read_pages, spaced_letters  # noqa: E402

MAX_CHAPTERS = 999
NUMBER = r"(?:[IVXLC]{1,8}|\d{1,3})"
WORDS = (
    "primeir[oa]|segund[oa]|terceir[oa]|quart[oa]|quint[oa]|sext[oa]|sétim[oa]|oitav[oa]|non[oa]|décim[oa]|"
    "um|dois|três|quatro|cinco|seis|sete|oito|nove|dez|onze|doze|treze|catorze|quatorze|quinze|"
    "dezesseis|dezessete|dezoito|dezenove|vinte(?: e \\w+)?|trinta(?: e \\w+)?|quarenta(?: e \\w+)?"
)
CHAPTER = re.compile(rf"^cap[ií]tulo\s+({NUMBER}|{WORDS})\b(?![,;])(.*)$", re.IGNORECASE)
CHAPTER_ALONE = re.compile(r"^cap[ií]tulo$", re.IGNORECASE)
PART = re.compile(rf"^(?:parte\s+({NUMBER}|{WORDS})|({WORDS})\s+parte)\b(?![,;])(.{{0,60}})$", re.IGNORECASE)
SECTION = re.compile(
    r"^(pr[óo]logo|ep[íi]logo|pref[áa]cio|posf[áa]cio|introdu[çc][ãa]o|apresenta[çc][ãa]o|conclus[ãa]o)$",
    re.IGNORECASE,
)
CONTENTS_LINE = re.compile(r"(?:\.\s?){4,}|\s{3,}\d{1,4}$")


def info(pdf: Path) -> dict[str, str]:
    res = subprocess.run(
        ["pdfinfo", "-enc", "UTF-8", str(pdf)], capture_output=True, text=True, errors="replace", check=False
    )
    pairs = (line.split(":", 1) for line in res.stdout.splitlines() if ":" in line)
    return {name.strip(): value.strip() for name, value in pairs}


def compact(line: str) -> str:
    """'P A R T E   P R I M E I R A' -> 'PARTE PRIMEIRA' (words are three spaces apart or more)."""
    s = line.strip()
    return (
        " ".join("".join(word.split()) for word in re.split(r"\s{2,}", s))
        if spaced_letters(s)
        else re.sub(r"\s+", " ", s)
    )


def outline(pdf: Path) -> list[tuple[str, int, int]]:
    """(title, page, depth) of every bookmark."""
    cmd = ["pdftohtml", "-xml", "-i", "-q", "-f", "1", "-l", "1", "-stdout", str(pdf)]
    res = subprocess.run(cmd, capture_output=True, check=False)
    text = res.stdout.decode("utf-8", "replace")
    start, end = text.find("<outline>"), text.rfind("</outline>")
    if start < 0 or end < 0:
        return []
    try:
        root = ET.fromstring(re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f]", "", text[start : end + 10]))
    except ET.ParseError:
        return []
    found: list[tuple[str, int, int]] = []

    def walk(node: ET.Element, depth: int) -> None:
        for child in node:
            if child.tag == "item":
                title = re.sub(r"\s+", " ", "".join(child.itertext())).strip()
                page = child.get("page", "")
                if title and page.isdigit() and int(page) > 0:
                    found.append((title[:200], int(page), depth))
            elif child.tag == "outline":
                walk(child, depth + 1)

    walk(root, 0)
    return found


def headings_from_outline(entries: list[tuple[str, int, int]]) -> list[tuple[str, int, int]]:
    """(title, part, page): the parts are the entries named so, or those with entries inside."""
    if len(entries) < 2:
        return []
    named = any(PART.match(title) for title, _, _ in entries)
    depth = min((d for t, _, d in entries if CHAPTER.match(t)), default=None)
    result, part = [], 0
    for i, (title, page, level) in enumerate(entries):
        inside = i + 1 < len(entries) and entries[i + 1][2] > level
        if PART.match(title) and not CHAPTER.match(title):
            part += 1
            continue
        if depth is not None and level > depth:
            continue  # sections inside a chapter
        if depth is None and level > 0 and not named:
            continue
        if inside and depth is not None and level < depth:
            part += 0 if named else 1
            continue
        result.append((title, max(part, 1), page))
    return result


def headings_from_text(pages: list[list[str]]) -> list[tuple[str, int, int]]:
    result: list[tuple[str, int, int]] = []
    part, seen_part = 0, ""
    for number, lines in enumerate(pages, 1):
        filled = [line for line in lines if line.strip()]
        texts = [compact(line) for line in filled]
        if sum(bool(CHAPTER.match(t) or PART.match(t)) for t in texts) >= 4:
            continue  # the printed table of contents
        for i, text in enumerate(texts):
            if CONTENTS_LINE.search(filled[i]) or len(text) > 100:
                continue
            is_part = PART.match(text)
            if is_part and not re.search(r"cap[ií]tulo", text, re.IGNORECASE):
                name = key(text)
                if name != seen_part:  # printed again on top of the next pages
                    part, seen_part = part + 1, name
                continue
            title = ""
            match = CHAPTER.match(text)
            if match and not re.search(r"[a-zà-ú][.,;]$|[,;]$", match.group(2)):
                title = text
            elif CHAPTER_ALONE.match(text) and i + 1 < len(texts):
                following = texts[i + 1]
                if re.fullmatch(rf"{NUMBER}|{WORDS}", following, re.IGNORECASE):
                    title = f"Capítulo {following}"
            elif SECTION.match(text) and i < 3:
                title = text
            if title:
                title = title.capitalize() if title.isupper() and not CHAPTER.match(title) else title
                title = re.sub(r"^CAP[ÍI]TULO\b", "Capítulo", title)
                if not result or key(result[-1][0]) != key(title) or result[-1][1] != max(part, 1):
                    result.append((title, max(part, 1), number))
    if sum(bool(CHAPTER.match(t)) for t, _, _ in result) >= 2:
        return result
    return lone_numbers(pages) or result


def _value(text: str) -> int | None:
    if re.fullmatch(r"\d{1,3}", text):
        return int(text)
    if not re.fullmatch(r"[IVXLC]{1,8}", text):
        return None
    digits = [{"I": 1, "V": 5, "X": 10, "L": 50, "C": 100}[c] for c in text]
    return sum(-d if d < max(digits[i:]) else d for i, d in enumerate(digits))


def lone_numbers(pages: list[list[str]]) -> list[tuple[str, int, int]]:
    """Chapters headed only by 1, 2, 3 or I, II, III near the top of a page (not page numbers)."""
    result: list[tuple[str, int, int]] = []
    for number, lines in enumerate(pages, 1):
        texts = [line.strip() for line in lines if line.strip()]
        for text in texts[:3] if len(texts) > 4 else []:
            if _value(text) == len(result) + 1:
                result.append((f"Capítulo {text}", 1, number))
                break
    if len(result) < 3 or (result[-1][2] - result[0][2]) / (len(result) - 1) < 3:
        return []
    return result


def with_ranges(found: list[tuple[str, int, int]], pages: list[list[str]]) -> list[dict[str, object]]:
    """Each chapter goes to the page before the next one, or shares the page where the next one starts."""
    found = [f for f in found if f[2] <= len(pages)][:MAX_CHAPTERS]
    chapters: list[dict[str, object]] = []
    for i, (title, part, first) in enumerate(found):
        last = len(pages)
        if i + 1 < len(found):
            following, _, page = found[i + 1]
            last = page if starts_inside(pages[page - 1], following) else page - 1
            # A page with only the name of the next part belongs to no chapter.
            while last > first and only_part_name(pages[last - 1]):
                last -= 1
        chapters.append({"title": title, "part": part, "firstPage": first, "lastPage": max(first, last)})
    return chapters


def only_part_name(lines: list[str]) -> bool:
    return len(" ".join(lines).split()) < 40 and any(PART.match(compact(line)) for line in lines)


def starts_inside(lines: list[str], title: str) -> bool:
    """There is text of the previous chapter above this heading."""
    at = find_heading(lines, title)
    if not at:
        return False
    above = [line for line in lines[: at[0]] if not is_heading_noise(line)]
    return len(" ".join(above).split()) > 12


def main() -> int:
    if len(sys.argv) != 2:
        print(__doc__, file=sys.stderr)
        return 1
    pdf = Path(sys.argv[1])
    facts = info(pdf)
    count = int(facts.get("Pages", "0") or 0)
    if not count:
        locked = (
            "Encrypted" in facts
            or "password"
            in subprocess.run(
                ["pdfinfo", str(pdf)], capture_output=True, text=True, errors="replace", check=False
            ).stderr.lower()
        )
        print("O PDF tem senha." if locked else "Não foi possível ler o PDF.", file=sys.stderr)
        return 1
    pages = read_pages(pdf, 1, count)
    pages += [[] for _ in range(count - len(pages))]
    letters = sorted(sum(c.isalpha() for line in page for c in line) for page in pages)
    # Half of the pages with fewer than 100 letters: images, not text.
    scan = letters[len(letters) // 2] < 100
    found, source = [], "none"
    if not scan or count:
        found = headings_from_outline(outline(pdf))
        source = "outline" if found else "none"
    if not found and not scan:
        found = headings_from_text(pages)
        source = "headings" if found else "none"
    title = facts.get("Title", "")
    if re.search(r"\.(?:docx?|pdf|indd|odt|rtf)$|^microsoft word|^untitled", title, re.IGNORECASE):
        title = ""
    result = {
        "kind": "pdf-scan" if scan else "pdf-text",
        "title": title[:300],
        "author": facts.get("Author", "")[:300],
        "pages": count,
        "from": source,
        "chapters": with_ranges(found, pages),
    }
    print(json.dumps(result, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
