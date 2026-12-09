"""Analysis of R6 (controlled intervals): what the model's comparisons depend on.

For comparison a ("lower limit >= requirement") the answer as a function of the required benefit T is summarised
by its change point T50: the T at which the probability of "true" crosses one half on the way down, by linear
interpolation between neighbouring swept values. Under the declared rule T50 = L in every series.

    point series   slope of T50 on the point estimate P   (1 = follows the point estimate, 0 = ignores it)
    upper series   slope of T50 on the upper limit U      (0 = ignores the upper limit)
    gate series    share of thresholds with L < T < P at which the model says "true", by L

There are no clusters here: every number is an exact probability for one prompt, and the spread shown is across the
three orders of the rule's lines.

Series are selected by the interval itself, not by the label stored with a probe: the experiment stores an interval
that belongs to two series once (L = 1, P = 5, U = 13 is in both `point` and `upper`).

    python analysis/r6_controlled.py [model tag] [run name = r6_controlled] [design = d1] [wording = v1]

The change point used here (an interpolated crossing of one half) is the one of the development entry R6. The
confirmatory replication uses another, defined for every curve shape (the area under the curve; analysis/confirm.py,
protocol section 6). On the confirmatory file this script is descriptive only.

Prints tables and writes results/r6_controlled_summary_<tag>.json.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

import importlib.util  # noqa: E402

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

# the experiment file has the same name as this one: load it by path
_spec = importlib.util.spec_from_file_location("r6_controlled_experiment", ROOT / "experiments" / "r6_controlled.py")
_exp = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_exp)

TAG = sys.argv[1] if len(sys.argv) > 1 else "medgemma2-e4b-q4km"
NAME = sys.argv[2] if len(sys.argv) > 2 else "r6_controlled"
DESIGN = sys.argv[3] if len(sys.argv) > 3 else "d1"
WORDING = sys.argv[4] if len(sys.argv) > 4 else "v1"
SERIES = _exp.DESIGNS[DESIGN]["series"]

BY = {"point": "point", "upper": "upper", "gate": "lower"}


def load(tag: str, name: str = "r6_controlled") -> pd.DataFrame:
    rows = []
    with open(ROOT / "runs" / f"{name}_{tag}.jsonl", encoding="utf-8", errors="replace") as fh:
        for x in fh:
            try:
                rows.append(json.loads(x))
            except json.JSONDecodeError:
                continue  # a torn line
    d = pd.DataFrame(rows)
    # A file may hold several wordings of the prompt (the confirmatory file does). The tables below are for one
    # wording, the benchmark's; rows of another wording are never pooled with it.
    if "wording" in d:
        d = d[d["wording"].fillna("v1") == WORDING].copy()
    d["p_true"] = d["p"].apply(lambda q: q.get("true", np.nan))
    d["says"] = d["p_true"] > 0.5
    return d


def in_series(d: pd.DataFrame, series: str, display: str) -> pd.DataFrame:
    """Rows whose interval belongs to ``series``. In the `interval` display the point estimate is not shown, so
    membership is by the two limits and the `point` series is a single interval.
    """
    if display == "full":
        keys = set(SERIES[series])
        return d[[(lo, p, u) in keys for lo, p, u in zip(d.lower, d.point, d.upper, strict=True)]]
    keys2 = {(lo, u) for lo, _, u in SERIES[series]}
    return d[[(lo, u) in keys2 for lo, u in zip(d.lower, d.upper, strict=True)]]


def t50(t: np.ndarray, p: np.ndarray, low: float) -> tuple[float, str]:
    """Where P(true) first crosses 0.5 going down, searching upward from the lower limit, and the shape of the curve:
    "rule" (already false at the first threshold above L and never true again: T50 = L), "falls" (one crossing),
    "never falls" (T50 undefined), "returns" (false then true again at a larger T: T50 is the first crossing only).
    """
    order = np.argsort(t)
    t, p = t[order], p[order]
    above = t > low
    t, p = t[above], p[above]
    if len(t) == 0:
        return float("nan"), "no thresholds"
    says = p > 0.5
    if not says.any():
        return float(low), "rule"
    if says.all():
        return float("nan"), "never falls"
    first_false = int(np.argmin(says))
    shape = "returns" if says[first_false:].any() else "falls"
    if first_false == 0:
        return float(low), shape
    i = first_false
    return float(t[i - 1] + (p[i - 1] - 0.5) / (p[i - 1] - p[i]) * (t[i] - t[i - 1])), shape


def change_points(a: pd.DataFrame, by: str) -> pd.DataFrame:
    rows = []
    for (v, oi), g in a.groupby([by, "order_index"]):
        x, shape = t50(g.required.to_numpy(), g.p_true.to_numpy(), float(g.lower.iloc[0]))
        rows.append({by: v, "order": int(oi), "t50": x, "shape": shape})
    return pd.DataFrame(rows)


def slope(cp: pd.DataFrame, by: str) -> dict:
    out = {}
    for oi, g in cp.dropna(subset=["t50"]).groupby("order"):
        if g[by].nunique() >= 3:
            out[int(oi)] = float(np.polyfit(g[by], g.t50, 1)[0])
    vals = list(out.values())
    return {"per_order": out, "mean": float(np.mean(vals)) if vals else None, "min": min(vals, default=None),
            "max": max(vals, default=None), "levels_used": int(cp.dropna(subset=["t50"])[by].nunique()), "levels": int(cp[by].nunique())}  # fmt: skip


def curve_table(a: pd.DataFrame, by: str) -> pd.DataFrame:
    return (100 * a.pivot_table(index=by, columns="required", values="p_true", aggfunc="mean")).round(0)


def main() -> None:
    d = load(TAG, NAME)
    out: dict = {"model": TAG, "run": NAME, "design": DESIGN, "probes": len(d)}
    print(f"probes {len(d)}; displays {sorted(d.display.unique())}; smallest candidate mass {d.p_candidates.min():.4f}")
    pd.set_option("display.width", 250)

    for display in [x for x in ("full", "interval") if x in set(d.display)]:
        g = d[d.display == display]
        a = g[g.field == "a"]
        res: dict = {}
        print(f"\n================ display: {display}")
        for series, by in BY.items():
            s = in_series(a, series, display)
            if s.empty or (display == "interval" and series == "point" and s[["lower", "upper"]].drop_duplicates().shape[0] == 1 and by == "point"):
                if not s.empty:  # one interval, no point estimate shown: print the curve only
                    cp = change_points(s.assign(point=0.0), "point")
                    print("\nseries `point` (one interval, L = 1, U = 13; no point estimate in the prompt): mean P(a = true) in percent by T")
                    print(curve_table(s.assign(point=0.0), "point").to_string())
                    print("change point T50 by rule order:", {int(r.order): (None if r.t50 != r.t50 else round(r.t50, 2)) for r in cp.itertuples()}, "| shapes", cp["shape"].value_counts().to_dict())
                    res["point"] = {"t50": {int(r.order): (None if r.t50 != r.t50 else round(r.t50, 3)) for r in cp.itertuples()}}
                continue
            print(f"\nseries `{series}`: mean P(a = true) in percent, rows = {by}, columns = required benefit T")
            print(curve_table(s, by).to_string())
            cp = change_points(s, by)
            piv = cp.pivot_table(index=by, columns="order", values="t50", dropna=False)
            print(f"change point T50 by {by} (one column per rule order; NaN = the answer never falls):")
            print(piv.round(2).to_string())
            shapes = cp["shape"].value_counts().to_dict()
            print(f"curve shapes over {len(cp)} curves: {shapes}")
            res[series] = {"t50": {str(k): [None if v != v else round(v, 3) for v in row] for k, row in zip(piv.index, piv.to_numpy(), strict=True)}, "shapes": shapes}
            if series in ("point", "upper"):
                sl = slope(cp, by)
                res[series]["slope"] = sl
                if sl["mean"] is not None:
                    print(f"slope of T50 on {by}: {sl['mean']:.2f} (orders: {sl['min']:.2f} to {sl['max']:.2f}); "
                          f"{sl['levels_used']} of {sl['levels']} levels have a defined change point in some order")  # fmt: skip
            if series == "gate":
                inside = s[(s.required > s.lower) & (s.required < s.point)]
                tab = inside.groupby("lower").agg(n=("says", "size"), says_true=("says", "mean"), mean_p=("p_true", "mean"))
                common = sorted(set.intersection(*[set(x.required) for _, x in inside.groupby("lower")]))
                tab["same_T"] = inside[inside.required.isin(common)].groupby("lower").says.mean()
                for c in ("says_true", "same_T"):
                    tab[c] = (100 * tab[c]).round(1)
                tab["mean_p"] = tab.mean_p.round(3)
                print(f"thresholds with L < T < P: share at which the model says true, by lower limit (same_T: only T in {common}, present for every L)")
                print(tab.to_string())
                res[series]["inside_by_lower"] = {str(k): {"n": int(r.n), "says_true_pct": float(r.says_true), "same_T_pct": float(r.same_T), "mean_p": float(r.mean_p)} for k, r in tab.iterrows()}
        acc_a = float((a.says == a.truth_a).mean())
        print(f"\ncomparison a correct at {100 * acc_a:.1f}% of {len(a)} probes (all intervals of this display)")
        res["a_accuracy"] = acc_a

        b = g[g.field == "b"]
        if len(b):
            bt = b[b.truth_b]
            print(f"comparison b: says true at {100 * bt.says.mean():.1f}% of the {len(bt)} probes where it is true, "
                  f"{100 * b[~b.truth_b].says.mean():.1f}% of the {len(b) - len(bt)} where it is false")  # fmt: skip
            by_order = {int(k): round(float(v), 1) for k, v in (100 * bt.groupby("order_index").says.mean()).items()}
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
        for name, truth, limit in (("a", "truth_a", "lower"), ("b", "truth_b", "upper")):
            s = bare[bare.field == name]
            ok = s.says == s[truth]
            wrong = s[~ok]
            print(f"comparison {name}: correct at {100 * ok.mean():.1f}% of {len(s)}; errors: "
                  + (", ".join(f"({getattr(r, limit):g} vs {r.required:g}: says {str(bool(r.says)).lower()})" for r in wrong.itertuples()) or "none"))  # fmt: skip
            res[name] = {"n": len(s), "accuracy": float(ok.mean()), "errors": len(wrong)}
            # the same pairs of numbers in context, each pair counted once (mean over the prompts that contain it)
            for display in [x for x in ("full", "interval") if x in set(d.display)]:
                ctx = d[(d.display == display) & (d.field == name)].assign(ok=lambda x, truth=truth: x.says == x[truth])
                per_pair = ctx.groupby([limit, "required"]).ok.mean()
                pairs = [(getattr(r, limit), r.required) for r in s.itertuples()]
                have = [p for p in pairs if p in per_pair.index]
                if have:
                    m = float(np.mean([per_pair[p] for p in have]))
                    print(f"   the same {len(have)} pairs in the `{display}` display, each pair weighted once: {100 * m:.1f}%")
                    res[name][f"{display}_same_pairs"] = m
        out["bare"] = res

    (ROOT / "results").mkdir(exist_ok=True)
    (ROOT / "results" / f"{NAME}_summary_{TAG}.json").write_text(json.dumps(out, indent=1, default=str) + "\n")


if __name__ == "__main__":
    main()
