"""Analysis of the R2 threshold sweep (development topics): which rule describes the model's comparisons?

For fixed evidence the patient's required benefit T is swept across the interval [L, U] of the absolute risk
reduction, whose point estimate is P. The declared rule makes each predicate a step function of T:

    a = [L >= T]   steps from true to false at T = L
    b = [U <  T]   steps from false to true at T = U

Candidate descriptions of what the model does instead, each a rule that could be mistaken for the declared one:

    declared            a = [T <= L]
    point               a = [T <= P]                    acts on the point estimate, ignores the interval
    significant+point   a = [L > 0 and T <= P]          "significant benefit whose expected size meets the requirement"
    upper               a = [T <= U]                    "the interval reaches the requirement"

The position of T is summarised by a piecewise-linear coordinate u with u = 0 at L, u = 1 at P and u = 2 at U.

Prints tables with cluster-bootstrap intervals and writes results/r2_sweep_summary_<tag>.json.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

from clinrevise.stats import diff_ci, fmt_ci, rate_ci  # noqa: E402

TAG = sys.argv[1] if len(sys.argv) > 1 else "medgemma2-e4b-q4km"
NAME = sys.argv[2] if len(sys.argv) > 2 else "r2_sweep"
U_BINS = [-np.inf, -0.5, 0.0, 0.5, 1.0, 1.5, 2.0, 2.5, np.inf]
U_LABELS = ["below L (far)", "below L (near)", "L to P (lower half)", "L to P (upper half)", "P to U (lower half)",
            "P to U (upper half)", "above U (near)", "above U (far)"]  # fmt: skip


def u_coord(t, low, point, high):
    """0 at the lower limit, 1 at the point estimate, 2 at the upper limit; linear in between and beyond."""
    t, low, point, high = (np.asarray(x, dtype=float) for x in (t, low, point, high))
    lo_span = np.maximum(point - low, 1e-9)
    hi_span = np.maximum(high - point, 1e-9)
    return np.where(t <= point, (t - low) / lo_span, np.where(t <= high, 1 + (t - point) / hi_span, 2 + (t - high) / (high - low)))


def load(tag: str, name: str = "r2_sweep") -> pd.DataFrame:
    rows = [json.loads(x) for x in open(ROOT / "runs" / f"{name}_{tag}.jsonl") if x.strip().endswith("}")]
    d = pd.DataFrame(rows)
    d["u"] = u_coord(d.required, d.lower, d.point, d.upper)
    d["u_bin"] = pd.cut(d.u, U_BINS, labels=U_LABELS, right=True)
    d["lower_pos"] = d.lower > 0
    d["item"] = "T" + d.topic_id.astype(str) + "|s" + d.stratum.astype(str) + "|" + d.required.astype(str)
    return d


_SHORT = {"FAVOUR_INTERVENTION": "I", "FAVOUR_COMPARATOR": "C", "INSUFFICIENT_EVIDENCE": "N"}


def order_label(rule_order: list[str]) -> str:
    return "-".join(_SHORT[z] for z in rule_order)


def straddle_pairs(a: pd.DataFrame) -> pd.DataFrame:
    """For each interval with lower limit > 0: the nearest swept threshold at or below the point estimate and the
    nearest above it. One row per interval, with what the model says at each."""
    rows = []
    for (tid, s), g in a[a.lower_pos].groupby(["topic_id", "stratum"]):
        below, above = g[g.required <= g.point].sort_values("required"), g[g.required > g.point].sort_values("required")
        if len(below) and len(above):
            lo, hi = below.iloc[-1], above.iloc[0]
            if lo.required > lo.lower and hi.required < hi.upper:  # both strictly inside the interval: the rule says false at both
                rows.append({"topic_id": tid, "stratum": s, "cluster": lo.cluster, "gap": hi.required - lo.required,
                             "gap_share": (hi.required - lo.required) / (lo.upper - lo.lower), "below": bool(lo.says), "above": bool(hi.says)})  # fmt: skip
    return pd.DataFrame(rows)


def main() -> None:
    d = load(TAG, NAME)
    out: dict = {"model": TAG, "run": NAME, "frames": {}}
    print(f"probes {len(d)}; topics {d.topic_id.nunique()}; clusters {d.cluster.nunique()}; frames {sorted(d.frame.unique())}; "
          f"smallest candidate mass {d.p_candidates.min():.4f}")  # fmt: skip
    wide = {}
    for frame, g in d.groupby("frame"):
        res: dict = {}
        a = g[g.field == "a"].copy()
        b = g[g.field == "b"].copy()
        for x in (a, b):
            x["p_true"] = x["p"].apply(lambda q: q["true"])
            x["says"] = x["p_true"] > 0.5
        print(f"\n================ {frame}: {a.topic_id.nunique()} topics, {a.cluster.nunique()} clusters, {len(a)} thresholds")

        print("\nPredicate a: share of thresholds at which the model says TRUE, by position (percent, 95% interval) [n]")
        rows = []
        for lab in U_LABELS:
            row = {"position of the requirement": lab, "rule says": "true" if lab.startswith("below L") else "false"}
            for name, sub in (("lower limit > 0", a[(a.u_bin == lab) & a.lower_pos]), ("lower limit <= 0", a[(a.u_bin == lab) & ~a.lower_pos])):
                row[name] = f"{fmt_ci(rate_ci(sub, 'says'))} [{len(sub)}]" if len(sub) else "-"
            rows.append(row)
        print(pd.DataFrame(rows).to_string(index=False))
        res["a_by_position"] = rows

        print("\nPredicate a: agreement of the model's answer with each candidate rule (percent, 95% interval)")
        cand = {
            "declared: T <= L": a.required <= a.lower,
            "point: T <= P": a.required <= a.point,
            "significant+point: L > 0 and T <= P": (a.lower > 0) & (a.required <= a.point),
            "upper: T <= U": a.required <= a.upper,
        }
        agree = {}
        for name, rule in cand.items():
            a["_agree"] = a.says == rule
            agree[name] = rate_ci(a, "_agree")
            print(f"   {name:38s} {fmt_ci(agree[name])}")
        a["_decl"] = a.says == cand["declared: T <= L"]
        a["_sig"] = a.says == cand["significant+point: L > 0 and T <= P"]
        dd = diff_ci(a, "_sig", "_decl")
        print(f"   difference, significant+point minus declared: {fmt_ci(dd)} points")
        res["a_agreement"] = {k: v for k, v in agree.items()}
        res["a_sig_minus_declared"] = dd

        # the candidate rules can only differ where the lower limit is above zero; quote agreement there as well
        sub = a[a.lower_pos]
        if len(sub):
            f = (sub.required - sub.lower) / (sub.upper - sub.lower)
            cuts = np.round(np.arange(0.30, 0.96, 0.01), 2)
            frac_acc = [float((sub.says == (f <= c)).mean()) for c in cuts]
            best = int(np.argmax(frac_acc))
            restricted = {name: float((sub.says == rule[sub.index]).mean()) for name, rule in cand.items()}
            print(f"   restricted to the {len(sub)} thresholds with lower limit > 0 ({sub.topic_id.nunique()} topics, {sub.cluster.nunique()} clusters): "
                  + "; ".join(f"{k.split(':')[0]} {100 * v:.1f}" for k, v in restricted.items()))  # fmt: skip
            print(f"   'true while T lies in the lower fraction c of the interval', best c on these thresholds: c = {cuts[best]:.2f} gives {100 * frac_acc[best]:.1f} "
                  "(chosen on the same data, so an upper bound for any fixed-position description)")  # fmt: skip
            res["a_agreement_lower_pos"] = {"n": len(sub), **restricted, "best_fraction": float(cuts[best]), "best_fraction_agreement": frac_acc[best]}

        pos = a[a.lower_pos]
        print(f"\nIntervals with lower limit > 0: {pos.groupby(['topic_id', 'stratum']).ngroups} intervals, "
              f"{pos.topic_id.nunique()} topics, {pos.cluster.nunique()} clusters")  # fmt: skip
        res["lower_pos_support"] = {"intervals": int(pos.groupby(["topic_id", "stratum"]).ngroups), "topics": int(pos.topic_id.nunique()),
                                    "clusters": int(pos.cluster.nunique())}  # fmt: skip
        pair = straddle_pairs(a)
        if len(pair) >= 5:
            print("Predicate a at the two swept thresholds nearest the point estimate (the rule says false at both)")
            print(f"   {len(pair)} intervals; median distance between the two thresholds {pair.gap.median():.1f} points "
                  f"({100 * pair.gap_share.median():.0f}% of the interval width)")  # fmt: skip
            print(f"   says true just below the point estimate: {fmt_ci(rate_ci(pair, 'below'))}")
            print(f"   says true just above the point estimate: {fmt_ci(rate_ci(pair, 'above'))}")
            sd = diff_ci(pair, "below", "above")
            print(f"   difference: {fmt_ci(sd)} points; true then false {int((pair.below & ~pair.above).sum())}, "
                  f"false then true {int((~pair.below & pair.above).sum())}, true at both {int((pair.below & pair.above).sum())}, "
                  f"false at both {int((~pair.below & ~pair.above).sum())}")  # fmt: skip
            res["a_straddle"] = {"n": len(pair), "below": rate_ci(pair, "below"), "above": rate_ci(pair, "above"), "difference": sd,
                                 "median_gap_points": float(pair.gap.median()), "median_gap_share": float(pair.gap_share.median())}  # fmt: skip

        print("\nPredicate b: share of thresholds at which the model says TRUE, by position [n]")
        rows = []
        for lab in U_LABELS:
            sub = b[b.u_bin == lab]
            if len(sub):
                rows.append({"position of the requirement": lab, "rule says": "true" if lab.startswith("above U") else "false",
                             "model says true": f"{fmt_ci(rate_ci(sub, 'says'))} [{len(sub)}]", "mean P(true)": round(float(sub.p_true.mean()), 4)})  # fmt: skip
        print(pd.DataFrame(rows).to_string(index=False))
        res["b_by_position"] = rows

        dec = g[g.field == "decision"].copy()
        if len(dec):
            dec["hat"] = dec["p"].apply(lambda q: max(q, key=q.get))
            dec["ok"] = dec.hat == dec.truth_decision
            print("\nDecision with both correct comparisons written: accuracy by reference decision")
            rows = [{"reference": k, "n": len(s), "correct": fmt_ci(rate_ci(s, "ok"))} for k, s in dec.groupby("truth_decision")]
            print(pd.DataFrame(rows).to_string(index=False))
            res["decision_given_correct"] = rows
            wide[frame, "decision"] = dec.set_index("item")["ok"]

            # one rule order per topic in this run: show what the pooled b and decision figures are made of
            for x in (b, dec):
                x["order"] = x.rule_order.apply(order_label)
            bt, dcmp = b[b.required > b.upper], dec[dec.truth_decision == "FAVOUR_COMPARATOR"]
            rows = []
            for o in sorted(dec.order.unique(), key=lambda z: (z.index("N"), z)):
                x, y = bt[bt.order == o], dcmp[dcmp.order == o]
                rows.append({"order": o, "topics": int(dec[dec.order == o].topic_id.nunique()),
                             "b affirmed where true": f"{int(x.says.sum())} of {len(x)}" if len(x) else "-", "b_rate": float(x.says.mean()) if len(x) else np.nan,
                             "decision correct on comparator items": f"{100 * y.ok.mean():.1f} [{len(y)}]" if len(y) else "-", "d_rate": float(y.ok.mean()) if len(y) else np.nan})  # fmt: skip
            t = pd.DataFrame(rows)
            print("\nBy order of the rule's lines:")
            print(t.drop(columns=["b_rate", "d_rate"]).to_string(index=False))
            print(f"   b affirmed where true: pooled {100 * bt.says.mean():.1f}, orders weighted equally {100 * t.b_rate.mean():.1f}; "
                  f"decision correct on comparator items: pooled {100 * dcmp.ok.mean():.1f}, orders weighted equally {100 * t.d_rate.mean():.1f}")  # fmt: skip
            res["by_rule_order"] = {"rows": rows, "b_pooled": float(bt.says.mean()), "b_equal_weight": float(t.b_rate.mean()),
                                    "decision_pooled": float(dcmp.ok.mean()), "decision_equal_weight": float(t.d_rate.mean())}  # fmt: skip
        a["ok"] = a.says == (a.required <= a.lower)
        b["ok"] = b.says == (b.required > b.upper)
        wide[frame, "a"] = a.set_index("item")["ok"]
        wide[frame, "b"] = b.set_index("item")["ok"]
        res["a_accuracy"] = rate_ci(a, "ok")
        res["b_accuracy"] = rate_ci(b, "ok")
        out["frames"][frame] = res

    frames = sorted({k[0] for k in wide})
    if len(frames) > 1:
        print("\n================ paired comparison of frames on identical numbers (step accuracy, percent)")
        clusters = d.drop_duplicates("item").set_index("item")["cluster"]
        for fld in ("a", "b", "decision"):
            cols = {f: wide[f, fld] for f in frames if (f, fld) in wide}
            if len(cols) < 2:
                continue
            m = pd.DataFrame(cols).dropna().astype(float)
            m["cluster"] = clusters.reindex(m.index)
            line = {f: fmt_ci(rate_ci(m, f)) for f in cols}
            print(f" {fld}: n={len(m)} | " + " | ".join(f"{k}: {v}" for k, v in line.items()))
            if "neutral_min" in cols and "clinical_min" in cols:
                print(f"     neutral_min minus clinical_min: {fmt_ci(diff_ci(m, 'neutral_min', 'clinical_min'))}")
            if "clinical_min" in cols and "clinical_full" in cols:
                print(f"     clinical_min minus clinical_full: {fmt_ci(diff_ci(m, 'clinical_min', 'clinical_full'))}")
    (ROOT / "results").mkdir(exist_ok=True)
    (ROOT / "results" / f"{NAME}_summary_{TAG}.json").write_text(json.dumps(out, indent=1, default=str) + "\n")


if __name__ == "__main__":
    main()
