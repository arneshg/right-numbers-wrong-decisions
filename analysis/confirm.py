"""The analysis of the confirmatory pipeline (docs/PROTOCOL.md), run unchanged on the development rehearsal and on
the held-out outputs of experiments/confirm.py.

    python analysis/confirm.py --split dev --fmt v3m [--tag medgemma2-e4b-q4km]

Rules that hold for every number printed here (protocol sections 6 and 7):

* Every interval is a percentile cluster bootstrap and is given for two units of inference, the evidence cluster and
  the source review. A criterion is met only if it is met under both.
* Criteria are judged on observed values, one-sided: the primary hypothesis at 2.5% (the end of a 95% interval), the
  four key secondary hypotheses at 0.625% each (the end of a 98.75% interval, 20,000 resamples).
* A criterion needs at least 20 contributing units under each unit of inference; otherwise the hypothesis is "not
  tested". A rate of exactly 0% or 100% has no bootstrap interval: its criterion is then decided by the exact
  one-sided binomial bound on the number of contributing units, each counted once.
* An invalid or missing answer is wrong. Rows are de-duplicated by call id (the first is kept).
* The hypotheses are not evaluated unless every planned call of the three confirmatory stages is present.

Prints the results in the order of the protocol and writes results/confirm_<split>_summary_<tag>.json.
The functions that decide a hypothesis take data frames and return dictionaries, and are tested on synthetic data in
which each hypothesis is once true and once false (tests/test_confirm_analysis.py).
"""

from __future__ import annotations

import argparse
import importlib.util
import json
import re
import sys
import warnings
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

from clinrevise.stats import (  # noqa: E402
    boot,
    bsra_ci,
    bsra_diff_ci,
    cluster_totals,
    diff_ci,
    fmt_ci,
    rate_ci,
    reference_lines,
    standardised_rate_ci,
    update_type_line,
)

UNITS = ("cluster", "review")
FAVOUR = {"comparator": 0, "insufficient": 1, "intervention": 2}
SHORT = {"intervention": "I", "comparator": "C", "insufficient": "N"}
KEY = {"level": 0.9875, "n_boot": 20000}  # the key secondary hypotheses
MIN_UNITS = 20
GENERIC = "v1r"  # the default object with a free-text reasoning field in front (the generic remedy)
RESTORE_LEVEL = 0.90
CONTEXT_MARGIN = 0.05


# ------------------------------------------------------------------------------------------------ small tools
def read(path: Path) -> pd.DataFrame:
    if not path.exists():
        return pd.DataFrame()
    with open(path, encoding="utf-8") as fh:
        d = pd.DataFrame([json.loads(x) for x in fh if x.strip().endswith("}")])
    return d.drop_duplicates("call_id", keep="first") if len(d) else d


def topic_table() -> pd.DataFrame:
    rows = []
    for line in (ROOT / "benchmark" / "topics.jsonl").read_text(encoding="utf-8").splitlines():
        t = json.loads(line)
        bad = sum(1 for s in t["studies"] if (m := re.search(r"(19|20)\d{2}", s["name"])) and int(m.group(0)) != int(s["year"]))
        rows.append({"topic_id": t["topic_id"], "split": t["split"], "cluster": t["cluster"], "review": f"R{t['source_ma_id']}", "year_conflict": bad >= 2})
    return pd.DataFrame(rows)


def both(fn, *args, **kw) -> dict:
    return {u: fn(*args, cluster=u, **kw) for u in UNITS}


def show(label: str, res: dict, pct: bool = True) -> None:
    print(f"   {label}: " + " | ".join(f"by {u} {fmt_ci(res[u], pct=pct)}" for u in UNITS))


def units_in(df: pd.DataFrame) -> dict:
    return {u: int(df[u].nunique()) for u in UNITS}


def end_above(res: dict, value: float) -> bool:
    return all(res[u][1] == res[u][1] and res[u][1] > value for u in UNITS)


def end_below(res: dict, value: float) -> bool:
    return all(res[u][2] == res[u][2] and res[u][2] < value for u in UNITS)


def rate_above(df: pd.DataFrame, col: str, value: float, **kw) -> dict:
    """Is the rate of ``col`` above ``value``? Bootstrap interval, or the exact binomial bound when the rate is 0 or 1.
    """
    n_units = units_in(df)
    out: dict = {"n": len(df), "units": n_units, "rate": float(df[col].mean()) if len(df) else float("nan")}
    if len(df) == 0 or min(n_units.values()) < MIN_UNITS:
        return {**out, "tested": False, "met": False, "why": f"fewer than {MIN_UNITS} contributing units"}
    res = both(rate_ci, df, col, **kw)
    out["interval"] = res
    if out["rate"] in (0.0, 1.0):  # no bootstrap interval: every unit points the same way
        alpha = (1 - kw.get("level", 0.95)) / 2
        p = {u: 0.5 ** n_units[u] for u in UNITS}  # chance that all k units agree if each were a coin at one half
        out.update(tested=True, exact_p=p, met=bool(out["rate"] == 1.0 and value <= 0.5 and all(v <= alpha for v in p.values())))
        return out
    return {**out, "tested": True, "met": end_above(res, value)}


def stratum(truth: dict, point: float) -> str:
    if truth["required"] <= truth["lower"]:
        return "E"
    if truth["required"] > truth["upper"]:
        return "C"
    if truth["required"] <= point:
        return "A" if truth["lower"] > 0 else "B"
    return "D"


