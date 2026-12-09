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
* The hypotheses are not evaluated unless every planned call of the three confirmatory stages is present. H5 is
  evaluated only if, in addition, the sequential stage holds an answer for every item whose earlier answer was valid.
* The further sentences of H1 are licensed in a fixed order, each only if every sentence before it was licensed.
* On held-out outputs the file first checks that it is the frozen analysis: every file and input the plan hashed is
  unchanged, the stored plan is the one named in the frozen protocol, and the formats are the plan's. Otherwise it
  stops, unless it is told with --amended that it is a recorded fix, and then every report says so in its first lines.

Prints the results in the order of the protocol and writes results/confirm_<split>_summary_<tag>.json.
The functions that decide a hypothesis take data frames and return dictionaries, and are tested on synthetic data in
which each hypothesis is once true and once false (tests/test_confirm_analysis.py).
"""

from __future__ import annotations

import argparse
import hashlib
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

from clinrevise import lock  # noqa: E402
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
FOLLOWS_POINT = "slope on the point estimate at least 0.8 in each order"  # the first condition of the replication


# ------------------------------------------------------------------------------------------------ small tools
def read(path: Path) -> pd.DataFrame:
    if not path.exists():
        return pd.DataFrame()
    rows = []
    with open(path, encoding="utf-8", errors="replace") as fh:
        for x in fh:
            if x.strip():
                try:
                    row = json.loads(x)
                except json.JSONDecodeError:
                    continue  # a line torn by an interrupted write: the runner skips it too and runs the call again
                if isinstance(row, dict) and "call_id" in row:
                    rows.append(row)
    d = pd.DataFrame(rows)
    return d.drop_duplicates("call_id", keep="first") if len(d) else d


def frozen_problems(plan: dict, fmt: str, control_fmt: str) -> list[str]:
    """Is this the frozen analysis of the frozen run? Returns what is not as the stored plan recorded it."""
    body = plan.get("body", {})
    out = []
    for group in ("code_sha256", "inputs_sha256"):
        for f, h in body.get(group, {}).items():
            q = ROOT / f
            if not q.exists() or hashlib.sha256(q.read_bytes()).hexdigest() != h:
                out.append(f"{f} is not the file the plan hashed")
    bench = ROOT / "benchmark" / f"scenarios_{body.get('split')}.jsonl"
    if "benchmark_sha256" in body and (not bench.exists() or hashlib.sha256(bench.read_bytes()).hexdigest() != body["benchmark_sha256"]):
        out.append(f"benchmark/{bench.name} is not the file the plan hashed")
    if hashlib.sha256(json.dumps(body, sort_keys=True).encode()).hexdigest() != plan.get("sha256"):
        out.append("the stored plan's hash is not the hash of its body")
    if lock.frozen_plan_hash() != plan.get("sha256"):
        out.append("the stored plan is not the plan named in the frozen protocol")
    if fmt != body.get("format") or control_fmt != body.get("control_format"):
        out.append(f"the formats given ({fmt}, {control_fmt}) are not the plan's ({body.get('format')}, {body.get('control_format')})")
    return out


def topic_table() -> pd.DataFrame:
    rows = []
    for line in (ROOT / "benchmark" / "topics.jsonl").read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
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


def exact_all(k: int, c: float, alpha: float) -> bool:
    """Every one of k contributing units lies entirely on one side. If a unit did so with probability c, all k would
    with probability c**k; the criterion against the comparison value c is met when that is at most alpha.
    (8 units for one half at 0.625%; 36 units for 90% at 2.5%.)
    """
    return k > 0 and c**k <= alpha


def exact_none(k: int, margin: float, alpha: float) -> bool:
    """No unit of k shows the event. The one-sided upper bound on the share of units that would show it,
    1 - alpha**(1/k), must lie below the margin. (99 units for a margin of 5% at 0.625%.)
    """
    return k > 0 and 1 - alpha ** (1 / k) < margin


def units_for_all(c: float, alpha: float) -> int:
    """The smallest number of units, all on one side, for which ``exact_all`` holds."""
    k = 1
    while not exact_all(k, c, alpha):
        k += 1
    return k


def units_for_none(margin: float, alpha: float) -> int:
    """The smallest number of units, none showing the event, for which ``exact_none`` holds."""
    k = 1
    while not exact_none(k, margin, alpha):
        k += 1
    return k


# A criterion decided by a bootstrap interval needs at least as many contributing units as its exact rule would need
# at a rate of exactly 0% or 100%. Otherwise a perfect result would be judged more strictly than a nearly perfect one:
# the percentile interval of a rate one error short of 100% is narrow whatever the number of units.
LEVEL_UNITS = units_for_all(RESTORE_LEVEL, 0.025)  # 36: the 90% levels of H1
MARGIN_UNITS = units_for_none(CONTEXT_MARGIN, (1 - KEY["level"]) / 2)  # 99: the margin of H5


def role_units(w: pd.DataFrame) -> dict:
    """For each unit of inference, the smaller of the numbers of units that hold an affected and an unaffected item:
    what a criterion on BSRA, which is the mean of the two roles' rates, rests on.
    """
    aff, una = w[w.role == "affected"], w[w.role == "unaffected"]
    return {u: min(int(aff[u].nunique()), int(una[u].nunique())) for u in UNITS}


def bsra_units_ok(w: pd.DataFrame, least: int = MIN_UNITS) -> bool:
    return len(w) > 0 and min(role_units(w).values()) >= least


def meets(df: pd.DataFrame, col: str, res: dict, value: float, side: str, alpha: float) -> bool:
    """The criterion for the rate of ``col`` against ``value``: by the end of the bootstrap interval, or, when the rate
    is exactly 0 or 1 and the interval has no width, by the exact bound on the number of contributing units.
    """
    rate = float(df[col].mean())
    k = units_in(df)
    if rate == 1.0:
        return side == "above" and all(exact_all(k[u], value, alpha) for u in UNITS)
    if rate == 0.0:
        return side == "below" and all(exact_all(k[u], 1 - value, alpha) for u in UNITS)
    return end_above(res, value) if side == "above" else end_below(res, value)


def how_decided(df: pd.DataFrame, col: str, res: dict, value: float, alpha: float, side: str = "above") -> str:
    """In words, what decided 'the rate of ``col`` is above (below) ``value``': the end of the interval, or the exact bound."""
    if len(df) == 0:
        return "no items"
    k = units_in(df)
    rate = float(df[col].mean())
    if rate in (0.0, 1.0):
        if (rate == 1.0) != (side == "above"):
            return f"the rate is exactly {100 * rate:.0f}%: every unit is on the other side"
        c = value if side == "above" else 1 - value
        return f"the rate is exactly {100 * rate:.0f}%; exact bound " + ", ".join(f"{c:g}^{k[u]} = {c ** k[u]:.2g} by {u}" for u in UNITS) + f", needed at most {alpha:g}"
    end, word = (1, "lower") if side == "above" else (2, "upper")
    return f"{word} end of the interval " + ", ".join(f"{100 * res[u][end]:.2f} by {u}" for u in UNITS) + f", needed {side} {100 * value:.2f}"


def rate_decision(df: pd.DataFrame, col: str, value: float, side: str, **kw) -> dict:
    """Is the rate of ``col`` above (or below) ``value``? Not tested with fewer than MIN_UNITS contributing units."""
    n_units = units_in(df)
    out: dict = {"n": len(df), "units": n_units, "rate": float(df[col].mean()) if len(df) else float("nan")}
    if len(df) == 0 or min(n_units.values()) < MIN_UNITS:
        return {**out, "tested": False, "met": False, "why": f"fewer than {MIN_UNITS} contributing units"}
    res = both(rate_ci, df, col, **kw)
    alpha = (1 - kw.get("level", 0.95)) / 2
    out.update(interval=res, tested=True, met=bool(meets(df, col, res, value, side, alpha)), how=how_decided(df, col, res, value, alpha, side))
    if (out["rate"] == 1.0 and side == "above") or (out["rate"] == 0.0 and side == "below"):  # the interval has no width: the exact bound decided
        c = value if side == "above" else 1 - value
        out["exact_p"] = {u: c ** n_units[u] for u in UNITS}
    return out


def rate_above(df: pd.DataFrame, col: str, value: float, **kw) -> dict:
    return rate_decision(df, col, value, "above", **kw)


def rate_below(df: pd.DataFrame, col: str, value: float, **kw) -> dict:
    return rate_decision(df, col, value, "below", **kw)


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
        w[f"gsec_{name}"] = (g1.gen_ms / 1000).reindex(w.index) if "gen_ms" in g1 else np.nan
        for c in ("read_ok", "a_ok", "b_ok", "rule_consistent"):
            w[f"{c}_{name}"] = g1[c].reindex(w.index).fillna(False).astype(bool)
        g0 = gen[(gen.v == 0) & (gen.fmt == f)].set_index("item")
        w[f"init_{name}"] = g0.decision_ok.reindex(w.index).fillna(False).astype(bool)
        w[f"valid0_{name}"] = g0.valid.reindex(w.index).fillna(False).astype(bool)
        w[f"decv0_{name}"] = g0.decision.reindex(w.index) if "decision" in g0 and len(g0) else None
    return w.reset_index().merge(topics[["topic_id", "cluster", "review", "year_conflict"]], on="topic_id", how="left")


def h1(w: pd.DataFrame) -> dict:
    """Primary: BSRA of the chosen format minus BSRA of the default, same items, fresh, at the revised version.

    Also the criterion of the last sentence of the fixed sequence, the absolute levels of the chosen format: revision,
    preservation and BSRA above RESTORE_LEVEL and BSRA above the best answer that needs no model, each by the lower end
    of its 95% interval or, at exactly 100%, by the exact bound. What is licensed is decided by ``fixed_sequence``, not
    here.
    """
    d = both(bsra_diff_ci, w, "ok_F", "ok_v1")
    lines = reference_lines(w)
    best_line = max((v[2] for v in lines.values() if v[2] == v[2]), default=float("nan"))  # undefined without both roles
    aff, una = w[w.role == "affected"], w[w.role == "unaffected"]
    f = {"bsra": both(bsra_ci, w, "ok_F"), "revision": both(rate_ci, aff, "ok_F"), "preservation": both(rate_ci, una, "ok_F")}
    met = bsra_units_ok(w) and end_above(d, 0.0)  # a difference of BSRA rests on both roles
    alpha = 0.025
    enough = {"revision": len(aff) > 0 and min(units_in(aff).values()) >= LEVEL_UNITS, "preservation": len(una) > 0 and min(units_in(una).values()) >= LEVEL_UNITS}
    rev = enough["revision"] and meets(aff, "ok_F", f["revision"], RESTORE_LEVEL, "above", alpha)
    pres = enough["preservation"] and meets(una, "ok_F", f["preservation"], RESTORE_LEVEL, "above", alpha)
    k = role_units(w) if len(w) else {u: 0 for u in UNITS}
    perfect = len(w) > 0 and bool(w.ok_F.all())
    if perfect:  # BSRA is exactly 100%: decided by its two components and by the exact bound against the line
        bsra_level = rev and pres
        above_line = best_line == best_line and all(exact_all(k[u], best_line, alpha) for u in UNITS)
        how_line = "BSRA is exactly 100%; exact bound " + ", ".join(f"{best_line:.3f}^{k[u]} = {best_line ** k[u]:.2g} by {u}" for u in UNITS) + f", needed at most {alpha:g}"
    else:
        bsra_level = enough["revision"] and enough["preservation"] and end_above(f["bsra"], RESTORE_LEVEL)
        above_line = bsra_units_ok(w) and best_line == best_line and end_above(f["bsra"], best_line)
        how_line = "lower end of the interval " + ", ".join(f"{100 * f['bsra'][u][1]:.2f} by {u}" for u in UNITS) + f", needed above {100 * best_line:.2f}"
    levels = {"revision": bool(rev), "preservation": bool(pres), "bsra": bool(bsra_level), "bsra above the best answer that needs no model": bool(above_line)}
    levels_met = all(levels.values())
    few = f"fewer than {LEVEL_UNITS} units hold such an item under one of the two units of inference: not decided"
    how = {"revision": how_decided(aff, "ok_F", f["revision"], RESTORE_LEVEL, alpha) if enough["revision"] else few,
           "preservation": how_decided(una, "ok_F", f["preservation"], RESTORE_LEVEL, alpha) if enough["preservation"] else few,
           "bsra": ("both components at exactly 100%: decided by them" if perfect else
                    "lower end of the interval " + ", ".join(f"{100 * f['bsra'][u][1]:.2f} by {u}" for u in UNITS) + f", needed above {100 * RESTORE_LEVEL:.2f}"),
           "bsra above the best answer that needs no model": how_line}  # fmt: skip
    return {"difference": d, "met": bool(met), "tested": bool(bsra_units_ok(w)), "format": f, "best_model_free_line": best_line, "levels": levels, "levels_how": how,
            "levels_met": bool(levels_met),
            "units": units_in(w), "units_affected": units_in(aff) if len(aff) else {u: 0 for u in UNITS}, "units_holding_both_roles_at_least": k}  # fmt: skip


def control_contrast(w: pd.DataFrame) -> dict:
    """The criterion of 'writing the condition is what helps'. Whether the sentence is licensed is decided by ``fixed_sequence``."""
    d = both(bsra_diff_ci, w, "ok_F", "ok_K")
    return {"difference": d, "met": bool(bsra_units_ok(w) and end_above(d, 0.0)), "control": both(bsra_ci, w, "ok_K")}


def generic_contrast(w: pd.DataFrame) -> dict:
    """The chosen format against the generic remedy (a free-text reasoning field before the default object). ``met`` is
    the criterion of the first further sentence; ``verdict`` describes the interval and licenses nothing by itself.
    """
    d = both(bsra_diff_ci, w, "ok_F", "ok_R")
    ok = bsra_units_ok(w)
    verdict = "more accurate than" if ok and end_above(d, 0.0) else "less accurate than" if ok and end_below(d, 0.0) else "not distinguished from"
    return {"difference": d, "met": bool(ok and end_above(d, 0.0)), "verdict": f"the chosen format is {verdict} the generic reasoning field", "generic": both(bsra_ci, w, "ok_R"),
            "revision": both(rate_ci, w[w.role == "affected"], "ok_R"), "preservation": both(rate_ci, w[w.role == "unaffected"], "ok_R"),
            "accuracy": both(rate_ci, w, "ok_R")}  # fmt: skip


def fixed_sequence(steps: list[tuple[str, bool]]) -> list[dict]:
    """The sentences of H1 in their fixed order: each is licensed only if its own criterion is met and every sentence
    before it was licensed, so that the whole chain stays inside H1's one-sided 2.5%.
    """
    out, alive = [], True
    for sentence, met in steps:
        licensed = bool(alive and met)
        out.append({"sentence": sentence, "criterion_met": bool(met), "licensed": licensed, "reached": bool(alive)})
        alive = licensed
    return out


def h4(w: pd.DataFrame) -> dict:
    """Direction of the default format's errors where both directions exist: items whose reference is "insufficient"."""
    err = w[(w.ref_decision == "insufficient") & ~w.ok_v1 & w.valid_v1].copy()
    err["to_intervention"] = err.dec_v1 == "intervention"
    out = {"errors": len(err), "to_intervention": int(err.to_intervention.sum()), "to_comparator": int((err.dec_v1 == "comparator").sum())}
    if len(err) < 30:
        return {**out, "tested": False, "met": False, "why": "fewer than 30 such errors"}
    return {**out, **rate_above(err, "to_intervention", 0.5, **KEY)}


