"""Analysis of the R4 probes: does writing the comparison out restore the declared rule? (development topics)

The same 576 items as R1, probed at every decision point of another response format (formats.py):

    v2   "lower_vs_required": "<lower> OP <required>" before lower_meets_required, and the same for the upper limit
    v1b  as v1, with the first predicate named lower_at_or_above_required ("true if lower >= required")

Every step is conditioned on the reference text before it, as in R1, so "the boolean given a correct written
comparison" is exactly what the probe of the boolean measures in v2.

The criterion fixed before the v2 run (experiments/r4_explicit.py): both written operators at least 95% accurate,
both booleans at least 95% accurate, and for each boolean the lower end of the 95% interval above the v1 estimate.

    python analysis/r4_probes.py [name of the run = r4_explicit] [model tag]

Prints tables with cluster-bootstrap intervals and writes results/<name>_probes_summary_<tag>.json.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

import pandas as pd  # noqa: E402

from clinrevise.plans import STRATA  # noqa: E402
from clinrevise.stats import bsra_ci, diff_ci, fmt_ci, rate_ci  # noqa: E402

NAME = sys.argv[1] if len(sys.argv) > 1 else "r4_explicit"
TAG = sys.argv[2] if len(sys.argv) > 2 else "medgemma2-e4b-q4km"
STEP_NAMES = {
    "op_lower": "written operator, lower limit against requirement",
    "lower_meets_required": "a: lower >= required",
    "op_upper": "written operator, upper limit against requirement",
    "upper_below_required": "b: upper < required",
    "decision": "decision",
}


def load(name: str) -> pd.DataFrame:
    rows = [json.loads(x) for x in open(ROOT / "runs" / f"{name}_probes_{TAG}.jsonl") if x.strip().endswith("}")]
    d = pd.DataFrame(rows)
    d["item"] = d["scenario_id"] + "|" + d["pid"] + "|v" + d["v"].astype(str)
    d["hat"] = d["p"].apply(lambda q: max(q, key=q.get))

    def target(r) -> str:
        t = r["truth"]
        if r["field"] == "op_lower":
            return ">=" if t["lower"] >= t["required"] else "<"
        if r["field"] == "op_upper":
            return "<" if t["upper"] < t["required"] else ">="
        if r["field"] == "decision":
            return t["decision"]
        return "true" if t[r["field"]] else "false"

    d["target"] = d.apply(target, axis=1)
    d["ok"] = d["hat"] == d["target"]
    return d


def wide(d: pd.DataFrame) -> pd.DataFrame:
    """One row per item with a column per step (True/False), plus the item's descriptors."""
    w = d.pivot_table(index="item", columns="field", values="ok", aggfunc="first")
    meta = d.drop_duplicates("item").set_index("item")[["cluster", "role", "v", "ref_decision", "topic_id"]]
    return w.join(meta).dropna()


