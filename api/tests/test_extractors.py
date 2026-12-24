"""scripts/pdf_text.py, pdf_chapters.py and epub_text.py (spec 018), on small files made here."""

import json
import subprocess
import sys
import zipfile
from pathlib import Path

import pytest

from .makers import make_epub, make_pdf

SCRIPTS = Path(__file__).resolve().parents[2] / "scripts"
FILLER = "o vento soprava devagar sobre a cidade e ninguém dizia nada"


def run(script: str, *args: object) -> subprocess.CompletedProcess[str]:
    return subprocess.run(  # noqa: S603
        [sys.executable, "-I", str(SCRIPTS / script), *map(str, args)],
        capture_output=True,
        text=True,
        check=False,
    )


def page(*start: str, lines: int = 14) -> list[str]:
    return [
        *start,
        "",
        *(("   " if i % 5 == 0 else "") + f"{FILLER} {'abcdefghijklmnop'[i]}." for i in range(lines)),
    ]


def pdf_file(tmp_path: Path, *args, **kwargs) -> Path:
    path = tmp_path / "book.pdf"
    path.write_bytes(make_pdf(*args, **kwargs))
    return path


def chapters(path: Path) -> dict:
    result = run("pdf_chapters.py", path)
    assert result.returncode == 0, result.stderr
    return json.loads(result.stdout)


# ---------- PDF: chapters ----------
def test_chapters_from_the_outline(tmp_path):
    pdf = pdf_file(
        tmp_path,
        [page(f"Página {i}") for i in range(6)],
        [("Prólogo", 1), ("A chegada", 2), ("A partida", 5)],
        title="Meu livro",
        author="Autora",
    )
    found = chapters(pdf)
    assert (found["kind"], found["title"], found["author"], found["pages"]) == (
        "pdf-text",
        "Meu livro",
        "Autora",
        6,
    )
    assert found["from"] == "outline"
    assert [(c["title"], c["firstPage"], c["lastPage"]) for c in found["chapters"]] == [
        ("Prólogo", 1, 1),
        ("A chegada", 2, 4),
        ("A partida", 5, 6),
    ]


def test_chapters_from_headings_with_parts_and_a_shared_page(tmp_path):
    contents = [
        "SUMÁRIO",
        *(f"Capítulo {r} ........ {n}" for r, n in (("I", 3), ("II", 5), ("III", 7), ("IV", 9))),
    ]
    middle = [*page(lines=8), "", "CAPÍTULO II", "", *page(lines=5)]
    pages = [
        contents,
        ["PARTE PRIMEIRA"],
        page("CAPÍTULO I"),
        middle,
        page(),
        ["PARTE SEGUNDA"],
        page("CAPÍTULO I"),
        page(),
    ]
    found = chapters(pdf_file(tmp_path, pages))
    assert found["from"] == "headings"
    assert [(c["title"], c["part"], c["firstPage"], c["lastPage"]) for c in found["chapters"]] == [
        ("Capítulo I", 1, 3, 4),
        ("Capítulo II", 1, 4, 5),
        ("Capítulo I", 2, 7, 8),
    ]


