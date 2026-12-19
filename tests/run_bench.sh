#!/bin/bash
# Runs both benchmarks twice, one after the other, and nothing else meanwhile.
# Usage: run_bench.sh <blender> <output dir> [view]   ("view" skips the one without a window)
B="$1"; R="$2"; mkdir -p "$R"
for n in 1 2; do
  [ "$3" = view ] || "$B" --background --factory-startup --python-exit-code 1 --python tests/bench.py -- "$R/bench$n.json" > "$R/bench$n.txt" 2>&1 < /dev/null
  mkdir -p "$R/view$n"
  timeout 280 "$B" --factory-startup --enable-event-simulate -p 100 100 1200 900 --python tests/bench_view.py -- "$R/view$n" > "$R/view$n/blender.txt" 2>&1 < /dev/null
  [ -f "$R/view$n/view.json" ] || { echo "view $n failed"; tail -5 "$R/view$n/sim.log"; exit 1; }
done
