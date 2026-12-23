#!/usr/bin/env python3
"""Chapters and text of an EPUB, with the standard library only (spec 018).

Usage:
  python3 -I scripts/epub_text.py <book.epub> --list [--cover <file without extension>]
  python3 -I scripts/epub_text.py <book.epub> --item 3 --output <chapter.txt> --title "Capítulo um."

--list prints JSON: {"kind": "epub", "title", "author", "pages": 0, "from": "contents" | "files",
"chapters": [{"title", "part", "item", "words"}]}. An item is an entry of the table of contents (or
a file of the reading order when there is no table); its text goes to the next entry.

The file is untrusted: it is a zip read in memory, never unpacked to disk, with limits on the
number of entries and sizes, no names that leave it, and no XML entities.
"""

import argparse
import json
import posixpath
import re
import sys
import xml.etree.ElementTree as ET
import zipfile
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote, urlsplit

sys.path.insert(0, str(Path(__file__).resolve().parent))  # python -I leaves this folder out

import text_filter  # noqa: E402

MAX_ENTRIES = 10_000
MAX_TOTAL = 1_000_000_000
MAX_TEXT_FILE = 20_000_000
MAX_COVER = 20_000_000
MAX_RATIO = 200
MAX_ITEMS = 999
FONT_LOCKS = ("http://www.idpf.org/2008/embedding", "http://ns.adobe.com/pdf/enc#RC")

BLOCKS = set(
    "address article aside blockquote body center dd div dl dt figcaption figure footer h1 h2 h3 h4 h5 h6 "
    "header hr li main nav ol p pre section table td th tr ul".split()
)
SKIPPED = {"head", "script", "style", "svg", "math", "template", "audio", "video", "rt", "rp"}
VOID = {"area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta", "source", "track", "wbr"}
NOTE_TYPES = {"footnote", "footnotes", "endnote", "endnotes", "rearnote", "rearnotes", "note"}


class BadBook(Exception):
    """The message is shown to the owner."""


