#!/usr/bin/env python3
"""Move book folders from the old Portuguese layout to the English one (spec 024).

Uso:
  python3 -I scripts/migrate_books_layout.py livros books            # só mostra o plano
  python3 -I scripts/migrate_books_layout.py livros books --apply    # move de verdade

Old layout (livros/<slug>/)              New layout (books/<slug>/)
  livro.json + capitulos.json        ->    book.json
  <source>.pdf                       ->    source/<source>.pdf
  texto/capituloNN.txt               ->    text/chapterNN.txt
  texto/backup/capituloNN-*.txt      ->    text/backup/chapterNN-*.txt
  audio/capitulos/capituloNN.mp3     ->    audio/chapters/chapterNN.mp3
  audio/<slug>-completo.mp3          ->    audio/<slug>-full.mp3
  ocr/*                              ->    ocr/*

Files are renamed on the same disk (instant): nothing is copied, nothing is narrated again.
It never overwrites a file, skips symlinks, leaves anything it does not know (for example
antigo/) in the old folder and reports it, and is safe to run twice. Standard library only.
"""

import argparse
import json
import os
import re
import sys
from pathlib import Path

SLUG = re.compile(r"^[a-z0-9](?:[a-z0-9-]{0,62}[a-z0-9])?$")
SOURCE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,120}\.(pdf|epub)$")
CHAPTER = re.compile(r"^capitulo(\d{2,3})(.*)$")
MAX_JSON = 1_000_000


def english_name(name: str) -> str:
    """Portuguese chapter file name to the English one; the number and any suffix are kept."""
    m = CHAPTER.match(name)
    return f"chapter{m.group(1)}{m.group(2)}" if m else name


def read_json(path: Path) -> dict:
    if path.stat().st_size > MAX_JSON:
        raise ValueError(f"{path.name} grande demais")
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise ValueError(f"{path.name} não é um objeto JSON")
    return data


def book_file(old: Path) -> dict:
    meta = read_json(old / "livro.json")
    chapters_path = old / "capitulos.json"
    chapters = read_json(chapters_path).get("chapters", []) if chapters_path.is_file() else []
    source = meta.get("source", "")
    if not isinstance(source, str) or not SOURCE.match(source):
        raise ValueError(f"source inválido em livro.json: {source!r}")
    return {
        "version": 1,
        "title": meta.get("title", old.name),
        "author": meta.get("author", ""),
        "kind": meta.get("kind", "pdf-text"),
        "pages": meta.get("pages", 0),
        "source": source,
        "chapters": chapters,
    }


def plan_book(old: Path, new: Path) -> tuple[list[tuple[Path, Path]], list[Path]]:
    """(moves, files left behind) for one book. Raises ValueError when it cannot be moved."""
    meta = book_file(old)
    slug = old.name
    moves: list[tuple[Path, Path]] = []
    claimed: set[Path] = {old / "livro.json", old / "capitulos.json"}

    def add(src: Path, dst: Path) -> None:
        if src.is_symlink():
            return
        moves.append((src, dst))
        claimed.add(src)

    pdf = old / meta["source"]
    if pdf.is_file():
        add(pdf, new / "source" / meta["source"])
    for sub_old, sub_new in (("texto", "text"), ("texto/backup", "text/backup"), ("ocr", "ocr")):
        folder = old / sub_old
        if folder.is_dir() and not folder.is_symlink():
            for f in sorted(folder.iterdir()):
                if f.is_file():
                    add(f, new / sub_new / english_name(f.name))
    chapters = old / "audio" / "capitulos"
    if chapters.is_dir() and not chapters.is_symlink():
        for f in sorted(chapters.iterdir()):
            if f.is_file():
                add(f, new / "audio" / "chapters" / english_name(f.name))
    full = old / "audio" / f"{slug}-completo.mp3"
    if full.is_file():
        add(full, new / "audio" / f"{slug}-full.mp3")

    left = sorted(p for p in old.rglob("*") if (p.is_file() or p.is_symlink()) and p not in claimed)
    targets = [dst for _, dst in moves]
    if len(set(targets)) != len(targets):
        raise ValueError("dois arquivos iriam para o mesmo destino")
    busy = [dst for dst in targets + [new / "book.json"] if dst.exists() or dst.is_symlink()]
    if busy:
        raise ValueError(f"já existe no destino: {busy[0]}")
    return moves, left


def remove_empty_dirs(folder: Path) -> None:
    for d in sorted((p for p in folder.rglob("*") if p.is_dir() and not p.is_symlink()), reverse=True):
        if not any(d.iterdir()):
            d.rmdir()
    if folder.is_dir() and not any(folder.iterdir()):
        folder.rmdir()


def migrate(old_root: Path, new_root: Path, apply: bool) -> int:
    if not old_root.is_dir():
        print(f"Pasta não encontrada: {old_root}", file=sys.stderr)
        return 1
    if os.path.realpath(old_root) == os.path.realpath(new_root):
        print("A pasta de origem e a de destino são a mesma.", file=sys.stderr)
        return 1
    failed = 0
    for old in sorted(p for p in old_root.iterdir() if p.is_dir() and not p.is_symlink()):
        if not SLUG.match(old.name) or not (old / "livro.json").is_file():
            continue
        new = new_root / old.name
        if (new / "book.json").is_file():
            print(f"{old.name}: já está no formato novo, nada a fazer.")
            continue
        try:
            moves, left = plan_book(old, new)
        except (OSError, ValueError) as exc:
            print(f"{old.name}: não dá para mover ({exc}).", file=sys.stderr)
            failed += 1
            continue
        print(f"{old.name}: {len(moves)} arquivo(s) para mover, mais book.json")
        for src, dst in moves:
            print(f"  {src.relative_to(old_root)} -> {dst.relative_to(new_root)}")
        print(f"  livro.json + capitulos.json -> {old.name}/book.json")
        for p in left:
            print(f"  fica em {p.relative_to(old_root)} (não faz parte do formato novo)")
        if not apply:
            continue
        meta = book_file(old)
        for src, dst in moves:
            dst.parent.mkdir(parents=True, exist_ok=True)
            os.rename(src, dst)  # same disk: instant; raises across disks instead of copying
        target = new / "book.json"
        new.mkdir(parents=True, exist_ok=True)
        tmp = target.with_suffix(".tmp")
        tmp.write_text(json.dumps(meta, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
        os.replace(tmp, target)
        if read_json(target) != meta:
            print(f"{old.name}: book.json não confere; livro.json e capitulos.json ficaram.", file=sys.stderr)
            failed += 1
            continue
        for name in ("livro.json", "capitulos.json"):
            (old / name).unlink(missing_ok=True)
        remove_empty_dirs(old)
        print(f"{old.name}: pronto.")
    if not apply:
        print("Nada foi mudado. Rode de novo com --apply para mover.")
    return 1 if failed else 0


def main() -> int:
    ap = argparse.ArgumentParser(description="Move os livros para o formato novo (spec 024).")
    ap.add_argument("origem", type=Path, help="pasta antiga com os livros (ex.: livros)")
    ap.add_argument("destino", type=Path, help="pasta nova (ex.: books)")
    ap.add_argument("--apply", action="store_true", help="move de verdade (sem isso, só mostra o plano)")
    args = ap.parse_args()
    return migrate(args.origem, args.destino, args.apply)


if __name__ == "__main__":
    sys.exit(main())
