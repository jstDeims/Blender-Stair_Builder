#!/bin/bash
# Runs the undo tests at the same time, one Blender window each.
# Usage: run_undo.sh <blender> <output dir> [section...]
B="$1"; R="$2"; shift 2
[ $# -eq 0 ] && set -- flat curved:TOP curved:FRONT bezier:TOP bezier:FRONT circular:TOP circular:FRONT chain arrows reset panel
for k in "$@"; do
  d="$R/${k/:/_}"; mkdir -p "$d"
  timeout 280 "$B" --factory-startup --enable-event-simulate -p 100 100 1200 900 \
    --python tests/sim_undo.py -- "$k" "$d" > "$d/blender.txt" 2>&1 < /dev/null &
done
wait
for k in "$@"; do
  d="$R/${k/:/_}"
  echo "== $k: $(grep -c '^ok' "$d/sim.log") ok"
  grep -vE "^ok" "$d/sim.log" | cut -c1-260 | head -40
done
