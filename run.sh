#!/usr/bin/env bash
# Starts the Prosa Books app (local audiobooks) with Docker Compose (spec 016).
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

# Same name as `name:` in docker-compose.yml. Until 2026-12-24 the project was called "audiobooks".
project="$(sed -n 's/^name: *//p' docker-compose.yml | head -n 1)"
[ -n "$project" ] || die "no project name in docker-compose.yml."
image="${project}-app:local"
old_project="audiobooks"

env_value() { sed -n "s/^$1=\(.*\)$/\1/p" .env | tail -n 1; }

# Models (spec 020): Kokoro and the Whisper sizes in WHISPER_MODELS, downloaded once into the
# models volume at pinned revisions and checked by hash. Only this step may use the network;
# FETCH_NETWORK in .env picks the Docker network for it (default: bridge).
fetch_models() {
  local whisper network
  # Missing line: both sizes. An empty value (WHISPER_MODELS=) means no Whisper model.
  if grep -q '^WHISPER_MODELS=' .env; then whisper="$(env_value WHISPER_MODELS)"; else whisper="small,medium"; fi
  network="$(env_value FETCH_NETWORK)"
  docker volume create --label "com.docker.compose.project=${project}" --label com.docker.compose.volume=models "${project}_models" >/dev/null
  docker run --rm --network "${network:-bridge}" -v "${project}_models:/models" \
    --cap-drop ALL --security-opt no-new-privileges:true \
    "$image" python -m audiobooks.fetch_models --whisper "$whisper" \
    || die "could not get the models. Check the internet connection (FETCH_NETWORK in .env) and run ./run.sh again."
}

# One time, when the old project still has data: moves the database and the models to the volumes of
# the new name (scripts/migrate_project_volumes.sh). The old volumes and the books folder stay as they are.
migrate_old_project() {
  scripts/migrate_project_volumes.sh --check "$old_project" "$project" || return 0
  echo "Moving the data of the old project '$old_project' to '$project' (once; the old volumes stay until you delete them)."
  if curl -fsS "${url}api/jobs" 2>/dev/null | grep -qE '"status":"(queued|running)"'; then
    die "a narration is in progress. Wait for it to finish (or cancel it) and run ./run.sh again."
  fi
  docker compose -p "$old_project" down
  scripts/migrate_project_volumes.sh "$old_project" "$project" "$image"
}

case "${1:-start}" in
  start)
    docker compose build
    migrate_old_project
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
  models) docker compose build && migrate_old_project && fetch_models ;;
  *) die "unknown command '$1'. Use: start, stop, logs, status, models, generate or script." ;;
esac
