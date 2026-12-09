#!/bin/bash
# Sequential job runner for the single model slot, with a memory governor.
#
# Commands are the lines of runs/queue.txt. The runner runs the first line and removes it from the file once it has
# succeeded, then repeats until the file is empty; lines can be added, removed or reordered while it runs. Every
# experiment script is resumable. Blank lines and lines starting with # are skipped.
#
# DIRECTIVES. A line that starts with @ is for the runner itself and is removed once it has been carried out.
#     @server <path to model.gguf> [context]
# stops the running model server and starts one for that model (only one model fits in memory). If that server does
# not answer within 90 checks, 3 seconds apart, the start is made again, three times in all; if none succeeds the queue
# stops with the line at its head.
#     @stop
# stops the model server and leaves it stopped. The steps after it are run without a server being started, so a step
# that needs no model (the analysis) has the memory to itself, until the next @server line. A step that needs the
# model must therefore not follow @stop without an @server line before it. The lines of that block are written to
# the file SERVER_STOPPED beside the queue file. A runner that is started again with one of them at the head of the
# queue runs without a server as before; with any other line at the head it removes the file and serves the default
# model, so to go on without a model after such a line has been changed, put @stop back at the head of the queue.
# The next @server line removes the file, and so does a runner that ends with an empty queue.
# Any other line whose first non-blank character is @ stops the queue; it is not run.
# Without a directive the runner serves the default model (MODEL_DEFAULT below): before a step it starts that server
# unless a server is already answering.
#
# FAILURES. A step that exits with an error is run again (it resumes where it stopped), after the model server has
# been restarted if it is down, up to QUEUE_MAX_TRIES times (default 6). If it still fails the runner stops and the
# step stays at the head of the queue: nothing after a failed step is ever run.
#
# GOVERNOR. On 2026-12-09 this workload froze the laptop and it had to be force-restarted. The governor therefore
# checks every few seconds and
#   * PAUSES the model server (SIGSTOP) while macOS reports critical memory pressure, or free disk is under 3 GB
#     (swap lives on the same volume), and resumes it after three checks in a row below critical;
#   * if the pause has lasted 10 minutes, STOPS the server and the running step. The runner then waits until 8 checks
#     in a row, 15 seconds apart (about two minutes), have found the pressure below critical and free disk at or
#     above the same 3 GB, and runs the step again. The log names what it is waiting for. If an hour of checks passes
#     without that, the runner stops, the log says which of the two did not clear, and the step stays at the head
#     of the queue.
# A paused server uses no GPU time, so the machine stays usable; the waiting client simply sees a slow reply.
# The governor stops the model server and the experiment scripts only: a step that is neither (the analysis) is not
# stopped by it.
#
# AWAKE. The runner starts "caffeinate -i -w <its own process id>", which holds off idle sleep until the runner
# exits, however the runner was started. It does not prevent the sleep that closing the lid causes. If caffeinate is
# not installed the runner says so and goes on.
#
# For tests: QUEUE_FILE names another queue file and QUEUE_NO_SERVER=1 skips everything that touches a model server
# (the server, the governor, caffeinate). The runner's own files (GOVERNOR_ABORTED, SERVER_STOPPED, server_logs/) are
# kept in the directory of the queue file, which is runs/ unless QUEUE_FILE says otherwise.
cd "$(dirname "$0")/.." || exit 1
Q=${QUEUE_FILE:-runs/queue.txt}
QDIR=$(dirname "$Q")
PORT=8089
MODEL_DEFAULT="$(cd .. && pwd)/models/medgemma-2-E4B-it-Q4_K_M.gguf"
MAX_TRIES=${QUEUE_MAX_TRIES:-6}
RETRY_WAIT=${QUEUE_RETRY_WAIT:-30}
DISK_MIN_MB=3000 # the governor pauses the model under this much free disk; wait_calm waits for at least this much
ABORTED="$QDIR/GOVERNOR_ABORTED"
STOPMARK="$QDIR/SERVER_STOPPED"
say() { echo "=== [$(date '+%F %T')] $*"; }

server_up() {
  [ -n "$QUEUE_NO_SERVER" ] && return 0
  case "$(curl -s -m 3 "http://127.0.0.1:$PORT/health" 2>/dev/null)" in
    *'"status":"ok"'*) return 0 ;;
    *) return 1 ;;
  esac
}
stop_server() { pkill -CONT -x llama-server 2>/dev/null; pkill -x llama-server 2>/dev/null; sleep 3; }
start_server() { # $1 model, $2 context
  [ -n "$QUEUE_NO_SERVER" ] && return 0
  stop_server
  say "starting server: $(basename "$1")"
  nohup bash scripts/serve.sh "$1" "$PORT" "${2:-4096}" > "$QDIR/server_logs/serve.out" 2>&1 &
  for _ in $(seq 1 90); do
    server_up && { say "server ready"; return 0; }
    sleep 3
  done
  say "SERVER FAILED TO START"
  return 1
}

