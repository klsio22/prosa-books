"""Take out of a text what should not be read aloud (spec 018 D3), and say what was taken out.

Shared by pdf_text.py and epub_text.py. Nothing is removed in silence: every function returns the
removed pieces, and the extractors save them for the review page (the small numbers that call a
footnote are the only thing not listed: the note itself is).
"""

import re

URL = re.compile(r"(?:https?://|www\.)[^\s<>()\"“”]*[^\s<>()\"“”.,;:!?]", re.IGNORECASE)
EMAIL = re.compile(r"\b[\w.+-]+@[\w-]+(?:\.[\w-]+)+\b")
EMOJI = re.compile("[\U0001f000-\U0001faff\u2600-\u27bf\ufe0f\u200d]+")
# A note marker stuck to a word or its punctuation: "palavra¹", "palavra.[12]".
# (not the ones of a measure: "km²").
SUPERSCRIPT = re.compile(r"(?<=\S)(?<!\bm)(?<!\bkm)(?<!\bcm)[¹²³⁰⁴-⁹]+")
BRACKETED = re.compile(r"(?<=\S)\s?\[(?:\d{1,3}|\*{1,3})\]")

# First line of a footnote: "12 Texto", "[12] Texto", "¹ Texto", "* Texto".
NOTE_START = re.compile(r"^\s*(?:\[?(\d{1,3})\]?[.)]?|([¹²³⁰⁴-⁹]+)|(\*{1,3}))\s*(?=[^\W\d_]|[“\"'(])")
_SUPER = str.maketrans("⁰¹²³⁴⁵⁶⁷⁸⁹", "0123456789")


def clean_paragraph(text: str) -> tuple[str, list[str]]:
    """The paragraph without links, e-mail addresses, emoji and note markers; and what was removed."""
    removed: list[str] = []

    def take(match: re.Match[str]) -> str:
        removed.append(match.group(0).strip())
        return ""

    for pattern in (URL, EMAIL, EMOJI, SUPERSCRIPT, BRACKETED):
        text = pattern.sub(take, text)
    if removed:
        text = re.sub(r"\(\s*\)|<\s*>", "", text)
        text = re.sub(r"\s+([,.;:!?])", r"\1", text)
        text = re.sub(r"\s{2,}", " ", text).strip()
    return text, removed


def _marker_in_body(number: str, stars: str, body: str) -> re.Pattern[str] | None:
    """How this note is called in the text above it, or None when the text never calls it."""
    if stars:
        pattern = re.compile(r"(?<=[^\s*])" + re.escape(stars) + r"(?!\*)")
    else:
        plain = str(int(number))
        superscript = plain.translate(str.maketrans("0123456789", "⁰¹²³⁴⁵⁶⁷⁸⁹"))
        # After a letter (or its punctuation), never after a space: "em 12 dias" is not a call.
        pattern = re.compile(
            rf"(?:(?<=[^\W\d_])|(?<=[^\W\d_][.,;:!?”\"»)…])){plain}(?!\d)|{superscript}|\[{plain}\]"
        )
    return pattern if pattern.search(body) else None


def split_footnotes(lines: list[str]) -> tuple[list[str], list[str]]:
    """(body lines, footnote lines) of one page.

    A footnote starts in the lower part of the page with a marker that the text above calls;
    everything below it is notes. The calls are taken out of the body too.
    """
    filled = [i for i, line in enumerate(lines) if line.strip()]
    if len(filled) < 4:
        return lines, []
    start = None
    calls: list[re.Pattern[str]] = []
    for i in filled[len(filled) // 3 :]:
        match = NOTE_START.match(lines[i])
        if not match:
            continue
        number = match.group(1) or (match.group(2) or "").translate(_SUPER)
        if number and not int(number):
            continue
        call = _marker_in_body(number, match.group(3) or "", "\n".join(lines[: start if start else i]))
        if call:
            calls.append(call)
            start = i if start is None else start
    if start is None:
        return lines, []
    body = lines[:start]
    for call in calls:
        body = [call.sub("", line) for line in body]
    return body, [line.strip() for line in lines[start:] if line.strip()]
