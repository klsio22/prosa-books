"""OCR de paginas de PDF com EasyOCR (portugues). Salva um JSON por pagina com linhas e posicao."""
import json
import subprocess
import sys
import time
from pathlib import Path

import easyocr

pdf, ini, fim, pasta_img, pasta_json = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), Path(sys.argv[4]), Path(sys.argv[5])
pasta_img.mkdir(parents=True, exist_ok=True)
pasta_json.mkdir(parents=True, exist_ok=True)
leitor = easyocr.Reader(["pt"], gpu=False, verbose=False)

for n in range(ini, fim + 1):
    saida = pasta_json / f"p{n:03d}.json"
    if saida.exists():
        print(f"pagina {n}: ja feita", flush=True)
        continue
    prefixo = pasta_img / f"p{n:03d}"
    subprocess.run(["pdftoppm", "-r", "200", "-f", str(n), "-l", str(n), "-png", "-singlefile", pdf, str(prefixo)], check=True)
    t0 = time.time()
    caixas = leitor.readtext(str(prefixo) + ".png", detail=1, paragraph=False)
    itens = [{"x0": float(min(p[0] for p in c[0])), "x1": float(max(p[0] for p in c[0])),
              "y0": float(min(p[1] for p in c[0])), "y1": float(max(p[1] for p in c[0])),
              "texto": c[1], "conf": float(c[2])} for c in caixas]
    saida.write_text(json.dumps(itens, ensure_ascii=False), encoding="utf-8")
    print(f"pagina {n}: {len(itens)} caixas em {time.time() - t0:.0f}s", flush=True)
