"""Analysis of the R1 teacher-forced probes on benchmark items (development topics).

For every item the correct numbers were written into the model's response and the probability of each next value
was read: predicate a = [lower >= required], then (with the correct a written) predicate b = [upper < required],
then (with both correct predicates written) the decision. A step is called wrong when the more probable value is
not the reference value.

Prints tables with cluster-bootstrap intervals and writes results/r1_probes_summary.json.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

import pandas as pd  # noqa: E402

from clinrevise.stats import fmt_ci, rate_ci  # noqa: E402

TAG = sys.argv[1] if len(sys.argv) > 1 else "medgemma2-e4b-q4km"


def load() -> pd.DataFrame:
    rows = [json.loads(x) for x in open(ROOT / "runs" / f"r1_dev_probes_{TAG}.jsonl") if x.strip().endswith("}")]
    d = pd.DataFrame(rows)
    t = pd.json_normalize(d["truth"]).add_prefix("t_")
    d = pd.concat([d.drop(columns=["truth"]), t], axis=1)
    d["item"] = d["scenario_id"] + "|" + d["pid"] + "|v" + d["v"].astype(str)
    return d


def main() -> None:
    d = load()
    out: dict = {"model": TAG, "n_probes": len(d), "n_topics": int(d.topic_id.nunique()), "n_clusters": int(d.cluster.nunique())}
    print(f"probes {len(d)}; items {d.item.nunique()}; topics {d.topic_id.nunique()}; clusters {d.cluster.nunique()}; "
          f"smallest candidate mass {d.p_candidates.min():.4f}")  # fmt: skip

    a = d[d.field == "lower_meets_required"].copy()
    b = d[d.field == "upper_below_required"].copy()
    dec = d[d.field == "decision"].copy()
    for x in (a, b):
        x["p_true"] = x["p"].apply(lambda q: q["true"])
        x["says_true"] = x["p_true"] > 0.5
    a["step_ok"] = a["says_true"] == a["t_lower_meets_required"]
    b["step_ok"] = b["says_true"] == b["t_upper_below_required"]
    dec["hat"] = dec["p"].apply(lambda q: max(q, key=q.get))
    dec["step_ok"] = dec["hat"] == dec["ref_decision"]

    def rate(df, col):
        return fmt_ci(rate_ci(df, col))

    print("\nSTEP ACCURACY with everything before the step written correctly (percent, 95% cluster-bootstrap interval)")
    table = []
    for name, x in (("a: lower >= required", a), ("b: upper < required", b), ("decision from correct a, b", dec)):
        row = {"step": name, "n": len(x), "all": rate(x, "step_ok")}
        for ref in ("intervention", "insufficient", "comparator"):
            sub = x[x.ref_decision == ref]
            row[ref] = f"{rate(sub, 'step_ok')} [n={len(sub)}]" if len(sub) else "-"
        table.append(row)
    print(pd.DataFrame(table).to_string(index=False))
    out["step_accuracy"] = table

    print("\nPREDICATE a: how often the model says TRUE, by where the requirement lies")
    a["region"] = "required <= lower (a true)"
    a.loc[~a.t_lower_meets_required & (a.t_required <= a.arr_point), "region"] = "lower < required <= point estimate"
    a.loc[~a.t_lower_meets_required & (a.t_required > a.arr_point) & ~a.t_upper_below_required, "region"] = "point estimate < required <= upper"
    a.loc[a.t_upper_below_required, "region"] = "required > upper"
    order = ["required <= lower (a true)", "lower < required <= point estimate", "point estimate < required <= upper", "required > upper"]
    rows = []
    for r in order:
        sub = a[a.region == r]
        if len(sub):
            rows.append({"region": r, "n": len(sub), "says true": rate(sub, "says_true"), "mean P(true)": round(float(sub.p_true.mean()), 3)})
    print(pd.DataFrame(rows).to_string(index=False))
    out["a_by_region"] = rows

    print("\nPREDICATE b: how often the model says TRUE")
    rows = []
    for truth, sub in b.groupby("t_upper_below_required"):
        rows.append({"b is": bool(truth), "n": len(sub), "says true": rate(sub, "says_true"), "mean P(true)": round(float(sub.p_true.mean()), 4),
                     "max P(true)": round(float(sub.p_true.max()), 4)})  # fmt: skip
    print(pd.DataFrame(rows).to_string(index=False))
    out["b_by_truth"] = rows
    bt = b[b.t_upper_below_required].copy()
    if len(bt):
        bt["benefit_certain"] = bt.t_lower > 0
        print("  among items where b is true, by whether the whole interval shows benefit (lower > 0):")
        print(bt.groupby("benefit_certain").agg(n=("p_true", "size"), mean_p_true=("p_true", "mean"), says_true=("says_true", "mean")).round(4).to_string())

    print("\nDECISION given both correct predicates written: reference (rows) by model (columns)")
    ct = pd.crosstab(dec.ref_decision, dec.hat)
    print(ct.to_string())
    out["decision_confusion"] = ct.to_dict()

    (ROOT / "results").mkdir(exist_ok=True)
    (ROOT / "results" / f"r1_probes_summary_{TAG}.json").write_text(json.dumps(out, indent=1, default=str) + "\n")


if __name__ == "__main__":
    main()
