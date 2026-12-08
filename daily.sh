#!/usr/bin/env bash
# HEARTFLIX TALES daily run: setup (idempotent) -> render given story ids in parallel -> QC -> stage for upload.
# Usage: bash daily.sh 08_x 09_y 10_z ...
set -u
cd "$(dirname "$0")"
ROOT=$(pwd)

# --- setup (skips what is already there) ---
python3 -c "import skia" 2>/dev/null || { apt-get install -y -qq libegl1 >/dev/null 2>&1; }
python3 -c "import skia, kokoro_onnx, soundfile, spellchecker" 2>/dev/null || \
  pip install -q skia-python kokoro-onnx soundfile pyspellchecker
[ -f /usr/share/fonts/opentype/inter/InterDisplay-Black.otf ] || apt-get install -y -qq fonts-inter >/dev/null 2>&1
command -v ffmpeg >/dev/null || apt-get install -y -qq ffmpeg >/dev/null 2>&1
mkdir -p models output/logs
R=https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0
[ -s models/kokoro.onnx ] || curl -sfL -o models/kokoro.onnx $R/kokoro-v1.0.onnx
[ -s models/voices.bin ] || curl -sfL -o models/voices.bin $R/voices-v1.0.bin
export KOKORO_DIR=$ROOT/models

# --- render, 3 at a time ---
pids=()
for id in "$@"; do
  python3 -W ignore engine/produce.py "$id" > "output/logs/$id.log" 2>&1 &
  pids+=($!)
  if [ ${#pids[@]} -ge 3 ]; then wait "${pids[0]}"; pids=("${pids[@]:1}"); fi
done
wait

# --- report + stage the ones that passed QC ---
ok=()
for id in "$@"; do
  if python3 -c "import json,sys;sys.exit(0 if json.load(open('output/$id/qc.json')).get('all_passed') else 1)" 2>/dev/null; then
    ok+=("$id"); echo "PASS $id $(python3 -c "import json;print(json.load(open('output/$id/qc.json'))['duration_90_120']['value'])")s"
  else
    echo "FAIL $id"; python3 -c "import json;q=json.load(open('output/$id/qc.json'));print({k:v for k,v in q.items() if isinstance(v,dict) and not v.get('ok')})" 2>/dev/null || tail -3 "output/logs/$id.log"
  fi
done
[ ${#ok[@]} -gt 0 ] && python3 engine/stage.py "${ok[@]}"
echo "STAGED ${#ok[@]} of $#"
