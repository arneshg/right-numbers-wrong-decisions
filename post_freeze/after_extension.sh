#!/usr/bin/env bash
# After the extension's last held-out sessions end: fetch them, show rows per stage, run the registered analysis
# and generate Part II's results section into the paper. Stops at the first failure. Nothing here is sent anywhere.
#
#     bash post_freeze/after_extension.sh h3-b h4-d
set -euo pipefail
cd "$(dirname "$0")/.."
PY="uv run python"
for s in "$@"; do
  if [ -d "extension/kaggle/sessions/$s" ]; then echo "== $s already fetched"; else $PY extension/kaggle/push.py fetch --name "$s"; fi
done
echo "== rows per stage"
$PY extension/analyse.py --split heldout --status
echo "== the registered analysis"
$PY extension/analyse.py --split heldout
echo "== Part II results into the paper"
$PY paper/part2.py --split heldout --insert
ls -l extension/results/pooled_heldout.json extension/results/report_heldout.md paper/part2_results_heldout.md
