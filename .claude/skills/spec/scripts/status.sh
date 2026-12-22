#!/usr/bin/env bash
# Shows each project spec status and open items (global SessionStart hook).
# Reads specs/NNN-*/spec.md: the "Status:" line and every unchecked "- [ ]".
# Projects without specs/ (simple projects): prints nothing.
set -u
dir="${CLAUDE_PROJECT_DIR:-$PWD}/specs"
[ -d "$dir" ] || exit 0
shopt -s nullglob
files=("$dir"/[0-9][0-9][0-9]-*/spec.md)
[ ${#files[@]} -eq 0 ] && [ ! -f "$dir/HANDOFF.md" ] && exit 0

# Handoff: shows the "Agora" section (where it stopped, next step).
if [ -f "$dir/HANDOFF.md" ]; then
  echo "Handoff (specs/HANDOFF.md): read the whole file before continuing; record every finished or interrupted task in it (skill handoff). Reply to the user in pt-BR."
  grep -m1 '^Atualizado' "$dir/HANDOFF.md"
  awk '/^## Agora/{on=1;next} /^## /{on=0} on && NF' "$dir/HANDOFF.md" | head -8 | cut -c1-220
  echo
fi
[ ${#files[@]} -eq 0 ] && exit 0

echo "Project specs (specs/). When a spec step ends or changes, update its Status: line and the table in specs/README.md (skill spec)."
for f in "${files[@]}"; do
  name="$(basename "$(dirname "$f")")"
  status="$(grep -m1 '^Status:' "$f" | sed 's/^Status: *//')"
  case "$status" in OK*) echo; echo "- $name: $status"; continue;; esac
  echo
  echo "- $name: ${status:-no Status}"
  grep -E '^[[:space:]]*- \[ \]' "$f" | head -8 | sed -E 's/^[[:space:]]*- \[ \] */    open: /' | cut -c1-220
  n="$(grep -cE '^[[:space:]]*- \[ \]' "$f")"
  [ "$n" -gt 8 ] && echo "    (+$((n - 8)) more open items in specs/$name/spec.md)"
done
exit 0
