---
name: docker-best-practices
description: >
  Docker and Docker Compose rules for this project (spec 016): multi stage
  Dockerfile, slim base images pinned by version and digest, non root user, ports
  only on 127.0.0.1, volumes for books, database and models, secrets out of the
  image, health checks, image scanning with Trivy, CPU default and NVIDIA
  override. Use whenever creating, changing, reviewing or debugging a Dockerfile,
  docker-compose file, .dockerignore, run.sh or anything about containers, and
  when the owner says "Docker", "container", "imagem", "compose", "volume".
---

# Docker best practices (this project)

Talk to the owner in Brazilian Portuguese; files and comments in English (see `AGENTS.md`).
Official references: Dockerfile best practices https://docs.docker.com/build/building/best-practices/ · Compose file reference https://docs.docker.com/reference/compose-file/ · Docker security https://docs.docker.com/engine/security/

## 1. Images
- Base images only from Docker Official Images or verified publishers (`python`, `node`, `postgres`).
- Choose the version with skill `dependency-versions-and-cves` (latest patch of a supported line, no known high or critical issue without a fix), then pin it by tag **and** digest: `FROM python:3.12.x-slim-bookworm@sha256:...`. Record the tag, digest and date in `scripts/ENGINES.md`.
- Slim variants; install system packages with `apt-get install --no-install-recommends` and clean the apt lists in the same layer.
- Multi stage: `web` (Node, builds Angular) and `app` (Python runtime). Build tools never reach the final image.
- Order layers so dependencies are cached: copy lock files, install, then copy the source.
- Python: `PYTHONDONTWRITEBYTECODE=1`, `PYTHONUNBUFFERED=1`, `pip install --no-cache-dir` from pinned files; CPU PyTorch wheel by default.
- Final image runs as a non root user with UID 1000 (`USER 1000:1000`), so files written to the `books/` bind mount belong to the owner.
- `HEALTHCHECK` (or a compose `healthcheck`) for `api` and `db`.
- `.dockerignore` keeps out `books/`, `livros/`, `.tmp/`, `.env`, `.git/`, `node_modules/`, `__pycache__/`, audio and PDF files. Copyrighted material must never enter an image.

## 2. Compose
- Published ports only on localhost: `"127.0.0.1:8765:8000"`. Never a bare `"8765:8000"` (that opens the port to the whole network).
- Only `api` publishes a port; `db` and `worker` stay on an internal network.
- Volumes: `./books` bind mount; named volumes `db-data` and `models`. The `scripts/` bind mount only in a development override file.
- Secrets from `.env` (git ignored; `.env.example` committed with placeholders). Never put a password in the compose file, the Dockerfile or a build argument.
- `restart: unless-stopped` for `api`, `worker` and `db`; `depends_on` with `condition: service_healthy` for the database.
- No `privileged`, no Docker socket mounted, no `network_mode: host`. Drop capabilities where possible (`cap_drop: [ALL]` for `api`, then add back only what fails).
- GPU only in `docker-compose.nvidia.yml` (override); CPU is the default.
- Resource limits only if the owner asks: Kokoro should use all CPU cores.

## 3. Scanning and checks
- After every image build that goes into a PR, scan it with Trivy run as a container (nothing to install):
  `docker run --rm -v /var/run/docker.sock:/var/run/docker.sock aquasec/trivy:<pinned> image --severity HIGH,CRITICAL --ignore-unfixed <image>`
  Pin the Trivy image too. Report the result to the owner; a HIGH or CRITICAL issue with a fix available blocks the PR until the base image or package is updated.
- Check that the port is not reachable from the network: `ss -tlnp | grep 8765` shows `127.0.0.1`, not `0.0.0.0`.
- Check the user: `docker compose exec api id` shows UID 1000.
- Check that no book file is in the image: `docker run --rm <image> find / -name "*.pdf" -o -name "*.mp3" 2>/dev/null` finds nothing of ours.

## 4. Disk
The Docker root is on the system disk. After rebuilding, show the owner `docker system df` and offer `docker image prune` (only with the owner's ok).
