#!/usr/bin/env bash
# Gera o audiolivro: um MP3 por capítulo (Kokoro) e depois junta tudo em um MP3 só.
# Uso: scripts/gerar_livro.sh <nome-do-livro ou pasta> [-v voz] [-s velocidade] [-a autor] [-l livro] [-j]
# Retoma de onde parou: capítulos que já têm MP3 são pulados.

set -euo pipefail

uso() {
  cat <<'EOF'
Uso: gerar_livro.sh <nome-do-livro ou pasta> [opções]

Lê livros/<nome>/texto/*.txt e gera:
  livros/<nome>/audio/capitulos/<capitulo>.mp3
  livros/<nome>/audio/<nome>-completo.mp3

  -v VOZ         voz do Kokoro (padrão pm_santa)
  -s VELOCIDADE  velocidade (padrão 1.0)
  -a AUTOR       autor nos metadados
  -l LIVRO       título do livro nos metadados
  -j             só juntar os capítulos que já existem (não gera nada novo)
  -h             esta ajuda

Para rodar em segundo plano e acompanhar:
  mkdir -p .tmp/logs
  nohup scripts/gerar_livro.sh o-idiota -a "Dostoiévski" -l "O Idiota" > .tmp/logs/o-idiota.log 2>&1 &
  tail -f .tmp/logs/o-idiota.log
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
elif [ -d "$raiz/livros/$alvo" ]; then
  pasta_livro="$raiz/livros/$alvo"
else
  echo "Livro não encontrado: $alvo (procurei em livros/$alvo)" >&2
  exit 1
fi

nome="$(basename "$pasta_livro")"
texto="$pasta_livro/texto"
capitulos="$pasta_livro/audio/capitulos"
completo="$pasta_livro/audio/$nome-completo.mp3"
python_kokoro="$raiz/.tmp/venv-kokoro/bin/python"

if [ ! -d "$texto" ]; then
  echo "Pasta de texto não existe: $texto" >&2
  exit 1
fi

if [ "$so_juntar" -ne 1 ]; then
  if [ ! -x "$python_kokoro" ]; then
    echo "Ambiente do Kokoro não encontrado: $python_kokoro" >&2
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