governor() {
  local paused=0 since=0 calm=0 lvl disk now
  while true; do
    sleep 6
    lvl=$(sysctl -n kern.memorystatus_vm_pressure_level 2>/dev/null || echo 1)
    disk=$(df -k /System/Volumes/Data | awk 'NR==2{print int($4/1024)}')
    now=$(date +%s)
    if [ "$lvl" -ge 4 ] || [ "$disk" -lt "$DISK_MIN_MB" ]; then
      if [ "$paused" -eq 0 ]; then
        pkill -STOP -x llama-server 2>/dev/null
        paused=1
        since=$now
        say "GOVERNOR: paused the model (pressure level $lvl, free disk ${disk} MB)"
      elif [ $((now - since)) -ge 600 ]; then
        say "GOVERNOR: pressure did not clear in 10 minutes; stopping the server and the running step"
        date '+%F %T' > "$ABORTED"
        pkill -CONT -x llama-server 2>/dev/null
        pkill -x llama-server 2>/dev/null
        pkill -f "experiments/[a-z0-9_]*\.py" 2>/dev/null # every experiment script, the confirmatory one included
        paused=0
      fi
    elif [ "$paused" -eq 1 ]; then
      calm=$((calm + 1))
      if [ "$calm" -ge 3 ]; then # three checks in a row below critical (the warning level is normal with a model loaded)
        pkill -CONT -x llama-server 2>/dev/null
        paused=0
        say "GOVERNOR: resumed the model (pressure level $lvl, free disk ${disk} MB)"
      fi
    fi
    [ "$lvl" -ge 4 ] && calm=0
  done
}

# After the governor stopped a step. Returns 0 once 8 checks in a row, 15 seconds apart (about two minutes), have
# found memory pressure below critical and free disk at or above the governor's limit; returns 1 if an hour of checks
# (240) passes without that. HELD_BY is left naming what the last check that was not calm found. A free-disk value
# that cannot be read does not hold the queue, as it does not make the governor pause.
wait_calm() {
  local ok=0 waited=0 lvl disk now last="-"
  HELD_BY=""
  while [ "$waited" -lt 3600 ]; do
    lvl=$(sysctl -n kern.memorystatus_vm_pressure_level 2>/dev/null || echo 1)
    disk=$(df -k /System/Volumes/Data | awk 'NR==2{print int($4/1024)}')
    now=""
    [ "$lvl" -ge 4 ] && now="memory pressure (level $lvl, critical)"
    if [ -n "$disk" ] && [ "$disk" -lt "$DISK_MIN_MB" ]; then now="${now:+$now and }free disk ($disk MB, limit $DISK_MIN_MB MB)"; fi
    if [ -z "$now" ]; then ok=$((ok + 1)); else ok=0; HELD_BY=$now; fi
    if [ "$now" != "$last" ]; then # one line whenever what holds the queue changes
      if [ -n "$now" ]; then say "waiting for: $now"; else say "memory pressure is below critical and free disk is at least $DISK_MIN_MB MB; this has to hold at 8 checks in a row"; fi
      last=$now
    fi
    if [ "$ok" -ge 8 ]; then
      say "calm at 8 checks in a row after $waited s; waited for: ${HELD_BY:-nothing, both conditions held from the first check}"
      return 0
    fi
    sleep 15
    waited=$((waited + 15))
  done
  say "gave up after an hour of checks; last held by: $HELD_BY"
  return 1
}

first_line() { awk '!/^[[:space:]]*(#|$)/ {print; exit}' "$Q" 2>/dev/null; }
# Remove the first line equal to $1. The line goes to awk through the environment and is compared as a string: given
# with -v, awk would read a backslash in it as an escape, the line would never match, and a step that had succeeded
# would stay at the head and be run again without end.
drop_line() { LINE="$1" awk 'BEGIN{d=0} { if (!d && ($0 "") == (ENVIRON["LINE"] "")) { d=1; next } print }' "$Q" > "$Q.tmp" && mv "$Q.tmp" "$Q"; }
# The lines from the head of the queue to the next @server line: what an @stop line that has just been removed governs.
stopped_block() { awk '!/^[[:space:]]*(#|$)/ { if (/^@server /) exit; print }' "$Q" 2>/dev/null; }
# Is $1 one of the lines kept in SERVER_STOPPED?
in_stopped_block() { LINE="$1" awk 'BEGIN{no=1} ($0 "") == (ENVIRON["LINE"] "") {no=0} END{exit no}' "$STOPMARK" 2>/dev/null; }

