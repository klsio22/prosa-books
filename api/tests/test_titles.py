import pytest

from audiobooks.titles import number_in_words, roman_to_int, spoken_heading, spoken_title


@pytest.mark.parametrize(
    ("roman", "n"), [("I", 1), ("IV", 4), ("IX", 9), ("XII", 12), ("XVI", 16), ("XL", 40)]
)
def test_roman(roman, n):
    assert roman_to_int(roman) == n


def test_bad_roman():
    with pytest.raises(ValueError):
        roman_to_int("ABC")


@pytest.mark.parametrize(
    ("n", "word"), [(1, "um"), (2, "dois"), (14, "catorze"), (16, "dezesseis"), (21, "vinte e um")]
)
def test_number_in_words(n, word):
    assert number_in_words(n) == word


def test_spoken_titles_follow_the_owner_rule():
    assert spoken_title(1, "I") == "Capítulo um."
    assert spoken_title(1, "II") == "Capítulo dois."
    assert spoken_title(2, "I") == "Parte segunda. Capítulo um."
    assert spoken_title(2, "III") == "Capítulo três."
    assert spoken_title(4, "I") == "Parte quarta. Capítulo um."


def test_spoken_headings_come_from_the_printed_title():
    assert spoken_heading(1, "3", "Capítulo III") == "Capítulo três."
    assert spoken_heading(2, "9", "Capítulo 1") == "Parte segunda. Capítulo um."
    assert spoken_heading(1, "5", "CAPÍTULO V: A festa") == "Capítulo cinco. A festa."
    assert spoken_heading(1, "1", "Prólogo") == "Prólogo."
    assert spoken_heading(1, "2", "Quem é você?") == "Quem é você?"
    assert spoken_heading(2, "I", "") == "Parte segunda. Capítulo um."
