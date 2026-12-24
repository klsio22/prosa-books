#!/usr/bin/env python3
"""Transforma o JSON do OCR (EasyOCR) em texto limpo: um parágrafo por linha.

Uso:
  python3 -I scripts/clean_ocr.py --json <pasta-json> --from 2 --to 12 \
      --raw <saida-bruto.txt> --output <capitulo.txt> --title "Capítulo um." --stop-marker 2

Passos: agrupa caixas em linhas, tira número de página e cabeçalhos, separa parágrafos
pela indentação da primeira linha, junta linhas e corrige erros típicos do OCR.
--start-marker N: ignora tudo até o marcador "— N —" (capítulo que começa no meio da página).
--stop-marker N: para ao achar o marcador "— N —" (início do próximo capítulo).
"""
import argparse
import json
import re
import statistics
import sys
from pathlib import Path

MARCADOR = re.compile(r"^[—–\-~]\s*(\d+)\s*[—–\-~]$")
SO_NUMERO = re.compile(r"^\d{1,3}$")
CABECALHO = re.compile(r"^(PRIMEIRA|SEGUNDA|TERCEIRA|QUARTA) PARTE$")
Y_RODAPE = 2100  # abaixo disso (200 dpi, A4) fica o número da página
RECUO_MIN = 40  # pixels (200 dpi) acima da margem para contar como início de parágrafo


def linhas_da_pagina(itens):
    itens = sorted(itens, key=lambda c: (c["y0"] + c["y1"]) / 2)
    if not itens:
        return []
    altura = statistics.median(c["y1"] - c["y0"] for c in itens)
    limite = altura * 0.6
    grupos, atual = [], []
    for c in itens:
        yc = (c["y0"] + c["y1"]) / 2
        if atual and abs(yc - atual[-1][0]) > limite:
            grupos.append(atual)
            atual = []
        atual.append((yc, c))
    if atual:
        grupos.append(atual)
    linhas = []
    for g in grupos:
        g.sort(key=lambda t: t[1]["x0"])
        texto = " ".join(c["texto"].strip() for _, c in g)
        texto = re.sub(r"\s+", " ", texto).strip()
        linhas.append({"x0": g[0][1]["x0"], "y": g[0][0], "texto": texto})
    return linhas


def corrigir(texto: str) -> str:
    texto = re.sub(r"(?<=[.!?] )0(?= [a-zà-ú])", "O", texto)  # "0" depois de ponto final vira "O"
    texto = re.sub(r"(?<![\w.,])0(?![\w.,%])", "o", texto)  # "0" sozinho vira "o"
    texto = re.sub(r"(?<=[a-zà-ú,]) OS (?=[a-zà-ú])", " os ", texto)
    texto = re.sub(r"(?<=[a-zà-ú,]) AS (?=[a-zà-ú])", " as ", texto)
    texto = re.sub(r"\bIh(e|es)\b", r"lh\1", texto)  # "Ihe" (i maiúsculo) vira "lhe"
    texto = re.sub(r"(?<=[a-zà-ú])I(?=[a-zà-ú])", "l", texto)  # i maiúsculo no meio da palavra
    texto = texto.replace("*", "")
    texto = re.sub(r"\s+([,.;:!?])", r"\1", texto)
    texto = re.sub(r"\s+", " ", texto).strip()
    return texto


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--json", type=Path, required=True)
    ap.add_argument("--from", dest="first", type=int, required=True)
    ap.add_argument("--to", dest="last", type=int, required=True)
    ap.add_argument("--raw", type=Path, required=True)
    ap.add_argument("--output", type=Path, required=True)
    ap.add_argument("--title", default="")
    ap.add_argument("--stop-marker", type=int, default=0, help="parar no marcador '— N —'")
    ap.add_argument("--start-marker", type=int, default=0, help="começar depois do marcador '— N —' (capítulo que começa no meio da página)")
    args = ap.parse_args()

    bruto, paragrafos, atual = [], [], []
    parar = False
    iniciou = not args.start_marker
    for n in range(args.first, args.last + 1):
        arq = args.json / f"p{n:03d}.json"
        if not arq.exists():
            print(f"Falta o OCR da página {n}: {arq}", file=sys.stderr)
            return 1
        linhas = linhas_da_pagina(json.loads(arq.read_text(encoding="utf-8")))
        bruto.append(f"=== página {n} ===")
        bruto += [l["texto"] for l in linhas]
        margem = statistics.quantiles([l["x0"] for l in linhas], n=10)[0] if len(linhas) >= 10 else min(l["x0"] for l in linhas)
        nota = False
        for l in linhas:
            t = l["texto"]
            num = None
            m = MARCADOR.match(t)
            if m:
                num = int(m.group(1))
            elif SO_NUMERO.match(t) and l["y"] < Y_RODAPE:
                # número solto no meio da página: o OCR perdeu os traços de "— N —"
                num = int(t)
            if num is not None:
                if not iniciou and num == args.start_marker:
                    iniciou = True
                elif iniciou and args.stop_marker and num == args.stop_marker:
                    parar = True
                    break
                continue
            if SO_NUMERO.match(t) or CABECALHO.match(t):
                continue
            if not iniciou:
                continue
            if t.startswith("*") or t.lower().startswith("nota:"):
                nota = True  # nota de rodapé: ignora até o fim da página
            if nota:
                continue
            if l["x0"] > margem + RECUO_MIN and atual:
                paragrafos.append(atual)
                atual = []
            atual.append(t)
        if parar:
            break
    if atual:
        paragrafos.append(atual)

    finais = []
    for p in paragrafos:
        texto = ""
        for linha in p:
            if texto.endswith("-") and linha[:1].islower():
                texto += linha  # mantém o hífen (palavra composta ou quebra)
            else:
                texto += (" " if texto else "") + linha
        finais.append(corrigir(texto))

    if args.title:
        finais.insert(0, args.title)
    args.raw.parent.mkdir(parents=True, exist_ok=True)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.raw.write_text("\n".join(bruto) + "\n", encoding="utf-8")
    args.output.write_text("\n".join(f for f in finais if f) + "\n", encoding="utf-8")
    palavras = sum(len(f.split()) for f in finais)
    print(f"{len(finais)} parágrafos, {palavras} palavras. Fim do capítulo encontrado: {parar}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
