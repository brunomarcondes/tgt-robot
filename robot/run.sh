#!/usr/bin/env bash
# Produção completa em uma máquina só: ./robot/run.sh ep02 [mock]
set -euo pipefail; cd "$(dirname "$0")/.."; EP=$1; MODE=${2:-eleven}; P=${PARTS:-2}
python3 robot/check.py $EP; python3 robot/images.py $EP; python3 robot/voice.py $EP $MODE; python3 robot/timeline.py $EP; python3 robot/render.py $EP probe; python3 robot/render.py $EP thumb
python3 robot/music.py $EP long; python3 robot/music.py $EP short
for K in long short; do pids=(); for i in $(seq 0 $((P-1))); do python3 robot/render.py $EP $K $i $P & pids+=($!); done; for p in "${pids[@]}"; do wait $p; done; done
python3 robot/assemble.py $EP $MODE
