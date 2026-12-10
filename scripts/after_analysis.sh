#!/bin/bash
# Everything that is written from the frozen analysis, in one go: tables, section 7, the two-page summary, the
# abstract, talk outline and draft email, the figures and the demonstration page. Nothing here calls a model and
# nothing recomputes a result: each step reads the summaries that analysis/confirm.py stored, or recorded outputs.
#
#     bash scripts/after_analysis.sh            # the held-out run (refuses until its analysis is complete)
#     bash scripts/after_analysis.sh dev        # the same steps on the rehearsal, as a trial
#     bash scripts/after_analysis.sh heldout --amended   # from an amended analysis stored beside the frozen one; every
#                                                        # piece then says so. Without the switch the generators stop
#                                                        # if such a file exists, so that it cannot be passed over.
#
# It stops at the first step that fails and says which. The worked example of the held-out run was fixed by a rule
# on reference values before any output was opened (figures/pick_case.py; ledger, 2026-12-10).
set -euo pipefail
cd "$(dirname "$0")/.."

SPLIT=${1:-heldout}
AMENDED=${2:-}
if [ -n "$AMENDED" ] && [ "$AMENDED" != "--amended" ]; then
  echo "usage: bash scripts/after_analysis.sh [heldout|dev] [--amended]" >&2
  exit 2
fi
FMT=v3m
TAG=medgemma2-e4b-q4km
PY=../.venv/bin/python
case "$SPLIT" in
heldout) CASE=T138-withdraw_hi ;;
dev) CASE=T20-withdraw_hi ;; # the development figure that already exists; the trial does not redraw it
*)
  echo "usage: bash scripts/after_analysis.sh [heldout|dev]" >&2
  exit 2
  ;;
esac

step() {
  echo
  echo "=== $*"
  "$@" || {
    echo "FAILED: $*" >&2
    exit 1
  }
}

# the analysis has to be complete: the same condition as clinrevise.lock.require_reported
$PY - "$SPLIT" "$TAG" <<'EOF'
import json, sys
from pathlib import Path
split, tag = sys.argv[1], sys.argv[2]
p = Path("results") / f"confirm_{split}_summary_{tag}.json"
if not p.exists():
    sys.exit(f"no analysis summary yet: {p}")
if json.loads(p.read_text()).get("complete") is not True:
    sys.exit(f"the analysis in {p} is not complete: nothing is written from an incomplete run")
print(f"analysis complete: {p}")
EOF

step $PY paper/results_tables.py --split "$SPLIT" --fmt $FMT $AMENDED
step $PY paper/section7.py --split "$SPLIT" --fmt $FMT $AMENDED
step $PY figures/fig_results.py --split "$SPLIT" --fmt $FMT
if [ "$SPLIT" = heldout ]; then
  step $PY figures/fig_case.py $CASE $FMT "runs/confirm_${SPLIT}_items_${TAG}.jsonl"
  step $PY figures/fig_sweep.py $TAG "held-out topics" confirm_heldout_sweep
fi
# the summary and the talk describe the worked example from the table fig_case wrote, so they come after the figures
step $PY paper/summary.py --split "$SPLIT" --fmt $FMT --case $CASE $AMENDED
step $PY paper/outreach.py --split "$SPLIT" --fmt $FMT --case $CASE $AMENDED
if [ "$SPLIT" = heldout ]; then
  step $PY demo/build.py --split "$SPLIT" --fmt $FMT --first $CASE
else
  step $PY demo/build.py --split "$SPLIT" --fmt $FMT
fi
step node demo/test_page.js
if [ "$SPLIT" = heldout ]; then
  # the generated title, abstract and section 7 into the manuscript, and the talk as one offline deck
  step $PY paper/assemble.py --split heldout
  step $PY paper/slides.py --split heldout
fi

echo
echo "=== written"
git status --short paper figures/out demo | cut -c1-160
