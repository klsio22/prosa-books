import json
from pathlib import Path

import pytest

from audiobooks.storage import (
    BookFile,
    LocalBookStorage,
    chapter_audio_name,
    chapter_number,
    chapter_text_name,
    full_audio_name,
)

META = {"title": "Livro", "source": "livro.pdf", "kind": "pdf-text"}


def make_book(books: Path, slug: str = "livro", meta: dict | None = None) -> Path:
    folder = books / slug
    folder.mkdir(parents=True)
    (folder / "book.json").write_text(json.dumps(meta or META), encoding="utf-8")
    return folder


def test_names():
    assert chapter_text_name(3) == "chapter03.txt"
    assert chapter_audio_name(12) == "chapter12.mp3"
    assert chapter_audio_name(120) == "chapter120.mp3"
    assert full_audio_name("o-idiota") == "o-idiota-full.mp3"
    assert chapter_number("chapter07.mp3") == 7
    assert chapter_number("capitulo07.mp3") is None
    assert chapter_number("o-idiota-full.mp3") is None


def test_layout_paths(tmp_path: Path):
    make_book(tmp_path)
    book = LocalBookStorage(tmp_path).book("livro")
    assert book is not None
    root = (tmp_path / "livro").resolve()
    assert book.text_path(1) == root / "text" / "chapter01.txt"
    assert book.backup_dir == root / "text" / "backup"
    assert book.audio_path(2) == root / "audio" / "chapters" / "chapter02.mp3"
    assert book.full_audio == root / "audio" / "livro-full.mp3"
    assert book.source_path("livro.pdf") == root / "source" / "livro.pdf"


@pytest.mark.parametrize("slug", ["..", "../x", "Livro", "a/b", "", "-x", "x" * 70])
def test_bad_slugs_are_refused(tmp_path: Path, slug: str):
    make_book(tmp_path)
    assert LocalBookStorage(tmp_path).book(slug) is None


def test_folder_without_book_file_is_not_a_book(tmp_path: Path):
    (tmp_path / "vazio").mkdir()
    make_book(tmp_path)
    store = LocalBookStorage(tmp_path)
    assert store.book("vazio") is None
    assert store.slugs() == ["livro"]


def test_missing_books_dir(tmp_path: Path):
    assert LocalBookStorage(tmp_path / "nada").slugs() == []


def test_symlinked_book_folder_outside_is_refused(tmp_path: Path):
    books = tmp_path / "books"
    books.mkdir()
    outside = make_book(tmp_path, "fora")
    (books / "fora").symlink_to(outside)
    assert LocalBookStorage(books).book("fora") is None


def test_symlinked_files_outside_are_refused(tmp_path: Path):
    books = tmp_path / "books"
    folder = make_book(books)
    secret = tmp_path / "secret.mp3"
    secret.write_bytes(b"ID3")
    (folder / "audio" / "chapters").mkdir(parents=True)
    (folder / "audio" / "chapters" / "chapter01.mp3").symlink_to(secret)
    (folder / "source").mkdir()
    (folder / "source" / "livro.pdf").symlink_to(secret)
    book = LocalBookStorage(books).book("livro")
    assert book is not None
    assert book.audio_files() == []
    assert book.find_audio("chapter01.mp3") is None
    assert book.source() is None


def test_find_audio(tmp_path: Path):
    folder = make_book(tmp_path)
    (folder / "audio" / "chapters").mkdir(parents=True)
    (folder / "audio" / "chapters" / "chapter01.mp3").write_bytes(b"ID3")
    (folder / "audio" / "livro-full.mp3").write_bytes(b"ID3")
    (folder / "audio" / "chapters" / "Notas.MP3").write_bytes(b"ID3")
    book = LocalBookStorage(tmp_path).book("livro")
    assert book is not None
    assert [(k, p.name) for k, p in book.audio_files()] == [
        ("chapter", "chapter01.mp3"),
        ("book", "livro-full.mp3"),
    ]
    assert book.find_audio("chapter01.mp3")[0] == "chapter"  # type: ignore[index]
    assert book.find_audio("livro-full.mp3")[0] == "book"  # type: ignore[index]
    assert book.find_audio("../livro-full.mp3") is None
    assert book.find_audio("chapter02.mp3") is None


@pytest.mark.parametrize(
    "change",
    [
        {"source": "../fora.pdf"},
        {"source": "sub/livro.pdf"},
        {"source": "livro.exe"},
        {"kind": "docx"},
        {"title": ""},
        {"extra": True},
        {"version": 2},
        {"chapters": [{"number": 0, "part": 1, "chapter": "I", "firstPage": 1, "lastPage": 2}]},
    ],
)
def test_invalid_book_file(tmp_path: Path, change: dict):
    make_book(tmp_path, meta={**META, **change})
    book = LocalBookStorage(tmp_path).book("livro")
    assert book is not None
    with pytest.raises(ValueError):
        book.read_book()
    assert book.source() is None


def test_book_file_too_large(tmp_path: Path):
    folder = make_book(tmp_path)
    (folder / "book.json").write_text(json.dumps({**META, "author": "x" * 1_000_001}), encoding="utf-8")
    book = LocalBookStorage(tmp_path).book("livro")
    assert book is not None
    with pytest.raises(ValueError):
        book.read_book()


def test_valid_book_file(tmp_path: Path):
    chapters = [{"number": 1, "part": 1, "chapter": "I", "firstPage": 3, "lastPage": 9}]
    folder = make_book(tmp_path, meta={**META, "version": 1, "pages": 9, "chapters": chapters})
    (folder / "source").mkdir()
    (folder / "source" / "livro.pdf").write_bytes(b"%PDF")
    book = LocalBookStorage(tmp_path).book("livro")
    assert book is not None
    meta = book.read_book()
    assert isinstance(meta, BookFile)
    assert meta.chapters[0].lastPage == 9
    assert book.source() == (folder / "source" / "livro.pdf").resolve()