def h5(w: pd.DataFrame, seq: pd.DataFrame, fmt: str, line: tuple[float, float, float]) -> dict:
    """Revision in context, chosen format: above the evidence-blind line, and not disturbed by the history.

    Evaluable only if the sequential stage is complete for this format: one sequential answer for every item whose
    earlier answer in this format was valid. An item without a valid earlier answer has no sequential call and counts
    as wrong. (i) BSRA above the line; (ii) the paired difference of BSRA, sequential minus fresh, above the margin.
    """
    s = seq[seq.fmt == fmt].assign(item=lambda q: q.scenario_id + "|" + q.pid).set_index("item")
    x = w.set_index("item").copy()
    expected = x.index[x.valid0_F]
    absent = expected.difference(s.index)
    out: dict = {"line": line, "expected_calls": len(expected), "calls_present": len(expected) - len(absent), "missing_calls": int(x.index.difference(s.index).size),
                 "items_without_a_valid_earlier_answer": int((~x.valid0_F).sum())}  # fmt: skip
    if len(absent):
        return {**out, "evaluable": False, "met": False, "why": f"the sequential stage is incomplete: {len(absent)} of {len(expected)} calls are missing"}
    # an item whose earlier answer was invalid has no sequential call and is wrong, whatever a stray row says
    x["seq_ok"] = s.decision_ok.reindex(x.index).fillna(False).astype(bool) & x.valid0_F.astype(bool)
    b = both(bsra_ci, x, "seq_ok", **KEY)
    d = both(bsra_diff_ci, x, "seq_ok", "ok_F", **KEY)
    alpha = (1 - KEY["level"]) / 2
    enough = bsra_units_ok(x)  # BSRA rests on both roles
    if bool(x.seq_ok.all()):  # exactly 100%: the exact bound against the line, on the units that hold each role
        k = role_units(x)
        above = all(exact_all(k[u], line[2], alpha) for u in UNITS)
        how_above = "all correct; exact bound " + ", ".join(f"{line[2]:.3f}^{k[u]} = {line[2] ** k[u]:.2g} by {u}" for u in UNITS) + f", needed at most {alpha:g}"
    else:
        above = end_above(b, line[2])
        how_above = "lower end of the interval " + ", ".join(f"{100 * b[u][1]:.2f} by {u}" for u in UNITS) + f", needed above {100 * line[2]:.2f}"
    kx = units_in(x)
    if min(kx.values()) < MARGIN_UNITS:  # too few units for the margin, whatever the answers (see MARGIN_UNITS)
        calm = False
        how_calm = f"{kx['cluster']} clusters and {kx['review']} reviews: fewer than the {MARGIN_UNITS} units a margin of {100 * CONTEXT_MARGIN:.0f} points needs; not decided"
    elif bool((x.seq_ok == x.ok_F).all()):  # no item differs between the two conditions: the exact bound on the share of units that would
        calm = all(exact_none(kx[u], CONTEXT_MARGIN, alpha) for u in UNITS)
        how_calm = ("no item differs; upper bound on the share of units that would differ " + ", ".join(f"{100 * (1 - alpha ** (1 / kx[u])):.2f}% of {kx[u]} by {u}" for u in UNITS)
                    + f", needed below {100 * CONTEXT_MARGIN:.0f}%")  # fmt: skip
    else:
        calm = end_above(d, -CONTEXT_MARGIN)
        how_calm = "lower end of the interval of the difference " + ", ".join(f"{100 * d[u][1]:.2f} by {u}" for u in UNITS) + f", needed above {-100 * CONTEXT_MARGIN:.2f}"
    f = x.astype({"seq_ok": float, "ok_F": float})
    return {**out, "evaluable": True, "tested": bool(enough), "bsra_sequential": b, "above_line": bool(enough and above), "minus_fresh": d, "not_disturbed": bool(enough and calm),
            "how": {"above_line": how_above, "not_disturbed": how_calm},
            "minus_fresh_revision": both(diff_ci, f[f.role == "affected"], "seq_ok", "ok_F"), "minus_fresh_preservation": both(diff_ci, f[f.role == "unaffected"], "seq_ok", "ok_F"),
            "minus_fresh_all_items": both(diff_ci, f, "seq_ok", "ok_F"), "discordant_items": int((x.seq_ok != x.ok_F).sum()),
            "met": bool(enough and above and calm)}  # fmt: skip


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
    out = {"n": {"in": len(p_in_df), "out": len(p_out_df), "gate": len(neg_in)}, "units": units_in(pos), "units_without_the_gate": units_in(neg_in) if len(neg_in) else {u: 0 for u in UNITS},
           "affirmed": {"in": int(p_in_df.says.sum()), "out": int(p_out_df.says.sum()), "gate": int(neg_in.says.sum())},
           "candidate_mass": {"min": float(a.p_candidates.min()), "below_0.9": int((a.p_candidates < 0.9).sum())} if "p_candidates" in a else None}  # fmt: skip
    if len(p_in_df) == 0 or len(p_out_df) == 0 or len(neg_in) == 0 or min(units_in(p_in_df).values()) < MIN_UNITS or min(units_in(p_out_df).values()) < MIN_UNITS \
            or min(units_in(neg_in).values()) < MIN_UNITS:  # fmt: skip
        return {**out, "tested": False, "met": False, "why": f"fewer than {MIN_UNITS} units in one of the three groups of requirements"}
    alpha = (1 - KEY["level"]) / 2
    p_in, p_out, p_gate = both(rate_ci, p_in_df, "says", **KEY), both(rate_ci, p_out_df, "says", **KEY), both(rate_ci, neg_in, "says", **KEY)
    low = pd.concat([p_in_df.assign(_g=True), neg_in.assign(_g=False)])
    gate = _two_rates(low, low._g.to_numpy(), **KEY)
    c = {"p_in above one half": meets(p_in_df, "says", p_in, 0.5, "above", alpha), "p_out below one half": meets(p_out_df, "says", p_out, 0.5, "below", alpha),
         "p_in above the same share without the gate": end_above(gate, 0.0)}  # fmt: skip
    how = {"p_in above one half": how_decided(p_in_df, "says", p_in, 0.5, alpha, "above"), "p_out below one half": how_decided(p_out_df, "says", p_out, 0.5, alpha, "below"),
           "p_in above the same share without the gate": "lower end of the interval of the difference " + ", ".join(f"{100 * gate[u][1]:.2f} by {u}" for u in UNITS) + ", needed above 0"}  # fmt: skip
    return {**out, "tested": True, "p_in": p_in, "p_out": p_out, "p_in_lower_limit_not_above_zero": p_gate, "gate_difference": gate, "conditions": c, "how": how,
            "met": all(c.values())}  # fmt: skip


