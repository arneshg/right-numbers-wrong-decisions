#!/bin/bash
# Run one command and pause it (SIGSTOP) while macOS reports critical memory pressure; stop it if the pressure does
# not clear in 10 minutes. For jobs that load the model themselves instead of using the governed model server.
"$@" &
pid=$!
since=0
while kill -0 "$pid" 2>/dev/null; do
  lvl=$(sysctl -n kern.memorystatus_vm_pressure_level 2>/dev/null || echo 1)
  if [ "$lvl" -ge 4 ]; then
    kill -STOP "$pid" 2>/dev/null
    [ "$since" -eq 0 ] && since=$(date +%s) && echo "governed: paused (pressure $lvl) at $(date +%T)"
    if [ $(( $(date +%s) - since )) -ge 600 ]; then echo "governed: aborting"; kill -CONT "$pid"; kill "$pid"; exit 3; fi
  elif [ "$since" -ne 0 ]; then
    kill -CONT "$pid" 2>/dev/null; since=0; echo "governed: resumed at $(date +%T)"
  fi
  sleep 5
done
wait "$pid"