class Book:
    def __init__(self, path: Path) -> None:
        try:
            self.zip = zipfile.ZipFile(path)
        except (zipfile.BadZipFile, OSError) as exc:
            raise BadBook("O arquivo não é um EPUB válido.") from exc
        entries = self.zip.infolist()
        if len(entries) > MAX_ENTRIES or sum(e.file_size for e in entries) > MAX_TOTAL:
            raise BadBook("O EPUB tem arquivos demais ou é grande demais depois de aberto.")
        for e in entries:
            parts = e.filename.replace("\\", "/").split("/")
            if e.filename.startswith(("/", "\\")) or ".." in parts or ":" in parts[0]:
                raise BadBook("O EPUB tem nomes de arquivo inválidos.")
        self.names = {e.filename: e for e in entries}
        if self.read("mimetype", 100).strip() != b"application/epub+zip":
            raise BadBook("O arquivo não é um EPUB válido.")
        self._refuse_locked()
        root = self.xml("META-INF/container.xml").find(".//{*}rootfile")
        opf = root.get("full-path", "") if root is not None else ""
        package = self.xml(opf)
        self.base = posixpath.dirname(opf)
        self.title = self._meta(package, "title")
        self.author = ", ".join(
            dict.fromkeys(filter(None, (self._clean(e) for e in package.iterfind(".//{*}creator"))))
        )
        self.manifest = {i.get("id", ""): i for i in package.iterfind(".//{*}manifest/{*}item")}
        self.spine = []
        spine = package.find(".//{*}spine")
        for ref in spine if spine is not None else []:
            item = self.manifest.get(ref.get("idref", ""))
            name = self.resolve(self.base, item.get("href", "")) if item is not None else ""
            if name in self.names and name not in self.spine:
                self.spine.append(name)
        if not self.spine:
            raise BadBook("O EPUB não tem capítulos que o app saiba ler.")
        self.toc_id = spine.get("toc", "") if spine is not None else ""
        self.package = package
        self._documents: dict[str, Document] = {}

    @staticmethod
    def _clean(element: ET.Element) -> str:
        return re.sub(r"\s+", " ", "".join(element.itertext())).strip()

    def _meta(self, package: ET.Element, name: str) -> str:
        found = package.find(f".//{{*}}metadata/{{*}}{name}")
        return self._clean(found) if found is not None else ""

    def read(self, name: str, limit: int = MAX_TEXT_FILE) -> bytes:
        entry = self.names.get(name)
        if entry is None:
            raise BadBook("O EPUB está incompleto.")
        if (
            entry.file_size > limit
            or entry.file_size > 1_000_000
            and entry.file_size > entry.compress_size * MAX_RATIO
        ):
            raise BadBook("O EPUB tem um arquivo grande demais.")
        try:
            with self.zip.open(entry) as f:
                data = f.read(limit + 1)  # never trust the size written in the zip
        except (zipfile.BadZipFile, RuntimeError, NotImplementedError, OSError, EOFError, ValueError) as exc:
            raise BadBook("O EPUB está danificado ou protegido por senha.") from exc
        except Exception as exc:  # zlib.error has no common base with the others
            raise BadBook("O EPUB está danificado.") from exc
        if len(data) > limit:
            raise BadBook("O EPUB tem um arquivo grande demais.")
        return data

    def xml(self, name: str) -> ET.Element:
        data = self.read(name)
        if b"<!ENTITY" in data.upper() or b"<\0!\0E\0N\0T\0I\0T\0Y" in data.upper():
            raise BadBook("O EPUB tem conteúdo XML não permitido.")
        try:
            return ET.fromstring(data)
        except (ET.ParseError, ValueError, LookupError) as exc:
            raise BadBook("O EPUB está danificado.") from exc

    def _refuse_locked(self) -> None:
        """Books sold with DRM have their text encrypted. Obfuscated fonts are not a lock."""
        locked = "META-INF/license.lcpl" in self.names or "META-INF/sinf.xml" in self.names
        if "META-INF/encryption.xml" in self.names:
            methods = self.xml("META-INF/encryption.xml").iterfind(".//{*}EncryptedData/{*}EncryptionMethod")
            locked = locked or any(m.get("Algorithm", "") not in FONT_LOCKS for m in methods)
        if locked:
            raise BadBook("Este EPUB está protegido (DRM): o app não consegue ler o texto dele.")

    def resolve(self, folder: str, href: str) -> str:
        path = unquote(urlsplit(href).path)
        return posixpath.normpath(posixpath.join(folder, path)) if path else ""

    def document(self, name: str) -> "Document":
        if name not in self._documents:
            data = self.read(name)
            found = re.search(rb"(?:encoding|charset)=[\"']?([\w-]+)", data[:500])
            encoding = (
                "utf-16"
                if data[:2] in (b"\xff\xfe", b"\xfe\xff")
                else found.group(1).decode()
                if found
                else "utf-8"
            )
            try:
                text = data.decode(encoding, "replace")
            except LookupError:
                text = data.decode("utf-8", "replace")
            parser = Document()
            parser.feed(text)
            parser.close()
            parser.end()
            self._documents[name] = parser
        return self._documents[name]

    # ---------- Table of contents ----------
    def contents(self) -> list[tuple[str, int, str, str]]:
        """(title, depth, file, fragment) of every entry that points into the reading order."""
        entries: list[tuple[str, int, str, str]] = []
        for item in self.manifest.values():
            if "nav" in (item.get("properties") or "").split():
                name = self.resolve(self.base, item.get("href", ""))
                if name in self.names:
                    nav = Navigation()
                    nav.feed(self.read(name).decode("utf-8", "replace"))
                    nav.close()
                    entries = self._point(nav.entries, posixpath.dirname(name))
        if entries:
            return entries
        ncx = self.manifest.get(self.toc_id)
        if ncx is None:
            ncx = next(
                (i for i in self.manifest.values() if i.get("media-type") == "application/x-dtbncx+xml"), None
            )
        name = self.resolve(self.base, ncx.get("href", "")) if ncx is not None else ""
        if name not in self.names:
            return []
        found: list[tuple[str, int, str]] = []

        def walk(node: ET.Element, depth: int) -> None:
            for point in node.iterfind("{*}navPoint"):
                label, content = point.find("{*}navLabel"), point.find("{*}content")
                if label is not None and content is not None:
                    found.append((self._clean(label), depth, content.get("src", "")))
                if depth < 20:
                    walk(point, depth + 1)

        nav_map = self.xml(name).find("{*}navMap")
        if nav_map is not None:
            walk(nav_map, 0)
        return self._point(found, posixpath.dirname(name))

    def _point(self, entries: list[tuple[str, int, str]], folder: str) -> list[tuple[str, int, str, str]]:
        result = []
        for title, depth, href in entries:
            name = self.resolve(folder, href)
            if title and name in self.spine:
                result.append((title[:200], depth, name, unquote(urlsplit(href).fragment)))
        return result

    def items(self) -> tuple[str, list[dict[str, object]]]:
        """Every entry with the place where it starts: (spine position, paragraph), in reading order."""
        entries = self.contents()
        rows: list[dict[str, object]] = []
        for i, (title, depth, name, fragment) in enumerate(entries):
            at = self.document(name).anchors.get(fragment, 0) if fragment else 0
            inside = i + 1 < len(entries) and entries[i + 1][1] > depth
            rows.append(
                {"title": title, "depth": depth, "parent": inside, "at": (self.spine.index(name), at)}
            )
        if rows:
            rows.sort(key=lambda row: row["at"])  # stable: a part stays before its first chapter
            return "contents", rows[:MAX_ITEMS]
        for i, name in enumerate(self.spine[:MAX_ITEMS]):
            document = self.document(name)
            if document.paragraphs:
                title = document.heading or f"Trecho {len(rows) + 1}"
                rows.append({"title": title[:200], "depth": 0, "parent": False, "at": (i, 0)})
        return "files", rows

    def text(self, rows: list[dict[str, object]], index: int) -> list[str]:
        """Paragraphs from this entry to the next one."""
        first, start = rows[index]["at"]
        last, stop = rows[index + 1]["at"] if index + 1 < len(rows) else (len(self.spine), 0)
        result: list[str] = []
        for i in range(first, min(last + 1, len(self.spine))):
            found = self.document(self.spine[i]).paragraphs
            result += found[start if i == first else 0 : stop if i == last else None]
        return result

    def cover(self) -> tuple[str, bytes] | None:
        wanted = next(
            (i for i in self.manifest.values() if "cover-image" in (i.get("properties") or "").split()), None
        )
        if wanted is None:
            meta = next(
                (m for m in self.package.iterfind(".//{*}metadata/{*}meta") if m.get("name") == "cover"), None
            )
            wanted = self.manifest.get(meta.get("content", "")) if meta is not None else None
        name = self.resolve(self.base, wanted.get("href", "")) if wanted is not None else ""
        if name not in self.names:
            return None
        try:
            data = self.read(name, MAX_COVER)
        except BadBook:
            return None
        if data.startswith(b"\xff\xd8\xff"):
            return "jpg", data
        return ("png", data) if data.startswith(b"\x89PNG\r\n\x1a\n") else None


