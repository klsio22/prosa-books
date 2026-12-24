#!/usr/bin/env bash
# Copia os volumes do Docker de um projeto antigo para o projeto com o nome novo.
#
# Uso:
#   scripts/migrate_project_volumes.sh --check <projeto-antigo> <projeto-novo>
#       sai com 0 se ainda há volume para copiar, com 1 se não há nada a fazer
#   scripts/migrate_project_volumes.sh <projeto-antigo> <projeto-novo> <imagem>
#       copia db-data e models (a imagem só precisa ter o programa cp)
#
# Os volumes antigos nunca são alterados nem apagados. Um volume novo que já existe nunca é
# sobrescrito. Se uma cópia falhar, o volume novo incompleto é removido e a próxima execução tenta de novo.
# Pare os containers do projeto antigo antes (o banco não pode estar em uso).
set -euo pipefail

KINDS=(db-data models)

die() { echo "Erro: $*" >&2; exit 1; }
exists() { docker volume inspect "$1" >/dev/null 2>&1; }

pending() { # <old> <new>
  local kind
  for kind in "${KINDS[@]}"; do
    if exists "$1_$kind" && ! exists "$2_$kind"; then return 0; fi
  done
  return 1
}

if [ "${1:-}" = "--check" ]; then
  [ "$#" -eq 3 ] || die "uso: $0 --check <projeto-antigo> <projeto-novo>"
  pending "$2" "$3"
  exit $?
fi

[ "$#" -eq 3 ] || die "uso: $0 <projeto-antigo> <projeto-novo> <imagem>"
old="$1"; new="$2"; image="$3"
[[ "$old" =~ ^[a-z0-9][a-z0-9_-]*$ && "$new" =~ ^[a-z0-9][a-z0-9_-]*$ ]] || die "nome de projeto inválido."
[ "$old" != "$new" ] || die "os dois nomes são iguais."
[ -z "$(docker ps -q --filter "label=com.docker.compose.project=$old")" ] \
  || die "o projeto '$old' ainda está rodando. Pare-o antes (docker compose -p $old down)."

count() { # <volume>: number of entries inside it
  docker run --rm --user 0:0 --network none --entrypoint sh -v "$1":/v:ro "$image" -c 'cd /v && find . | wc -l'
}

# Root, but only inside this throwaway container and only to keep the owners of the files (the image
# itself runs as user 1000, which cannot write to a new volume nor give files to the database user).
copy() { # <from volume> <to volume>
  docker run --rm --user 0:0 --network none --cap-drop ALL --cap-add CHOWN --cap-add DAC_OVERRIDE \
    --cap-add FOWNER --entrypoint cp -v "$1":/from:ro -v "$2":/to "$image" -a /from/. /to/
}

for kind in "${KINDS[@]}"; do
  from="${old}_${kind}"; to="${new}_${kind}"
  exists "$from" || continue
  if exists "$to"; then echo "Já existe $to: não mexi."; continue; fi
  echo "Copiando $from para $to..."
  # The labels make Docker Compose treat the volume as its own (no warning at the next start).
  docker volume create --label "com.docker.compose.project=$new" --label "com.docker.compose.volume=$kind" "$to" >/dev/null
  if ! copy "$from" "$to" || [ "$(count "$from")" != "$(count "$to")" ]; then
    docker volume rm "$to" >/dev/null 2>&1 || true
    die "a cópia de $from falhou. Nada foi apagado; rode de novo."
  fi
  echo "Pronto: $to ($(count "$to") itens, igual ao original)."
done
