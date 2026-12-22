#!/usr/bin/env python3
"""OCR de páginas de PDF com tesseract (português). Mesmo formato de saída do ocr_paginas.py.

Uso:
  python3 -I scripts/ocr_paginas_tesseract.py <livro.pdf> <primeira> <ultima> <pasta-imagens> <pasta-json>

Requer: tesseract e tesseract-ocr-por (sudo apt install tesseract-ocr tesseract-ocr-por) e pdftoppm.
Salva um JSON por página com uma caixa por linha de texto e a posição dela.
"""
import csv
import io
import json
import os
import subprocess
import sys
import time
from pathlib import Path


def ocr_pagina(imagem: Path) -> list[dict]:
    env = dict(os.environ, OMP_THREAD_LIMIT="2")  # não disputa todos os núcleos com outros trabalhos
    r = subprocess.run(
        ["tesseract", str(imagem), "stdout", "-l", "por", "--psm", "4", "tsv"],
        check=True, capture_output=True, text=True, env=env,
    )
    linhas: dict[tuple, list[dict]] = {}
    for row in csv.DictReader(io.StringIO(r.stdout), delimiter="\t", quoting=csv.QUOTE_NONE):
        if row["level"] != "5" or not (row["text"] or "").strip():
            continue
        chave = (row["block_num"], row["par_num"], row["line_num"])
        linhas.setdefault(chave, []).append(row)
    itens = []
    for palavras in linhas.values():
        palavras.sort(key=lambda w: int(w["left"]))
        itens.append({
            "x0": float(min(int(w["left"]) for w in palavras)),
            "x1": float(max(int(w["left"]) + int(w["width"]) for w in palavras)),
            "y0": float(min(int(w["top"]) for w in palavras)),
            "y1": float(max(int(w["top"]) + int(w["height"]) for w in palavras)),
            "texto": " ".join(w["text"].strip() for w in palavras),
            "conf": max(0.0, sum(float(w["conf"]) for w in palavras) / len(palavras)) / 100,
        })
    return itens


def main() -> int:
    if len(sys.argv) != 6:
        print(__doc__, file=sys.stderr)
        return 1
    pdf, ini, fim = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
    pasta_img, pasta_json = Path(sys.argv[4]), Path(sys.argv[5])
    pasta_img.mkdir(parents=True, exist_ok=True)
    pasta_json.mkdir(parents=True, exist_ok=True)
    for n in range(ini, fim + 1):
        saida = pasta_json / f"p{n:03d}.json"
        if saida.exists():
            print(f"página {n}: já feita", flush=True)
            continue
        prefixo = pasta_img / f"p{n:03d}"
        if not prefixo.with_suffix(".png").exists():
            subprocess.run(["pdftoppm", "-r", "200", "-f", str(n), "-l", str(n), "-png", "-singlefile", pdf, str(prefixo)], check=True)
        t0 = time.time()
        itens = ocr_pagina(prefixo.with_suffix(".png"))
        saida.write_text(json.dumps(itens, ensure_ascii=False), encoding="utf-8")
        print(f"página {n}: {len(itens)} linhas em {time.time() - t0:.0f}s", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
