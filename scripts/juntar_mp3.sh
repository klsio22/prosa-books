#!/usr/bin/env bash
# Junta todos os MP3 de uma pasta, em ordem alfabética, em um único MP3 (sem recodificar).
# Uso: scripts/juntar_mp3.sh <pasta-com-mp3> <saida.mp3> [-t titulo] [-a autor] [-l album] [-f]

set -euo pipefail

uso() {
  cat <<'EOF'
Uso: juntar_mp3.sh <pasta-com-mp3> <saida.mp3> [opções]

  -t TITULO  título nos metadados
  -a AUTOR   autor nos metadados
  -l ALBUM   álbum (nome do livro) nos metadados
  -f         sobrescrever a saída se já existir
  -h         esta ajuda

Os MP3 são juntados em ordem alfabética (capitulo01.mp3, capitulo02.mp3...).
Arquivos .parcial.mp3 são ignorados.
EOF
}

if [ "$#" -lt 2 ]; then
  uso
  exit 1
fi

pasta="$1"
saida="$2"
shift 2

titulo=""
autor=""
album=""
forcar=0

while getopts ":t:a:l:fh" opt; do
  case "$opt" in
    t) titulo="$OPTARG" ;;
    a) autor="$OPTARG" ;;
    l) album="$OPTARG" ;;
    f) forcar=1 ;;
    h) uso; exit 0 ;;
    *) echo "Opção inválida: -$OPTARG" >&2; uso; exit 1 ;;
  esac
done

if ! command -v ffmpeg >/dev/null 2>&1; then
  echo "ffmpeg não encontrado." >&2
  exit 1
fi

if [ ! -d "$pasta" ]; then
  echo "Pasta não encontrada: $pasta" >&2
  exit 1
fi

case "$saida" in
  *.mp3) ;;
  *) echo "A saída precisa terminar em .mp3: $saida" >&2; exit 1 ;;
esac

if [ -e "$saida" ] && [ "$forcar" -ne 1 ]; then
  echo "Já existe: $saida (use -f para sobrescrever)" >&2
  exit 1
fi

pasta_abs="$(cd "$pasta" && pwd)"
tmp="$(mktemp -d)"
trap 'rm -rf "$tmp"' EXIT

lista="$tmp/lista.txt"
: > "$lista"
total=0
while IFS= read -r -d '' arquivo; do
  nome="$(basename "$arquivo")"
  case "$nome" in
    *.parcial.mp3) continue ;;
  esac
  escapado="${arquivo//\'/\'\\\'\'}"
  printf "file '%s'\n" "$escapado" >> "$lista"
  total=$((total + 1))
done < <(find "$pasta_abs" -maxdepth 1 -type f -name '*.mp3' -print0 | sort -z)

if [ "$total" -eq 0 ]; then
  echo "Nenhum .mp3 em: $pasta" >&2
  exit 1
fi

meta=()
[ -n "$titulo" ] && meta+=(-metadata "title=$titulo")
[ -n "$autor" ] && meta+=(-metadata "artist=$autor")
[ -n "$album" ] && meta+=(-metadata "album=$album")

mkdir -p "$(dirname "$saida")"
parcial="${saida%.mp3}.parcial.mp3"
ffmpeg -nostdin -loglevel error -y -f concat -safe 0 -i "$lista" -c copy -map_metadata -1 ${meta[@]+"${meta[@]}"} "$parcial"
mv -f "$parcial" "$saida"
echo "OK: $saida ($total arquivo(s) juntados)"
