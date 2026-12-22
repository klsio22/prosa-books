#!/usr/bin/env python3
"""Converte capítulos .txt em MP3 com o Kokoro, um por um.

Rode dentro da imagem Docker do projeto (tem o Kokoro):
  ./run.sh script texto_para_mp3_kokoro.py <pasta-com-txt> --saida <pasta-mp3>

Regras do texto: um parágrafo por linha, UTF-8. Capítulos em ordem alfabética
(capitulo01.txt, capitulo02.txt...). Capítulos que já têm MP3 são pulados.
"""
import argparse
import subprocess
import sys
import tempfile
import time
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
CONVERSOR = RAIZ / "scripts" / "wav_para_mp3.sh"
TAXA = 24000  # taxa de amostragem do Kokoro


def ler_paragrafos(caminho: Path) -> list[str]:
    linhas = caminho.read_text(encoding="utf-8").splitlines()
    return [linha.strip() for linha in linhas if linha.strip()]


def gerar_wav(pipe, paragrafos, voz, velocidade, pausa, destino: Path, ao_paragrafo=None) -> float:
    import numpy as np
    import soundfile as sf

    silencio = np.zeros(int(TAXA * pausa), dtype=np.float32)
    partes = []
    for n, paragrafo in enumerate(paragrafos, start=1):
        for _, _, audio in pipe(paragrafo, voice=voz, speed=velocidade):
            partes.append(np.asarray(audio, dtype=np.float32))
        partes.append(silencio)
        if ao_paragrafo:
            ao_paragrafo(n)
    todo = np.concatenate(partes)
    sf.write(str(destino), todo, TAXA)
    return len(todo) / TAXA


def para_mp3(wav: Path, mp3: Path, titulo, autor, livro, bitrate) -> None:
    parcial = mp3.with_name(mp3.stem + ".parcial.mp3")
    cmd = [str(CONVERSOR), str(wav), "-o", str(parcial), "-b", bitrate, "-f", "-t", titulo]
    if autor:
        cmd += ["-a", autor]
    if livro:
        cmd += ["-l", livro]
    subprocess.run(cmd, check=True)
    parcial.replace(mp3)


def formatar(segundos: float) -> str:
    h, resto = divmod(int(segundos), 3600)
    m, s = divmod(resto, 60)
    return f"{h}h{m:02d}min{s:02d}s"


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("entrada", type=Path, help="pasta com os .txt dos capítulos")
    ap.add_argument("--saida", type=Path, required=True, help="pasta dos MP3")
    ap.add_argument("--voz", default="pm_santa")
    ap.add_argument("--velocidade", type=float, default=1.0)
    ap.add_argument("--pausa", type=float, default=0.7, help="segundos de pausa entre parágrafos")
    ap.add_argument("--bitrate", default="64k")
    ap.add_argument("--autor", default="")
    ap.add_argument("--livro", default="")
    ap.add_argument(
        "--progresso",
        action="store_true",
        help="imprime '@progresso <capítulo> <total> <parágrafo> <parágrafos>' a cada parágrafo (usado pelo app)",
    )
    args = ap.parse_args()

    if not args.entrada.is_dir():
        print(f"Pasta não encontrada: {args.entrada}", file=sys.stderr)
        return 1
    capitulos = sorted(args.entrada.glob("*.txt"))
    if not capitulos:
        print(f"Nenhum .txt em: {args.entrada}", file=sys.stderr)
        return 1
    args.saida.mkdir(parents=True, exist_ok=True)

    from kokoro import KPipeline

    pipe = KPipeline(lang_code="p", repo_id="hexgrad/Kokoro-82M")
    inicio = time.time()
    feitos = 0
    audio_total = 0.0

    for i, txt in enumerate(capitulos, start=1):
        mp3 = args.saida / f"{txt.stem}.mp3"
        if mp3.exists():
            print(f"[{i}/{len(capitulos)}] pulando {txt.stem} (já existe)", flush=True)
            continue
        paragrafos = ler_paragrafos(txt)
        if not paragrafos:
            print(f"[{i}/{len(capitulos)}] {txt.stem} está vazio, pulando", file=sys.stderr, flush=True)
            continue
        t0 = time.time()
        print(f"[{i}/{len(capitulos)}] gerando {txt.stem} ({len(paragrafos)} parágrafos)...", flush=True)
        with tempfile.TemporaryDirectory(prefix="kokoro-") as tmp:
            wav = Path(tmp) / f"{txt.stem}.wav"
            aviso = None
            if args.progresso:
                def aviso(k, i=i, total=len(paragrafos)):
                    print(f"@progresso {i} {len(capitulos)} {k} {total}", flush=True)
            dur = gerar_wav(pipe, paragrafos, args.voz, args.velocidade, args.pausa, wav, aviso)
            para_mp3(wav, mp3, txt.stem, args.autor, args.livro, args.bitrate)
        feitos += 1
        audio_total += dur
        print(f"    pronto {mp3.name}: {formatar(dur)} de áudio em {formatar(time.time() - t0)}", flush=True)

    print(f"Fim. {feitos} capítulo(s) gerado(s), {formatar(audio_total)} de áudio, em {formatar(time.time() - inicio)}.", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
