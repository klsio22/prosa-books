#!/usr/bin/env python3
"""Interface web local do projeto.

Uso:
  python3 -I scripts/interface.py [--porta 8765] [--abrir]

Sobe um servidor que atende SÓ este computador (127.0.0.1) e mostra uma página
para fazer o fluxo todo: escolher o livro, fazer o OCR de um capítulo, revisar o
texto olhando a página, gerar o áudio e ouvir. A página só dispara os scripts que já
existem em scripts/. Usa apenas a biblioteca padrão do Python.
"""
import argparse
import json
import os
import re
import shutil
import signal
import subprocess
import sys
import threading
import time
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

RAIZ = Path(__file__).resolve().parent.parent
LIVROS = Path(os.environ.get("INTERFACE_LIVROS", RAIZ / "livros")).resolve()
WEB = RAIZ / "src"
TMP = RAIZ / ".tmp" / "interface"

SLUG = re.compile(r"^[a-z0-9][a-z0-9-]{0,60}$")
NOME = re.compile(r"^[a-z0-9][a-z0-9-]{0,60}$")
ARQ_AUDIO = re.compile(r"^(capitulos/)?[A-Za-z0-9][A-Za-z0-9._-]{0,100}\.mp3$")
VOZES = {"pm_santa", "pm_alex", "pf_dora"}
MAX_CORPO = 6_000_000
ESTATICOS = {
    "/": ("index.html", "text/html; charset=utf-8"),
    "/index.html": ("index.html", "text/html; charset=utf-8"),
    "/style.css": ("style.css", "text/css; charset=utf-8"),
    "/app.js": ("app.js", "text/javascript; charset=utf-8"),
}
RUIDO = ("warn", "lstm", "weightnorm", "super().__init__")


class Erro(Exception):
    def __init__(self, status: int, msg: str):
        super().__init__(msg)
        self.status = status
        self.msg = msg


def limpar_texto_curto(s, maximo=100) -> str:
    s = re.sub(r"[\x00-\x1f\x7f]", " ", str(s or "")).strip()
    return s[:maximo]


def pasta_livro(slug: str) -> Path:
    if not isinstance(slug, str) or not SLUG.match(slug):
        raise Erro(400, "Nome de livro inválido.")
    pasta = (LIVROS / slug).resolve()
    if pasta.parent != LIVROS or not pasta.is_dir():
        raise Erro(404, "Livro não encontrado.")
    return pasta


def nome_valido(nome: str) -> str:
    if not isinstance(nome, str) or not NOME.match(nome):
        raise Erro(400, "Nome inválido. Use letras minúsculas, números e hífen (ex.: capitulo02).")
    return nome


def pdf_do_livro(pasta: Path) -> Path:
    candidato = pasta / f"{pasta.name}.pdf"
    if candidato.is_file():
        return candidato
    pdfs = sorted(pasta.glob("*.pdf"))
    if not pdfs:
        raise Erro(404, "Este livro não tem PDF na pasta.")
    return pdfs[0]


def paginas_do_pdf(pdf: Path) -> int:
    r = subprocess.run(["pdfinfo", str(pdf)], capture_output=True, text=True, timeout=30)
    m = re.search(r"^Pages:\s+(\d+)", r.stdout, re.M)
    return int(m.group(1)) if m else 0


def inteiro(valor, nome, minimo, maximo) -> int:
    try:
        n = int(valor)
    except (TypeError, ValueError):
        raise Erro(400, f"{nome} precisa ser um número inteiro.")
    if not minimo <= n <= maximo:
        raise Erro(400, f"{nome} fora do intervalo ({minimo} a {maximo}).")
    return n