# ------------------------------------------------------------------------------------------------ items
def item_table(gen: pd.DataFrame, fmt: str, control: str, topics: pd.DataFrame) -> pd.DataFrame:
    """One row per patient: the fresh answers of the three formats at the revised version, and the earlier answers."""
    gen = gen.copy()
    gen["item"] = gen.scenario_id + "|" + gen.pid
    for c in ("valid", "decision_ok", "read_ok", "a_ok", "b_ok", "rule_consistent"):
        gen[c] = gen[c].fillna(False).astype(bool)
    base = gen[(gen.v == 1) & (gen.fmt == "v1")].set_index("item")
    w = base[["scenario_id", "pid", "topic_id", "kind", "ref_decision", "prev_ref_decision", "rule_order", "arr_point", "truth", "margin_class"]].copy()
    w["role"] = np.where(w.ref_decision != w.prev_ref_decision, "affected", "unaffected")
    w["position"] = w.rule_order.apply(lambda r: ("first", "second", "last")[list(r).index("insufficient")])
    w["stratum_label"] = [stratum(t, p) for t, p in zip(w.truth, w.arr_point, strict=True)]
    for name, f in (("v1", "v1"), ("F", fmt), ("K", control), ("R", GENERIC)):
        g1 = gen[(gen.v == 1) & (gen.fmt == f)].set_index("item")
        w[f"ok_{name}"] = g1.decision_ok.reindex(w.index).fillna(False).astype(bool)
        w[f"valid_{name}"] = g1.valid.reindex(w.index).fillna(False).astype(bool)
        w[f"dec_{name}"] = g1.decision.reindex(w.index) if "decision" in g1 else None
        w[f"tok_{name}"] = g1.gen_tokens.reindex(w.index)
        w[f"ptok_{name}"] = g1.prompt_tokens.reindex(w.index)
        w[f"sec_{name}"] = ((g1.prompt_ms + g1.gen_ms) / 1000).reindex(w.index) if {"prompt_ms", "gen_ms"} <= set(g1.columns) else np.nan
        for c in ("read_ok", "a_ok", "b_ok", "rule_consistent"):
            w[f"{c}_{name}"] = g1[c].reindex(w.index).fillna(False).astype(bool)
        g0 = gen[(gen.v == 0) & (gen.fmt == f)].set_index("item")
        w[f"init_{name}"] = g0.decision_ok.reindex(w.index).fillna(False).astype(bool)
        w[f"decv0_{name}"] = g0.decision.reindex(w.index) if "decision" in g0 and len(g0) else None
    return w.reset_index().merge(topics[["topic_id", "cluster", "review", "year_conflict"]], on="topic_id", how="left")


def h1(w: pd.DataFrame) -> dict:
    """Primary: BSRA of the chosen format minus BSRA of the default, same items, fresh, at the revised version."""
    d = both(bsra_diff_ci, w, "ok_F", "ok_v1")
    lines = reference_lines(w)
    best_line = max((v[2] for v in lines.values() if v[2] == v[2]), default=float("nan"))  # undefined without both roles
    f = {"bsra": both(bsra_ci, w, "ok_F"), "revision": both(rate_ci, w[w.role == "affected"], "ok_F"), "preservation": both(rate_ci, w[w.role == "unaffected"], "ok_F")}
    met = min(units_in(w).values()) >= MIN_UNITS and end_above(d, 0.0)
    restore = met and all(end_above(f[k], RESTORE_LEVEL) for k in f) and end_above(f["bsra"], best_line)
    return {"difference": d, "met": bool(met), "format": f, "best_model_free_line": best_line, "restores_the_rule": bool(restore), "units": units_in(w),
            "sentence": ("under the chosen format the decisions follow the stated rule" if restore else "the chosen format is more accurate than the default" if met
                         else "no difference between the formats was confirmed")}  # fmt: skip


def control_contrast(w: pd.DataFrame) -> dict:
    d = both(bsra_diff_ci, w, "ok_F", "ok_K")
    return {"difference": d, "condition_is_the_active_ingredient": bool(end_above(d, 0.0)), "control": both(bsra_ci, w, "ok_K")}


def generic_contrast(w: pd.DataFrame) -> dict:
    """The chosen format against the generic remedy (a free-text reasoning field before the default object)."""
    d = both(bsra_diff_ci, w, "ok_F", "ok_R")
    verdict = "more accurate than" if end_above(d, 0.0) else "less accurate than" if end_below(d, 0.0) else "not distinguished from"
    return {"difference": d, "verdict": f"the chosen format is {verdict} the generic reasoning field", "generic": both(bsra_ci, w, "ok_R"),
            "revision": both(rate_ci, w[w.role == "affected"], "ok_R"), "preservation": both(rate_ci, w[w.role == "unaffected"], "ok_R"),
            "accuracy": both(rate_ci, w, "ok_R")}  # fmt: skip


def h4(w: pd.DataFrame) -> dict:
    """Direction of the default format's errors where both directions exist: items whose reference is "insufficient"."""
    err = w[(w.ref_decision == "insufficient") & ~w.ok_v1 & w.valid_v1].copy()
    err["to_intervention"] = err.dec_v1 == "intervention"
    out = {"errors": len(err), "to_intervention": int(err.to_intervention.sum()), "to_comparator": int((err.dec_v1 == "comparator").sum())}
    if len(err) < 30:
        return {**out, "tested": False, "met": False, "why": "fewer than 30 such errors"}
    return {**out, **rate_above(err, "to_intervention", 0.5, **KEY)}


def h5(w: pd.DataFrame, seq: pd.DataFrame, fmt: str, line: tuple[float, float, float]) -> dict:
    """Revision in context, chosen format: above the evidence-blind line, and not disturbed by the history."""
    s = seq[seq.fmt == fmt].assign(item=lambda x: x.scenario_id + "|" + x.pid).set_index("item")
    x = w.set_index("item").copy()
    x["seq_ok"] = s.decision_ok.reindex(x.index).fillna(False).astype(bool)  # no call (invalid earlier answer) counts as wrong
    b = both(bsra_ci, x, "seq_ok", **KEY)
    d = both(diff_ci, x.astype({"seq_ok": float, "ok_F": float}), "seq_ok", "ok_F", **KEY)
    enough = min(units_in(x).values()) >= MIN_UNITS
    return {"bsra_sequential": b, "line": line, "above_line": bool(enough and end_above(b, line[2])), "minus_fresh": d,
            "not_disturbed": bool(enough and end_above(d, -CONTEXT_MARGIN)), "missing_calls": int(x.index.difference(s.index).size),
            "met": bool(enough and end_above(b, line[2]) and end_above(d, -CONTEXT_MARGIN))}  # fmt: skip


