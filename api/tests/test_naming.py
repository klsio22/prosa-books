import pytest

from audiobooks.naming import book_download_name, chapter_download_name, download_name, slugify


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("O Idiota", "o_idiota"),
        ("Crime e Castigo: Edição", "crime_e_castigo_edicao"),
        ("  Dom   Casmurro  ", "dom_casmurro"),
        ("Fiódor Dostoiévski", "fiodor_dostoievski"),
        ("../../etc", "etc"),
        ("", "audiolivro"),
    ],
)
def test_slugify(text, expected):
    assert slugify(text) == expected


def test_chapter_and_book_names():
    assert chapter_download_name("O Idiota", 1) == "o_idiota_capitulo_01.mp3"
    assert chapter_download_name("O Idiota", 50) == "o_idiota_capitulo_50.mp3"
    assert book_download_name("O Idiota") == "o_idiota_completo.mp3"


def test_download_name_from_file():
    assert download_name("O Idiota", "capitulo07.mp3", "chapter") == "o_idiota_capitulo_07.mp3"
    assert download_name("O Idiota", "o-idiota-completo.mp3", "book") == "o_idiota_completo.mp3"
    assert download_name("O Idiota", "extra-faixa.mp3", "chapter") == "o_idiota_extra_faixa.mp3"
