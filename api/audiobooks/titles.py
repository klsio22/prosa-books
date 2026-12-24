"""Spoken titles at the start of each chapter text (owner's decision, 2026-12-21).

Chapter 1 of part 1: "Capítulo um." First chapter of a later part: "Parte segunda. Capítulo um."
Any other chapter: "Capítulo <number in words>." (the number inside its part).
"""

import re

_UNITS = [
    "zero", "um", "dois", "três", "quatro", "cinco", "seis", "sete", "oito", "nove", "dez",
    "onze", "doze", "treze", "catorze", "quinze", "dezesseis", "dezessete", "dezoito", "dezenove",
]  # fmt: skip
_TENS = {20: "vinte", 30: "trinta", 40: "quarenta", 50: "cinquenta"}
_PART_ORDINALS = {1: "primeira", 2: "segunda", 3: "terceira", 4: "quarta", 5: "quinta", 6: "sexta"}
_ROMAN = {"I": 1, "V": 5, "X": 10, "L": 50, "C": 100}


def roman_to_int(roman: str) -> int:
    if not re.fullmatch(r"[IVXLC]{1,8}", roman):
        raise ValueError(f"not a roman numeral: {roman!r}")
    total = 0
    for i, char in enumerate(roman):
        value = _ROMAN[char]
        nxt = _ROMAN[roman[i + 1]] if i + 1 < len(roman) else 0
        total += -value if value < nxt else value
    return total


def int_to_roman(n: int) -> str:
    """1 to 399 -> roman numeral."""
    out = ""
    for value, sign in (
        (100, "C"), (90, "XC"), (50, "L"), (40, "XL"), (10, "X"), (9, "IX"), (5, "V"), (4, "IV"), (1, "I"),
    ):  # fmt: skip
        out += sign * (n // value)
        n %= value
    return out


def number_in_words(n: int) -> str:
    if 0 <= n < 20:
        return _UNITS[n]
    if 20 <= n < 60:
        tens, unit = divmod(n, 10)
        word = _TENS[tens * 10]
        return word if unit == 0 else f"{word} e {_UNITS[unit]}"
    return str(n)


def spoken_title(part: int, chapter: str) -> str:
    number = int(chapter) if chapter.isdecimal() else roman_to_int(chapter)
    spoken = f"Capítulo {number_in_words(number)}."
    if part > 1 and number == 1:
        ordinal = _PART_ORDINALS.get(part, str(part))
        return f"Parte {ordinal}. {spoken}"
    return spoken


_NUMBERED = re.compile(r"^cap[ií]tulo\s+([IVXLC]{1,8}|\d{1,3})\b[\s.:\u2013\u2014-]*(.*)$", re.IGNORECASE)


def spoken_heading(part: int, chapter: str, title: str) -> str:
    """First line read aloud. "Capítulo V: A festa" -> "Capítulo cinco. A festa."; other titles as printed."""
    if not title.strip():
        return spoken_title(part, chapter)
    match = _NUMBERED.match(title.strip())
    rest = match.group(2) if match else title.strip()
    if rest and rest[-1] not in ".!?…":
        rest += "."
    return " ".join(filter(None, (spoken_title(part, match.group(1).upper()) if match else "", rest)))
