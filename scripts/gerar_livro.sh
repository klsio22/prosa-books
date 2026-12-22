#!/usr/bin/env bash
# Gera o audiolivro: um MP3 por capítulo (Kokoro) e depois junta tudo em um MP3 só.
# Uso: scripts/gerar_livro.sh <nome-do-livro ou pasta> [-v voz] [-s velocidade] [-a autor] [-l livro] [-j]
# Retoma de onde parou: capítulos que já têm MP3 são pulados.

set -euo pipefail

uso() {
  cat <<'EOF'
Uso: gerar_livro.sh <nome-do-livro ou pasta> [opções]

Lê books/<nome>/text/*.txt e gera:
  books/<nome>/audio/chapters/<capítulo>.mp3
  books/<nome>/audio/<nome>-full.mp3

  -v VOZ         voz do Kokoro (padrão pm_santa)
  -s VELOCIDADE  velocidade (padrão 1.0)
  -a AUTOR       autor nos metadados
  -l LIVRO       título do livro nos metadados
  -j             só juntar os capítulos que já existem (não gera nada novo)
  -h             esta ajuda

Rode pelo Docker (a imagem tem o Kokoro e o ffmpeg), na raiz do projeto:
  ./run.sh generate o-idiota -a "Dostoiévski" -l "O Idiota"

Variáveis (já definidas na imagem):
  KOKORO_PYTHON  Python com o Kokoro instalado
  BOOKS_DIR      pasta com as pastas dos livros (padrão: books/ na raiz)
EOF
}

if [ "$#" -lt 1 ]; then
  uso
  exit 1
fi

alvo="$1"
shift

voz="pm_santa"
velocidade="1.0"
autor=""
livro=""
so_juntar=0

while getopts ":v:s:a:l:jh" opt; do
  case "$opt" in
    v) voz="$OPTARG" ;;
    s) velocidade="$OPTARG" ;;
    a) autor="$OPTARG" ;;
    l) livro="$OPTARG" ;;
    j) so_juntar=1 ;;
    h) uso; exit 0 ;;
    *) echo "Opção inválida: -$OPTARG" >&2; uso; exit 1 ;;
  esac
done

raiz="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"

if [ -d "$alvo" ]; then
  pasta_livro="$(cd "$alvo" && pwd)"
elif [ -d "${BOOKS_DIR:-$raiz/books}/$alvo" ]; then
  pasta_livro="${BOOKS_DIR:-$raiz/books}/$alvo"
else
  echo "Livro não encontrado: $alvo (procurei em ${BOOKS_DIR:-$raiz/books}/$alvo)" >&2
  exit 1
fi

nome="$(basename "$pasta_livro")"
# Layout do livro: api/audiobooks/storage.py (spec 024).
texto="$pasta_livro/text"
capitulos="$pasta_livro/audio/chapters"
completo="$pasta_livro/audio/$nome-full.mp3"
python_kokoro="${KOKORO_PYTHON:-}"

if [ ! -d "$texto" ]; then
  echo "Pasta de texto não existe: $texto" >&2
  exit 1
fi

if [ "$so_juntar" -ne 1 ]; then
  if [ -z "$python_kokoro" ] || [ ! -x "$python_kokoro" ]; then
    echo "Python do Kokoro não encontrado (KOKORO_PYTHON='$python_kokoro'). Rode pelo Docker: ./run.sh generate <livro>" >&2
    exit 1
  fi
  args=("$texto" --saida "$capitulos" --voz "$voz" --velocidade "$velocidade")
  [ -n "$autor" ] && args+=(--autor "$autor")
  [ -n "$livro" ] && args+=(--livro "$livro")
  "$python_kokoro" -I "$raiz/scripts/texto_para_mp3_kokoro.py" "${args[@]}"
fi

meta=()
[ -n "$autor" ] && meta+=(-a "$autor")
[ -n "$livro" ] && meta+=(-t "$livro" -l "$livro")
"$raiz/scripts/juntar_mp3.sh" "$capitulos" "$completo" -f ${meta[@]+"${meta[@]}"}
echo "Pronto: $completo"