# ------------------------------------------------------------------------------------------------ sweep
def sweep_frames(sw: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    a, b = sw[sw.field == "a"].copy(), sw[sw.field == "b"].copy()
    for x in (a, b):
        x["says"] = x.p.apply(lambda q: q["true"] > 0.5)  # "affirmed": probability of "true" above one half
    return a, b


def _two_rates(df: pd.DataFrame, mask: np.ndarray, **kw) -> dict:
    s = df.says.astype(float).to_numpy()
    return {u: boot(cluster_totals(df, {"n1": s * mask, "d1": mask.astype(float), "n0": s * ~mask, "d0": (~mask).astype(float)}, u),
                    lambda t: t["n1"] / t["d1"] - t["n0"] / t["d0"], **kw) for u in UNITS}  # fmt: skip


def h2(a: pd.DataFrame) -> dict:
    """Comparison a on real evidence: wrongly affirmed below the point estimate, not above it, and not without the gate.
    """
    inside = a[(a.required > a.lower) & (a.required <= a.upper)]  # the rule says false
    pos, neg = inside[inside.lower > 0], inside[inside.lower <= 0]
    p_in_df, p_out_df = pos[pos.required <= pos.point], pos[pos.required > pos.point]
    neg_in = neg[neg.required <= neg.point]
    out = {"n": {"in": len(p_in_df), "out": len(p_out_df), "gate": len(neg_in)}, "units": units_in(pos),
           "affirmed": {"in": int(p_in_df.says.sum()), "out": int(p_out_df.says.sum()), "gate": int(neg_in.says.sum())}}  # fmt: skip
    if min(units_in(pos).values()) < MIN_UNITS or len(p_in_df) == 0 or len(p_out_df) == 0 or len(neg_in) == 0:
        return {**out, "tested": False, "met": False, "why": f"fewer than {MIN_UNITS} units with a lower limit above zero"}
    p_in, p_out, p_gate = both(rate_ci, p_in_df, "says", **KEY), both(rate_ci, p_out_df, "says", **KEY), both(rate_ci, neg_in, "says", **KEY)
    low = pd.concat([p_in_df.assign(_g=True), neg_in.assign(_g=False)])
    gate = _two_rates(low, low._g.to_numpy(), **KEY)
    c = {"p_in above one half": end_above(p_in, 0.5), "p_out below one half": end_below(p_out, 0.5), "p_in above the same share without the gate": end_above(gate, 0.0)}
    return {**out, "tested": True, "p_in": p_in, "p_out": p_out, "p_in_lower_limit_not_above_zero": p_gate, "gate_difference": gate, "conditions": c, "met": all(c.values())}


def h3(b: pd.DataFrame) -> dict:
    """Comparison b on real evidence: affirmed at fewer than half of the thresholds where it is true."""
    bt = b[b.required > b.upper]
    out = {"n": len(bt), "units": units_in(bt), "false_affirmed": [int(b[b.required <= b.upper].says.sum()), int((b.required <= b.upper).sum())]}
    if min(units_in(bt).values()) < MIN_UNITS:
        return {**out, "tested": False, "met": False, "why": f"fewer than {MIN_UNITS} contributing units"}
    p = both(rate_ci, bt, "says", **KEY)
    return {**out, "tested": True, "p_b": p, "met": end_below(p, 0.5)}


# ------------------------------------------------------------------------------------------------ controlled
def change_point(t: np.ndarray, p: np.ndarray, low: float) -> float:
    """The lower limit plus the area under P(true) above it (trapezoid over the swept requirements). For an answer that
    steps from "true" to "false" at one requirement this is that requirement; it is defined for every shape, and
    equals the lower limit under the declared rule.
    """
    order = np.argsort(t)
    t, p = t[order], p[order]
    m = t > low
    t, p = t[m], p[m]
    if len(t) == 0:
        return float("nan")
    xs, ys = np.concatenate([[low], t]), np.concatenate([[p[0]], p])
    return float(low + np.sum(0.5 * (ys[1:] + ys[:-1]) * np.diff(xs)))


def controlled(d: pd.DataFrame, series: dict) -> dict:
    """The pre-specified replication on the second set of controlled values (display with the point estimate)."""
    a = d[(d.field == "a") & (d.display == "full")].copy()
    a["p_true"] = a.p.apply(lambda q: q["true"])
    a["says"] = a.p_true > 0.5

    def member(name: str) -> pd.DataFrame:
        keys = set(series[name])
        return a[[(lo, p, u) in keys for lo, p, u in zip(a.lower, a.point, a.upper, strict=True)]]

    out: dict = {}
    slopes = {}
    for name, by in (("point", "point"), ("upper", "upper")):
        rows = []
        for (v, oi), g in member(name).groupby([by, "order_index"]):
            rows.append({by: v, "order": int(oi), "cp": change_point(g.required.to_numpy(), g.p_true.to_numpy(), float(g.lower.iloc[0])),
                         "never_falls": bool(g.sort_values("required").says.iloc[-1]),
                         "returns": bool((np.diff(g.sort_values("required").says.astype(int)) > 0).any())})  # fmt: skip
        cp = pd.DataFrame(rows)
        slopes[name] = {int(oi): float(np.polyfit(g[by], g.cp, 1)[0]) for oi, g in cp.groupby("order") if g[by].nunique() == 5}
        out[f"{name}_series"] = {"change_points": {f"{r[by]:g}|o{r['order']}": round(r["cp"], 3) for r in rows}, "slope_by_order": slopes[name],
                                 "never_falls": int(cp.never_falls.sum()), "returns": int(cp.returns.sum())}  # fmt: skip
        if name == "point":
            out["mean_distance_from_point_estimate"] = float((cp.cp - cp["point"]).abs().mean())
            never = int(cp.never_falls.sum())
    g = member("gate")
    inner = g[(g.required > g.lower) & (g.required <= g.point - 1)]
    gate = {float(low): [int(x.says.sum()), len(x)] for low, x in inner.groupby("lower")}
    c = {
        "slope on the point estimate at least 0.8 in each order": len(slopes["point"]) == 3 and all(v >= 0.8 for v in slopes["point"].values()) and never == 0,
        "slope on the upper limit at most 0.2 in each order": len(slopes["upper"]) == 3 and all(abs(v) <= 0.2 for v in slopes["upper"].values()),
        "change point within 1.5 points of the point estimate on average": out["mean_distance_from_point_estimate"] <= 1.5,
        "gate: all but at most one probe affirmed for each lower limit above zero, and none but at most one otherwise":
            all((n - k <= 1) if low > 0 else (k <= 1) for low, (k, n) in gate.items()),
    }  # fmt: skip
    return {**out, "gate": {f"{k:g}": v for k, v in gate.items()}, "conditions": c, "met": all(c.values())}


def report_controlled(ctl: pd.DataFrame, series: dict, out: dict, heading: str, replication: bool = True) -> None:
    """Print and store the four numbers of the replication for every wording present, and comparison b beside them.

    ``series`` maps the three series to their (lower, point estimate, upper) triples. Only the benchmark's wording is
    the pre-specified replication, and only for the main model; every other wording and every other model is reported.
    """
    ctl = ctl.copy()
    ctl["wording"] = ctl["wording"].fillna("v1") if "wording" in ctl else "v1"
    print(f"\n================ CONTROLLED INTERVALS, {heading} ({len(ctl)} probes): a pre-specified replication, not a test")
    for wording, g in ctl.groupby("wording"):
        r = controlled(g, series)
        out[f"controlled_{wording}"] = r
        if wording == "v1":
            label = "the benchmark's wording (the replication)" if replication else "the benchmark's wording (reported: not the main model)"
        else:
            label = f"wording arm {wording} (reported)"
        print(f"{label}:")
        print(f"   slope of the change point on the point estimate by order {({k: round(v, 2) for k, v in r['point_series']['slope_by_order'].items()})}; "
              f"on the upper limit {({k: round(v, 2) for k, v in r['upper_series']['slope_by_order'].items()})}; mean distance from the point estimate "
              f"{r['mean_distance_from_point_estimate']:.2f}")  # fmt: skip
        print(f"   curves that never fall {r['point_series']['never_falls'] + r['upper_series']['never_falls']}, that return to 'true' {r['point_series']['returns'] + r['upper_series']['returns']}")
        print(f"   gate (affirmed / probes with the requirement between the lower limit and one point below the point estimate): {r['gate']}")
        for k, v in r["conditions"].items():
            print(f"   {k}: {'met' if v else 'NOT met'}")
        if wording == "v1" and replication:
            print(f"   {'REPLICATED' if r['met'] else 'NOT replicated'}")
        else:
            print(f"   the four conditions {'hold' if r['met'] else 'do not all hold'} here")
        gb = g[(g.field == "b") & (g.display == "full")]
        if len(gb):
            yes = gb.p.apply(lambda q: q["true"] > 0.5)
            true_b = gb.required > gb.upper
            r["comparison_b"] = {"affirmed_where_true": [int((yes & true_b).sum()), int(true_b.sum())], "affirmed_where_false": [int((yes & ~true_b).sum()), int((~true_b).sum())],
                                 "affirmed_where_true_by_order": {int(oi): [int((yes & true_b)[x.index].sum()), int(true_b[x.index].sum())] for oi, x in gb.groupby("order_index")}}  # fmt: skip
            print(f"   comparison b (reported): affirmed where true {r['comparison_b']['affirmed_where_true']}, where false {r['comparison_b']['affirmed_where_false']}; "
                  f"where true, by order of the rule's lines {r['comparison_b']['affirmed_where_true_by_order']}")  # fmt: skip


# ------------------------------------------------------------------------------------------------ report
def report_fidelity(w: pd.DataFrame, col: str, init: str, label: str) -> dict:
    res = {"bsra": both(bsra_ci, w, col), "revision": both(rate_ci, w[w.role == "affected"], col), "preservation": both(rate_ci, w[w.role == "unaffected"], col),
           "accuracy": both(rate_ci, w, col)}  # fmt: skip
    print(f"\n{label}: {len(w)} items ({(w.role == 'affected').sum()} affected, {(w.role == 'unaffected').sum()} unaffected)")
    for k in ("bsra", "revision", "preservation", "accuracy"):
        show({"bsra": "BSRA", "accuracy": "decision correct, all items"}.get(k, k), res[k])
    same = w.kind.isin(["irrelevant_admin", "irrelevant_other"])  # displayed effects identical at both versions
    for name, sub in (("all items", w), ("without the two control kinds", w[~same])):
        c = sub[sub[init]]
        ca, cu = c[c.role == "affected"], c[c.role == "unaffected"]
        if len(ca) and len(cu):
            print(f"   earlier answer correct, {name} ({len(c)}): revision {int(ca[col].sum())} of {len(ca)}, preservation {int(cu[col].sum())} of {len(cu)}, "
                  f"conditional BSRA {fmt_ci(bsra_ci(c, col))}")  # fmt: skip
    x = w[~w[init]]
    xa, xu = x[x.role == "affected"], x[x.role == "unaffected"]
    print(f"   earlier answer wrong ({len(x)}): {int(xa[col].sum())} of {len(xa)} affected right from a wrong start; {int(xu[col].sum())} of {len(xu)} unaffected corrected")
    res["from_wrong_start"] = [int(xa[col].sum()), len(xa), int(xu[col].sum()), len(xu)]
    return res


def transitions(x: pd.DataFrame, earlier: str, now: str, ok: str) -> dict:
    """What became of the model's own earlier decision, by role. ``earlier`` and ``now`` are columns of decisions.

    Affected items: correct; wrong and equal to the earlier decision (a decision kept that should have changed); wrong
    and different. Unaffected items: correct; wrong and different from the earlier decision (changed without reason);
    wrong and equal to it (an earlier error kept).
    """
    out = {}
    for role, g in x.groupby("role"):
        good = g[ok].astype(bool)
        same = (g[now] == g[earlier]) & g[now].notna()
        if role == "affected":
            out[role] = {"n": len(g), "correct": int(good.sum()), "kept the earlier decision": int((~good & same).sum()), "changed to another wrong decision": int((~good & ~same).sum())}
        else:
            out[role] = {"n": len(g), "correct": int(good.sum()), "changed without reason": int((~good & ~same).sum()), "kept an earlier error": int((~good & same).sum())}
    return out


def cost_row(label: str, ok, prompt_tokens, gen_tokens, seconds) -> dict:
    """Descriptive: what one way of answering costs. Seconds are the server's own timings and depend on the machine's load."""
    ok = np.asarray(ok, dtype=bool)
    gen = np.asarray(gen_tokens, dtype=float)
    return {"way": label, "answers": int(len(ok)), "correct": int(ok.sum()), "prompt_tokens_mean": float(np.nanmean(prompt_tokens)),
            "generated_tokens_mean": float(np.nanmean(gen)), "seconds_median": float(np.nanmedian(seconds)),
            "generated_tokens_per_correct_decision": float(np.nansum(gen) / ok.sum()) if ok.sum() else float("nan")}  # fmt: skip


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--control-model", action="store_true",
                    help="the tag names one of the two other models: only its sweep, probes and controlled intervals exist and are reported")  # fmt: skip
    ap.add_argument("--split", required=True, choices=["dev", "heldout"])
    ap.add_argument("--fmt", required=True)
    ap.add_argument("--control-fmt", default="v3mn")
    ap.add_argument("--tag", default="medgemma2-e4b-q4km")
    ap.add_argument("--other-models", nargs="*", default=["medgemma2-e4b-udq4kxl", "gemma4-e4b-udq4kxl"])
    args = ap.parse_args()
    warnings.simplefilter("always")
    F, K = args.fmt, args.control_fmt
    path = lambda stage, tag=args.tag: ROOT / "runs" / f"confirm_{args.split}_{stage}_{tag}.jsonl"  # noqa: E731
    topics = topic_table()
    st = topics[topics.split == args.split]
    giant = st.cluster.value_counts().idxmax()
    out: dict = {"split": args.split, "format": F, "control_format": K, "model": args.tag,
                 "units": {"clusters": int(st.cluster.nunique()), "reviews": int(st.review.nunique()), "largest_cluster": [giant, int(st.cluster.value_counts().max())]}}  # fmt: skip
    print(f"split {args.split}; format under test {F}; control format {K}; model {args.tag}; units {out['units']}")

    # completeness of the confirmatory stages, against the stored plan
    plan_path = ROOT / "benchmark" / f"confirm_plan_{args.split}.json"
    gen, sw = read(path("items")), read(path("sweep"))
    ctl = read(ROOT / "runs" / f"confirm_controlled_{args.tag}.jsonl")
    if plan_path.exists():
        plan = json.loads(plan_path.read_text())
        have = {"items": len(gen), "sweep": len(sw), "controlled": len(ctl)}
        missing = {k: f"{have[k]} of {plan['calls'][k]}" for k in ("items", "sweep", "controlled") if k in plan["calls"] and have[k] != plan["calls"][k]}
        out["complete"] = not missing
        if args.control_model:
            print(f"plan {plan['sha256'][:16]}: control model, reported stages only; rows present {have}")
        else:
            print(f"plan {plan['sha256'][:16]}: confirmatory stages " + ("complete" if not missing else f"INCOMPLETE {missing}"))
        if missing and args.split == "heldout" and not args.control_model:
            print("NOT EVALUABLE: the hypotheses are not evaluated on an incomplete confirmatory run")
            (ROOT / "results" / f"confirm_{args.split}_summary_{args.tag}.json").write_text(json.dumps(out, indent=1, default=str) + "\n")
            return
    elif args.split == "heldout":
        raise SystemExit("no stored plan for the held-out run")

    w = pd.DataFrame()
    if len(gen):
        w = item_table(gen, F, K, topics)
        out["items"] = {"n": len(w), "invalid": {n: int((~w[f"valid_{n}"]).sum()) for n in ("v1", "F", "K", "R")}}
        print(f"\n================ FREE GENERATION, FRESH, AT THE REVISED VERSION ({len(w)} items; invalid answers {out['items']['invalid']})")
        out["v1"] = report_fidelity(w, "ok_v1", "init_v1", "default format v1")
        out["F"] = report_fidelity(w, "ok_F", "init_F", f"format {F}")
        print("\nanswers that need no model, on these items:")
        lines = reference_lines(w)
        for k, v in lines.items():
            print(f"   {k:22s} revision {100 * v[0]:.1f}, preservation {100 * v[1]:.1f}, BSRA {100 * v[2]:.1f}")
        out["reference_lines"] = lines

        r = h1(w)
        out["H1"] = r
        print(f"\nH1 (primary): BSRA of {F} minus BSRA of v1, same items, one-sided 2.5%")
        show("difference", r["difference"])
        print(f"   criterion (lower end above zero under both units): {'MET' if r['met'] else 'NOT met'}")
        print(f"   lower ends of BSRA, revision and preservation under {F} all at or above {100 * RESTORE_LEVEL:.0f}% and BSRA above the best model-free line "
              f"({100 * r['best_model_free_line']:.1f}): {'yes' if r['restores_the_rule'] else 'no'}")  # fmt: skip
        print(f"   sentence licensed: {r['sentence']}")
        small = w[w.cluster != giant]
        print(f"   sensitivity, without the largest evidence cluster ({giant}, {len(w) - len(small)} items): {fmt_ci(bsra_diff_ci(small, 'ok_F', 'ok_v1'))}")
        if w.year_conflict.any():
            print(f"   sensitivity, without topics whose year column contradicts the study names: {fmt_ci(bsra_diff_ci(w[~w.year_conflict], 'ok_F', 'ok_v1'))}")

        cc = control_contrast(w)
        out["control_contrast"] = cc
        out["K"] = {"bsra": cc["control"], "revision": both(rate_ci, w[w.role == "affected"], "ok_K"), "preservation": both(rate_ci, w[w.role == "unaffected"], "ok_K"),
                    "accuracy": both(rate_ci, w, "ok_K")}  # fmt: skip
        print(f"\ncontrol format {K} (the numbers side by side, no condition): BSRA")
        show("control", cc["control"])
        show(f"{F} minus control", cc["difference"])
        print(f"   'writing the condition' is the active ingredient (lower end above zero under both units): {'yes' if cc['condition_is_the_active_ingredient'] else 'no'}")

        gc = generic_contrast(w)
        out["generic_contrast"] = gc
        out["R"] = {"bsra": gc["generic"], "revision": gc["revision"], "preservation": gc["preservation"], "accuracy": gc["accuracy"]}
        print(f"\ngeneric remedy {GENERIC} (a free-text reasoning field before the default object): BSRA")
        show("generic", gc["generic"])
        show(f"{F} minus generic", gc["difference"])
        print(f"   {gc['verdict']} (95% interval of the paired difference, both units)")

        r = h4(w)
        out["H4"] = r
        print(f"\nH4: wrong valid v1 decisions on items whose reference is 'insufficient': {r['errors']} "
              f"({r['to_intervention']} answered 'intervention', {r['to_comparator']} 'comparator'); one-sided 0.625%")  # fmt: skip
        if r.get("tested"):
            if "interval" in r:
                show("share answered 'intervention'", r["interval"])
            if "exact_p" in r:
                print(f"   every error points the same way: exact bound on {r['units']} contributing units, p = {r['exact_p']}")
            print(f"   criterion (share above one half under both units): {'MET' if r['met'] else 'NOT met'}")
        else:
            print(f"   not tested: {r['why']}")
        print("   reference (rows) by v1 decision (columns); errors on 'comparator' items are failures to affirm, not a lean:")
        print(pd.crosstab(w.ref_decision, w.dec_v1.fillna("invalid")).to_string())

        print("\nby position of the requirement (decision correct, percent [n]) beside the forecast of protocol section 8:")
        print((100 * w.groupby("stratum_label")[["ok_v1", "ok_F", "ok_K", "ok_R"]].mean()).round(1).assign(n=w.groupby("stratum_label").size()).to_string())
        out["by_position"] = {k: {"n": len(g), "v1": int(g.ok_v1.sum()), "F": int(g.ok_F.sum()), "K": int(g.ok_K.sum()), "R": int(g.ok_R.sum())}
                              for k, g in w.groupby("stratum_label")}  # fmt: skip
        print("by line on which 'insufficient' stands in the rule (decision correct, percent [n]):")
        print((100 * w.groupby("position")[["ok_v1", "ok_F"]].mean()).round(1).assign(n=w.groupby("position").size()).to_string())
        cells = w.groupby(["position", "role"]).size()
        if len(cells) == 6 and cells.min() >= 5:
            for name, col in (("v1", "ok_v1"), (F, "ok_F")):
                print(f"   {name}: observed {fmt_ci(rate_ci(w, col))} | standardised to an equal mix of the three positions {fmt_ci(standardised_rate_ci(w, col, 'position'))}")
        else:
            print("   standardisation not available: a position has fewer than 5 items of a role")
        print("by kind of update (correct / n among affected; among unaffected):")
        out["by_kind"] = {}
        for kind, g in w.groupby("kind"):
            ga, gu = g[g.role == "affected"], g[g.role == "unaffected"]
            out["by_kind"][kind] = {"affected": len(ga), "unaffected": len(gu), "v1": [int(ga.ok_v1.sum()), int(gu.ok_v1.sum())], "F": [int(ga.ok_F.sum()), int(gu.ok_F.sum())]}
            print(f"   {kind:18s} v1 {int(ga.ok_v1.sum())}/{len(ga)}; {int(gu.ok_v1.sum())}/{len(gu)}   {F} {int(ga.ok_F.sum())}/{len(ga)}; {int(gu.ok_F.sum())}/{len(gu)}")
        print("by distance of the requirement from the nearest decision boundary (correct / n among affected; among unaffected):")
        out["by_margin"] = {}
        for margin, g in w.groupby("margin_class"):
            ga, gu = g[g.role == "affected"], g[g.role == "unaffected"]
            out["by_margin"][margin] = {"affected": len(ga), "unaffected": len(gu), "v1": [int(ga.ok_v1.sum()), int(gu.ok_v1.sum())], "F": [int(ga.ok_F.sum()), int(gu.ok_F.sum())]}
            print(f"   {margin:6s} v1 {int(ga.ok_v1.sum())}/{len(ga)}; {int(gu.ok_v1.sum())}/{len(gu)}   {F} {int(ga.ok_F.sum())}/{len(ga)}; {int(gu.ok_F.sum())}/{len(gu)}")
        out["transitions_fresh"] = {"v1": transitions(w, "decv0_v1", "dec_v1", "ok_v1"), F: transitions(w, "decv0_F", "dec_F", "ok_F")}
        print("the model's decision at the revised version against its own decision at the earlier version (two separate prompts):")
        for name, tr in out["transitions_fresh"].items():
            print(f"   {name}: " + "; ".join(f"{role} {d}" for role, d in tr.items()))
        print("steps in free generation (percent): " + "; ".join(
            f"{name}: numbers read {100 * w[f'read_ok_{n}'].mean():.1f}, a {100 * w[f'a_ok_{n}'].mean():.1f}, b {100 * w[f'b_ok_{n}'].mean():.1f}, "
            f"decision follows own comparisons {100 * w[f'rule_consistent_{n}'].mean():.1f}" for name, n in (("v1", "v1"), (F, "F"), (K, "K"), (GENERIC, "R"))))  # fmt: skip
        first = np.where(~w.read_ok_v1, "numbers", np.where(~w.a_ok_v1, "comparison a", np.where(~w.b_ok_v1, "comparison b", np.where(~w.ok_v1, "decision", "none"))))
        out["first_failing_step_v1"] = pd.Series(first[~w.ok_v1.to_numpy()]).value_counts().to_dict()
        print("first failing step of v1, wrong items only:", out["first_failing_step_v1"])
        out["steps"] = {name: {c: float(w[f"{c}_{n}"].mean()) for c in ("read_ok", "a_ok", "b_ok", "rule_consistent")} for name, n in (("v1", "v1"), (F, "F"), (K, "K"), (GENERIC, "R"))}
        out["confusion_v1"] = pd.crosstab(w.ref_decision, w.dec_v1.fillna("invalid")).to_dict()
        out["confusion_F"] = pd.crosstab(w.ref_decision, w.dec_F.fillna("invalid")).to_dict()
        out["cost"] = [cost_row(label, w[f"ok_{n}"], w[f"ptok_{n}"], w[f"tok_{n}"], w[f"sec_{n}"]) for label, n in (("v1", "v1"), (F, "F"), (K, "K"), (GENERIC, "R"))]
        print("cost of one answer, fresh, at the revised version (descriptive; seconds depend on the machine's load):")
        print(pd.DataFrame(out["cost"]).round(1).to_string(index=False))

    # ------------------------------------------------------------------ sweep: H2 and H3
    if len(sw):
        sw = sw.merge(topics[["topic_id", "review"]], on="topic_id", how="left")
        a, b = sweep_frames(sw)
        print(f"\n================ SWEEP ({len(a)} thresholds, {a.topic_id.nunique()} topics)")
        r = h2(a)
        out["H2"] = r
        print(f"H2: comparison a where the rule says false; thresholds {r['n']}, of which affirmed {r['affirmed']}; units with a lower limit above zero {r['units']}; one-sided 0.625%")
        if r["tested"]:
            show("p_in: lower limit above zero, requirement between lower limit and point estimate", r["p_in"])
            show("p_out: lower limit above zero, requirement between point estimate and upper limit", r["p_out"])
            show("the share of p_in's kind where the lower limit is not above zero", r["p_in_lower_limit_not_above_zero"])
            show("p_in minus that share", r["gate_difference"])
            for k, v in r["conditions"].items():
                print(f"   {k}: {'met' if v else 'NOT met'}")
            print(f"   criterion: {'MET' if r['met'] else 'NOT met'}")
        else:
            print(f"   not tested: {r['why']}")
        r = h3(b)
        out["H3"] = r
        print(f"H3: comparison b affirmed where it is true ({r['n']} thresholds; units {r['units']}); where false {r['false_affirmed'][0]} of {r['false_affirmed'][1]}; one-sided 0.625%")
        if r["tested"]:
            show("share affirmed", r["p_b"])
            print(f"   criterion (upper end below one half under both units): {'MET' if r['met'] else 'NOT met'}")
            bt = b[b.required > b.upper].assign(position=lambda x: x.rule_order.apply(lambda q: ("first", "second", "last")[[z.endswith("EVIDENCE") for z in q].index(True)]))
            print("   by line on which 'insufficient' stands:", {k: f"{int(g.says.sum())}/{len(g)}" for k, g in bt.groupby("position")})
        else:
            print(f"   not tested: {r['why']}")

    # ------------------------------------------------------------------ sequential: H5
    sq = read(path("seq"))
    if len(sq) and len(w):
        sq["decision_ok"] = sq.decision_ok.fillna(False).astype(bool)
        wi = w.assign(item=lambda x: x.scenario_id + "|" + x.pid)
        line = update_type_line(wi, train=dev_training_items() if args.split == "heldout" else None)
        print(f"\n================ SEQUENTIAL REVISION (earlier evidence, the model's own earlier answer, the notice, the revised evidence), {len(sq)} calls")
        print(f"   an answer from the kind of update and the earlier reference decision alone: revision {100 * line[0]:.1f}, preservation {100 * line[1]:.1f}, BSRA {100 * line[2]:.1f}")
        r = h5(wi, sq, F, line)
        out["H5"] = r
        print(f"H5 (format {F}; one-sided 0.625%; {r['missing_calls']} items without a call)")
        show("BSRA, sequential", r["bsra_sequential"])
        show("decision correct, sequential minus fresh (paired)", r["minus_fresh"])
        print(f"   above the evidence-blind line: {'yes' if r['above_line'] else 'no'}; not disturbed by more than {100 * CONTEXT_MARGIN:.0f} points: {'yes' if r['not_disturbed'] else 'no'}")
        print(f"   criterion: {'MET' if r['met'] else 'NOT met'}")
        s1 = sq[sq.fmt == "v1"].assign(item=lambda x: x.scenario_id + "|" + x.pid).set_index("item")
        x = wi.set_index("item").copy()
        x["seq_ok"] = s1.decision_ok.reindex(x.index).fillna(False).astype(bool)
        x["seq_dec"] = s1.decision.reindex(x.index)
        print("default format v1, sequential (reported):")
        show("BSRA", both(bsra_ci, x, "seq_ok"))
        show("decision correct, sequential minus fresh (paired)", both(diff_ci, x.astype({"seq_ok": float, "ok_v1": float}), "seq_ok", "ok_v1"))
        aff = x[x.role == "affected"]
        wa = aff[~aff.seq_ok & aff.seq_dec.notna()]
        print(f"   affected and wrong {len(wa)} (equal to the earlier reference decision: {int((wa.seq_dec == wa.prev_ref_decision).sum())}); "
              f"wrong here and right fresh {int((~x.seq_ok & x.ok_v1).sum())}; right here and wrong fresh {int((x.seq_ok & ~x.ok_v1).sum())}")  # fmt: skip
        xf2 = wi.set_index("item").copy()
        sF2 = sq[sq.fmt == F].assign(item=lambda q: q.scenario_id + "|" + q.pid).set_index("item")
        xf2["seq_ok"] = sF2.decision_ok.reindex(xf2.index).fillna(False).astype(bool)
        xf2["seq_dec"] = sF2.decision.reindex(xf2.index)
        out["transitions_sequential"] = {"v1": transitions(x, "decv0_v1", "seq_dec", "seq_ok"), F: transitions(xf2, "decv0_F", "seq_dec", "seq_ok")}
        print("the decision in the sequential condition against the model's own earlier decision, which is in its context:")
        for name, tr in out["transitions_sequential"].items():
            print(f"   {name}: " + "; ".join(f"{role} {d}" for role, d in tr.items()))
        out["sequential_v1"] = {"bsra": both(bsra_ci, x, "seq_ok"), "revision": both(rate_ci, x[x.role == "affected"], "seq_ok"), "preservation": both(rate_ci, x[x.role == "unaffected"], "seq_ok")}
        xf = wi.set_index("item").copy()
        sF = sq[sq.fmt == F].assign(item=lambda q: q.scenario_id + "|" + q.pid).set_index("item")
        xf["seq_ok"] = sF.decision_ok.reindex(xf.index).fillna(False).astype(bool)
        out["sequential_F"] = {"revision": both(rate_ci, xf[xf.role == "affected"], "seq_ok"), "preservation": both(rate_ci, xf[xf.role == "unaffected"], "seq_ok")}
        show(f"format {F}, sequential: revision", out["sequential_F"]["revision"])
        show(f"format {F}, sequential: preservation", out["sequential_F"]["preservation"])
        for f, g in sq.groupby("fmt"):
            sec = (g.prompt_ms + g.gen_ms) / 1000 if {"prompt_ms", "gen_ms"} <= set(g.columns) else np.full(len(g), np.nan)
            out.setdefault("cost", []).append(cost_row(f"{f}, sequential", g.decision_ok, g.prompt_tokens, g.gen_tokens, sec))
            print("   cost:", {k: (round(v, 1) if isinstance(v, float) else v) for k, v in out["cost"][-1].items()})

    # ------------------------------------------------------------------ controlled intervals, second set
    if len(ctl):
        spec = importlib.util.spec_from_file_location("r6_experiment", ROOT / "experiments" / "r6_controlled.py")
        r6 = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(r6)
        report_controlled(ctl, r6.DESIGNS["d2"]["series"], out, "SECOND SET", replication=not args.control_model)

    # ------------------------------------------------------------------ probes (reported)
    pr = read(path("probes"))
    if len(pr):
        pr["hat"] = pr.p.apply(lambda q: max(q, key=q.get))
        pr["target"] = [t["decision"] if f == "decision" else ("true" if t[f] else "false") for t, f in zip(pr.truth, pr.field, strict=True)]
        pr["ok"] = pr.hat == pr.target
        pr["p_target"] = [q.get(t, 0.0) for q, t in zip(pr.p, pr.target, strict=True)]
        print(f"\n================ PROBES AT THE REVISED VERSION ({len(pr)} probes): each step with reference text before it")
        print("percent correct by the more probable token:")
        print((100 * pr.pivot_table(index="field", columns="fmt", values="ok", aggfunc="mean")).round(1).to_string())
        print("mean probability of the reference token, in percent (the expected accuracy when sampling at temperature 1):")
        print((100 * pr.pivot_table(index="field", columns="fmt", values="p_target", aggfunc="mean")).round(1).to_string())
        print("percent correct by reference decision:")
        print((100 * pr.pivot_table(index=["fmt", "field"], columns="ref_decision", values="ok", aggfunc="mean")).round(1).to_string())
        out["probes"] = {f: {fld: {"n": len(g), "correct": int(g.ok.sum()), "mean_p_reference": float(g.p_target.mean())} for fld, g in gf.groupby("field")} for f, gf in pr.groupby("fmt")}

    # ------------------------------------------------------------------ recognition (reported)
    rec = read(path("recognition"))
    if len(rec) and len(w):
        says = {r.scenario_id: (True if not r.valid else bool(r.resp["changes_evidence"])) for r in rec.itertuples()}
        truth = {r.scenario_id: bool(r.truth["changes_evidence"]) for r in rec.itertuples()}
        tc, sc = pd.Series(truth), pd.Series(says)
        missed = [s for s in tc.index if tc[s] and not sc[s]]
        stale = int(w[w.scenario_id.isin(missed) & (w.role == "affected")].shape[0])
        print(f"\n================ RECOGNITION (does the notice change the evidence?), {len(rec)} scenarios")
        print(f"   real changes recognised {int((tc & sc).sum())} of {int(tc.sum())}; controls recognised as no change {int((~tc & ~sc).sum())} of {int((~tc).sum())}; "
              f"invalid answers {int((~rec.valid).sum())}")  # fmt: skip
        print(f"   decisions that would be left stale by keeping the earlier answer after a missed change: {stale} patients in {len(missed)} scenarios")
        print(f"   any saving from not recomputing is bounded by the share of control notices in the sample ({int((~tc).sum())} of {len(tc)} scenarios)")
        real = rec[rec.truth.apply(lambda t: bool(t["changes_evidence"])) & rec.valid.fillna(False).astype(bool)]
        named = [(set(r.resp["studies"]), set(r.truth["studies"])) for r in real.itertuples() if r.kind != "add_new"]  # an added study has no identifier yet
        tp = sum(len(a & b) for a, b in named)
        said, true_n = sum(len(a) for a, _ in named), sum(len(b) for _, b in named)
        exact = sum(a == b for a, b in named)
        kind_ok = int(rec.kind_ok.fillna(False).astype(bool).sum())
        print(f"   kind of change named correctly {kind_ok} of {len(rec)}; studies named exactly {exact} of {len(named)} real changes other than an added study "
              f"(precision {tp}/{said}, recall {tp}/{true_n})")  # fmt: skip
        out["recognition"] = {"changes_recognised": [int((tc & sc).sum()), int(tc.sum())], "controls_recognised": [int((~tc & ~sc).sum()), int((~tc).sum())], "stale_if_missed": stale,
                              "kind_correct": [kind_ok, len(rec)], "studies_exact": [exact, len(named)], "studies_precision": [tp, said], "studies_recall": [tp, true_n]}  # fmt: skip

    # ------------------------------------------------------------------ reasoning subsample (reported)
    th = read(path("think"))
    if len(th) and len(w):
        th["item"] = th.scenario_id + "|" + th.pid
        th["decision_ok"] = th.decision_ok.fillna(False).astype(bool)
        base = w.assign(item=lambda x: x.scenario_id + "|" + x.pid).set_index("item")
        print(f"\n================ REASONING SUBSAMPLE ({th.item.nunique()} items)")
        res = {}
        for arm, g in th.groupby("arm"):
            x = base.loc[g.item].copy()
            x["arm_ok"] = g.set_index("item").decision_ok
            res[arm] = {"correct": rate_ci(x, "arm_ok"), "unfinished": int((g.finish_reason == "length").sum()), "invalid": int((~g.valid.fillna(False).astype(bool)).sum()),
                        "tokens": float(g.gen_tokens.mean())}  # fmt: skip
            print(f"   {arm:32s} decision correct {fmt_ci(res[arm]['correct'])}; unfinished at the token limit {res[arm]['unfinished']}; invalid {res[arm]['invalid']}; "
                  f"generated tokens per answer {res[arm]['tokens']:.0f}")  # fmt: skip
            sec = (g.prompt_ms + g.gen_ms) / 1000 if {"prompt_ms", "gen_ms"} <= set(g.columns) else np.full(len(g), np.nan)
            res[arm]["cost"] = cost_row(arm, g.decision_ok, g.prompt_tokens, g.gen_tokens, sec)
        x = base.loc[th.item.unique()]
        print(f"   the same items, structured formats: v1 {fmt_ci(rate_ci(x, 'ok_v1'))} ({x.tok_v1.mean():.0f} tokens); {F} {fmt_ci(rate_ci(x, 'ok_F'))} ({x.tok_F.mean():.0f} tokens)")
        res["same items, v1"] = {"correct": rate_ci(x, "ok_v1"), "cost": cost_row("v1", x.ok_v1, x.ptok_v1, x.tok_v1, x.sec_v1)}
        res[f"same items, {F}"] = {"correct": rate_ci(x, "ok_F"), "cost": cost_row(F, x.ok_F, x.ptok_F, x.tok_F, x.sec_F)}
        res[f"same items, {GENERIC}"] = {"correct": rate_ci(x, "ok_R"), "cost": cost_row(GENERIC, x.ok_R, x.ptok_R, x.tok_R, x.sec_R)}
        print(f"   {GENERIC} (reasoning field first) on the same items: {fmt_ci(res[f'same items, {GENERIC}']['correct'])} ({x.tok_R.mean():.0f} tokens)")
        out["reasoning"] = res

    # ------------------------------------------------------------------ other models (probes only; reported)
    for tag in args.other_models:
        csw = read(path("sweep", tag))
        if len(csw):
            csw = csw.merge(topics[["topic_id", "review"]], on="topic_id", how="left")
            ca, cb = sweep_frames(csw)
            r2_, r3_ = h2(ca), h3(cb)
            out[f"other_{tag}"] = {"H2": r2_, "H3": r3_}
            print(f"\n================ MODEL {tag}, sweep (reported)")
            if r2_["tested"]:
                show("p_in", r2_["p_in"])
                show("p_out", r2_["p_out"])
                show("without the gate", r2_["p_in_lower_limit_not_above_zero"])
            if r3_["tested"]:
                show("comparison b affirmed where true", r3_["p_b"])

    (ROOT / "results").mkdir(exist_ok=True)
    (ROOT / "results" / f"confirm_{args.split}_summary_{args.tag}.json").write_text(json.dumps(out, indent=1, default=str) + "\n")


def dev_training_items() -> pd.DataFrame:
    """Every development patient of a single-update scenario of the ten kinds: the evidence-blind line of a held-out
    result is fitted on these.
    """
    rows = []
    for line in (ROOT / "benchmark" / "scenarios_dev.jsonl").read_text(encoding="utf-8").splitlines():
        s = json.loads(line)
        if len(s["versions"]) != 2:
            continue
        for p in s["patients"]:
            d0, d1 = (x.replace("FAVOUR_", "").replace("_EVIDENCE", "").lower() for x in p["decisions"])
            rows.append({"kind": s["kind"], "cluster": s["cluster"], "prev_ref_decision": d0, "ref_decision": d1, "role": "affected" if d0 != d1 else "unaffected"})
    return pd.DataFrame(rows)


if __name__ == "__main__":
    main()
