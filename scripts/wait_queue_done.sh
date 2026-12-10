#!/bin/bash
# Wait until the queue runner has finished or stopped, then print where things stand. Reads the log and counts rows;
# opens no output of a run.
#
#     bash scripts/wait_queue_done.sh [seconds between checks, default 120]
#
# It returns when the runner process is gone, or when the log says that the queue stopped. Row counts and the last
# progress lines are printed; nothing else of the run files is read.
cd "$(dirname "$0")/.." || exit 1
EVERY=${1:-120}
LOG=runs/queue.log
start_lines=$(wc -l < "$LOG")
while pgrep -f "scripts/queue_runner.sh" > /dev/null; do
  if tail -n +"$((start_lines + 1))" "$LOG" | awk '/QUEUE STOPPED/{f=1} END{exit !f}'; then
    break
  fi
  sleep "$EVERY"
done
date '+%F %T'
if pgrep -f "scripts/queue_runner.sh" > /dev/null; then echo "the runner is still alive (the log says the queue stopped)"; else echo "the runner has exited"; fi
awk '/^=== \[[0-9: -]+\] (START|END rc=|QUEUE STOPPED|queue runner finished|GOVERNOR: pressure did not clear|the governor stopped|running the step again|@stop|control gate)/' "$LOG" | tail -30 | cut -c1-200
echo "queue lines left: $(awk '!/^[[:space:]]*(#|$)/' runs/queue.txt | wc -l | tr -d ' ')"
echo "rows:"
for f in runs/confirm_heldout_*.jsonl runs/confirm_controlled_*.jsonl; do
  [ -f "$f" ] && printf '%8d  %s\n' "$(wc -l < "$f")" "$f"
done
echo "result files:"
ls -la results | awk '/confirm_heldout/{print "  " $5, $6, $7, $8, $9}'
df -h . | awk 'NR==2{print "free disk: " $4}'
