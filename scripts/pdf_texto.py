#!/usr/bin/env python3
"""Tira o texto de um capítulo de um PDF digital (com texto embutido, sem OCR).

Uso:
  python3 -I scripts/pdf_texto.py <livro.pdf> --de 20 --ate 36 \
      --saida livros/<livro>/texto/capitulo01.txt --titulo "Capítulo um."

Passos: roda `pdftotext -layout` nas páginas pedidas, tira cabeçalhos com letras
espaçadas ("O   I D I O T A", "C A P Í T U L O"), números de página e o número
romano do capítulo, separa parágrafos pelo recuo da primeira linha e junta as
linhas: um parágrafo por linha, UTF-8 (o formato que texto_para_mp3_kokoro.py lê).
Use só em PDF que já tem texto. PDF escaneado (só imagem) precisa de OCR
(ocr_paginas_tesseract.py e limpar_ocr.py).
"""
import argparse
import re
import shutil
import subprocess
import sys
from pathlib import Path

SO_NUMERO = re.compile(r"^\d{1,4}$")
ROMANO = re.compile(r"^[IVXLC]{1,8}$")
LETRAS_ESPACADAS = re.compile(r"^\S(\s+\S)+$")  # todos os pedaços com 1 caractere
RECUO = re.compile(r"^ {2,}\S")  # linha que começa com recuo = novo parágrafo
TITULO_CAPITULO = "CAPÍTULO"


def eh_cabecalho(linha: str) -> bool:
    """Cabeçalho ou título com letras espaçadas, número de página, romano sozinho."""
    s = linha.strip()
    if not s:
        return True
    if SO_NUMERO.match(s) or ROMANO.match(s):
        return True
    if LETRAS_ESPACADAS.match(s) and all(len(p) == 1 for p in s.split()):
        return True
    return False


def eh_titulo_de_capitulo(linha: str) -> bool:
    return "".join(linha.split()) == TITULO_CAPITULO


def extrair(pdf: Path, de: int, ate: int) -> str:
    cmd = ["pdftotext", "-layout", "-enc", "UTF-8", "-f", str(de), "-l", str(ate), str(pdf), "-"]
    res = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", check=False)
    if res.returncode != 0:
        raise SystemExit(f"pdftotext falhou ({res.returncode}): {res.stderr.strip()}")
    return res.stdout


def montar_paragrafos(texto: str) -> tuple[list[str], int]:
    """Devolve (parágrafos, quantos títulos de capítulo apareceram)."""
    paragrafos: list[str] = []
    atual: list[str] = []
    titulos = 0

    def fechar():
        if atual:
            paragrafos.append(juntar(atual))
            atual.clear()

    for pagina in texto.split("\f"):
        for linha in pagina.splitlines():
            if eh_titulo_de_capitulo(linha):
                titulos += 1
                fechar()
                continue
            if eh_cabecalho(linha):
                continue
            if RECUO.match(linha):
                fechar()
            atual.append(linha.strip())
    fechar()
    return paragrafos, titulos


def juntar(linhas: list[str]) -> str:
    """Junta linhas de um parágrafo. Palavra composta quebrada no hífen fica sem espaço."""
    texto = ""
    for linha in linhas:
        if not texto:
            texto = linha
        elif re.search(r"\w-$", texto):
            texto += linha
        else:
            texto += " " + linha
    return re.sub(r"\s{2,}", " ", texto).strip()


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("pdf", type=Path)
    ap.add_argument("--de", type=int, required=True, help="primeira página do PDF")
    ap.add_argument("--ate", type=int, required=True, help="última página do PDF")
    ap.add_argument("--saida", type=Path, required=True)
    ap.add_argument("--titulo", default="", help='primeira linha falada, por exemplo "Capítulo um."')
    ap.add_argument("--sobrescrever", action="store_true", help="substituir a saída se já existir")
    args = ap.parse_args()

    if shutil.which("pdftotext") is None:
        print("pdftotext não encontrado (pacote poppler-utils).", file=sys.stderr)
        return 1
    if not args.pdf.is_file():
        print(f"PDF não encontrado: {args.pdf}", file=sys.stderr)
        return 1
    if args.de < 1 or args.ate < args.de:
        print("Faixa de páginas inválida.", file=sys.stderr)
        return 1
    if args.saida.exists() and not args.sobrescrever:
        print(f"Já existe: {args.saida} (use --sobrescrever)", file=sys.stderr)
        return 1

    texto = extrair(args.pdf, args.de, args.ate)
    if len(texto.strip()) < 50:
        print("Quase nenhum texto nessas páginas: o PDF pode ser escaneado (use OCR).", file=sys.stderr)
        return 1

    paragrafos, titulos = montar_paragrafos(texto)
    if titulos > 1:
        print(f"Aviso: {titulos} títulos de capítulo na faixa; confira se ela pega só um capítulo.",
              file=sys.stderr)
    if args.titulo:
        paragrafos.insert(0, args.titulo.strip())

    args.saida.parent.mkdir(parents=True, exist_ok=True)
    args.saida.write_text("\n".join(paragrafos) + "\n", encoding="utf-8")
    palavras = sum(len(p.split()) for p in paragrafos)
    print(f"OK: {args.saida} ({len(paragrafos)} parágrafos, {palavras} palavras)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
