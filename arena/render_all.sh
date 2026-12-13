#!/usr/bin/env bash
# Render THE ARENA episodes (3 in parallel); grand finals ("season_winners") render last. Usage: bash arena/render_all.sh <ids>
cd "$(dirname "$0")/.."
export KOKORO_DIR=$PWD/models
python3 -c "import skia, kokoro_onnx, soundfile, spellchecker" 2>/dev/null || pip install -q skia-python kokoro-onnx soundfile pyspellchecker
mkdir -p output/logs
first=(); last=()
for id in "$@"; do grep -q season_winners "arena/episodes/$id.json" && last+=("$id") || first+=("$id"); done
pids=()
for id in "${first[@]}"; do
  python3 -W ignore engine/arena.py "$id" > "output/logs/$id.log" 2>&1 & pids+=($!)
  if [ ${#pids[@]} -ge 3 ]; then wait "${pids[0]}"; pids=("${pids[@]:1}"); fi
done
wait
for id in "${last[@]}"; do python3 -W ignore engine/arena.py "$id" > "output/logs/$id.log" 2>&1; done
for id in "$@"; do tail -1 "output/logs/$id.log"; done
