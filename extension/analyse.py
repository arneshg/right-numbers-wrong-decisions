"""The extension's analysis (docs/EXTENSION_PROTOCOL.md, sections 4 to 7). No model is called.

    python extension/analyse.py --split heldout     # every registered model; refuses unless the protocol is frozen
    python extension/analyse.py --split dev         # the rehearsal

Reads extension/runs/, prints the report, and writes extension/results/summary_<tag>.json and pooled.json.

The endpoint, the two units of inference, the bootstrap, the unit minimums and the pattern verdict are the frozen
analysis's own functions, imported and called. What is written here is what a study of several models needs and the
frozen analysis does not have: completeness for each model, the tests at the extension's levels (one-sided 1.25%,
the lower end of a 97.5% interval, 20,000 resamples), Holm's order over models, the estimates pooled over models
with one resampling of the units, the equivalence of two precisions, and the columns of the deterministic solver.
"""

from __future__ import annotations

import argparse
import importlib.util
import json
import sys

import common
import numpy as np
import pandas as pd
import solver
from common import RESULTS, ROOT, RUNS, cf

from clinrevise.stats import SEED, boot, bsra_ci, bsra_diff_ci, cluster_totals, rate_ci

spec = importlib.util.spec_from_file_location("confirm_analysis_frozen", ROOT / "analysis" / "confirm.py")
an = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = an
spec.loader.exec_module(an)

TEST = {"level": 0.975, "n_boot": 20000}  # one-sided 1.25%
ALPHA = 0.0125
MARGIN = 0.05  # equivalence of precisions, in BSRA
MIN_MODELS = 3
FORMATS = (("v1", "default"), ("R", "reasoning field first"), ("K", "numbers side by side"), ("F", "each condition written"))
MAIN_ITEMS = ROOT / "runs" / "confirm_heldout_items_medgemma2-e4b-q4km.jsonl"


def pct(res: dict) -> str:
    return "; ".join(f"by {u} {100 * res[u][0]:.1f} ({100 * res[u][1]:.1f} to {100 * res[u][2]:.1f})" for u in an.UNITS)


def share_at_or_below_zero(w: pd.DataFrame, a: str, b: str, unit: str, n_boot: int = TEST["n_boot"]) -> float:
    """The share of bootstrap resamples in which the paired difference of BSRA (a minus b) is at or below zero: the same
    units, seed and statistic as ``clinrevise.stats.bsra_diff_ci``, which returns the interval only.
    """
    aff = (w.role == "affected").to_numpy()
    x = w[a].astype(float).to_numpy() - w[b].astype(float).to_numpy()
    t = cluster_totals(w, {"da": x * aff, "na": aff.astype(float), "du": x * ~aff, "nu": (~aff).astype(float)}, unit)
    k = len(t["na"])
    draws = np.random.default_rng(SEED).integers(0, k, size=(n_boot, k))
    with np.errstate(divide="ignore", invalid="ignore"):
        vals = 0.5 * (t["da"][draws].sum(axis=1) / t["na"][draws].sum(axis=1) + t["du"][draws].sum(axis=1) / t["nu"][draws].sum(axis=1))
    vals = vals[np.isfinite(vals)]
    return float((vals <= 0).mean()) if vals.size >= 0.9 * n_boot else float("nan")


def holm(p: dict[str, float], alpha: float = ALPHA) -> dict[str, bool]:
    """Holm's step-down procedure: the smallest p against alpha/m, the next against alpha/(m-1), and so on; the first
    that fails stops it. A p that is not a number fails.
    """
    order = sorted(p, key=lambda k: (not np.isfinite(p[k]), p[k]))
    out, alive = {}, True
    for i, k in enumerate(order):
        alive = alive and np.isfinite(p[k]) and p[k] <= alpha / (len(order) - i)
        out[k] = bool(alive)
    return out


def planned_ids(split: str, family: str) -> dict[str, set]:
    return {s: {getattr(x, "call_id", None) or x.probe_id for x in xs} for s, xs in common.request_sets(split, family).items()}


def load(tag: str, split: str, stage: str) -> pd.DataFrame:
    return an.read(RUNS / f"{split}_{stage}_{tag}.jsonl")


