#!/bin/bash
# Wait until the queue log shows one more finished step (or the queue stops or ends), then print where the run stands.
# Reads the log and counts rows; opens no held-out output.
#   bash scripts/watch_queue.sh [seconds between checks]
cd "$(dirname "$0")/.." || exit 1
LOG=runs/queue.log
EVERY=${1:-60}
count() { awk '/^=== \[[0-9: -]+\] (END rc=|QUEUE STOPPED|queue runner finished)/ {n++} END {print n+0}' "$LOG"; }
start=$(count)
until [ "$(count)" -gt "$start" ]; do
  pgrep -f "scripts/queue_runner.sh" > /dev/null || { echo "the queue runner is not running"; break; }
  sleep "$EVERY"
done
echo "--- $(date '+%F %T')"
awk '/^=== \[[0-9: -]+\] (START|END rc=|QUEUE STOPPED|queue runner finished|GOVERNOR|the governor|running the step again|@stop|starting server)/' "$LOG" | tail -6 | cut -c1-200
echo "rows:"
for f in runs/confirm_heldout_*_*.jsonl runs/confirm_controlled_*.jsonl; do [ -f "$f" ] && printf '   %7d  %s\n' "$(wc -l < "$f")" "$f"; done
echo "queue lines left: $(awk '!/^[[:space:]]*(#|$)/' runs/queue.txt | wc -l | tr -d ' ')"
df -h /System/Volumes/Data | tail -1 | awk '{print "free disk: " $4}'