# ---------------------------------------------------------------- tarefas longas
class Tarefa:
    """Uma tarefa pesada por vez, rodando em segundo plano no servidor."""

    def __init__(self):
        self.trava = threading.Lock()
        self.estado = {"estado": "ocioso", "titulo": "", "passo": "", "log": [], "inicio": 0, "fim": 0}
        self.proc = None
        self.cancelada = False

    def ver(self) -> dict:
        with self.trava:
            return dict(self.estado, log=list(self.estado["log"][-40:]))

    def iniciar(self, titulo: str, passos: list) -> None:
        with self.trava:
            if self.estado["estado"] == "rodando":
                raise Erro(409, "Já existe uma tarefa rodando. Espere terminar ou cancele.")
            self.cancelada = False
            self.estado = {"estado": "rodando", "titulo": titulo, "passo": "", "log": [], "inicio": time.time(), "fim": 0}
        threading.Thread(target=self._rodar, args=(passos,), daemon=True).start()

    def _log(self, linha: str) -> None:
        linha = linha.rstrip()
        if not linha or any(r in linha.lower() for r in RUIDO):
            return
        with self.trava:
            self.estado["log"].append(linha[:300])
            del self.estado["log"][:-200]

    def _rodar(self, passos: list) -> None:
        final = "concluido"
        for nome, argv in passos:
            with self.trava:
                self.estado["passo"] = nome
            self._log(f"== {nome}")
            try:
                self.proc = subprocess.Popen(
                    argv, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True,
                    start_new_session=True, cwd=str(RAIZ),
                )
                for linha in self.proc.stdout:
                    self._log(linha)
                codigo = self.proc.wait()
            except OSError as e:
                self._log(f"Erro ao iniciar: {e}")
                codigo = 1
            if self.cancelada:
                final = "cancelado"
                break
            if codigo != 0:
                self._log(f"O passo terminou com erro (código {codigo}).")
                final = "erro"
                break
        with self.trava:
            self.estado["estado"] = final
            self.estado["fim"] = time.time()
        self.proc = None

    def cancelar(self) -> None:
        proc = self.proc
        if proc and proc.poll() is None:
            self.cancelada = True
            try:
                os.killpg(proc.pid, signal.SIGTERM)
            except ProcessLookupError:
                pass


TAREFA = Tarefa()


# ---------------------------------------------------------------- números por extenso
UNID = ["zero", "um", "dois", "três", "quatro", "cinco", "seis", "sete", "oito", "nove", "dez", "onze", "doze",
        "treze", "catorze", "quinze", "dezesseis", "dezessete", "dezoito", "dezenove"]
DEZ = ["", "", "vinte", "trinta", "quarenta", "cinquenta", "sessenta", "setenta", "oitenta", "noventa"]


def por_extenso(n: int) -> str:
    if n < 20:
        return UNID[n]
    d, u = divmod(n, 10)
    return DEZ[d] + (f" e {UNID[u]}" if u else "")


# ---------------------------------------------------------------- API
def info_livros() -> list:
    saida = []
    if LIVROS.is_dir():
        for p in sorted(LIVROS.iterdir()):
            if p.is_dir() and SLUG.match(p.name):
                saida.append(p.name)
    return saida


def info_livro(slug: str) -> dict:
    pasta = pasta_livro(slug)
    pdf = next(iter([pasta / f"{slug}.pdf"] if (pasta / f"{slug}.pdf").is_file() else sorted(pasta.glob("*.pdf"))), None)
    textos = []
    for t in sorted((pasta / "texto").glob("*.txt")):
        conteudo = t.read_text(encoding="utf-8", errors="replace")
        textos.append({"nome": t.stem, "palavras": len(conteudo.split()), "modificado": int(t.stat().st_mtime)})
    audios = []
    pasta_audio = pasta / "audio"
    for a in sorted((pasta_audio / "capitulos").glob("*.mp3")) if (pasta_audio / "capitulos").is_dir() else []:
        if a.name.endswith(".parcial.mp3"):
            continue
        audios.append({"arquivo": f"capitulos/{a.name}", "nome": a.stem, "bytes": a.stat().st_size})
    for a in sorted(pasta_audio.glob("*-completo.mp3")) if pasta_audio.is_dir() else []:
        audios.append({"arquivo": a.name, "nome": a.stem, "bytes": a.stat().st_size, "completo": True})
    return {"slug": slug, "pdf": pdf.name if pdf else None, "paginas": paginas_do_pdf(pdf) if pdf else 0,
            "textos": textos, "audios": audios}


