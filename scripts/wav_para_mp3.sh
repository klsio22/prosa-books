#!/usr/bin/env bash
# Converte WAV em MP3 (voz, mono) para ouvir no celular.
# Uso: scripts/wav_para_mp3.sh <arquivo.wav ou pasta> [-o saida] [-b 64k] [-t titulo] [-a autor] [-l album] [-f]

set -euo pipefail

uso() {
  cat <<'EOF'
Uso: wav_para_mp3.sh <arquivo.wav ou pasta> [opções]

Opções:
  -o SAIDA   arquivo .mp3 (para um WAV) ou pasta de saída (para uma pasta)
  -b KBPS    qualidade, padrão 64k (ex.: 96k, 128k)
  -t TITULO  título nos metadados
  -a AUTOR   autor nos metadados
  -l ALBUM   álbum (nome do livro) nos metadados
  -f         sobrescrever MP3 que já existe
  -h         esta ajuda

Sem -o, o MP3 fica ao lado do WAV, com o mesmo nome.
EOF
}

entrada=""
saida=""
bitrate="64k"
titulo=""
autor=""
album=""
forcar=0

if [ "$#" -eq 0 ]; then
  uso
  exit 1
fi

entrada="$1"
shift

while getopts ":o:b:t:a:l:fh" opt; do
  case "$opt" in
    o) saida="$OPTARG" ;;
    b) bitrate="$OPTARG" ;;
    t) titulo="$OPTARG" ;;
    a) autor="$OPTARG" ;;
    l) album="$OPTARG" ;;
    f) forcar=1 ;;
    h) uso; exit 0 ;;
    *) echo "Opção inválida: -$OPTARG" >&2; uso; exit 1 ;;
  esac
done

if ! command -v ffmpeg >/dev/null 2>&1; then
  echo "ffmpeg não encontrado. Instale o ffmpeg." >&2
  exit 1
fi

if ! [[ "$bitrate" =~ ^[0-9]+k$ ]]; then
  echo "Qualidade inválida: $bitrate (use por exemplo 64k)." >&2
  exit 1
fi

converter() {
  local wav="$1" mp3="$2"
  if [ -e "$mp3" ] && [ "$forcar" -ne 1 ]; then
    echo "Já existe, pulando: $mp3 (use -f para sobrescrever)"
    return 0
  fi
  mkdir -p "$(dirname "$mp3")"
  local meta=()
  [ -n "$titulo" ] && meta+=(-metadata "title=$titulo")
  [ -n "$autor" ] && meta+=(-metadata "artist=$autor")
  [ -n "$album" ] && meta+=(-metadata "album=$album")
  ffmpeg -nostdin -loglevel error -y -i "$wav" -vn -ac 1 -codec:a libmp3lame -b:a "$bitrate" ${meta[@]+"${meta[@]}"} "$mp3"
  echo "OK: $mp3"
}

if [ -f "$entrada" ]; then
  case "$entrada" in
    *.wav|*.WAV) ;;
    *) echo "O arquivo precisa ser .wav: $entrada" >&2; exit 1 ;;
  esac
  destino="${saida:-${entrada%.*}.mp3}"
  converter "$entrada" "$destino"
elif [ -d "$entrada" ]; then
  pasta_saida="${saida:-$entrada}"
  encontrou=0
  for wav in "$entrada"/*.wav "$entrada"/*.WAV; do
    [ -e "$wav" ] || continue
    encontrou=1
    nome="$(basename "${wav%.*}")"
    converter "$wav" "$pasta_saida/$nome.mp3"
  done
  if [ "$encontrou" -eq 0 ]; then
    echo "Nenhum .wav em: $entrada" >&2
    exit 1
  fi
else
  echo "Não encontrei: $entrada" >&2
  exit 1
fi
