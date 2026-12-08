#!/bin/bash
# Download one pinned model file from the Hugging Face hub and verify its SHA-256.
#
#   fetch_model.sh <repo> <revision> <filename> <sha256> [dest_dir]
#
# The revision is pinned in the URL, the download resumes if interrupted, and the file is kept only if
# its SHA-256 equals the value recorded by the hub. Refuses to start when free disk is too low, because
# swap lives on the same volume on the development machine.
set -euo pipefail
REPO="$1"; REV="$2"; FILE="$3"; SHA="$4"; DEST="${5:-$(cd "$(dirname "$0")/../.." && pwd)/models}"
mkdir -p "$DEST"
OUT="$DEST/$FILE"
URL="https://huggingface.co/$REPO/resolve/$REV/$FILE"

free_mb() { df -k "$DEST" | awk 'NR==2{print int($4/1024)}'; }
need_mb() { curl -sIL -m 60 -A "generic-client/1.0" "$URL" | awk 'tolower($1)=="content-length:"{v=$2} END{printf "%d", v/1048576}'; }

if [ -f "$OUT" ] && [ "$(shasum -a 256 "$OUT" | awk '{print $1}')" = "$SHA" ]; then
  echo "already present and verified: $OUT"; exit 0
fi
SIZE=$(need_mb); FREE=$(free_mb)
echo "[$(date +%T)] $REPO@$REV/$FILE  size=${SIZE} MB  free=${FREE} MB"
if [ "$FREE" -lt $((SIZE + 4000)) ]; then echo "FATAL: need ${SIZE} MB plus a 4 GB margin; only ${FREE} MB free"; exit 2; fi

curl -L --fail --retry 30 --retry-delay 5 --retry-all-errors -C - -sS -A "generic-client/1.0" -o "$OUT.part" "$URL"
GOT=$(shasum -a 256 "$OUT.part" | awk '{print $1}')
if [ "$GOT" != "$SHA" ]; then echo "FATAL: sha256 mismatch: got $GOT expected $SHA (partial file kept as $OUT.part)"; exit 3; fi
mv "$OUT.part" "$OUT"
echo "[$(date +%T)] verified sha256=$GOT -> $OUT ; free=$(free_mb) MB"