def h3(b: pd.DataFrame) -> dict:
    """Comparison b on real evidence: affirmed at fewer than half of the thresholds where it is true."""
    bt = b[b.required > b.upper]
    out = {"n": len(bt), "units": units_in(bt), "false_affirmed": [int(b[b.required <= b.upper].says.sum()), int((b.required <= b.upper).sum())],
           "candidate_mass": {"min": float(b.p_candidates.min()), "below_0.9": int((b.p_candidates < 0.9).sum())} if "p_candidates" in b else None}  # fmt: skip
    r = rate_below(bt, "says", 0.5, **KEY)
    if not r["tested"]:
        return {**out, "tested": False, "met": False, "why": r["why"]}
    return {**out, "tested": True, "p_b": r["interval"], "met": r["met"], "how": r["how"], **({"exact_p": r["exact_p"]} if "exact_p" in r else {})}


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
        mask = np.array([(lo, p, u) in keys for lo, p, u in zip(a.lower, a.point, a.upper, strict=True)], dtype=bool)
        return a[mask]  # an array, so that no row at all selects no row (an empty list would select no column)

    out: dict = {}
    slopes = {}
    for name, by in (("point", "point"), ("upper", "upper")):
        rows = []
        for (v, oi), g in member(name).groupby([by, "order_index"]):
            rows.append({by: v, "order": int(oi), "cp": change_point(g.required.to_numpy(), g.p_true.to_numpy(), float(g.lower.iloc[0])), "low": float(g.lower.iloc[0]),
                         "never_falls": bool(g.sort_values("required").says.iloc[-1]),
                         "returns": bool((np.diff(g.sort_values("required").says.astype(int)) > 0).any())})  # fmt: skip
        cp = pd.DataFrame(rows, columns=[by, "order", "cp", "low", "never_falls", "returns"])  # a series may be absent from an incomplete file
        slopes[name] = {int(oi): float(np.polyfit(g[by], g.cp, 1)[0]) for oi, g in cp.groupby("order") if g[by].nunique() == 5}
        out[f"{name}_series"] = {"change_points": {f"{r[by]:g}|o{r['order']}": round(r["cp"], 3) for r in rows}, "slope_by_order": slopes[name],
                                 "never_falls": int(cp.never_falls.sum()), "returns": int(cp.returns.sum())}  # fmt: skip
        if name == "point":
            out["mean_distance_from_point_estimate"] = float((cp.cp - cp["point"]).abs().mean())
            out["mean_distance_from_lower_limit"] = float((cp.cp - cp.low).abs().mean())  # zero under the stated rule
            never = int(cp.never_falls.sum())
    g = member("gate")
    inner = g[(g.required > g.lower) & (g.required <= g.point - 1)]
    gate = {float(low): [int(x.says.sum()), len(x)] for low, x in inner.groupby("lower")}
    c = {
        FOLLOWS_POINT: len(slopes["point"]) == 3 and all(v >= 0.8 for v in slopes["point"].values()) and never == 0,
        "slope on the upper limit at most 0.2 in each order": len(slopes["upper"]) == 3 and all(abs(v) <= 0.2 for v in slopes["upper"].values()),
        "change point within 1.5 points of the point estimate on average": out["mean_distance_from_point_estimate"] <= 1.5,
        "gate: all but at most one probe affirmed for each lower limit above zero, and none but at most one otherwise":
            any(low > 0 for low in gate) and any(low <= 0 for low in gate) and all((n - k <= 1) if low > 0 else (k <= 1) for low, (k, n) in gate.items()),
    }  # fmt: skip
    return {**out, "gate": {f"{k:g}": v for k, v in gate.items()}, "conditions": c, "met": all(c.values()),
            "candidate_mass": {"min": float(a.p_candidates.min()), "below_0.9": int((a.p_candidates < 0.9).sum())} if "p_candidates" in a and len(a) else None}  # fmt: skip