class Document(HTMLParser):
    """The paragraphs of one XHTML file, and the paragraph where each id starts."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.paragraphs: list[str] = []
        self.anchors: dict[str, int] = {}
        self.heading = ""
        self.notes: list[str] = []
        self._text: list[str] = []
        self._stack: list[tuple[str, str]] = []  # (tag, "" | "skip" | "note" | "call")
        self._note: list[str] = []
        self._level = ""

    def _mode(self) -> str:
        return next((mode for _, mode in reversed(self._stack) if mode), "")

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        data = {name: value or "" for name, value in attrs}
        if tag in BLOCKS:
            self._flush()
        if tag == "br":
            self._text.append(" ")
        for name in ("id", "name"):
            if data.get(name) and not self._mode():
                self.anchors.setdefault(data[name], len(self.paragraphs))
        if tag in VOID:
            return
        kinds = set(data.get("epub:type", "").split()) | {data.get("role", "").removeprefix("doc-")}
        mode = ""
        if tag in SKIPPED:
            mode = "skip"
        elif kinds & NOTE_TYPES:
            mode = "note"
        elif "noteref" in kinds or (tag == "a" and any(t == "sup" for t, _ in self._stack)):
            mode = "call"
        elif tag == "sup":
            mode = "sup"
        if re.fullmatch(r"h[1-6]", tag):
            self._level = tag
        self._stack.append((tag, mode))

    def handle_startendtag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        self.handle_starttag(tag, attrs)
        if tag not in VOID:
            self.handle_endtag(tag)

    def handle_endtag(self, tag: str) -> None:
        if tag in VOID or not any(t == tag for t, _ in self._stack):
            return
        if tag in BLOCKS:
            self._flush()
        while self._stack:
            open_tag, mode = self._stack.pop()
            if mode == "note" and self._mode() != "note":
                self._close_note()
            if open_tag == tag:
                break
        if tag == self._level:
            self._level = ""

    def handle_data(self, data: str) -> None:
        mode = self._mode()
        if mode == "note":
            self._note.append(data)
        elif (
            mode == "sup"
            and re.fullmatch(r"\s*[\[(]?(?:\d{1,3}|\*{1,3})[\])]?\s*", data)
            and self._text
            and not re.search(r"\b(?:m|km|cm)$", self._text[-1])
        ):
            self._note_call(data)
        elif mode == "call":
            self._note_call(data)
        elif mode != "skip":
            self._text.append(data)

    def _note_call(self, data: str) -> None:
        # Only a mark ("12", "[3]", "*") is left out; words in a link stay.
        if re.fullmatch(r"\s*[\[(]?(?:\d{1,4}|\*{1,3}|[ivxlc]{1,6}|[a-z])[\])]?\s*", data, re.IGNORECASE):
            return
        self._text.append(data)

    def _flush(self) -> None:
        text = re.sub(
            r"[\s\u00ad\u200b]+",
            lambda m: " " if m.group(0).strip("\u00ad\u200b") else "",
            "".join(self._text),
        ).strip()
        self._text.clear()
        if not text:
            return
        if self._level and not self.heading:
            self.heading = text
        self.paragraphs.append(text)

    def _close_note(self) -> None:
        note = re.sub(r"\s+", " ", "".join(self._note)).strip()
        self._note.clear()
        if note:
            self.notes.append(note)

    def end(self) -> None:
        self._flush()
        self._close_note()


class Navigation(HTMLParser):
    """Entries of <nav epub:type="toc">: (title, depth, href)."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.entries: list[tuple[str, int, str]] = []
        self._in = False
        self._depth = -1
        self._href: str | None = None
        self._title: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        data = {name: value or "" for name, value in attrs}
        if tag == "nav" and (("toc" in data.get("epub:type", "").split()) or data.get("role") == "doc-toc"):
            self._in = True
        elif self._in and tag == "ol":
            self._depth += 1
        elif self._in and tag == "a" and data.get("href"):
            self._href, self._title = data["href"], []

    def handle_data(self, data: str) -> None:
        if self._href is not None:
            self._title.append(data)

    def handle_endtag(self, tag: str) -> None:
        if tag == "nav":
            self._in = False
        elif self._in and tag == "ol":
            self._depth -= 1
        elif self._in and tag == "a" and self._href is not None:
            title = re.sub(r"\s+", " ", "".join(self._title)).strip()
            self.entries.append((title, max(self._depth, 0), self._href))
            self._href = None


