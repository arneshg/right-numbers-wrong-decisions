#!/bin/bash
# Sequential job runner for the single model slot, with a memory governor.
#
# Commands are the lines of runs/queue.txt. The runner takes the first line, removes it from the file, runs it and
# repeats until the file is empty, so lines can be added, removed or reordered while it runs. Every experiment
# script is resumable: an interrupted step can simply be queued again. Blank lines and lines starting with # are
# skipped. A line of the form
#     @server <path to model.gguf> [context]
# stops the running model server and starts one for that model (only one model fits in memory).
#
# GOVERNOR. On 2026-12-09 this workload froze the laptop and it had to be force-restarted. The governor therefore
# checks every few seconds and
#   * PAUSES the model server (SIGSTOP) while macOS reports critical memory pressure, or free disk is under 3 GB
#     (swap lives on the same volume), and resumes it after three checks in a row below critical;
#   * ABORTS the whole run (server and job stopped) if the pause has lasted 10 minutes.
# A paused server uses no GPU time, so the machine stays usable; the waiting client simply sees a slow reply.
cd "$(dirname "$0")/.." || exit 1
Q=runs/queue.txt
PORT=8089
MODEL_DEFAULT="$(cd .. && pwd)/models/medgemma-2-E4B-it-Q4_K_M.gguf"
say() { echo "=== [$(date '+%F %T')] $*"; }

server_up() {
  case "$(curl -s -m 3 "http://127.0.0.1:$PORT/health" 2>/dev/null)" in
    *'"status":"ok"'*) return 0 ;;
    *) return 1 ;;
  esac
}
stop_server() { pkill -CONT -x llama-server 2>/dev/null; pkill -x llama-server 2>/dev/null; sleep 3; }
start_server() { # $1 model, $2 context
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
        say "GOVERNOR: pressure did not clear in 10 minutes; aborting the run"
        pkill -CONT -x llama-server 2>/dev/null
        pkill -x llama-server 2>/dev/null
        pkill -f "experiments/[a-z0-9_]*\.py" 2>/dev/null # every experiment script, the confirmatory one included
        touch runs/GOVERNOR_ABORTED
        return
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

mkdir -p runs/server_logs
rm -f runs/GOVERNOR_ABORTED
governor &
GOV=$!
trap 'kill $GOV 2>/dev/null' EXIT

while true; do
  [ -e runs/GOVERNOR_ABORTED ] && { say "stopping: governor aborted"; break; }
  line=$(awk '!/^[[:space:]]*(#|$)/ {print; exit}' "$Q" 2>/dev/null)
  [ -z "$line" ] && break
  awk -v l="$line" 'BEGIN{d=0} { if (!d && $0==l) { d=1; next } print }' "$Q" > "$Q.tmp" && mv "$Q.tmp" "$Q"
  if [ "${line#@server }" != "$line" ]; then
    # shellcheck disable=SC2086
    set -- ${line#@server }
    start_server "$1" "${2:-4096}" || break
    continue
  fi
  server_up || start_server "$MODEL_DEFAULT" 4096 || break
  say "START $line"
  bash -c "$line"
  rc=$?
  say "END rc=$rc $line"
done
say "queue runner finished (remaining lines: $(awk '!/^[[:space:]]*(#|$)/' "$Q" 2>/dev/null | wc -l | tr -d ' '))"
