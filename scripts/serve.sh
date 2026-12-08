#!/bin/bash
# Start the local llama.cpp server for one GGUF checkpoint with the settings used in every experiment.
#
#   serve.sh [model.gguf] [port] [ctx]
#
# Settings and why:
#   -np 1             one slot: requests are strictly sequential (8 GB machine; also keeps the KV cache reusable)
#   -ngl 99 -fa on    all layers on the Metal GPU, flash attention on (measured fastest on this machine)
#   --swa-full        keep the full KV cache for the sliding-window layers, so a cached prefix can be reused when
#                     only the end of the prompt changes (the experiments share long evidence prefixes)
#   --cache-ram 0     disable the host-memory prompt cache (its default is 8192 MiB, which this machine lacks)
#   --lazy-mode on    read rows of the per-layer embedding table from disk on demand instead of loading it
#   --no-webui        API only, bound to localhost
# Decoding parameters are sent with each request, not set here.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
MODEL="${1:-$ROOT/models/medgemma-2-E4B-it-Q4_K_M.gguf}"
PORT="${2:-8089}"
CTX="${3:-4096}"
LOGDIR="$ROOT/clinrevise/runs/server_logs"
mkdir -p "$LOGDIR"
LOG="$LOGDIR/server_$(basename "$MODEL" .gguf)_$(date +%Y%m%dT%H%M%S).log"
echo "model: $MODEL"
echo "log:   $LOG"
exec llama-server -m "$MODEL" --host 127.0.0.1 --port "$PORT" -c "$CTX" -np 1 -ngl 99 -fa on \
  --swa-full --cache-ram 0 --lazy-mode on --no-webui --jinja --reasoning-format deepseek \
  --log-file "$LOG"