def by_position(pr: pd.DataFrame) -> dict:
    """The default format's probes by step and position of the requirement: the lines of the frozen analysis's main."""
    pr = pr.copy()
    pr["hat"] = pr.p.apply(lambda q: max(q, key=q.get))
    pr["target"] = [t["decision"] if f == "decision" else ("true" if t[f] else "false") for t, f in zip(pr.truth, pr.field, strict=True)]
    pr["ok"] = pr.hat == pr.target
    short = {"lower_meets_required": "a", "upper_below_required": "b", "decision": "decision"}
    return {f"{short[fld]}|{pos}": [int(g.ok.sum()), len(g)] for (fld, pos), g in pr[pr.fmt == "v1"].groupby(["field", "stratum_label"])}


def model_summary(m: dict, split: str, topics: pd.DataFrame, plan: dict[str, set]) -> tuple[dict, pd.DataFrame | None]:
    tag = m["tag"]
    out: dict = {"tag": tag, "name": m["name"], "family": m["family"], "split": split}
    gate_file = RESULTS / f"gate_{tag}.json"
    out["gate"] = json.loads(gate_file.read_text(encoding="utf-8"))["verdict"] if gate_file.exists() else "missing"
    frames = {s: load(tag, split, s) for s in plan}
    out["rows"] = {s: [int(len(frames[s])), len(plan[s])] for s in plan}
    out["complete"] = {s: len(frames[s]) > 0 and set(frames[s].call_id) == plan[s] for s in plan}
    gen_stages = [s for s in ("gen", "gen0") if s in plan]
    if not all(out["complete"][s] for s in gen_stages):
        out["status"] = "not run" if all(len(frames[s]) == 0 for s in gen_stages) else "incomplete"
        return out, None
    out["status"] = "complete"
    gen = pd.concat([frames[s] for s in gen_stages], ignore_index=True)
    w = an.item_table(gen, common.FMT, cf.CONTROL_FMT, topics)
    out["items"] = {"n": int(len(w)), "affected": int((w.role == "affected").sum()), "units": an.units_in(w), "units_ok": bool(an.bsra_units_ok(w))}
    latest = gen[gen.v == 1]
    out["invalid"] = {f: int((~latest[latest.fmt == f].valid.astype(bool)).sum()) for f in ("v1", "v1r", "v3mn", common.FMT)}
    out["cut_at_token_limit"] = {f: int((latest[latest.fmt == f].finish_reason == "length").sum()) for f in ("v1", "v1r", "v3mn", common.FMT)}
    # what code gives for the numbers the model wrote, for each format
    by_fmt = {"v1": "v1", "v1r": "R", "v3mn": "K", common.FMT: "F"}
    latest = latest.assign(item=latest.scenario_id + "|" + latest.pid, sv=[solver.on_answer(r) == r["truth"]["decision"] for r in latest.to_dict("records")])
    for f, n in by_fmt.items():
        w[f"sv_{n}"] = latest[latest.fmt == f].set_index("item").sv.reindex(w["item"] if "item" in w.columns else w.index).fillna(False).to_numpy()
    out["formats"] = {}
    for n, label in FORMATS:
        col = f"ok_{n}"
        out["formats"][n] = {"label": label, "correct": int(w[col].sum()), "bsra": an.both(bsra_ci, w, col),
                             "revision": an.both(rate_ci, w[w.role == "affected"], col), "preservation": an.both(rate_ci, w[w.role == "unaffected"], col),
                             "code_on_model_numbers": {"correct": int(w[f"sv_{n}"].sum()), "bsra": an.both(bsra_ci, w, f"sv_{n}")},
                             "tokens_per_correct_decision": float(w[f"tok_{n}"].sum() / max(int(w[col].sum()), 1))}  # fmt: skip
    fr = frames.get("free")
    if fr is not None and len(fr):  # exploratory: the free-form explanation on the subsample, no test
        out["free_form"] = {"answers": int(len(fr)), "planned": len(plan["free"]), "correct": int(fr.correct.fillna(False).astype(bool).sum()),
                            "valid": int(fr.valid.fillna(False).astype(bool).sum()), "cut_at_token_limit": int((fr.finish_reason == "length").sum()),
                            "tokens_mean": float(fr.gen_tokens.mean())}  # fmt: skip
    out["contrasts"] = {}
    for name, a, b in (("F_minus_v1", "ok_F", "ok_v1"), ("F_minus_R", "ok_F", "ok_R"), ("F_minus_K", "ok_F", "ok_K")):
        d = an.both(bsra_diff_ci, w, a, b, **TEST)
        out["contrasts"][name] = {"interval_97.5": d, "interval_95": an.both(bsra_diff_ci, w, a, b), "lower_end_above_zero": bool(an.bsra_units_ok(w) and an.end_above(d, 0.0)),
                                  "p_one_sided": {u: share_at_or_below_zero(w, a, b, u) for u in an.UNITS}}  # fmt: skip
    # the probes of the default format and the pattern verdict
    probe_stages = [s for s in ("probes", "controlled") if s in plan]
    if out["gate"] != "PASS":
        out["pattern"] = {"verdict": "not run", "reason": f"gate {out['gate']}"}
    elif split != "heldout" or not all(out["complete"][s] for s in probe_stages):
        out["pattern"] = {"verdict": "no conclusion", "reason": "the planned probes are not all present" if split == "heldout" else "a rehearsal has no second controlled set"}
    else:
        pos = by_position(frames["probes"])
        ctl = an.controlled(frames["controlled"], cf.r6.DESIGNS["d2"]["series"])
        out["probes_v1_by_position"], out["controlled_v1"], out["pattern"] = pos, ctl, an.pattern(ctl, pos)
    return out, w


