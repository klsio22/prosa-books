#!/usr/bin/env bash
# Opens the local web interface of the project.
# Usage: ./run.sh [port]     (default port 8765)
# Address: http://127.0.0.1:<port>/  (only this computer can open it)

set -euo pipefail
root="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
port="${1:-8765}"

missing=0
for tool in ffmpeg pdftoppm tesseract; do
  if ! command -v "$tool" >/dev/null 2>&1; then
    echo "Warning: '$tool' not found. See scripts/ENGINES.md." >&2
    missing=1
  fi
done
tesseract_langs=""
command -v tesseract >/dev/null 2>&1 && tesseract_langs="$(tesseract --list-langs 2>/dev/null || true)"
if command -v tesseract >/dev/null 2>&1 && ! grep -qx "por" <<<"$tesseract_langs"; then
  echo "Warning: tesseract has no Portuguese data. Install: sudo apt install tesseract-ocr-por" >&2
  missing=1
fi
if [ ! -x "$root/.tmp/venv-kokoro/bin/python" ]; then
  echo "Warning: Kokoro environment not found (.tmp/venv-kokoro). See scripts/ENGINES.md." >&2
  missing=1
fi
[ "$missing" -eq 1 ] && echo "The page opens anyway, but the steps that need the missing tools will fail." >&2

exec python3 -I "$root/scripts/interface.py" --porta "$port" --abrir
