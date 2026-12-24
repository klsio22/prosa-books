#!/usr/bin/env bash
# Starts the local audiobooks app with Docker Compose (spec 016).
# Usage: ./run.sh [start|stop|logs|status|models]   (default: start; models: only download the models)
#        ./run.sh generate <book> [options]   narrate a book in the container (scripts/generate_book.sh)
#        ./run.sh script <name> [args]        run one of scripts/ in the container
# Address: http://127.0.0.1:<AUDIOBOOKS_PORT>/  (only this computer can open it)

set -euo pipefail
root="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$root"

die() { echo "Error: $*" >&2; exit 1; }

command -v docker >/dev/null 2>&1 || die "Docker is not installed. See https://docs.docker.com/engine/install/"
docker compose version >/dev/null 2>&1 || die "Docker Compose v2 is not available ('docker compose')."
docker info >/dev/null 2>&1 || die "Cannot talk to Docker. Is the service running and is your user in the 'docker' group?"

# First run: create .env with a random database password, readable only by you.
if [ ! -f .env ]; then
  password="$(LC_ALL=C tr -dc 'A-Za-z0-9' </dev/urandom | head -c 32 || true)"
  [ "${#password}" -eq 32 ] || die "could not generate a password."
  umask 077
  sed -e "s/^POSTGRES_PASSWORD=.*/POSTGRES_PASSWORD=${password}/" \
      -e "s/^APP_UID=.*/APP_UID=$(id -u)/" \
      -e "s/^APP_GID=.*/APP_GID=$(id -g)/" .env.example > .env
  echo "Created .env (database password generated)."
fi

port="$(sed -n 's/^AUDIOBOOKS_PORT=\([0-9]\{1,5\}\)$/\1/p' .env | tail -n 1)"
port="${port:-8765}"
url="http://127.0.0.1:${port}/"

# Created here so the folder belongs to you, not to root.
mkdir -p books

env_value() { sed -n "s/^$1=\(.*\)$/\1/p" .env | tail -n 1; }

# Models (spec 020): Kokoro and the Whisper sizes in WHISPER_MODELS, downloaded once into the
# models volume at pinned revisions and checked by hash. Only this step may use the network;
# FETCH_NETWORK in .env picks the Docker network for it (default: bridge).
fetch_models() {
  local whisper network
  # Missing line: both sizes. An empty value (WHISPER_MODELS=) means no Whisper model.
  if grep -q '^WHISPER_MODELS=' .env; then whisper="$(env_value WHISPER_MODELS)"; else whisper="small,medium"; fi
  network="$(env_value FETCH_NETWORK)"
  docker volume create audiobooks_models >/dev/null
  docker run --rm --network "${network:-bridge}" -v audiobooks_models:/models \
    --cap-drop ALL --security-opt no-new-privileges:true \
    audiobooks-app:local python -m audiobooks.fetch_models --whisper "$whisper" \
    || die "could not get the models. Check the internet connection (FETCH_NETWORK in .env) and run ./run.sh again."
}

case "${1:-start}" in
  start)
    docker compose build
    fetch_models
    docker compose up -d
    printf "Waiting for the app"
    for _ in $(seq 1 90); do
      if curl -fsS "${url}api/health" >/dev/null 2>&1; then
        printf "\nReady: %s\n" "$url"
        exit 0
      fi
      printf "."
      sleep 2
    done
    printf "\n"
    die "the app did not answer in time. See: ./run.sh logs"
    ;;
  stop) docker compose down ;;
  logs) docker compose logs -f --tail=200 ;;
  status) docker compose ps ;;
  generate)
    shift
    [ "$#" -ge 1 ] || die "usage: ./run.sh generate <book> [options] (see scripts/generate_book.sh -h)"
    docker compose run --rm --no-deps worker scripts/generate_book.sh "$@"
    ;;
  script)
    shift
    [ "$#" -ge 1 ] || die "usage: ./run.sh script <name> [args]"
    name="$1"
    shift
    [[ "$name" =~ ^[a-z0-9_]+\.(py|sh)$ ]] || die "invalid script name '$name'."
    [ -f "scripts/$name" ] || die "scripts/$name does not exist."
    if [[ "$name" == *.py ]]; then
      docker compose run --rm --no-deps worker python -I "scripts/$name" "$@"
    else
      docker compose run --rm --no-deps worker "scripts/$name" "$@"
    fi
    ;;
  models) docker compose build && fetch_models ;;
  *) die "unknown command '$1'. Use: start, stop, logs, status, models, generate or script." ;;
esac
