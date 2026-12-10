#!/bin/bash
# Starts the queue runner again after the machine has been restarted, if a queue is left and no runner is running.
#
# Written on 2026-12-10 after three forced restarts of the machine during the confirmatory run: nothing started the
# runner again after a restart, and the third time the run stood still for four hours. A LaunchAgent
# (scripts/resume_queue.plist, copied to ~/Library/LaunchAgents) runs this script at login.
#
# It changes one thing in the queue, and only when the queue file's own instruction asks for it: if the line at the
# head is the gate line of one of the two other models, that block's "@server" line is put back above it, because a
# runner that is started by itself serves the main model and the block's steps would refuse. Every other head (an
# "@server" or "@stop" line, a step of the main model, an analysis line) is left as it is: the runner handles those.
#
#     bash scripts/resume_queue.sh          # start the runner if it should run (waits RESUME_WAIT seconds first)
#     RESUME_DRY=1 QUEUE_FILE=... bash scripts/resume_queue.sh   # say what would be done, change nothing
cd "$(dirname "$0")/.." || exit 1
export PATH="/opt/homebrew/bin:/usr/local/bin:/usr/bin:/bin:/usr/sbin:/sbin:$PATH"
export LANG="${LANG:-C.UTF-8}"
Q=${QUEUE_FILE:-runs/queue.txt}
LOG=${RESUME_LOG:-runs/queue.log}
MODELS="$(cd .. && pwd)/models"
say() { echo "=== [$(date '+%F %T')] RESUME: $*"; }

[ -f "$Q" ] || { say "no queue file"; exit 0; }
head_line() { awk '!/^#/ && NF {print; exit}' "$Q"; }
running() { pgrep -f 'scripts/queue_runner.sh' > /dev/null; }

[ -n "$(head_line)" ] || { say "the queue is empty: nothing to start"; exit 0; }
if [ -z "$RESUME_DRY" ]; then
  running && { say "a runner is already running: nothing to start"; exit 0; }
  # let the applications that open at login settle before a 5 GB model is loaded beside them
  sleep "${RESUME_WAIT:-60}"
  running && { say "a runner was started in the meantime: nothing to start"; exit 0; }
fi

server=""
case "$(head_line)" in
  *"scripts/control_gate.py --tag medgemma2-e4b-udq4kxl "*) server="@server $MODELS/medgemma-2-E4B-it-UD-Q4_K_XL.gguf" ;;
  *"scripts/control_gate.py --tag gemma4-e4b-udq4kxl "*) server="@server $MODELS/gemma-4-E4B-it-UD-Q4_K_XL.gguf" ;;
esac
if [ -n "$server" ]; then
  say "the head of the queue is a step of another model's block: putting back \"$server\""
  if [ -z "$RESUME_DRY" ]; then
    awk -v s="$server" '!done && !/^#/ && NF {print s; done = 1} {print}' "$Q" > "$Q.resume" && mv "$Q.resume" "$Q"
  fi
fi
say "starting the runner (head of the queue: $(head_line | cut -c1-90))"
[ -n "$RESUME_DRY" ] && exit 0
mkdir -p "$(dirname "$Q")/server_logs"
exec bash scripts/queue_runner.sh >> "$LOG" 2>&1 < /dev/null