def pooled(ws: dict[str, pd.DataFrame], a: str, b: str) -> dict:
    """The paired difference of BSRA (a minus b) averaged over models, with the units resampled once for all models."""
    tags = sorted(ws)
    base = ws[tags[0]]
    keyed = {t: ws[t].set_index("item") if "item" in ws[t].columns else ws[t] for t in tags}
    idx = keyed[tags[0]].index
    aff = (keyed[tags[0]].role == "affected").to_numpy()
    res = {}
    for u in an.UNITS:
        cols = {"na": aff.astype(float), "nu": (~aff).astype(float)}
        for i, t in enumerate(tags):
            x = keyed[t].loc[idx, a].astype(float).to_numpy() - keyed[t].loc[idx, b].astype(float).to_numpy()
            cols[f"da{i}"], cols[f"du{i}"] = x * aff, x * ~aff
        tot = cluster_totals(base, cols, u)
        res[u] = boot(tot, lambda s: np.mean([0.5 * (s[f"da{i}"] / s["na"] + s[f"du{i}"] / s["nu"]) for i in range(len(tags))], axis=0), **TEST)
    return res


def equivalence(wa: pd.DataFrame, wb: pd.DataFrame) -> dict:
    """Two runs of the same items (a minus b): for the default format and for v3m, the paired difference in BSRA with
    its 95% interval, whether it lies inside the margin under both units, and the share of items with the
    same decision.
    """
    a = wa.set_index("item") if "item" in wa.columns else wa
    b = wb.set_index("item") if "item" in wb.columns else wb
    b = b.loc[a.index]
    out = {}
    for n in ("v1", "F"):
        wide = a.assign(xa=a[f"ok_{n}"].astype(float), xb=b[f"ok_{n}"].astype(float).to_numpy())
        d = an.both(bsra_diff_ci, wide, "xa", "xb")
        out[n] = {"difference": d, "inside_margin": bool(all(d[u][1] > -MARGIN and d[u][2] < MARGIN for u in an.UNITS)),
                  "same_decision": float((a[f"dec_{n}"].to_numpy() == b[f"dec_{n}"].to_numpy()).mean())}  # fmt: skip
    return out


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--split", choices=("dev", "heldout"), required=True)
    args = ap.parse_args()
    reg = common.registry()
    if args.split == "heldout":
        common.require_extension_frozen("the extension's analysis", common.extension_plan()["sha256"])
    topics = an.topic_table()
    plans = {fam: planned_ids(args.split, fam) for fam in ("B", "A")}
    RESULTS.mkdir(parents=True, exist_ok=True)
    summaries, ws = {}, {}
    for m in reg["models"]:
        s, w = model_summary(m, args.split, topics, plans["A" if m["family"] in common.FULL_FAMILIES else "B"])
        summaries[m["tag"]] = s
        (RESULTS / f"summary_{args.split}_{m['tag']}.json").write_text(json.dumps(s, indent=1, default=float) + "\n", encoding="utf-8")
        print(f"\n================ {m['name']} ({m['tag']}, family {m['family']}): {s['status']}; gate {s['gate']}; rows {s['rows']}")
        if w is None:
            continue
        ws[m["tag"]] = w
        for n, label in FORMATS:
            f = s["formats"][n]
            print(f"   {label}: {f['correct']} of {len(w)} correct; BSRA {pct(f['bsra'])}; code on the model's numbers {f['code_on_model_numbers']['correct']} of {len(w)}")
        for name, c in s["contrasts"].items():
            print(f"   {name}: {pct(c['interval_97.5'])} (97.5%); lower end above zero under both units: {c['lower_end_above_zero']}")
        print(f"   invalid answers {s['invalid']}; cut at the token limit {s['cut_at_token_limit']}; pattern verdict: {s['pattern']['verdict']}")
        if "free_form" in s:
            print(f"   free-form explanation on the subsample (no test): {s['free_form']}")

    out: dict = {"split": args.split, "models": {t: s["status"] for t, s in summaries.items()}}
    b_tags = [m["tag"] for m in reg["models"] if m["family"] == "B" and m["tag"] in ws]
    print(f"\n================ Family B, pooled over {len(b_tags)} complete models: {b_tags}")
    if len(b_tags) >= MIN_MODELS:
        wb = {t: ws[t] for t in b_tags}
        x1 = pooled(wb, "ok_F", "ok_v1")
        p = {t: max(summaries[t]["contrasts"]["F_minus_v1"]["p_one_sided"].values()) for t in b_tags}
        x3a, x3b = pooled(wb, "ok_F", "ok_R"), pooled(wb, "ok_F", "ok_K")
        seq = an.fixed_sequence([("X1", an.end_above(x1, 0.0)), ("X3: more accurate than a generic reasoning field", an.end_above(x3a, 0.0)),
                                 ("X3: writing the condition is what helps", an.end_above(x3b, 0.0))])  # fmt: skip
        out["B"] = {"models": b_tags, "X1": {"difference": x1, "met": bool(an.end_above(x1, 0.0))}, "X2": {"p": p, "holm": holm(p)},
                    "X3": {"F_minus_R": x3a, "F_minus_K": x3b}, "sequence": seq,
                    "verdicts": {t: summaries[t]["pattern"]["verdict"] for t in b_tags}}  # fmt: skip
        print(f"   X1 (v3m minus v1, mean over models): {pct(x1)} (97.5%); met: {out['B']['X1']['met']}")
        print(f"   X2 (each model, Holm at {ALPHA}): {out['B']['X2']}")
        print(f"   X3: v3m minus v1r {pct(x3a)}; v3m minus v3mn {pct(x3b)}; sequence {seq}")
    else:
        out["B"] = {"models": b_tags, "X1": "not tested: fewer than three complete models"}
        print("   X1 not tested: fewer than three complete models")

    a_tag = next((m["tag"] for m in reg["models"] if m["family"] == "A"), None)
    a0_tag = next((m["tag"] for m in reg["models"] if m["family"] == "A0"), None)
    if args.split == "heldout" and (a_tag in ws or a0_tag in ws):
        main_w = an.item_table(an.read(MAIN_ITEMS), common.FMT, cf.CONTROL_FMT, topics)
        out["A"] = {}
        if a_tag in ws:
            q1 = summaries[a_tag]["contrasts"]["F_minus_v1"]
            out["A"]["Q1"] = {"difference": q1["interval_97.5"], "met": q1["lower_end_above_zero"]}
            sw = load(a_tag, "heldout", "sweep")
            if summaries[a_tag]["complete"].get("sweep"):
                sw = sw.merge(topics[["topic_id", "review"]], on="topic_id")
                fa, fb = an.sweep_frames(sw)
                out["A"]["Q2"] = {"H2": an.h2(fa), "H3": an.h3(fb)}
            out["A"]["Q3_full_precision_minus_frozen_4bit"] = equivalence(ws[a_tag], main_w)
            print(f"\n================ Family A. Q1: {pct(q1['interval_97.5'])}; met {q1['lower_end_above_zero']}. Q3: {out['A']['Q3_full_precision_minus_frozen_4bit']}")
        if a0_tag in ws:
            out["A"]["same_4bit_file_notebook_gpu_minus_laptop"] = equivalence(ws[a0_tag], main_w)
            if a_tag in ws:
                out["A"]["full_precision_minus_4bit_on_the_same_gpu"] = equivalence(ws[a_tag], ws[a0_tag])
    (RESULTS / f"pooled_{args.split}.json").write_text(json.dumps(out, indent=1, default=float) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
