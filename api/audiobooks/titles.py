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


def number_in_words(n: int) -> str:
    if 0 <= n < 20:
        return _UNITS[n]
    if 20 <= n < 60:
        tens, unit = divmod(n, 10)
        word = _TENS[tens * 10]
        return word if unit == 0 else f"{word} e {_UNITS[unit]}"
    return str(n)


def spoken_title(part: int, chapter_roman: str) -> str:
    number = roman_to_int(chapter_roman)
    chapter = f"Capítulo {number_in_words(number)}."
    if part > 1 and number == 1:
        ordinal = _PART_ORDINALS.get(part, str(part))
        return f"Parte {ordinal}. {chapter}"
    return chapter
