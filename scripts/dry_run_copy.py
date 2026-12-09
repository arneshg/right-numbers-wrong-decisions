"""Build a scratch copy of this project in which the rehearsal's rows stand in for held-out rows, so that the
held-out paths of analysis/confirm.py can be run before any held-out output exists.

    python scripts/dry_run_copy.py /some/scratch/dir/clinrevise
    cd /some/scratch/dir/clinrevise && python analysis/confirm.py --split heldout --fmt v3m

The copy holds: the code, the benchmark files, the six stage files of the rehearsal under held-out names, a second
controlled set whose rows carry the real design values with synthetic probabilities (the development pattern, or the
stated rule), the default format's probes and a second set for one other model, a plan file whose hashes are those
of the copy, and a protocol whose status paragraph names that plan. Nothing is sent to a model, nothing in the
repository is written, and the copy's protocol is frozen only inside the copy. Do not run experiments/confirm.py
with a run stage inside the copy.
"""
import hashlib
import importlib.util
import json
import shutil
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
DRY = Path(sys.argv[1])
TAG, OTHER = "medgemma2-e4b-q4km", "medgemma2-e4b-udq4kxl"
if DRY.exists():
    shutil.rmtree(DRY)
for d in ("src", "analysis", "experiments", "benchmark", "scripts"):
    shutil.copytree(REPO / d, DRY / d, ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
(DRY / "docs").mkdir()
(DRY / "runs").mkdir()
(DRY / "results").mkdir()
n = {}
for stage in ("items", "sweep", "probes", "seq", "recognition", "think"):
    src = REPO / "runs" / f"confirm_dev_{stage}_{TAG}.jsonl"
    rows = [json.loads(x) for x in open(src)]
    n[stage] = len(rows)
    with open(DRY / "runs" / f"confirm_heldout_{stage}_{TAG}.jsonl", "w") as fh:
        for r in rows:
            fh.write(json.dumps(r, ensure_ascii=False) + "\n")
sys.path.insert(0, str(DRY / "src"))
spec = importlib.util.spec_from_file_location("confirm_experiment", DRY / "experiments" / "confirm.py")
cf = importlib.util.module_from_spec(spec)
spec.loader.exec_module(cf)

def synth(probes, behaviour):
    """Rows as run_probes writes them, with probabilities from a stated behaviour: 'found' = the development pattern
    (a true iff L > 0 and T < P; b never affirmed); 'rule' = the stated rule."""
    out = []
    for p in probes:
        m = p.meta
        L, P, U, T = m["lower"], m.get("point"), m["upper"], m["required"]
        if m["field"] == "a":
            yes = (L >= T) if behaviour == "rule" else (L >= T or (L > 0 and P is not None and T < P))
            pm = {"true": 0.97 if yes else 0.02, "false": 0.03 if yes else 0.98}
        elif m["field"] == "b":
            yes = (U < T) if behaviour == "rule" else False
            pm = {"true": 0.97 if yes else 0.02, "false": 0.03 if yes else 0.98}
        else:
            ref = m.get("truth_decision")
            pm = {k: (0.9 if k == ref else 0.05) for k in p.candidates}
        out.append({"call_id": p.probe_id, "model": "synthetic", **m, "p": pm, "p_candidates": round(sum(pm.values()), 6), "top_token": "", "prompt_tokens": 500, "wall_s": 0.1, "cached": False, "key": "x"})
    return out

full = cf.controlled_probes()
with open(DRY / "runs" / f"confirm_controlled_{TAG}.jsonl", "w") as fh:
    for r in synth(full, "found"):
        fh.write(json.dumps(r, ensure_ascii=False) + "\n")
n["controlled"] = len(full)
# another model: the v1 probes of the stand-in items and the second set in the benchmark's wording
v1 = [json.loads(x) for x in open(REPO / "runs" / f"confirm_dev_probes_{TAG}.jsonl")]
v1 = [r for r in v1 if r["fmt"] == "v1"]
with open(DRY / "runs" / f"confirm_heldout_probes_{OTHER}.jsonl", "w") as fh:
    for r in v1:
        fh.write(json.dumps({**r, "model": OTHER}, ensure_ascii=False) + "\n")
only = cf.controlled_probes(True)
for name, beh in (("found", "found"), ("rule", "rule")):
    with open(DRY / "runs" / f"other_controlled_{name}.jsonl", "w") as fh:
        for r in synth(only, beh):
            fh.write(json.dumps(r, ensure_ascii=False) + "\n")
shutil.copy(DRY / "runs" / "other_controlled_found.jsonl", DRY / "runs" / f"confirm_controlled_{OTHER}.jsonl")


def sha(f: str) -> str:
    return hashlib.sha256((DRY / f).read_bytes()).hexdigest()


body = {"split": "heldout", "format": "v3m", "control_format": "v3mn", "generic_format": "v1r",
        "code_sha256": {f: sha(f) for f in cf.CODE_FILES}, "inputs_sha256": {f: sha(f) for f in cf.INPUT_FILES},
        "benchmark_sha256": sha("benchmark/scenarios_heldout.jsonl"), "stages": {k: {"n": v} for k, v in n.items()},
        "model": {"file": cf.MAIN_MODEL, "tag": TAG}, "other_model_calls": {"probes": len(v1), "controlled": len(only)}}
plan = {"sha256": hashlib.sha256(json.dumps(body, sort_keys=True).encode()).hexdigest(), "split": "heldout", "format": "v3m", "patients": 144,
        "calls": {"items": n["items"], "sweep": n["sweep"], "controlled": n["controlled"], "probes": n["probes"], "seq": n["seq"], "recognition": n["recognition"], "think": n["think"]}, "body": body}
(DRY / "benchmark" / "confirm_plan_heldout.json").write_text(json.dumps(plan, indent=1, sort_keys=True) + "\n")
(DRY / "docs" / "PROTOCOL.md").write_text(f"# Confirmatory protocol (scratch copy)\n\nStatus: **FROZEN** on 2026-12-09; plan sha256 `{plan['sha256']}`. A scratch copy for a dry run.\n\nText.\n")
print("scratch copy at", DRY, "| rows", n, "| other model: probes", len(v1), "controlled", len(only), "| plan", plan["sha256"][:16])