def ler_texto(slug: str, nome: str) -> dict:
    pasta = pasta_livro(slug)
    arq = pasta / "texto" / f"{nome_valido(nome)}.txt"
    if not arq.is_file():
        raise Erro(404, "Texto não encontrado.")
    return {"nome": nome, "conteudo": arq.read_text(encoding="utf-8", errors="replace")}


def salvar_texto(dados: dict) -> dict:
    pasta = pasta_livro(dados.get("livro"))
    nome = nome_valido(dados.get("nome"))
    conteudo = dados.get("conteudo")
    if not isinstance(conteudo, str) or len(conteudo) > 3_000_000:
        raise Erro(400, "Conteúdo inválido ou grande demais.")
    conteudo = conteudo.replace("\r\n", "\n").strip("\n") + "\n"
    destino = pasta / "texto" / f"{nome}.txt"
    destino.parent.mkdir(parents=True, exist_ok=True)
    if destino.exists():
        copia = TMP / pasta.name / "backup"
        copia.mkdir(parents=True, exist_ok=True)
        shutil.copy2(destino, copia / f"{nome}-{int(time.time())}.txt")
    parcial = destino.with_suffix(".txt.parcial")
    parcial.write_text(conteudo, encoding="utf-8")
    parcial.replace(destino)
    return {"ok": True, "palavras": len(conteudo.split())}


def pedir_ocr(dados: dict) -> dict:
    pasta = pasta_livro(dados.get("livro"))
    pdf = pdf_do_livro(pasta)
    total = paginas_do_pdf(pdf)
    nome = nome_valido(dados.get("nome"))
    primeira = inteiro(dados.get("primeira"), "Primeira página", 1, max(total, 1))
    ultima = inteiro(dados.get("ultima"), "Última página", primeira, max(total, 1))
    if ultima - primeira > 60:
        raise Erro(400, "Intervalo grande demais (máximo 61 páginas por vez).")
    destino = pasta / "texto" / f"{nome}.txt"
    if destino.exists() and not dados.get("sobrescrever"):
        raise Erro(409, f"O texto {nome}.txt já existe. Marque 'sobrescrever' se quiser refazer (o antigo fica de backup).")
    if destino.exists():
        copia = TMP / pasta.name / "backup"
        copia.mkdir(parents=True, exist_ok=True)
        shutil.copy2(destino, copia / f"{nome}-{int(time.time())}.txt")
    inicio = dados.get("inicio")
    fim = dados.get("fim")
    inicio = inteiro(inicio, "Marcador de início", 1, 999) if str(inicio or "").strip() else 0
    fim = inteiro(fim, "Marcador de fim", 1, 999) if str(fim or "").strip() else 0
    titulo = limpar_texto_curto(dados.get("titulo"))
    base = TMP / pasta.name
    imgs, jsons = base / "paginas", base / "json"
    py = sys.executable
    passos = [
        ("OCR das páginas (tesseract)", [py, "-I", str(RAIZ / "scripts/ocr_paginas_tesseract.py"), str(pdf),
                                         str(primeira), str(ultima), str(imgs), str(jsons)]),
        ("Limpeza do texto", [py, "-I", str(RAIZ / "scripts/limpar_ocr.py"), "--json", str(jsons), "--de", str(primeira),
                              "--ate", str(ultima), "--bruto", str(pasta / "ocr" / f"{nome}.bruto.txt"),
                              "--saida", str(destino), "--titulo", titulo]
         + (["--inicio", str(inicio)] if inicio else []) + (["--fim", str(fim)] if fim else [])),
    ]
    TAREFA.iniciar(f"OCR de {nome} (páginas {primeira} a {ultima})", passos)
    return {"ok": True}


