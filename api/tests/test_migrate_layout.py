"""scripts/migrate_books_layout.py (spec 024): move without copying, never overwrite, run twice safely."""

import importlib.util
import json
from pathlib import Path

import pytest

from audiobooks.storage import LocalBookStorage

SCRIPT = Path(__file__).resolve().parents[2] / "scripts" / "migrate_books_layout.py"
spec = importlib.util.spec_from_file_location("migrate_books_layout", SCRIPT)
assert spec and spec.loader
mig = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mig)

CHAPTERS = [{"number": 1, "part": 1, "chapter": "I", "firstPage": 20, "lastPage": 36}]


def old_book(root: Path, slug: str = "o-idiota") -> Path:
    b = root / slug
    (b / "texto" / "backup").mkdir(parents=True)
    (b / "audio" / "capitulos").mkdir(parents=True)
    (b / "ocr").mkdir()
    (b / "antigo" / "audio").mkdir(parents=True)
    meta = {"version": 1, "title": "O Idiota", "author": "F. D.", "source": f"{slug}.pdf", "kind": "pdf-text"}
    (b / "livro.json").write_text(json.dumps({**meta, "pages": 989}), encoding="utf-8")
    (b / "capitulos.json").write_text(
        json.dumps({"version": 1, "source": f"{slug}.pdf", "chapters": CHAPTERS}), encoding="utf-8"
    )
    (b / f"{slug}.pdf").write_bytes(b"%PDF")
    (b / "texto" / "capitulo01.txt").write_text("um\n", encoding="utf-8")
    (b / "texto" / "backup" / "capitulo01-20261222T010203.txt").write_text("velho\n", encoding="utf-8")
    (b / "audio" / "capitulos" / "capitulo01.mp3").write_bytes(b"ID3one")
    (b / "audio" / f"{slug}-completo.mp3").write_bytes(b"ID3all")
    (b / "antigo" / "audio" / "x.mp3").write_bytes(b"ID3old")
    return b


def test_dry_run_changes_nothing(tmp_path: Path, capsys):
    old = old_book(tmp_path / "livros")
    before = sorted(p.relative_to(tmp_path) for p in tmp_path.rglob("*"))
    assert mig.migrate(tmp_path / "livros", tmp_path / "books", apply=False) == 0
    assert sorted(p.relative_to(tmp_path) for p in tmp_path.rglob("*")) == before
    out = capsys.readouterr().out
    assert "texto/capitulo01.txt -> o-idiota/text/chapter01.txt" in out
    assert "fica em o-idiota/antigo/audio/x.mp3" in out
    assert old.is_dir()


def test_apply_moves_into_the_new_layout(tmp_path: Path):
    old = old_book(tmp_path / "livros")
    pdf_inode = (old / "o-idiota.pdf").stat().st_ino
    assert mig.migrate(tmp_path / "livros", tmp_path / "books", apply=True) == 0
    new = tmp_path / "books" / "o-idiota"
    assert (new / "source" / "o-idiota.pdf").stat().st_ino == pdf_inode  # renamed, not copied
    assert (new / "text" / "chapter01.txt").read_text(encoding="utf-8") == "um\n"
    assert (new / "text" / "backup" / "chapter01-20261222T010203.txt").is_file()
    assert (new / "audio" / "chapters" / "chapter01.mp3").read_bytes() == b"ID3one"
    assert (new / "audio" / "o-idiota-full.mp3").read_bytes() == b"ID3all"
    assert not (new / "ocr").exists()  # it was empty
    # What is not part of the new layout stays where it was; empty folders are gone.
    assert (old / "antigo" / "audio" / "x.mp3").is_file()
    assert sorted(p.name for p in old.iterdir()) == ["antigo"]
    # The app reads the result.
    book = LocalBookStorage(tmp_path / "books").book("o-idiota")
    assert book is not None
    meta = book.read_book()
    assert (meta.title, meta.pages, meta.chapters[0].lastPage) == ("O Idiota", 989, 36)
    assert book.source() is not None


def test_second_run_changes_nothing(tmp_path: Path, capsys):
    old_book(tmp_path / "livros")
    mig.migrate(tmp_path / "livros", tmp_path / "books", apply=True)
    before = sorted(p.relative_to(tmp_path) for p in tmp_path.rglob("*"))
    assert mig.migrate(tmp_path / "livros", tmp_path / "books", apply=True) == 0
    assert sorted(p.relative_to(tmp_path) for p in tmp_path.rglob("*")) == before


def test_refuses_to_overwrite(tmp_path: Path):
    old = old_book(tmp_path / "livros")
    busy = tmp_path / "books" / "o-idiota" / "text" / "chapter01.txt"
    busy.parent.mkdir(parents=True)
    busy.write_text("já existe\n", encoding="utf-8")
    assert mig.migrate(tmp_path / "livros", tmp_path / "books", apply=True) == 1
    assert busy.read_text(encoding="utf-8") == "já existe\n"
    assert (old / "texto" / "capitulo01.txt").is_file()
    assert (old / "livro.json").is_file()


def test_symlinks_are_not_followed(tmp_path: Path):
    old = old_book(tmp_path / "livros")
    secret = tmp_path / "secret.txt"
    secret.write_text("x", encoding="utf-8")
    (old / "texto" / "capitulo02.txt").symlink_to(secret)
    assert mig.migrate(tmp_path / "livros", tmp_path / "books", apply=True) == 0
    assert not (tmp_path / "books" / "o-idiota" / "text" / "chapter02.txt").exists()
    assert (old / "texto" / "capitulo02.txt").is_symlink()
    assert secret.read_text(encoding="utf-8") == "x"


@pytest.mark.parametrize("source", ["../fora.pdf", "sub/x.pdf", "x.exe", 3])
def test_bad_source_is_refused(tmp_path: Path, source):
    old = old_book(tmp_path / "livros")
    meta = json.loads((old / "livro.json").read_text(encoding="utf-8"))
    meta["source"] = source
    (old / "livro.json").write_text(json.dumps(meta), encoding="utf-8")
    assert mig.migrate(tmp_path / "livros", tmp_path / "books", apply=True) == 1
    assert not (tmp_path / "books" / "o-idiota").exists()


def test_same_folder_is_refused(tmp_path: Path):
    old_book(tmp_path / "livros")
    assert mig.migrate(tmp_path / "livros", tmp_path / "livros", apply=True) == 1


def test_names():
    assert mig.english_name("capitulo07.txt") == "chapter07.txt"
    assert mig.english_name("capitulo120.mp3") == "chapter120.mp3"
    assert mig.english_name("notas.txt") == "notas.txt"