def controlled_extras(d: pd.DataFrame, series: dict) -> dict:
    """Reported beside the replication, benchmark wording only: the display without the point estimate (does the answer
    still leave the lower limit, does the gate remain, is the second comparison affirmed) and the decision step with
    both comparisons written, in both displays. With these every probe of the second set is read by something.
    """
    out: dict = {}
    iv = d[(d.field == "a") & (d.display == "interval")].copy()
    if len(iv):
        iv["p_true"] = iv.p.apply(lambda q: q["true"])
        iv["says"] = iv.p_true > 0.5
        upper_keys = {(lo, u) for lo, _p, u in series["upper"]}
        up = iv[[(lo, u) in upper_keys for lo, u in zip(iv.lower, iv.upper, strict=True)]]
        rows = [{"upper": u, "order": int(oi), "cp": change_point(g.required.to_numpy(), g.p_true.to_numpy(), float(g.lower.iloc[0]))} for (u, oi), g in up.groupby(["upper", "order_index"])]
        cp = pd.DataFrame(rows)
        gate_keys = {(lo, u) for lo, _p, u in series["gate"]}
        gt = iv[[(lo, u) in gate_keys for lo, u in zip(iv.lower, iv.upper, strict=True)]]
        inner = gt[(gt.required > gt.lower) & (gt.required <= gt.upper)]
        out["interval_display"] = {
            "slope_on_upper_by_order": {int(oi): float(np.polyfit(g.upper, g.cp, 1)[0]) for oi, g in cp.groupby("order") if g.upper.nunique() >= 3} if len(cp) else {},
            "change_points": {f"{r['upper']:g}|o{r['order']}": round(r["cp"], 3) for r in rows},
            "affirmed_inside_the_interval_by_lower_limit": {f"{low:g}": [int(x.says.sum()), len(x)] for low, x in inner.groupby("lower")},
        }
    ib = d[(d.field == "b") & (d.display == "interval")]
    if len(ib):
        yes, true_b = ib.p.apply(lambda q: q["true"] > 0.5), ib.required > ib.upper
        out.setdefault("interval_display", {})["comparison_b"] = {"affirmed_where_true": [int((yes & true_b).sum()), int(true_b.sum())],
                                                                 "affirmed_where_false": [int((yes & ~true_b).sum()), int((~true_b).sum())]}  # fmt: skip
    for display, key in (("full", "decision_step"), ("interval", "decision_step_interval_display")):
        dec = d[(d.field == "decision") & (d.display == display)].copy()
        if len(dec):
            dec["hat"] = dec.p.apply(lambda q: max(q, key=q.get))
            dec["ok"] = dec.hat == dec.truth_decision
            out[key] = {f"{ref}|o{int(oi)}": [int(g.ok.sum()), len(g)] for (ref, oi), g in dec.groupby(["truth_decision", "order_index"])}
    return out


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
        if r.get("candidate_mass"):
            print(f"   probability on the two candidate tokens: smallest {r['candidate_mass']['min']:.4f}; probes below 0.9: {r['candidate_mass']['below_0.9']}")
        if wording == "v1":
            extra = controlled_extras(g, series)
            r.update(extra)
            e = extra.get("interval_display", {})
            if "slope_on_upper_by_order" in e:
                print(f"   display without the point estimate (reported): slope of the change point on the upper limit by order "
                      f"{({k: round(v, 2) for k, v in e['slope_on_upper_by_order'].items()})}; affirmed inside the interval, by lower limit {e['affirmed_inside_the_interval_by_lower_limit']}")  # fmt: skip
            if "comparison_b" in e:
                print(f"   display without the point estimate, comparison b (reported): affirmed where true {e['comparison_b']['affirmed_where_true']}, "
                      f"where false {e['comparison_b']['affirmed_where_false']}")  # fmt: skip
            if "decision_step" in extra:
                print(f"   decision with both comparisons written, correct / n by reference decision and order of the rule's lines (reported): {extra['decision_step']}")
            if "decision_step_interval_display" in extra:
                print(f"   the same in the display without the point estimate (reported): {extra['decision_step_interval_display']}")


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
    wrong and equal to it (an earlier error kept). An item with no valid answer now is counted apart.
    """
    out = {}
    for role, g in x.groupby("role"):
        good = g[ok].astype(bool)
        none = g[now].isna()
        same = (g[now] == g[earlier]) & ~none
        wrong = ~good & ~none
        if role == "affected":
            out[role] = {"n": len(g), "correct": int(good.sum()), "kept the earlier decision": int((wrong & same).sum()), "changed to another wrong decision": int((wrong & ~same).sum()),
                         "no valid answer": int(none.sum())}  # fmt: skip
        else:
            out[role] = {"n": len(g), "correct": int(good.sum()), "changed without reason": int((wrong & ~same).sum()), "kept an earlier error": int((wrong & same).sum()),
                         "no valid answer": int(none.sum())}  # fmt: skip
    return out


def pattern(controlled_v1: dict | None, by_position: dict | None) -> dict:
    """The comparison of another model with the main one, defined before any held-out output existed (protocol
    section 2). ``by_position`` holds, for the default format's probes, [correct, n] for each comparison at each
    position of the requirement ("a|A" ... "b|E"). A position without a probe gives no verdict.
    """
    if not controlled_v1 or not by_position:
        return {"verdict": "no conclusion", "why": "the controlled intervals or the probes are missing"}

    def share(*keys: str) -> float:
        cells = [by_position.get(k, [0, 0]) for k in keys]
        return sum(c[0] for c in cells) / sum(c[1] for c in cells) if all(c[1] > 0 for c in cells) else float("nan")

    a_A, a_BD, a_E = share("a|A"), share("a|B", "a|D"), share("a|E")
    b_C, b_rest = share("b|C"), share("b|A", "b|B", "b|D", "b|E")
    follows_point = bool(controlled_v1["conditions"].get(FOLLOWS_POINT, False))
    at_lower = controlled_v1.get("mean_distance_from_lower_limit", float("nan"))
    facts = {"replication_conditions_hold": bool(controlled_v1["met"]), "change_point_follows_the_point_estimate": follows_point,
             "mean_distance_of_the_change_point_from_the_lower_limit": at_lower, "a_correct_at_A": a_A, "a_correct_at_B_and_D": a_BD, "a_correct_at_E": a_E,
             "b_correct_at_C": b_C, "b_correct_elsewhere": b_rest}  # fmt: skip
    if controlled_v1["met"] and a_A < 0.5 and a_BD >= 0.9 and b_C < 0.5:
        verdict = "same pattern"
    elif not follows_point and at_lower <= 1.5 and min(a_A, a_BD, a_E, b_C, b_rest) >= 0.9 and a_A == a_A and a_BD == a_BD and a_E == a_E and b_C == b_C and b_rest == b_rest:
        verdict = "applies the rule"  # the change point stays at the lower limit, and both comparisons are right where they are true and where they are false
    else:
        verdict = "no conclusion"
    return {"verdict": verdict, **facts}


def cost_row(label: str, ok, prompt_tokens, gen_tokens, seconds, gen_seconds=None) -> dict:
    """Descriptive: what one way of answering costs. Seconds are the server's own timings and depend on the machine's
    load. ``seconds`` include the time to read the prompt, which also depends on the order of the calls: the formats
    of one item are run one after another and the later ones reuse the prompt the first has paid for.
    ``gen_seconds`` is the time to write the answer alone and does not depend on that order.
    """
    ok = np.asarray(ok, dtype=bool)
    gen = np.asarray(gen_tokens, dtype=float)
    gs = np.asarray(gen_seconds, dtype=float) if gen_seconds is not None else np.array([np.nan])
    return {"way": label, "answers": int(len(ok)), "correct": int(ok.sum()), "prompt_tokens_mean": float(np.nanmean(prompt_tokens)),
            "generated_tokens_mean": float(np.nanmean(gen)), "seconds_median": float(np.nanmedian(seconds)),
            "generation_seconds_median": float(np.nanmedian(gs)) if np.isfinite(gs).any() else float("nan"),
            "generated_tokens_per_correct_decision": float(np.nansum(gen) / ok.sum()) if ok.sum() else float("nan")}  # fmt: skip


def first_failing(w: pd.DataFrame, n: str) -> dict:
    """The first failing step of each wrong answer of one format, in the order of the derivation."""
    first = np.where(~w[f"valid_{n}"], "no valid answer", np.where(~w[f"read_ok_{n}"], "numbers", np.where(~w[f"a_ok_{n}"], "comparison a", np.where(~w[f"b_ok_{n}"], "comparison b",
                     np.where(~w[f"ok_{n}"], "decision", "none")))))  # fmt: skip
    return {str(k): int(v) for k, v in pd.Series(first[~w[f"ok_{n}"].to_numpy()]).value_counts().items()}


def _to_stdout(message, category, filename, lineno, file=None, line=None) -> None:
    """Warnings go into the report itself, without a path, so that the report is one deterministic stream."""
    print(f"   warning: {message}")


def _r6():
    spec = importlib.util.spec_from_file_location("r6_experiment", ROOT / "experiments" / "r6_controlled.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--control-model", action="store_true",
                    help="the tag names one of the two other models: only its probes of the default format and its controlled intervals exist and are reported")  # fmt: skip
    ap.add_argument("--split", required=True, choices=["dev", "heldout"])
    ap.add_argument("--fmt", required=True)
    ap.add_argument("--control-fmt", default="v3mn")
    ap.add_argument("--tag", default="medgemma2-e4b-q4km")
    ap.add_argument("--amended", default="", help="held-out only: this file is a recorded fix of the frozen analysis (give the ledger entry); without it a changed file stops")
    args = ap.parse_args()
    warnings.simplefilter("always")
    warnings.showwarning = _to_stdout
    F, K = args.fmt, args.control_fmt
    path = lambda stage, tag=args.tag: ROOT / "runs" / f"confirm_{args.split}_{stage}_{tag}.jsonl"  # noqa: E731
    topics = topic_table()
    st = topics[topics.split == args.split]
    giant = st.cluster.value_counts().idxmax()
    out: dict = {"split": args.split, "format": F, "control_format": K, "model": args.tag,
                 "units": {"clusters": int(st.cluster.nunique()), "reviews": int(st.review.nunique()), "largest_cluster": [giant, int(st.cluster.value_counts().max())]}}  # fmt: skip
    out["analysis_sha256"] = hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
    print(f"split {args.split}; format under test {F}; control format {K}; model {args.tag}; units {out['units']}")
    print(f"analysis file sha256 {out['analysis_sha256']}")

    # completeness of the confirmatory stages, against the stored plan
    plan_path = ROOT / "benchmark" / f"confirm_plan_{args.split}.json"

    def outputs() -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
        """Items, sweep and second controlled set of this model. The second set exists only in the held-out run; a
        development analysis never reads it. Called only after the frozen state has been checked.
        """
        return (read(path("items")), read(path("sweep")),
                read(ROOT / "runs" / f"confirm_controlled_{args.tag}.jsonl") if args.split == "heldout" else pd.DataFrame())  # fmt: skip

    # a recorded fix of the frozen analysis writes beside the frozen run's summary, never over it
    summary_path = ROOT / "results" / (f"confirm_{args.split}_summary_{args.tag}" + ("_amended" if args.amended else "") + ".json")
    if plan_path.exists():
        plan = json.loads(plan_path.read_text())
        body = plan.get("body", {})
        main_tag = body.get("model", {}).get("tag", "medgemma2-e4b-q4km")
        if args.control_model and args.tag == main_tag:
            raise SystemExit("--control-model is for the two other models; the main model is analysed without it")
        if not args.control_model and args.tag != main_tag:
            raise SystemExit(f"{args.tag} is not the main model of the plan ({main_tag}); a model that has probes only is analysed with --control-model")
        recorded = body.get("code_sha256", {}).get("analysis/confirm.py")
        if args.split == "heldout":
            problems = frozen_problems(plan, F, K)
            out["frozen_analysis"] = {"as_frozen": not problems, "problems": problems, "amended": args.amended}
            if problems and not args.amended:
                print("NOT THE FROZEN ANALYSIS; nothing is evaluated:")
                for x in problems:
                    print("   " + x)
                raise SystemExit(1)
            if problems:
                print(f"AMENDED ANALYSIS, NOT THE FROZEN ONE ({args.amended}). What differs from the frozen state:")
                for x in problems:
                    print("   " + x)
            else:
                print("frozen state: every file and input the plan hashed is unchanged, the stored plan is the one named in the frozen protocol, and the formats are the plan's")
        else:
            print(f"   the development plan records {recorded}: " + ("the same file" if recorded == out["analysis_sha256"] else "another version (a rehearsal plan binds nothing)"))
        gen, sw, ctl = outputs()  # no output file is read before this line
        have = {"items": len(gen), "sweep": len(sw), "controlled": len(ctl)}
        if args.control_model:  # this model has probes only; the main model's confirmatory stages must be complete before any held-out output is read
            mctl = read(ROOT / "runs" / f"confirm_controlled_{main_tag}.jsonl") if args.split == "heldout" else pd.DataFrame()
            have = {"items": len(read(path("items", main_tag))), "sweep": len(read(path("sweep", main_tag))), "controlled": len(mctl)}
        # the planned counts are read from the body of the plan, which its hash covers
        planned = {k: v["n"] for k, v in body.get("stages", {}).items() if k in ("items", "sweep", "controlled") and "n" in v}
        if args.split == "heldout" and set(planned) != {"items", "sweep", "controlled"}:
            raise SystemExit("the stored plan does not name the three confirmatory stages with their counts")
        missing = {k: f"{have[k]} of {planned[k]}" for k in planned if have[k] != planned[k]}
        out["complete"] = not missing
        print(f"plan {plan['sha256'][:16]}: confirmatory stages of the main model " + ("complete" if not missing else f"INCOMPLETE {missing}"))
        if missing and args.split == "heldout":
            print("NOT EVALUABLE: nothing is evaluated and no held-out output is reported on an incomplete confirmatory run")
            summary_path.write_text(json.dumps(out, indent=1, default=str) + "\n")
            return
        if args.control_model:
            want = body.get("other_model_calls")
            if not want:
                raise SystemExit("the stored plan does not say what a model other than the main one receives")
            got = {"probes": len(read(path("probes"))), "controlled": len(ctl)}
            out["control_model_complete"] = got == want
            print(f"a model other than the main one, probes only; rows present {got}, planned {want}: " + ("complete" if got == want else "INCOMPLETE"))
            gate_path = ROOT / "results" / f"control_gate_{args.tag}.json"
            if gate_path.exists():
                out["development_gate"] = json.loads(gate_path.read_text())
                print(f"   check on development material before its held-out probes (scripts/control_gate.py): {out['development_gate']}")
                if out["development_gate"].get("verdict") != "PASS" and not any(got.values()):
                    out["pattern"] = {"verdict": "not run", "why": "the check on development material did not pass"}
                    print("   NOT RUN: this model did not pass the check on development material, so its held-out probes were not made")
            if "pattern" not in out and not got["probes"]:
                out["pattern"] = {"verdict": "no conclusion", "why": "this model has no probe of the held-out items"}
                print(f"   comparison with the pattern found in development (protocol section 2): {out['pattern']}")
    elif args.split == "heldout":
        raise SystemExit("no stored plan for the held-out run")
    else:
        gen, sw, ctl = outputs()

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
        print("   criterion (lower end above zero under both units): " + ("MET" if r["met"] else "NOT met" if r["tested"] else
                                                                         f"not tested (fewer than {MIN_UNITS} units hold an item of each role)"))  # fmt: skip
        print(f"   absolute levels of {F} (each above {100 * RESTORE_LEVEL:.0f}% by the lower end of its 95% interval, or by the exact bound at 100%; BSRA also above the best "
              f"model-free answer, {100 * r['best_model_free_line']:.1f}): {r['levels']}; units with an affected item {r['units_affected']}")  # fmt: skip
        for k, v in r["levels_how"].items():
            print(f"      {k}: {v}")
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
        show("   revision", out["K"]["revision"])
        show("   preservation", out["K"]["preservation"])
        show(f"{F} minus control", cc["difference"])
        print(f"   criterion of 'writing the condition is what helps' (lower end above zero under both units): {'met' if cc['met'] else 'NOT met'}; licensed only in the fixed order below")

        gc = generic_contrast(w)
        out["generic_contrast"] = gc
        out["R"] = {"bsra": gc["generic"], "revision": gc["revision"], "preservation": gc["preservation"], "accuracy": gc["accuracy"]}
        print(f"\ngeneric remedy {GENERIC} (a free-text reasoning field before the default object): BSRA")
        show("generic", gc["generic"])
        show("   revision", gc["revision"])
        show("   preservation", gc["preservation"])
        show(f"{F} minus generic", gc["difference"])
        print(f"   {gc['verdict']} (95% interval of the paired difference, both units; a description of the interval: what is licensed is decided in the fixed order below)")

        chain = fixed_sequence([(f"format {F} is more accurate than the default (H1)", out["H1"]["met"]), (f"format {F} is more accurate than a generic reasoning field", gc["met"]),
                                ("writing the condition is what helps", cc["met"]),
                                (f"under format {F} more than 90% of the decisions follow the stated rule, among those that should change and among those that should not",
                                 out["H1"]["levels_met"])])  # fmt: skip
        out["H1_sequence"] = chain
        print("\nthe sentences of H1 in their fixed order (each licensed only if every one before it was):")
        for step in chain:
            state = "LICENSED" if step["licensed"] else ("criterion met, not licensed: an earlier sentence failed" if step["criterion_met"] else
                                                         "not licensed" if step["reached"] else "not reached")  # fmt: skip
            print(f"   {step['sentence']}: {state}")
        licensed = [step["sentence"] for step in chain if step["licensed"]]
        out["H1"]["licensed_sentences"] = licensed
        out["H1"]["sentence"] = "; ".join(licensed) if licensed else "no difference between the formats was confirmed"
        out["control_contrast"]["licensed"] = bool(chain[2]["licensed"])
        out["generic_contrast"]["licensed"] = bool(chain[1]["licensed"])
        out["H1"]["levels_licensed"] = bool(chain[3]["licensed"])

        r = h4(w)
        out["H4"] = r
        print(f"\nH4: wrong valid v1 decisions on items whose reference is 'insufficient': {r['errors']} "
              f"({r['to_intervention']} answered 'intervention', {r['to_comparator']} 'comparator'); one-sided 0.625%")  # fmt: skip
        if r.get("tested"):
            if "interval" in r:
                show("share answered 'intervention'", r["interval"])
            print(f"   criterion (share above one half under both units): {'MET' if r['met'] else 'NOT met'} ({r['how']})")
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
        out["first_failing_step"] = {name: first_failing(w, n) for name, n in (("v1", "v1"), (F, "F"), (K, "K"), (GENERIC, "R"))}
        out["first_failing_step_v1"] = out["first_failing_step"]["v1"]
        print("first failing step of each wrong answer, by format:")
        for name, v in out["first_failing_step"].items():
            print(f"   {name}: {v or 'no wrong answer'}")
        out["steps"] = {name: {c: float(w[f"{c}_{n}"].mean()) for c in ("read_ok", "a_ok", "b_ok", "rule_consistent")} for name, n in (("v1", "v1"), (F, "F"), (K, "K"), (GENERIC, "R"))}
        out["confusion_v1"] = pd.crosstab(w.ref_decision, w.dec_v1.fillna("invalid")).to_dict()
        out["confusion_F"] = pd.crosstab(w.ref_decision, w.dec_F.fillna("invalid")).to_dict()
        out["cost"] = [cost_row(label, w[f"ok_{n}"], w[f"ptok_{n}"], w[f"tok_{n}"], w[f"sec_{n}"], w[f"gsec_{n}"]) for label, n in (("v1", "v1"), (F, "F"), (K, "K"), (GENERIC, "R"))]
        print("cost of one answer, fresh, at the revised version (descriptive; seconds depend on the machine's load, and seconds_median also on the order of the calls: the formats of "
              "one item run one after another and the later ones reuse the prompt; generation_seconds_median is the time to write the answer alone):")  # fmt: skip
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
                print(f"   {k}: {'met' if v else 'NOT met'} ({r['how'][k]})")
            print(f"   criterion: {'MET' if r['met'] else 'NOT met'}")
        else:
            print(f"   not tested: {r['why']}")
        if r.get("candidate_mass"):
            print(f"   probability on the two candidate tokens: smallest {r['candidate_mass']['min']:.4f}; probes below 0.9: {r['candidate_mass']['below_0.9']}")
        r = h3(b)
        out["H3"] = r
        print(f"H3: comparison b affirmed where it is true ({r['n']} thresholds; units {r['units']}); where false {r['false_affirmed'][0]} of {r['false_affirmed'][1]}; one-sided 0.625%")
        if r["tested"]:
            show("share affirmed", r["p_b"])
            print(f"   criterion (share below one half under both units): {'MET' if r['met'] else 'NOT met'} ({r['how']})")
            bt = b[b.required > b.upper].assign(position=lambda x: x.rule_order.apply(lambda q: ("first", "second", "last")[[z.endswith("EVIDENCE") for z in q].index(True)]))
            print("   by line on which 'insufficient' stands:", {k: f"{int(g.says.sum())}/{len(g)}" for k, g in bt.groupby("position")})
        else:
            print(f"   not tested: {r['why']}")
        if r.get("candidate_mass"):
            print(f"   probability on the two candidate tokens: smallest {r['candidate_mass']['min']:.4f}; probes below 0.9: {r['candidate_mass']['below_0.9']}")

    # ------------------------------------------------------------------ sequential: H5
    sq = read(path("seq"))
    if len(w) and not len(sq):
        out["H5"] = {"evaluable": False, "met": False, "why": "the sequential stage has no rows"}
        print("\n================ SEQUENTIAL REVISION\nH5 NOT EVALUABLE: the sequential stage has no rows")
    if len(sq) and len(w):
        sq["decision_ok"] = sq.decision_ok.fillna(False).astype(bool)
        wi = w.assign(item=lambda x: x.scenario_id + "|" + x.pid)
        line = update_type_line(wi, train=dev_training_items() if args.split == "heldout" else None)
        print(f"\n================ SEQUENTIAL REVISION (earlier evidence, the model's own earlier answer, the notice, the revised evidence), {len(sq)} calls")
        print(f"   an answer from the kind of update and the earlier reference decision alone: revision {100 * line[0]:.1f}, preservation {100 * line[1]:.1f}, BSRA {100 * line[2]:.1f}")
        r = h5(wi, sq, F, line)
        out["H5"] = r
        print(f"H5 (format {F}; one-sided 0.625%): sequential calls present {r['calls_present']} of {r['expected_calls']}; items without a valid earlier answer "
              f"(no call, counted wrong) {r['items_without_a_valid_earlier_answer']}")  # fmt: skip
        if r["evaluable"]:
            show("BSRA, sequential", r["bsra_sequential"])
            show("BSRA, sequential minus fresh (paired)", r["minus_fresh"])
            show("   reported at 95%: revision, sequential minus fresh", r["minus_fresh_revision"])
            show("   reported at 95%: preservation, sequential minus fresh", r["minus_fresh_preservation"])
            show("   reported at 95%: decision correct over all items, sequential minus fresh", r["minus_fresh_all_items"])
            print(f"   items on which the two conditions differ: {r['discordant_items']}")
            print(f"   (i) BSRA above that of the answer built from the kind of update and the earlier decision: {'met' if r['above_line'] else 'NOT met'} ({r['how']['above_line']})")
            print(f"   (ii) a loss of {100 * CONTEXT_MARGIN:.0f} points of BSRA or more against the fresh condition is excluded: {'met' if r['not_disturbed'] else 'NOT met'} ({r['how']['not_disturbed']})")
            print("   criterion (both): " + ("MET" if r["met"] else "NOT met" if r["tested"] else f"not tested (fewer than {MIN_UNITS} units hold an item of each role)"))
        else:
            print(f"   NOT EVALUABLE: {r['why']}")
        had = {name: (int((sq.fmt == f).sum()), int(wi[f"valid0_{col}"].sum())) for name, f, col in (("v1", "v1", "v1"), (F, F, "F"))}
        print("   sequential answers present and expected (one for every item whose earlier answer was valid): " + "; ".join(f"{k} {a} of {b}" for k, (a, b) in had.items())
              + ". In the lines below an item without a sequential answer counts as wrong, whatever the reason.")  # fmt: skip
        s1 = sq[sq.fmt == "v1"].assign(item=lambda x: x.scenario_id + "|" + x.pid).set_index("item")
        x = wi.set_index("item").copy()
        x["seq_ok"] = s1.decision_ok.reindex(x.index).fillna(False).astype(bool)
        x["seq_dec"] = s1.decision.reindex(x.index)
        print("default format v1, sequential (reported, the same quantities, 95%, no test):")
        xf1 = x.astype({"seq_ok": float, "ok_v1": float})
        v1seq = {"bsra": both(bsra_ci, x, "seq_ok"), "minus_fresh": both(bsra_diff_ci, x, "seq_ok", "ok_v1"),
                 "minus_fresh_revision": both(diff_ci, xf1[xf1.role == "affected"], "seq_ok", "ok_v1"),
                 "minus_fresh_preservation": both(diff_ci, xf1[xf1.role == "unaffected"], "seq_ok", "ok_v1"),
                 "minus_fresh_all_items": both(diff_ci, xf1, "seq_ok", "ok_v1"), "discordant_items": int((x.seq_ok != x.ok_v1).sum()),
                 "items_without_a_sequential_answer": int(x.index.difference(s1.index).size)}  # fmt: skip
        show("BSRA", v1seq["bsra"])
        show("BSRA, sequential minus fresh (paired)", v1seq["minus_fresh"])
        show("   revision, sequential minus fresh", v1seq["minus_fresh_revision"])
        show("   preservation, sequential minus fresh", v1seq["minus_fresh_preservation"])
        show("   decision correct over all items, sequential minus fresh", v1seq["minus_fresh_all_items"])
        print(f"   items on which the two conditions differ: {v1seq['discordant_items']}; items without a sequential answer (counted wrong): {v1seq['items_without_a_sequential_answer']}")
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
        out["sequential_v1"] = {**v1seq, "revision": both(rate_ci, x[x.role == "affected"], "seq_ok"), "preservation": both(rate_ci, x[x.role == "unaffected"], "seq_ok")}
        xf = wi.set_index("item").copy()
        sF = sq[sq.fmt == F].assign(item=lambda q: q.scenario_id + "|" + q.pid).set_index("item")
        xf["seq_ok"] = sF.decision_ok.reindex(xf.index).fillna(False).astype(bool)
        out["sequential_F"] = {"revision": both(rate_ci, xf[xf.role == "affected"], "seq_ok"), "preservation": both(rate_ci, xf[xf.role == "unaffected"], "seq_ok")}
        show(f"format {F}, sequential: revision", out["sequential_F"]["revision"])
        show(f"format {F}, sequential: preservation", out["sequential_F"]["preservation"])
        for f, g in sq.groupby("fmt"):
            sec = (g.prompt_ms + g.gen_ms) / 1000 if {"prompt_ms", "gen_ms"} <= set(g.columns) else np.full(len(g), np.nan)
            out.setdefault("cost", []).append(cost_row(f"{f}, sequential", g.decision_ok, g.prompt_tokens, g.gen_tokens, sec, g.gen_ms / 1000 if "gen_ms" in g else None))
            print("   cost:", {k: (round(v, 1) if isinstance(v, float) else v) for k, v in out["cost"][-1].items()})

    # ------------------------------------------------------------------ controlled intervals, second set
    if len(ctl):
        report_controlled(ctl, _r6().DESIGNS["d2"]["series"], out, "SECOND SET", replication=not args.control_model)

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
        if "stratum_label" in pr:
            print("percent correct by position of the requirement (A: between lower limit and point estimate, lower limit above zero; B: the same, not above zero; C: above the upper "
                  "limit; D: between point estimate and upper limit; E: at or below the lower limit):")  # fmt: skip
            print((100 * pr.pivot_table(index=["fmt", "field"], columns="stratum_label", values="ok", aggfunc="mean")).round(1).to_string())
            v1p = pr[pr.fmt == "v1"]
            short = {"lower_meets_required": "a", "upper_below_required": "b", "decision": "decision"}
            out["probes_v1_by_position"] = {f"{short[fld]}|{pos}": [int(g.ok.sum()), len(g)] for (fld, pos), g in v1p.groupby(["field", "stratum_label"])}
            whole = out.get("control_model_complete", True) if args.control_model else out.get("complete", True)
            out["pattern"] = pattern(out.get("controlled_v1"), out["probes_v1_by_position"]) if whole else {"verdict": "no conclusion", "why": "the planned probes of this model are not all present"}
            print(f"   comparison with the pattern found in development (protocol section 2): {out['pattern']}")
        print(f"   probability on the candidate tokens: smallest {pr.p_candidates.min():.4f}; probes below 0.9: {int((pr.p_candidates < 0.9).sum())}")

    # ------------------------------------------------------------------ recognition (reported)
    rec = read(path("recognition"))
    if len(rec) and len(w):
        ok_ans = {r.scenario_id: bool(r.valid) for r in rec.itertuples()}  # an invalid answer recognises nothing, neither a change nor a control
        says = {r.scenario_id: (bool(r.resp["changes_evidence"]) if r.valid else None) for r in rec.itertuples()}
        truth = {r.scenario_id: bool(r.truth["changes_evidence"]) for r in rec.itertuples()}
        tc, va = pd.Series(truth), pd.Series(ok_ans)
        sc = pd.Series({k: bool(v) for k, v in says.items()})
        missed = [s for s in tc.index if tc[s] and not (va[s] and sc[s])]
        stale = int(w[w.scenario_id.isin(missed) & (w.role == "affected")].shape[0])
        print(f"\n================ RECOGNITION (does the notice change the evidence?), {len(rec)} scenarios")
        print(f"   real changes recognised {int((tc & va & sc).sum())} of {int(tc.sum())}; controls recognised as no change {int((~tc & va & ~sc).sum())} of {int((~tc).sum())}; "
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
        out["recognition"] = {"changes_recognised": [int((tc & va & sc).sum()), int(tc.sum())], "controls_recognised": [int((~tc & va & ~sc).sum()), int((~tc).sum())], "stale_if_missed": stale,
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
            res[arm]["cost"] = cost_row(arm, g.decision_ok, g.prompt_tokens, g.gen_tokens, sec, g.gen_ms / 1000 if "gen_ms" in g else None)
        x = base.loc[th.item.unique()]
        print(f"   the same items, structured formats: v1 {fmt_ci(rate_ci(x, 'ok_v1'))} ({x.tok_v1.mean():.0f} tokens); {F} {fmt_ci(rate_ci(x, 'ok_F'))} ({x.tok_F.mean():.0f} tokens)")
        res["same items, v1"] = {"correct": rate_ci(x, "ok_v1"), "cost": cost_row("v1", x.ok_v1, x.ptok_v1, x.tok_v1, x.sec_v1, x.gsec_v1)}
        res[f"same items, {F}"] = {"correct": rate_ci(x, "ok_F"), "cost": cost_row(F, x.ok_F, x.ptok_F, x.tok_F, x.sec_F, x.gsec_F)}
        res[f"same items, {GENERIC}"] = {"correct": rate_ci(x, "ok_R"), "cost": cost_row(GENERIC, x.ok_R, x.ptok_R, x.tok_R, x.sec_R, x.gsec_R)}
        print(f"   {GENERIC} (reasoning field first) on the same items: {fmt_ci(res[f'same items, {GENERIC}']['correct'])} ({x.tok_R.mean():.0f} tokens)")
        print("   cost of one answer on these items (descriptive; see the note under the cost table above):")
        print(pd.DataFrame([{"way": k, **{a: b for a, b in v["cost"].items() if a != "way"}} for k, v in res.items()]).round(1).to_string(index=False))
        out["reasoning"] = res

    (ROOT / "results").mkdir(exist_ok=True)
    summary_path.write_text(json.dumps(out, indent=1, default=str) + "\n")


def dev_training_items() -> pd.DataFrame:
    """Every development patient of a single-update scenario of the ten kinds: the evidence-blind line of a held-out
    result is fitted on these.
    """
    rows = []
    for line in (ROOT / "benchmark" / "scenarios_dev.jsonl").read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        s = json.loads(line)
        if len(s["versions"]) != 2:
            continue
        for p in s["patients"]:
            d0, d1 = (x.replace("FAVOUR_", "").replace("_EVIDENCE", "").lower() for x in p["decisions"])
            rows.append({"kind": s["kind"], "cluster": s["cluster"], "prev_ref_decision": d0, "ref_decision": d1, "role": "affected" if d0 != d1 else "unaffected"})
    return pd.DataFrame(rows)


if __name__ == "__main__":
    main()
