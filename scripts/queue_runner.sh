#!/bin/bash
# Sequential job runner for the single model slot, with a memory governor.
#
# Commands are the lines of runs/queue.txt. The runner runs the first line and removes it from the file once it has
# succeeded, then repeats until the file is empty; lines can be added, removed or reordered while it runs. Every
# experiment script is resumable. Blank lines and lines starting with # are skipped. A line of the form
#     @server <path to model.gguf> [context]
# stops the running model server and starts one for that model (only one model fits in memory).
#
# FAILURES. A step that exits with an error is run again (it resumes where it stopped), after the model server has
# been restarted if it is down, up to QUEUE_MAX_TRIES times (default 4). If it still fails the runner stops and the
# step stays at the head of the queue: nothing after a failed step is ever run.
#
# GOVERNOR. On 2026-12-09 this workload froze the laptop and it had to be force-restarted. The governor therefore
# checks every few seconds and
#   * PAUSES the model server (SIGSTOP) while macOS reports critical memory pressure, or free disk is under 3 GB
#     (swap lives on the same volume), and resumes it after three checks in a row below critical;
#   * if the pause has lasted 10 minutes, STOPS the server and the running step. The runner then waits until the
#     pressure has been below critical for two minutes (at most an hour) and runs the step again.
# A paused server uses no GPU time, so the machine stays usable; the waiting client simply sees a slow reply.
#
# For tests: QUEUE_FILE names another queue file and QUEUE_NO_SERVER=1 skips everything that touches a model server.
cd "$(dirname "$0")/.." || exit 1
Q=${QUEUE_FILE:-runs/queue.txt}
PORT=8089
MODEL_DEFAULT="$(cd .. && pwd)/models/medgemma-2-E4B-it-Q4_K_M.gguf"
MAX_TRIES=${QUEUE_MAX_TRIES:-4}
RETRY_WAIT=${QUEUE_RETRY_WAIT:-30}
ABORTED=runs/GOVERNOR_ABORTED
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
  nohup bash scripts/serve.sh "$1" "$PORT" "${2:-4096}" > runs/server_logs/serve.out 2>&1 &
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
    if [ "$lvl" -ge 4 ] || [ "$disk" -lt 3000 ]; then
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

wait_calm() { # after the governor stopped a step: below critical for two minutes, or give up after an hour
  local ok=0 waited=0 lvl
  while [ "$waited" -lt 3600 ]; do
    lvl=$(sysctl -n kern.memorystatus_vm_pressure_level 2>/dev/null || echo 1)
    if [ "$lvl" -lt 4 ]; then ok=$((ok + 1)); else ok=0; fi
    [ "$ok" -ge 8 ] && return 0
    sleep 15
    waited=$((waited + 15))
  done
  return 1
}

first_line() { awk '!/^[[:space:]]*(#|$)/ {print; exit}' "$Q" 2>/dev/null; }
drop_line() { awk -v l="$1" 'BEGIN{d=0} { if (!d && $0==l) { d=1; next } print }' "$Q" > "$Q.tmp" && mv "$Q.tmp" "$Q"; }

mkdir -p runs/server_logs
rm -f "$ABORTED"
if [ -z "$QUEUE_NO_SERVER" ]; then
  governor &
  GOV=$!
  trap 'kill $GOV 2>/dev/null' EXIT
fi
CURRENT_MODEL="$MODEL_DEFAULT"
CURRENT_CTX=4096
STOPPED=""

while true; do
  line=$(first_line)
  [ -z "$line" ] && break
  if [ "${line#@server }" != "$line" ]; then
    # shellcheck disable=SC2086
    set -- ${line#@server }
    CURRENT_MODEL="$1"
    CURRENT_CTX="${2:-4096}"
    start_server "$CURRENT_MODEL" "$CURRENT_CTX" || { STOPPED="the server for $(basename "$CURRENT_MODEL") did not start"; break; }
    drop_line "$line"
    continue
  fi
  tries=0
  done_ok=0
  while [ "$tries" -lt "$MAX_TRIES" ]; do
    rm -f "$ABORTED"
    if ! server_up; then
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
      say "the governor stopped this step; waiting for memory pressure to clear"
      wait_calm || { STOPPED="memory pressure did not clear within an hour"; break 2; }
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
say "queue runner finished (remaining lines: $(awk '!/^[[:space:]]*(#|$)/' "$Q" 2>/dev/null | wc -l | tr -d ' '))"