def pedir_geracao(dados: dict) -> dict:
    pasta = pasta_livro(dados.get("livro"))
    voz = dados.get("voz", "pm_santa")
    if voz not in VOZES:
        raise Erro(400, "Voz inválida.")
    try:
        velocidade = float(dados.get("velocidade", 1.0))
    except (TypeError, ValueError):
        raise Erro(400, "Velocidade inválida.")
    if not 0.5 <= velocidade <= 1.5:
        raise Erro(400, "Velocidade fora do intervalo (0.5 a 1.5).")
    if not list((pasta / "texto").glob("*.txt")):
        raise Erro(400, "Este livro ainda não tem textos em texto/.")
    argv = [str(RAIZ / "scripts/gerar_livro.sh"), str(pasta), "-v", voz, "-s", str(velocidade)]
    autor, titulo = limpar_texto_curto(dados.get("autor")), limpar_texto_curto(dados.get("titulo"))
    if autor:
        argv += ["-a", autor]
    if titulo:
        argv += ["-l", titulo]
    TAREFA.iniciar(f"Gerar áudio de {pasta.name}", [("Gerar capítulos e juntar", argv)])
    return {"ok": True}


# ---------------------------------------------------------------- HTTP
class Handler(BaseHTTPRequestHandler):
    server_version = "AudiolivroLocal"
    protocol_version = "HTTP/1.1"

    def log_message(self, fmt, *args):  # silencioso
        pass

    # --- utilidades
    def _host_ok(self) -> bool:
        host = (self.headers.get("Host") or "").lower()
        porta = self.server.server_address[1]
        return host in (f"127.0.0.1:{porta}", f"localhost:{porta}")

    def _json(self, status: int, corpo) -> None:
        dados = json.dumps(corpo, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(dados)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(dados)

    def _enviar_arquivo(self, caminho: Path, tipo: str, cache="no-store") -> None:
        tamanho = caminho.stat().st_size
        inicio, fim, status = 0, tamanho - 1, 200
        faixa = self.headers.get("Range")
        if faixa:
            m = re.match(r"bytes=(\d*)-(\d*)$", faixa.strip())
            if m and (m.group(1) or m.group(2)):
                if m.group(1):
                    inicio = int(m.group(1))
                    fim = int(m.group(2)) if m.group(2) else tamanho - 1
                else:
                    inicio = max(0, tamanho - int(m.group(2)))
                fim = min(fim, tamanho - 1)
                if inicio > fim:
                    self.send_response(416)
                    self.send_header("Content-Range", f"bytes */{tamanho}")
                    self.send_header("Content-Length", "0")
                    self.end_headers()
                    return
                status = 206
        self.send_response(status)
        self.send_header("Content-Type", tipo)
        self.send_header("Accept-Ranges", "bytes")
        self.send_header("Cache-Control", cache)
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Content-Length", str(fim - inicio + 1))
        if status == 206:
            self.send_header("Content-Range", f"bytes {inicio}-{fim}/{tamanho}")
        self.end_headers()
        with open(caminho, "rb") as f:
            f.seek(inicio)
            restante = fim - inicio + 1
            while restante > 0:
                bloco = f.read(min(65536, restante))
                if not bloco:
                    break
                self.wfile.write(bloco)
                restante -= len(bloco)

    def _corpo_json(self) -> dict:
        if (self.headers.get("Content-Type") or "").split(";")[0].strip() != "application/json":
            raise Erro(415, "Use application/json.")
        if self.headers.get("X-Interface") != "1":
            raise Erro(403, "Pedido não autorizado.")
        tamanho = int(self.headers.get("Content-Length") or 0)
        if tamanho > MAX_CORPO:
            raise Erro(413, "Pedido grande demais.")
        try:
            dados = json.loads(self.rfile.read(tamanho) or b"{}")
        except json.JSONDecodeError:
            raise Erro(400, "JSON inválido.")
        if not isinstance(dados, dict):
            raise Erro(400, "JSON inválido.")
        return dados

    def _tratar(self, funcao) -> None:
        try:
            if not self._host_ok():
                raise Erro(403, "Host não permitido.")
            funcao()
        except Erro as e:
            self._json(e.status, {"erro": e.msg})
        except (BrokenPipeError, ConnectionResetError):
            pass
        except Exception as e:  # nunca mostrar detalhes internos
            print(f"Erro interno: {e!r}", file=sys.stderr)
            self._json(500, {"erro": "Erro interno do servidor."})

    # --- GET
    def do_GET(self):
        self._tratar(self._get)

    def _get(self):
        url = urlparse(self.path)
        q = {k: v[0] for k, v in parse_qs(url.query).items()}
        rota = url.path
        if rota in ESTATICOS:
            nome, tipo = ESTATICOS[rota]
            arq = WEB / nome
            if not arq.is_file():
                raise Erro(404, "Arquivo da interface não encontrado.")
            return self._enviar_arquivo(arq, tipo)
        if rota == "/api/livros":
            return self._json(200, {"livros": info_livros()})
        if rota == "/api/livro":
            return self._json(200, info_livro(q.get("livro", "")))
        if rota == "/api/texto":
            return self._json(200, ler_texto(q.get("livro", ""), q.get("nome", "")))
        if rota == "/api/tarefa":
            return self._json(200, TAREFA.ver())
        if rota == "/api/pagina":
            pasta = pasta_livro(q.get("livro", ""))
            pdf = pdf_do_livro(pasta)
            n = inteiro(q.get("pagina"), "Página", 1, max(paginas_do_pdf(pdf), 1))
            img = TMP / pasta.name / "previa" / f"p{n:03d}.png"
            if not img.exists():
                img.parent.mkdir(parents=True, exist_ok=True)
                subprocess.run(["pdftoppm", "-r", "110", "-f", str(n), "-l", str(n), "-png", "-singlefile",
                                str(pdf), str(img.with_suffix(""))], check=True, timeout=60)
            return self._enviar_arquivo(img, "image/png", cache="private, max-age=3600")
        if rota == "/api/audio":
            pasta = pasta_livro(q.get("livro", ""))
            arquivo = q.get("arquivo", "")
            if not ARQ_AUDIO.match(arquivo) or arquivo.endswith(".parcial.mp3"):
                raise Erro(400, "Arquivo inválido.")
            caminho = (pasta / "audio" / arquivo).resolve()
            if (pasta / "audio").resolve() not in caminho.parents or not caminho.is_file():
                raise Erro(404, "Áudio não encontrado.")
            return self._enviar_arquivo(caminho, "audio/mpeg")
        raise Erro(404, "Não encontrado.")

    # --- POST
    def do_POST(self):
        self._tratar(self._post)

    def _post(self):
        rota = urlparse(self.path).path
        dados = self._corpo_json()
        if rota == "/api/texto":
            return self._json(200, salvar_texto(dados))
        if rota == "/api/ocr":
            return self._json(200, pedir_ocr(dados))
        if rota == "/api/gerar":
            return self._json(200, pedir_geracao(dados))
        if rota == "/api/cancelar":
            TAREFA.cancelar()
            return self._json(200, {"ok": True})
        if rota == "/api/titulo-sugerido":
            n = inteiro(dados.get("numero"), "Número", 1, 99)
            return self._json(200, {"titulo": f"Capítulo {por_extenso(n)}."})
        raise Erro(404, "Não encontrado.")

    def do_PUT(self):
        self._json(405, {"erro": "Método não permitido."})

    do_DELETE = do_PUT


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--porta", type=int, default=8765)
    ap.add_argument("--abrir", action="store_true", help="abre o navegador")
    args = ap.parse_args()
    if not WEB.is_dir():
        print(f"Pasta src/ (front-end) não encontrada: {WEB}", file=sys.stderr)
        return 1
    servidor = ThreadingHTTPServer(("127.0.0.1", args.porta), Handler)  # só este computador
    url = f"http://127.0.0.1:{args.porta}/"
    print(f"Interface em {url}  (Ctrl+C para parar)", flush=True)
    if args.abrir:
        webbrowser.open(url)
    try:
        servidor.serve_forever()
    except KeyboardInterrupt:
        print("\nParando...")
        TAREFA.cancelar()
    return 0


if __name__ == "__main__":
    sys.exit(main())
