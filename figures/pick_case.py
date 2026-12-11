"""Pick the held-out worked example for figure fig_case by a rule fixed before any held-out output is opened.
Reads the frozen plan and the frozen benchmark file only (reference values); reads no model output.

    python figures/pick_case.py                      # the rule as fixed on 2026-12-10 (picks T138-withdraw_hi)
    python figures/pick_case.py --outcome mortality  # the same rule among topics whose outcome type is mortality

The second form was added after the results (revision of 2026-12-11): the source records no field that says whether
an outcome was binary or a continuous outcome converted to an odds ratio, and mortality is the only outcome type that
is binary by nature, so it is the only restriction to binary outcomes that can be made from the source.
"""
import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
ap = argparse.ArgumentParser()
ap.add_argument("--outcome", choices=["any", "mortality", "objective", "subjective"], default="any")
args = ap.parse_args()
plan = json.loads((ROOT / "benchmark" / "confirm_plan_heldout.json").read_text())
sampled = set(plan["body"]["scenarios"])
outcome = {t["topic_id"]: t["outcome_type"] for t in map(json.loads, (ROOT / "benchmark" / "topics.jsonl").read_text(encoding="utf-8").splitlines())}
rows = {}
for line in (ROOT / "benchmark" / "scenarios_heldout.jsonl").read_text(encoding="utf-8").splitlines():
    s = json.loads(line)
    if s["scenario_id"] in sampled:
        rows[s["scenario_id"]] = s
def strata(s):
    out = []
    for p in s["patients"]:
        ab = s["versions"][1]["absolute"][p["stratum"]]
        L, P, U, T = ab["arr_low_pp"], ab["arr_pp"], ab["arr_high_pp"], p["threshold_pp"]
        pos = "E" if T <= L else "C" if T > U else ("A" if L > 0 else "B") if T <= P else "D"
        out.append((p["pid"], pos, p["decisions"][0], p["decisions"][1]))
    return out
cands = []
for sid in sorted(rows):
    s = rows[sid]
    if s["kind"] != "withdraw_hi":
        continue
    if args.outcome != "any" and outcome[s["topic_id"]] != args.outcome:
        continue
    st = strata(s)
    affected = [x for x in st if x[2] != x[3]]
    if affected and any(x[1] in ("A", "C") for x in st):
        cands.append((sid, st))
where = "" if args.outcome == "any" else f" whose topic's outcome type is {args.outcome}"
print(f"rule: the first sampled held-out scenario of kind withdraw_hi{where}, in sorted id order, with at least one patient whose decision changes and one at position A or C")
print("candidates", len(cands))
for sid, st in cands[:3]:
    print(sid, st)