def main() -> None:
    d = load(NAME)
    fmt = d["fmt"].iloc[0] if "fmt" in d else "?"
    steps = [s for s in STEP_NAMES if s in set(d.field)]
    n_items = d.item.nunique()
    complete = d.groupby("item").field.nunique().eq(len(steps)).sum()
    print(f"format {fmt}; probes {len(d)}; items {n_items} ({complete} with every step); topics {d.topic_id.nunique()}; "
          f"clusters {d.cluster.nunique()}; smallest candidate mass {d.p_candidates.min():.4f}")  # fmt: skip
    out: dict = {"model": TAG, "format": fmt, "items": int(n_items), "steps": {}}

    print("\nSTEP ACCURACY, everything before the step written correctly (percent, 95% cluster-bootstrap interval)")
    rows = []
    for s in steps:
        x = d[d.field == s]
        row = {"step": STEP_NAMES[s], "n": len(x), "all": fmt_ci(rate_ci(x, "ok"))}
        for ref in ("intervention", "insufficient", "comparator"):
            sub = x[x.ref_decision == ref]
            row[f"{ref} ({len(sub)})"] = fmt_ci(rate_ci(sub, "ok")) if len(sub) else "-"
        rows.append(row)
        out["steps"][s] = {"n": len(x), "all": rate_ci(x, "ok")}
    print(pd.DataFrame(rows).to_string(index=False))

    if "stratum_label" in d:
        print("\nby position of the requirement (strata of plans.STRATA), percent correct [n]")
        tab = {}
        for s in steps:
            x = d[d.field == s]
            tab[STEP_NAMES[s]] = {k: f"{100 * g.ok.mean():.1f} [{len(g)}]" for k, g in x.groupby("stratum_label")}
        print(pd.DataFrame(tab).T.to_string())
        for k, v in STRATA.items():
            print(f"   {k}: {v}")

    # paired comparison with the v1 probes of R1 on the same items
    v1_path = ROOT / "runs" / f"r1_dev_probes_{TAG}.jsonl"
    if v1_path.exists():
        r1 = pd.DataFrame([json.loads(x) for x in open(v1_path) if x.strip().endswith("}")])
        r1["item"] = r1["scenario_id"] + "|" + r1["pid"] + "|v" + r1["v"].astype(str)
        r1["hat"] = r1["p"].apply(lambda q: max(q, key=q.get))
        r1["target"] = r1.apply(lambda r: r["truth"]["decision"] if r["field"] == "decision" else ("true" if r["truth"][r["field"]] else "false"), axis=1)
        r1["ok"] = r1["hat"] == r1["target"]
        w1, w2 = wide(r1), wide(d)
        both = w2.merge(w1[["lower_meets_required", "upper_below_required", "decision"]], left_index=True, right_index=True, suffixes=("", "_v1"))
        print(f"\nPAIRED WITH v1 ON THE SAME {len(both)} ITEMS (percent; difference with 95% interval)")
        out["paired"] = {}
        for s in ("lower_meets_required", "upper_below_required", "decision"):
            new, old, dd = rate_ci(both, s), rate_ci(both, f"{s}_v1"), diff_ci(both, s, f"{s}_v1")
            print(f"   {STEP_NAMES[s]:24s} {fmt}: {fmt_ci(new)} | v1: {fmt_ci(old)} | difference {fmt_ci(dd)}")
            out["paired"][s] = {"new": new, "v1": old, "difference": dd}
        both["chain"] = both[steps].all(axis=1)
        both["chain_v1"] = both[["lower_meets_required_v1", "upper_below_required_v1", "decision_v1"]].all(axis=1)
        print(f"   every step correct       {fmt}: {fmt_ci(rate_ci(both, 'chain'))} | v1: {fmt_ci(rate_ci(both, 'chain_v1'))} | "
              f"difference {fmt_ci(diff_ci(both, 'chain', 'chain_v1'))}")  # fmt: skip
        rev = both[both.v == 1]
        if rev.role.nunique() == 2:
            b2, b1 = bsra_ci(rev, "chain"), bsra_ci(rev, "chain_v1")
            print(f"   at the revised version ({len(rev)} items): BSRA from the probe chain  {fmt}: {fmt_ci(b2)} | v1: {fmt_ci(b1)}")
            for role in ("affected", "unaffected"):
                g = rev[rev.role == role]
                print(f"      {role:10s} ({len(g)}): {fmt} {fmt_ci(rate_ci(g, 'chain'))} | v1 {fmt_ci(rate_ci(g, 'chain_v1'))}")
            out["bsra"] = {"new": b2, "v1": b1}

        if fmt == "v2" and complete < len(w1):
            print(f"\nrun incomplete ({complete} of {len(w1)} items): the criterion is not evaluated yet")
        if fmt == "v2" and complete == n_items == len(w1):
            print("\nCRITERION FIXED BEFORE THE RUN")
            verdicts = []
            for s in ("op_lower", "op_upper"):
                est = out["steps"][s]["all"][0]
                verdicts.append(est >= 0.95)
                print(f"   {STEP_NAMES[s]}: {100 * est:.1f}% (needs 95%) -> {'met' if verdicts[-1] else 'NOT met'}")
            for s in ("lower_meets_required", "upper_below_required"):
                est, lo, _ = out["paired"][s]["new"]
                v1_est = out["paired"][s]["v1"][0]
                ok = est >= 0.95 and lo > v1_est
                verdicts.append(ok)
                print(f"   {STEP_NAMES[s]}: {100 * est:.1f}% (needs 95%), lower end {100 * lo:.1f}% against v1 {100 * v1_est:.1f}% -> {'met' if ok else 'NOT met'}")
            print(f"   overall: {'criterion met' if all(verdicts) else 'criterion NOT met'}")
            out["criterion_met"] = bool(all(verdicts))

        if fmt in ("v3", "v3m") and complete == n_items == len(w1):
            print("\nCRITERION FIXED BEFORE THE RUN (formats.py)")
            verdicts = []
            for s in ("lower_meets_required", "upper_below_required"):
                est, lo, _ = out["paired"][s]["new"]
                v1_est = out["paired"][s]["v1"][0]
                verdicts.append(est >= 0.95 and lo > v1_est)
                print(f"   {STEP_NAMES[s]}: {100 * est:.1f}% (needs 95%), lower end {100 * lo:.1f}% against v1 {100 * v1_est:.1f}% -> {'met' if verdicts[-1] else 'NOT met'}")
            sa = d[(d.field == "lower_meets_required") & (d.stratum_label == "A")]
            verdicts.append(sa.ok.mean() >= 0.90)
            print(f"   a in stratum A: {100 * sa.ok.mean():.1f}% of {len(sa)} (needs 90%) -> {'met' if verdicts[-1] else 'NOT met'}")
            for ref in ("intervention", "insufficient", "comparator"):
                x = d[(d.field == "decision") & (d.ref_decision == ref)]
                verdicts.append(x.ok.mean() >= 0.95)
                print(f"   decision, reference {ref}: {100 * x.ok.mean():.1f}% of {len(x)} (needs 95%) -> {'met' if verdicts[-1] else 'NOT met'}")
            da = d[(d.field == "decision") & (d.stratum_label == "A")]
            out["decision_stratum_a"] = float(da.ok.mean())
            print(f"   decision step in stratum A: {100 * da.ok.mean():.1f}% of {len(da)} (v3m must not be below v3 here)")
            print(f"   overall: {'criterion met' if all(verdicts) else 'criterion NOT met'}")
            out["criterion_met"] = bool(all(verdicts))
        out["every_step_correct"] = rate_ci(both, "chain")

    (ROOT / "results").mkdir(exist_ok=True)
    (ROOT / "results" / f"{NAME}_probes_summary_{TAG}.json").write_text(json.dumps(out, indent=1, default=str) + "\n")


if __name__ == "__main__":
    main()