mkdir -p "$QDIR/server_logs"
rm -f "$ABORTED"
if [ -z "$QUEUE_NO_SERVER" ]; then
  governor &
  GOV=$!
  trap 'kill $GOV 2>/dev/null' EXIT
  if command -v caffeinate > /dev/null 2>&1; then
    caffeinate -i -w $$ > /dev/null 2>&1 &
    say "caffeinate holds off idle sleep until this runner (process $$) exits"
  else
    say "caffeinate not found: nothing holds off idle sleep"
  fi
fi
CURRENT_MODEL="$MODEL_DEFAULT"
CURRENT_CTX=4096
SERVER_OFF=""
if [ -e "$STOPMARK" ]; then # an earlier runner carried out an @stop line and did not reach the end of the queue
  if in_stopped_block "$(first_line)"; then
    SERVER_OFF=1
    say "the head of the queue is one of the lines that followed @stop ($STOPMARK): steps run without a model server until an @server line"
  else
    rm -f "$STOPMARK"
    say "$STOPMARK removed: the head of the queue is not one of its lines; the default model is served"
  fi
fi
STOPPED=""

while true; do
  line=$(first_line)
  [ -z "$line" ] && break
  if [[ "$line" =~ ^@stop[[:space:]]*$ ]]; then
    [ -z "$QUEUE_NO_SERVER" ] && stop_server
    SERVER_OFF=1
    drop_line "$line"
    stopped_block > "$STOPMARK"
    say "@stop: the model server is stopped; steps run without one until the next @server line"
    continue
  fi
  if [ "${line#@server }" != "$line" ]; then
    # shellcheck disable=SC2086
    set -- ${line#@server }
    CURRENT_MODEL="$1"
    CURRENT_CTX="${2:-4096}"
    started=0
    for attempt in 1 2 3; do # a start can fail while the machine is under memory pressure: try again before giving up
      start_server "$CURRENT_MODEL" "$CURRENT_CTX" && { started=1; break; }
      say "the server for $(basename "$CURRENT_MODEL") did not start (attempt $attempt of 3)"
      sleep "$RETRY_WAIT"
    done
    [ "$started" -eq 1 ] || { STOPPED="the server for $(basename "$CURRENT_MODEL") did not start in 3 attempts"; break; }
    SERVER_OFF=""
    rm -f "$STOPMARK"
    drop_line "$line"
    continue
  fi
  if [[ "$line" =~ ^[[:space:]]*@ ]]; then
    STOPPED="not a directive the runner knows, and not run: $line"
    break
  fi
  tries=0
  done_ok=0
  while [ "$tries" -lt "$MAX_TRIES" ]; do
    rm -f "$ABORTED"
    if [ -z "$SERVER_OFF" ] && ! server_up; then
      start_server "$CURRENT_MODEL" "$CURRENT_CTX" || { tries=$((tries + 1)); sleep "$RETRY_WAIT"; continue; }
    fi
    say "START $line"
    bash -c "$line"
    rc=$?
    say "END rc=$rc $line"
    if [ "$rc" -eq 0 ]; then
      done_ok=1
      break
    fi
    tries=$((tries + 1))
    [ "$tries" -ge "$MAX_TRIES" ] && break
    if [ -e "$ABORTED" ]; then
      say "the governor stopped this step; waiting until memory pressure is below critical and free disk is at least $DISK_MIN_MB MB at 8 checks in a row (15 s apart)"
      wait_calm || { STOPPED="after the governor stopped a step, an hour of checks passed without 8 calm ones in a row; last held by: $HELD_BY"; break 2; }
    else
      sleep "$RETRY_WAIT"
    fi
    say "running the step again (attempt $((tries + 1)) of $MAX_TRIES); it resumes where it stopped"
  done
  if [ "$done_ok" -eq 1 ]; then
    drop_line "$line"
  else
    STOPPED="a step failed $tries times and stays at the head of the queue"
    break
  fi
done
[ -n "$STOPPED" ] && say "QUEUE STOPPED: $STOPPED"
LEFT=$(awk '!/^[[:space:]]*(#|$)/' "$Q" 2>/dev/null | wc -l | tr -d ' ')
if [ "$LEFT" -eq 0 ]; then
  rm -f "$STOPMARK"
elif [ -n "$SERVER_OFF" ]; then
  say "the model server is stopped. A runner started again goes on without one if the head of the queue is a line of $STOPMARK; if that line is changed, put @stop at the head"
fi
say "queue runner finished (remaining lines: $LEFT)"
