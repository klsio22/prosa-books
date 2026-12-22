# syntax=docker/dockerfile:1
# One image for the api and worker services (spec 016). Versions and digests checked on 2026-12-21
# (skill dependency-versions-and-cves); recorded in scripts/ENGINES.md.

ARG NODE_IMAGE=node:26.15.1-trixie-slim@sha256:a74d637856659a6f5bb7e8e815a0c9c0be1901711ae0d0279c1e8a53e8d0c27e
ARG PYTHON_IMAGE=python:3.12.16-slim-trixie@sha256:d348349087e79cfc52b4a3eda389c62ff9cee8f71f01cafb9e0f4e3e7eb70c14

# Stage 1: build the Angular page. Node never reaches the final image.
FROM ${NODE_IMAGE} AS web
ENV NG_CLI_ANALYTICS=false \
    NPM_CONFIG_UPDATE_NOTIFIER=false
WORKDIR /web
COPY web/package.json web/package-lock.json ./
RUN npm ci --no-audit --no-fund
COPY web/ ./
RUN npx ng build --configuration production

# Stage 2: Python runtime with the API, the scripts and the engines.
FROM ${PYTHON_IMAGE} AS app
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1 \
    PATH=/opt/venv/bin:$PATH \
    WEB_DIR=/app/web \
    BOOKS_DIR=/app/books \
    KOKORO_PYTHON=/opt/venv/bin/python \
    HF_HOME=/models/huggingface \
    HF_HUB_DISABLE_TELEMETRY=1 \
    DO_NOT_TRACK=1

# ffmpeg (MP3), poppler-utils (pdftotext, pdftoppm), tesseract with Portuguese data (scanned PDFs).
RUN apt-get update \
    && apt-get install -y --no-install-recommends ffmpeg poppler-utils tesseract-ocr tesseract-ocr-por \
    && rm -rf /var/lib/apt/lists/*

# Every Python package pinned with hashes; CPU only PyTorch from the official PyTorch index.
COPY requirements/image.txt /tmp/image.txt
RUN python -m venv /opt/venv \
    && pip install --require-hashes --extra-index-url https://download.pytorch.org/whl/cpu -r /tmp/image.txt \
    && rm /tmp/image.txt

RUN groupadd --gid 1000 app \
    && useradd --uid 1000 --gid 1000 --create-home --shell /usr/sbin/nologin app \
    && mkdir -p /app/books /models \
    && chown 1000:1000 /app/books /models

WORKDIR /app
COPY api/audiobooks/ /app/audiobooks/
COPY scripts/ /app/scripts/
COPY --from=web /web/dist/audiobooks/browser/ /app/web/

USER 1000:1000
EXPOSE 8000
HEALTHCHECK --interval=30s --timeout=5s --start-period=20s --retries=3 \
    CMD ["python", "-c", "import urllib.request; urllib.request.urlopen('http://localhost:8000/api/health', timeout=4)"]
CMD ["uvicorn", "audiobooks.main:build", "--factory", "--host", "0.0.0.0", "--port", "8000", "--no-server-header"]