def key(text: str) -> str:
    return "".join(re.findall(r"[^\W_]", text)).casefold()


def suggestions(book: Book, rows: list[dict[str, object]]) -> list[dict[str, object]]:
    """Entries with text. One with others inside opens a part; its own text stays if it is long."""
    chapters: list[dict[str, object]] = []
    part = 0
    for i, row in enumerate(rows):
        words = sum(len(p.split()) for p in book.text(rows, i))
        if row["parent"] and row["depth"] == 0:
            part += 1
            if words < 40:
                continue
        if words < 10:
            continue  # cover, title page
        chapters.append({"title": row["title"], "part": max(part, 1), "item": i, "words": words})
    return chapters


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("epub", type=Path)
    ap.add_argument("--list", action="store_true", help="mostrar título, autor e capítulos em JSON")
    ap.add_argument("--cover", type=Path, help="salvar a capa aqui (a extensão é acrescentada)")
    ap.add_argument("--item", type=int, help="número da entrada, a partir de 0")
    ap.add_argument("--output", type=Path)
    ap.add_argument("--title", default="", help="primeira linha falada")
    ap.add_argument("--heading", default="", help="título impresso, retirado do começo do texto")
    ap.add_argument("--removed", type=Path, help="arquivo com o que foi retirado do texto")
    args = ap.parse_args()
    try:
        book = Book(args.epub)
        source, rows = book.items()
        if args.list:
            cover = book.cover() if args.cover else None
            if cover:
                args.cover.with_suffix("." + cover[0]).write_bytes(cover[1])
            result = {
                "kind": "epub",
                "title": book.title[:300],
                "author": book.author[:300],
                "pages": 0,
                "from": source,
                "chapters": suggestions(book, rows),
            }
            print(json.dumps(result, ensure_ascii=False))
            return 0
        if args.item is None or args.output is None or not 0 <= args.item < len(rows):
            print("Capítulo não encontrado no EPUB.", file=sys.stderr)
            return 1
        found = book.text(rows, args.item)
    except BadBook as exc:
        print(exc, file=sys.stderr)
        return 1
    # The printed heading is said by --title: do not read it twice.
    joined, taken = "", 0
    for p in found[:4]:
        joined += key(p)
        taken += 1
        if joined and joined == key(args.heading):
            found = found[taken:]
            break
    first, last = (
        rows[args.item]["at"][0],
        rows[args.item + 1]["at"][0] if args.item + 1 < len(rows) else len(book.spine),
    )
    removed = [
        note for name in book.spine[first : max(last, first + 1)] for note in book.document(name).notes
    ]
    result = [args.title.strip()] if args.title else []
    for paragraph in found:
        text, pieces = text_filter.clean_paragraph(paragraph)
        removed += pieces
        if text:
            result.append(text)
    if len(result) < (2 if args.title else 1):
        print("Este capítulo do EPUB não tem texto.", file=sys.stderr)
        return 1
    args.output.write_text("\n".join(result) + "\n", encoding="utf-8")
    if args.removed:
        args.removed.write_text("".join(line + "\n" for line in removed), encoding="utf-8")
    print(f"OK: {len(result)} parágrafos, {sum(len(p.split()) for p in result)} palavras")
    return 0


if __name__ == "__main__":
    sys.exit(main())