def test_lone_numbers_are_chapters_but_page_numbers_are_not(tmp_path):
    numbered = [page(*([str(i // 3 + 1)] if i % 3 == 0 else [])) for i in range(9)]
    assert [c["firstPage"] for c in chapters(pdf_file(tmp_path, numbered))["chapters"]] == [1, 4, 7]
    only_pages = [page(str(i + 1)) for i in range(9)]
    assert chapters(pdf_file(tmp_path, only_pages))["chapters"] == []


def test_a_pdf_without_text_is_a_scan(tmp_path):
    assert chapters(pdf_file(tmp_path, [[], [], ["3"]]))["kind"] == "pdf-scan"


def test_a_broken_pdf_says_so(tmp_path):
    path = tmp_path / "book.pdf"
    path.write_bytes(b"%PDF-1.4 nothing here")
    result = run("pdf_chapters.py", path)
    assert result.returncode == 1 and result.stderr.strip() == "Não foi possível ler o PDF."


# ---------- PDF: text ----------
def extract(tmp_path: Path, pdf: Path, first: int, last: int, *options: str) -> tuple[list[str], str]:
    out, removed = tmp_path / "out.txt", tmp_path / "removed.txt"
    result = run(
        "pdf_text.py",
        pdf,
        "--from",
        first,
        "--to",
        last,
        "--output",
        out,
        "--removed",
        removed,
        "--overwrite",
        *options,
    )
    assert result.returncode == 0, result.stderr
    return out.read_text(encoding="utf-8").splitlines(), removed.read_text(encoding="utf-8")


def test_running_header_and_page_numbers_go(tmp_path):
    pages = [[x.replace("vento", w) for x in page(lines=10)] for w in ("mar", "sol", "rio", "sino", "trem")]
    pdf = pdf_file(tmp_path, [["O LIVRO DE TESTE", *p, "", str(i + 1)] for i, p in enumerate(pages)])
    text, _ = extract(tmp_path, pdf, 1, 5, "--title=Capítulo um.")
    assert text[0] == "Capítulo um."
    assert "LIVRO DE TESTE" not in "\n".join(text)
    assert len(text) == 1 + 10  # two indented paragraphs on each page
    assert not any(line.split()[-1].isdigit() for line in text)


def test_a_chapter_that_starts_and_ends_inside_a_page(tmp_path):
    shared = [
        "Final do anterior.",
        "",
        "Capítulo II",
        "",
        "   Começo do segundo, com texto bastante para contar.",
    ]
    after = [
        "   Fim do segundo capítulo, que também tem texto.",
        "",
        "Capítulo III",
        "",
        "   Já é o terceiro.",
    ]
    pdf = pdf_file(tmp_path, [shared, after])
    text, _ = extract(tmp_path, pdf, 1, 2, "--start-title=Capítulo II", "--stop-title=Capítulo III")
    assert text == [
        "Começo do segundo, com texto bastante para contar.",
        "Fim do segundo capítulo, que também tem texto.",
    ]


def test_footnotes_are_removed_and_listed(tmp_path):
    lines = [
        "   Ele chegou a Pavlovsk1 no fim da tarde, em 12 dias.",
        "   Ninguém o esperava na estação naquele dia frio.",
        "   O criado abriu a porta e olhou para fora.",
        "   Depois veja www.exemplo.com para saber mais.",
        "",
        "1 Cidade perto de São Petersburgo.",
        "Era lugar de veraneio.",
    ]
    text, removed = extract(tmp_path, pdf_file(tmp_path, [lines]), 1, 1)
    assert text[0] == "Ele chegou a Pavlovsk no fim da tarde, em 12 dias."
    assert "veraneio" not in "\n".join(text) and "www" not in "\n".join(text)
    assert removed.splitlines() == [
        "página 1: 1 Cidade perto de São Petersburgo. Era lugar de veraneio.",
        "www.exemplo.com",
    ]


def test_words_cut_at_the_end_of_lines_are_joined(tmp_path):
    lines = []
    for i in range(8):
        lines += [
            "   Ela falou da casa e da jane-",
            "la aberta e do guarda-",
            "chuva, e então disse-",
            f"me tudo {i * 'a'}.",
        ]
    lines += ["   O guarda-chuva era dela."]
    text, _ = extract(tmp_path, pdf_file(tmp_path, [lines]), 1, 1)
    assert text[0] == "Ela falou da casa e da janela aberta e do guarda-chuva, e então disse-me tudo ."


def test_blocks_without_indent_are_split_by_blank_lines(tmp_path):
    lines = [
        "Primeira linha do bloco",
        "e a segunda linha dele.",
        "",
        "Outro bloco de texto aqui",
        "e termina.",
    ]
    text, _ = extract(tmp_path, pdf_file(tmp_path, [lines]), 1, 1)
    assert text == ["Primeira linha do bloco e a segunda linha dele.", "Outro bloco de texto aqui e termina."]


# ---------- EPUB ----------
def epub_file(tmp_path: Path, *args, **kwargs) -> Path:
    path = tmp_path / "book.epub"
    path.write_bytes(make_epub(*args, **kwargs))
    return path


def listing(path: Path, *options: object) -> dict:
    result = run("epub_text.py", path, "--list", *options)
    assert result.returncode == 0, result.stderr
    return json.loads(result.stdout)


def item(tmp_path: Path, path: Path, number: int, *options: str) -> tuple[list[str], str]:
    out, removed = tmp_path / "out.txt", tmp_path / "removed.txt"
    result = run("epub_text.py", path, "--item", number, "--output", out, "--removed", removed, *options)
    assert result.returncode == 0, result.stderr
    return out.read_text(encoding="utf-8").splitlines(), removed.read_text(encoding="utf-8")


def test_epub_chapters_follow_its_contents(tmp_path):
    long = f"<p>{FILLER}</p>" * 4
    book = epub_file(
        tmp_path,
        [
            ("cover.xhtml", "<p>Capa</p>"),
            (
                "a.xhtml",
                f'<h1>Parte Um</h1><h2 id="c1">Capítulo I</h2>{long}<h2 id="c2">Capítulo II</h2>'
                f"<p>Só {FILLER}.</p>",
            ),
            ("b.xhtml", f"<p>Continua o segundo.</p>{long}"),
            ("c.xhtml", f"<h2>Epílogo</h2>{long}"),
        ],
        nav='<li><a href="cover.xhtml">Capa</a></li><li><a href="a.xhtml">Parte Um</a><ol>'
        '<li><a href="a.xhtml#c1">Capítulo I</a></li><li><a href="a.xhtml#c2">Capítulo II</a></li></ol></li>'
        '<li><a href="c.xhtml">Epílogo</a></li>',
    )
    found = listing(book)
    assert (found["title"], found["author"], found["from"]) == ("Livro de teste", "Autora", "contents")
    assert [c["title"] for c in found["chapters"]] == ["Capítulo I", "Capítulo II", "Epílogo"]
    second = found["chapters"][1]["item"]
    text, _ = item(tmp_path, book, second, "--title=Capítulo dois.", "--heading=Capítulo II")
    assert text[:3] == ["Capítulo dois.", f"Só {FILLER}.", "Continua o segundo."]


def test_epub_2_contents_and_no_contents(tmp_path):
    docs = [("a.xhtml", f"<h1>Um</h1><p>{FILLER}</p>"), ("b.xhtml", f"<h1>Dois</h1><p>{FILLER}</p>")]
    point = "<navPoint><navLabel><text>{}</text></navLabel><content src='{}'/></navPoint>"
    old = epub_file(tmp_path, docs, ncx=point.format("Um", "a.xhtml") + point.format("Dois", "b.xhtml"))
    assert [c["title"] for c in listing(old)["chapters"]] == ["Um", "Dois"]
    bare = listing(epub_file(tmp_path, docs))
    assert bare["from"] == "files" and [c["title"] for c in bare["chapters"]] == ["Um", "Dois"]


def test_epub_text_has_no_html_scripts_or_notes(tmp_path):
    body = (
        "<h1>Um</h1><script>alert(1)</script><style>p{}</style>"
        "<p>Ele &amp; ela<sup><a href='#n1'>1</a></sup> foram<br/>embora, "
        "a 5 km<sup>2</sup> dali; 1<sup>o</sup> dia.</p>"
        f"<div>Texto <em>solto</em> aqui.<p>{FILLER}</p></div>"
        "<aside epub:type='footnote' id='n1'><p>1. Nota do editor.</p></aside>"
    )
    text, removed = item(tmp_path, epub_file(tmp_path, [("a.xhtml", body)]), 0)
    assert text == ["Um", "Ele & ela foram embora, a 5 km2 dali; 1o dia.", "Texto solto aqui.", FILLER]
    assert removed.splitlines() == ["1. Nota do editor."]


def test_epub_cover_is_saved_only_when_it_is_an_image(tmp_path):
    docs = [("a.xhtml", f"<p>{FILLER}</p>")]
    png = b"\x89PNG\r\n\x1a\n" + b"0" * 20
    listing(epub_file(tmp_path, docs, cover=png), "--cover", tmp_path / "cover")
    assert (tmp_path / "cover.png").read_bytes() == png
    listing(epub_file(tmp_path, docs, cover=b"<svg onload='x'/>"), "--cover", tmp_path / "other")
    assert not list(tmp_path.glob("other*"))


ENTITY = b'<?xml version="1.0"?><!DOCTYPE x [<!ENTITY a "aaaa">]><encryption>&a;</encryption>'
LOCK = (
    b'<encryption xmlns="urn:oasis:names:tc:opendocument:xmlns:container" xmlns:e="http://www.w3.org/2001/04/xmlenc#">'
    b'<e:EncryptedData><e:EncryptionMethod Algorithm="%s"/></e:EncryptedData></encryption>'
)


@pytest.mark.parametrize(
    ("extra", "message"),
    [
        ({"../fora.txt": b"x"}, "nomes de arquivo inválidos"),
        ({"/etc/x": b"x"}, "nomes de arquivo inválidos"),
        ({f"f{i}": b"" for i in range(10_001)}, "arquivos demais"),
        ({"META-INF/encryption.xml": ENTITY}, "XML não permitido"),
        ({"META-INF/encryption.xml": LOCK % b"http://www.w3.org/2001/04/xmlenc#aes128-cbc"}, "DRM"),
    ],
)
def test_malicious_or_locked_epubs_are_refused(tmp_path, extra, message):
    path = epub_file(tmp_path, [("a.xhtml", f"<p>{FILLER}</p>")], extra=extra)
    result = run("epub_text.py", path, "--list")
    assert result.returncode == 1 and message in result.stderr
    assert "Traceback" not in result.stderr


def test_a_zip_bomb_is_refused(tmp_path):
    path = epub_file(tmp_path, [("a.xhtml", "<p>" + "a" * 15_000_000 + "</p>")])
    result = run("epub_text.py", path, "--list")
    assert result.returncode == 1 and "grande demais" in result.stderr


def test_obfuscated_fonts_are_not_a_lock(tmp_path):
    extra = {"META-INF/encryption.xml": LOCK % b"http://www.idpf.org/2008/embedding"}
    assert listing(epub_file(tmp_path, [("a.xhtml", f"<p>{FILLER}</p>")], extra=extra))["chapters"]


def test_a_zip_that_is_not_an_epub(tmp_path):
    path = tmp_path / "x.epub"
    with zipfile.ZipFile(path, "w") as z:
        z.writestr("a.txt", "x")
    result = run("epub_text.py", path, "--list")
    assert result.returncode == 1 and "Traceback" not in result.stderr
