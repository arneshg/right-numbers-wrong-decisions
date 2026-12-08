#!/bin/bash
# Sequential job runner for the single model slot. Commands are the lines of runs/queue.txt. The runner takes the
# first line, removes it from the file, runs it, and repeats until the file is empty, so lines can be added,
# removed or reordered while it runs. Every experiment script is resumable: an interrupted step can be queued again.
# Blank lines and lines starting with # are skipped.
cd "$(dirname "$0")/.." || exit 1
Q=runs/queue.txt
while true; do
  line=$(awk '!/^[[:space:]]*(#|$)/ {print; exit}' "$Q" 2>/dev/null)
  [ -z "$line" ] && break
  awk -v l="$line" 'BEGIN{d=0} { if (!d && $0==l) { d=1; next } print }' "$Q" > "$Q.tmp" && mv "$Q.tmp" "$Q"
  echo "=== [$(date '+%F %T')] START $line"
  bash -c "$line"; rc=$?
  echo "=== [$(date '+%F %T')] END rc=$rc $line"
done
echo "=== [$(date '+%F %T')] queue empty"
