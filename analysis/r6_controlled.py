"""Analysis of R6 (controlled intervals): what the model's comparisons depend on.

For comparison a ("lower limit >= requirement") the answer as a function of the required benefit T is summarised
by its change point T50: the T at which the probability of "true" crosses one half on the way down, by linear
interpolation between neighbouring swept values. Under the declared rule T50 = L in every series.

    point series   slope of T50 on the point estimate P   (1 = follows the point estimate, 0 = ignores it)
    upper series   slope of T50 on the upper limit U      (0 = ignores the upper limit)
    gate series    share of thresholds with L < T < P at which the model says "true", by L

There are no clusters here: every number is an exact probability for one prompt, and the spread shown is across the
three orders of the rule's lines.

    python analysis/r6_controlled.py [model tag]

Prints tables and writes results/r6_controlled_summary_<tag>.json.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

TAG = sys.argv[1] if len(sys.argv) > 1 else "medgemma2-e4b-q4km"


def load(tag: str) -> pd.DataFrame:
    rows = [json.loads(x) for x in open(ROOT / "runs" / f"r6_controlled_{tag}.jsonl") if x.strip().endswith("}")]
    d = pd.DataFrame(rows)
    d["p_true"] = d["p"].apply(lambda q: q.get("true", np.nan))
    d["says"] = d["p_true"] > 0.5
    return d


def t50(t: np.ndarray, p: np.ndarray, low: float) -> float:
    """Where P(true) crosses 0.5 going down, searching upward from the lower limit. Equal to the lower limit (the
    declared rule) when the answer is already "false" at the first threshold above it; NaN if it never falls.
    """
    order = np.argsort(t)
    t, p = t[order], p[order]
    above = t > low
    t, p = t[above], p[above]
    if len(t) == 0:
        return float("nan")
    if p[0] <= 0.5:
        return float(low)
    for i in range(1, len(t)):
        if p[i] <= 0.5 < p[i - 1]:
            return float(t[i - 1] + (p[i - 1] - 0.5) / (p[i - 1] - p[i]) * (t[i] - t[i - 1]))
    return float("nan")


def change_points(a: pd.DataFrame, by: str) -> pd.DataFrame:
    rows = []
    for (v, oi), g in a.groupby([by, "order_index"]):
        rows.append({by: v, "order": int(oi), "t50": t50(g.required.to_numpy(), g.p_true.to_numpy(), float(g.lower.iloc[0]))})
    return pd.DataFrame(rows)


def slope(cp: pd.DataFrame, by: str) -> dict:
    out = {}
    for oi, g in cp.dropna().groupby("order"):
        if g[by].nunique() >= 3:
            out[int(oi)] = float(np.polyfit(g[by], g.t50, 1)[0])
    vals = list(out.values())
    return {"per_order": out, "mean": float(np.mean(vals)) if vals else None, "min": min(vals, default=None), "max": max(vals, default=None)}


def curve_table(a: pd.DataFrame, by: str) -> pd.DataFrame:
    return (100 * a.pivot_table(index=by, columns="required", values="p_true", aggfunc="mean")).round(0)


def main() -> None:
    d = load(TAG)
    out: dict = {"model": TAG, "probes": len(d)}
    print(f"probes {len(d)}; displays {sorted(d.display.unique())}; smallest candidate mass {d.p_candidates.min():.4f}")
    pd.set_option("display.width", 250)

    for display in [x for x in ("full", "interval") if x in set(d.display)]:
        g = d[d.display == display]
        a = g[g.field == "a"]
        res: dict = {}
        print(f"\n================ display: {display}")
        for series, by in (("point", "point"), ("upper", "upper"), ("gate", "lower")):
            s = a[a.series == series]
            if display == "interval" and series == "point":
                s = s[s.point == s.point.min()]  # the point estimate is not shown: one interval
            if s.empty:
                continue
            print(f"\nseries `{series}`: mean P(a = true) in percent, rows = {by}, columns = required benefit T")
            print(curve_table(s, by).to_string())
            cp = change_points(s, by)
            piv = cp.pivot_table(index=by, columns="order", values="t50")
            print(f"change point T50 by {by} (one column per rule order):")
            print(piv.round(2).to_string())
            res[series] = {"t50": {str(k): [None if v != v else round(v, 3) for v in row] for k, row in zip(piv.index, piv.to_numpy(), strict=True)}}
            if series in ("point", "upper") and not (display == "interval" and series == "point"):
                sl = slope(cp, by)
                res[series]["slope"] = sl
                if sl["mean"] is not None:
                    print(f"slope of T50 on {by}: {sl['mean']:.2f} (orders: {sl['min']:.2f} to {sl['max']:.2f})")
            if series == "gate":
                inside = s[(s.required > s.lower) & (s.required < s.point)]
                tab = inside.groupby("lower").agg(n=("says", "size"), says_true=("says", "mean"), mean_p=("p_true", "mean"))
                tab["says_true"] = (100 * tab.says_true).round(1)
                tab["mean_p"] = tab.mean_p.round(3)
                print("thresholds with L < T < P: share at which the model says true, by lower limit")
                print(tab.to_string())
                res[series]["inside_by_lower"] = {str(k): {"n": int(r.n), "says_true_pct": float(r.says_true), "mean_p": float(r.mean_p)} for k, r in tab.iterrows()}
        acc_a = float((a.says == a.truth_a).mean())
        print(f"\ncomparison a correct at {100 * acc_a:.1f}% of {len(a)} probes")
        res["a_accuracy"] = acc_a

        b = g[g.field == "b"]
        if len(b):
            bt = b[b.truth_b]
            print(f"comparison b: says true at {100 * bt.says.mean():.1f}% of the {len(bt)} probes where it is true, "
                  f"{100 * b[~b.truth_b].says.mean():.1f}% of the {len(b) - len(bt)} where it is false")  # fmt: skip
            by_order = (100 * bt.groupby("order_index").says.mean()).round(1).to_dict()
            bt = bt.assign(excess=pd.cut(bt.required - bt.upper, [0, 1, 3, 8, 40]))
            by_gap = (100 * bt.groupby("excess", observed=True).says.mean()).round(1)
            print(f"   where true, by rule order {by_order}; by distance of T above U: {({str(k): v for k, v in by_gap.items()})}")
            res["b"] = {"true_affirmed": float(bt.says.mean()), "false_affirmed": float(b[~b.truth_b].says.mean()), "by_order": by_order}
        dec = g[g.field == "decision"].copy()
        if len(dec):
            dec["hat"] = dec["p"].apply(lambda q: max(q, key=q.get))
            dec["ok"] = dec.hat == dec.truth_decision
            tab = (100 * dec.pivot_table(index="truth_decision", columns="order_index", values="ok", aggfunc="mean")).round(1)
            print("decision with both correct comparisons written: percent correct, by reference decision and rule order")
            print(tab.to_string())
            res["decision_given_correct"] = {str(k): {str(c): float(v) for c, v in row.items()} for k, row in tab.iterrows()}
        out[display] = res

    bare = d[d.display == "bare"]
    if len(bare):
        print("\n================ display: bare (two numbers and one comparison)")
        res = {}
        for name, truth in (("a", "truth_a"), ("b", "truth_b")):
            s = bare[bare.field == name]
            ok = s.says == s[truth]
            wrong = s[~ok]
            print(f"comparison {name}: correct at {100 * ok.mean():.1f}% of {len(s)}; errors: "
                  + (", ".join(f"({r.lower if name == 'a' else r.upper:g} vs {r.required:g}: says {str(bool(r.says)).lower()})" for r in wrong.itertuples()) or "none"))  # fmt: skip
            res[name] = {"n": len(s), "accuracy": float(ok.mean()), "errors": len(wrong)}
        out["bare"] = res

        # the same pairs of numbers in context: comparison a in `full`, restricted to pairs also asked bare
        if "full" in set(d.display):
            fa = d[(d.display == "full") & (d.field == "a")]
            print(f"for reference, comparison a in the full display is correct at {100 * (fa.says == fa.truth_a).mean():.1f}% of {len(fa)} probes")

    (ROOT / "results").mkdir(exist_ok=True)
    (ROOT / "results" / f"r6_controlled_summary_{TAG}.json").write_text(json.dumps(out, indent=1, default=str) + "\n")


if __name__ == "__main__":
    main()
