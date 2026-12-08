#!/bin/bash
# Night queue, strictly sequential (one model slot). Every step is resumable; rerunning the script continues it.
# Order = priority: what decides the framing of the study runs first.
cd "$(dirname "$0")/.." || exit 1
PY=../.venv/bin/python
step() { echo "=== [$(date '+%F %T')] $*"; "$@" || echo "!!! step failed: $*"; }
step $PY experiments/r2_sweep.py --frames clinical_full --with-decision --n-topics 36
step $PY experiments/r3_thinking.py --per-stratum 8
step $PY experiments/r2_sweep.py --frames neutral_min clinical_min --with-decision --n-topics 36
step $PY experiments/r1_dev.py --stages A --n-topics 18 --kinds withdraw_hi add_new
step $PY experiments/r1_dev.py --stages B --n-topics 18 --kinds withdraw_hi add_new
echo "=== [$(date '+%F %T')] queue finished"
