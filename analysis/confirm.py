"""The analysis of the confirmatory pipeline (docs/PROTOCOL.md), run unchanged on the development rehearsal and on
the held-out outputs of experiments/confirm.py.

    python analysis/confirm.py --split dev --fmt v3 [--tag medgemma2-e4b-q4km] [--control gemma4-e4b-udq4kxl]

Every interval is a percentile cluster bootstrap and is given for two units of inference: the evidence cluster and
the source review. A criterion is met only if it is met under both. An invalid or missing answer is wrong.

Prints the results in the order of the protocol and writes results/confirm_<split>_summary_<tag>.json.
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
KEY_LEVEL, KEY_BOOT = 0.9875, 20000  # the three key secondary hypotheses (protocol section 6)


def read(path: Path) -> pd.DataFrame:
    if not path.exists():
        return pd.DataFrame()
    return pd.DataFrame([json.loads(x) for x in open(path) if x.strip().endswith("}")])


def topic_table() -> pd.DataFrame:
    rows = []
    for line in open(ROOT / "benchmark" / "topics.jsonl"):
        t = json.loads(line)
        bad = sum(1 for s in t["studies"] if (m := re.search(r"(19|20)\d{2}", s["name"])) and int(m.group(0)) != int(s["year"]))
        rows.append({"topic_id": t["topic_id"], "split": t["split"], "cluster": t["cluster"], "review": f"R{t['source_ma_id']}", "year_conflict": bad >= 2})
    return pd.DataFrame(rows)


def both_units(fn, *args, **kw) -> dict:
    return {u: fn(*args, cluster=u, **kw) for u in UNITS}


def show(label: str, res: dict, pct: bool = True) -> None:
    print(f"   {label}: " + " | ".join(f"by {u} {fmt_ci(res[u], pct=pct)}" for u in UNITS))


def lower_ends_above(res: dict, value: float) -> bool:
    return all(res[u][1] == res[u][1] and res[u][1] > value for u in UNITS)


def stratum(truth: dict, point: float) -> str:
    if truth["required"] <= truth["lower"]:
        return "E"
    if truth["required"] > truth["upper"]:
        return "C"
    if truth["required"] <= point:
        return "A" if truth["lower"] > 0 else "B"
    return "D"


def item_table(gen: pd.DataFrame, fmt: str, topics: pd.DataFrame) -> pd.DataFrame:
    """One row per patient: the fresh answers of both formats at the earlier and the revised version."""
    gen = gen.copy()
    gen["item"] = gen.scenario_id + "|" + gen.pid
    for c in ("valid", "decision_ok"):
        gen[c] = gen[c].fillna(False).astype(bool)
    base = gen[(gen.v == 1) & (gen.fmt == "v1")].set_index("item")
    w = base[["scenario_id", "pid", "topic_id", "kind", "ref_decision", "prev_ref_decision", "rule_order", "arr_point", "truth"]].copy()
    w["role"] = np.where(w.ref_decision != w.prev_ref_decision, "affected", "unaffected")
    w["order"] = w.rule_order.apply(lambda r: "-".join(SHORT[x] for x in r))
    w["stratum_label"] = [stratum(t, p) for t, p in zip(w.truth, w.arr_point, strict=True)]
    for name, f in (("v1", "v1"), ("F", fmt)):
        for v, tag in ((1, "ok"), (0, "init")):
            g = gen[(gen.v == v) & (gen.fmt == f)].set_index("item")
            w[f"{tag}_{name}"] = g.decision_ok.reindex(w.index).fillna(False).astype(bool)
            if v == 1:
                w[f"valid_{name}"] = g.valid.reindex(w.index).fillna(False).astype(bool)
                w[f"dec_{name}"] = g.decision.reindex(w.index) if "decision" in g else None
                w[f"tok_{name}"] = g.gen_tokens.reindex(w.index)
                w[f"ptok_{name}"] = g.prompt_tokens.reindex(w.index)
                for c in ("read_ok", "a_ok", "b_ok", "rule_consistent"):
                    w[f"{c}_{name}"] = g[c].reindex(w.index).fillna(False).astype(bool)
            else:
                w[f"decv0_{name}"] = g.decision.reindex(w.index) if "decision" in g else None
    return w.reset_index().merge(topics[["topic_id", "cluster", "review", "year_conflict"]], on="topic_id", how="left")


def fidelity_block(w: pd.DataFrame, col: str, init: str, label: str, out: dict) -> None:
    res = {"bsra": both_units(bsra_ci, w, col), "revision": both_units(rate_ci, w[w.role == "affected"], col),
           "preservation": both_units(rate_ci, w[w.role == "unaffected"], col)}  # fmt: skip
    print(f"\n{label}: {len(w)} items ({(w.role == 'affected').sum()} affected, {(w.role == 'unaffected').sum()} unaffected)")
    show("BSRA", res["bsra"])
    show("revision", res["revision"])
    show("preservation", res["preservation"])
    c = w[w[init]]
    ca, cu = c[c.role == "affected"], c[c.role == "unaffected"]
    if len(ca) and len(cu):
        res["conditional"] = {"n": len(c), "bsra": both_units(bsra_ci, c, col), "revision": [int(ca[col].sum()), len(ca)], "preservation": [int(cu[col].sum()), len(cu)]}
        print(f"   earlier answer correct ({len(c)} items): revision {int(ca[col].sum())} of {len(ca)}, preservation {int(cu[col].sum())} of {len(cu)}")
        show("conditional BSRA", res["conditional"]["bsra"])
    x = w[~w[init]]
    xa, xu = x[x.role == "affected"], x[x.role == "unaffected"]
    print(f"   earlier answer wrong ({len(x)} items): {int(xa[col].sum())} of {len(xa)} affected right from a wrong start; {int(xu[col].sum())} of {len(xu)} unaffected corrected")
    res["from_wrong_start"] = [int(xa[col].sum()), len(xa), int(xu[col].sum()), len(xu)]
    out[label] = res


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--split", required=True, choices=["dev", "heldout"])
    ap.add_argument("--fmt", required=True)
    ap.add_argument("--tag", default="medgemma2-e4b-q4km")
    ap.add_argument("--control", default="gemma4-e4b-udq4kxl")
    args = ap.parse_args()
    warnings.simplefilter("always")
    F = args.fmt
    path = lambda stage, tag=args.tag: ROOT / "runs" / f"confirm_{args.split}_{stage}_{tag}.jsonl"  # noqa: E731
    topics = topic_table()
    split_topics = topics[topics.split == args.split]
    giant = split_topics.cluster.value_counts().idxmax()
    out: dict = {"split": args.split, "format": F, "model": args.tag,
                 "units": {"clusters": int(split_topics.cluster.nunique()), "reviews": int(split_topics.review.nunique()),
                           "largest_cluster": [giant, int(split_topics.cluster.value_counts().max())]}}  # fmt: skip
    print(f"split {args.split}; format under test {F}; model {args.tag}; units: {out['units']}")

    # ------------------------------------------------------------------ items: H1 and what is reported with it
    gen = read(path("items"))
    if len(gen):
        w = item_table(gen, F, topics)
        out["items"] = {"n": len(w), "invalid_v1": int((~w.valid_v1).sum()), "invalid_F": int((~w.valid_F).sum())}
        print(f"\n================ FREE GENERATION, FRESH, AT THE REVISED VERSION ({len(w)} items; invalid answers: v1 {out['items']['invalid_v1']}, {F} {out['items']['invalid_F']})")
        fidelity_block(w, "ok_v1", "init_v1", "default format v1", out)
        fidelity_block(w, "ok_F", "init_F", f"format {F}", out)
        print("\nanswers that need no model, on these items:")
        lines = reference_lines(w)
        for k, v in lines.items():
            print(f"   {k:22s} revision {100 * v[0]:.1f}, preservation {100 * v[1]:.1f}, BSRA {100 * v[2]:.1f}")
        out["reference_lines"] = lines

        h1 = both_units(bsra_diff_ci, w, "ok_F", "ok_v1")
        out["H1"] = {"difference": h1, "above_zero": lower_ends_above(h1, 0.0), "above_ten_points": lower_ends_above(h1, 0.10)}
        print(f"\nH1 (primary): BSRA of {F} minus BSRA of v1, same items")
        show("difference", h1)
        print(f"   criterion (lower end above zero under both units): {'MET' if out['H1']['above_zero'] else 'NOT met'}; "
              f"lower end above 10 points under both: {'yes' if out['H1']['above_ten_points'] else 'no'}")  # fmt: skip
        small = w[w.cluster != giant]
        print(f"   sensitivity, without the largest evidence cluster ({giant}, {len(w) - len(small)} items): {fmt_ci(bsra_diff_ci(small, 'ok_F', 'ok_v1'))}")
        if w.year_conflict.any():
            print(f"   sensitivity, without topics whose year column contradicts the study names: {fmt_ci(bsra_diff_ci(w[~w.year_conflict], 'ok_F', 'ok_v1'))}")

        print("\nstandardised to an equal mix of the six orders of the rule's lines (decision correct, all items):")
        for name, col in (("v1", "ok_v1"), (F, "ok_F")):
            print(f"   {name}: observed {fmt_ci(rate_ci(w, col))} | standardised {fmt_ci(standardised_rate_ci(w, col, 'order'))}")
        print("by order (decision correct, percent [n]):")
        print((100 * w.groupby("order")[["ok_v1", "ok_F"]].mean()).round(1).assign(n=w.groupby("order").size()).to_string())
        print("by position of the requirement (decision correct, percent [n]):")
        print((100 * w.groupby("stratum_label")[["ok_v1", "ok_F"]].mean()).round(1).assign(n=w.groupby("stratum_label").size()).to_string())
        print("by kind of update (decision correct, percent; affected / unaffected counts):")
        k = (100 * w.groupby("kind")[["ok_v1", "ok_F"]].mean()).round(1)
        k["affected"] = w[w.role == "affected"].groupby("kind").size().reindex(k.index).fillna(0).astype(int)
        k["unaffected"] = w[w.role == "unaffected"].groupby("kind").size().reindex(k.index).fillna(0).astype(int)
        print(k.to_string())
        print("steps in free generation (percent): " + "; ".join(
            f"{name}: numbers read {100 * w[f'read_ok_{n}'].mean():.1f}, a {100 * w[f'a_ok_{n}'].mean():.1f}, b {100 * w[f'b_ok_{n}'].mean():.1f}, "
            f"decision follows own comparisons {100 * w[f'rule_consistent_{n}'].mean():.1f}" for name, n in (("v1", "v1"), (F, "F"))))  # fmt: skip
        print(f"generated tokens per answer (mean): v1 {w.tok_v1.mean():.0f}, {F} {w.tok_F.mean():.0f}")

        # H3: direction of the default format's errors
        err = w[~w.ok_v1 & w.valid_v1].copy()
        err["towards"] = err.dec_v1.map(FAVOUR) > err.ref_decision.map(FAVOUR)
        out["H3"] = {"errors": len(err)}
        print(f"\nH3: wrong valid decisions of v1: {len(err)}; leaning further to the intervention than the reference: {int(err.towards.sum())}")
        if len(err) >= 30:
            h3 = both_units(rate_ci, err, "towards", n_boot=KEY_BOOT, level=KEY_LEVEL)
            out["H3"].update(share=h3, met=lower_ends_above(h3, 0.5))
            show("share (98.75% interval)", h3)
            print(f"   criterion (lower end above one half under both units): {'MET' if out['H3']['met'] else 'NOT met'}")
        else:
            print("   fewer than 30 errors: not tested")
        print("   reference (rows) by v1 decision (columns):")
        print(pd.crosstab(w.ref_decision, w.dec_v1.fillna("invalid")).to_string())

    # ------------------------------------------------------------------ sweep: H2
    sw = read(path("sweep"))
    if len(sw):
        sw = sw.merge(topics[["topic_id", "review"]], on="topic_id", how="left")
        a = sw[sw.field == "a"].copy()
        a["says"] = a.p.apply(lambda q: q["true"] > 0.5)
        pos = a[(a.lower > 0) & (a.required > a.lower) & (a.required <= a.upper)]
        inn, outside = pos[pos.required <= pos.point], pos[pos.required > pos.point]
        print(f"\n================ SWEEP ({len(a)} thresholds, {a.topic_id.nunique()} topics). Lower limit above zero and the rule says false: "
              f"{len(pos)} thresholds, {pos.topic_id.nunique()} topics, {pos.cluster.nunique()} clusters, {pos.review.nunique()} source reviews")  # fmt: skip
        kw = {"n_boot": KEY_BOOT, "level": KEY_LEVEL}
        p_in, p_out = both_units(rate_ci, inn, "says", **kw), both_units(rate_ci, outside, "says", **kw)
        m_in = (pos.required <= pos.point).to_numpy()
        s = pos.says.astype(float).to_numpy()
        dd = {u: boot(cluster_totals(pos, {"ni": s * m_in, "di": m_in.astype(float), "no": s * ~m_in, "do": (~m_in).astype(float)}, u),
                      lambda t: t["ni"] / t["di"] - t["no"] / t["do"], **kw) for u in UNITS}  # fmt: skip
        out["H2"] = {"p_in": p_in, "p_out": p_out, "difference": dd, "n": [len(inn), len(outside)],
                     "met": lower_ends_above(dd, 0.0) and lower_ends_above(p_in, 0.5)}  # fmt: skip
        print(f"H2: comparison a affirmed where the rule says false ({len(inn)} thresholds at or below the point estimate, {len(outside)} above it; 98.75% intervals)")
        show("p_in, requirement between lower limit and point estimate", p_in)
        show("p_out, requirement between point estimate and upper limit", p_out)
        show("p_in minus p_out", dd)
        print(f"   criterion (difference above zero and p_in above one half, under both units): {'MET' if out['H2']['met'] else 'NOT met'}")
        neg = a[a.lower <= 0]
        print(f"   lower limit at or below zero: affirmed at {int(neg.says.sum())} of {len(neg)} thresholds; below the lower limit (rule true): "
              f"{int(a[a.required <= a.lower].says.sum())} of {int((a.required <= a.lower).sum())}")  # fmt: skip
        b = sw[sw.field == "b"].copy()
        b["says"] = b.p.apply(lambda q: q["true"] > 0.5)
        bt = b[b.required > b.upper]
        print(f"   comparison b affirmed where true: {fmt_ci(rate_ci(bt, 'says'))} of {len(bt)}; where false: {int(b[b.required <= b.upper].says.sum())} of {int((b.required <= b.upper).sum())}")

    # ------------------------------------------------------------------ controlled intervals, second set: H4
    cpath = ROOT / "runs" / f"confirm_controlled_{args.tag}.jsonl"
    if cpath.exists():
        spec = importlib.util.spec_from_file_location("r6_analysis", ROOT / "analysis" / "r6_controlled.py")
        an = importlib.util.module_from_spec(spec)
        argv, sys.argv = sys.argv, [sys.argv[0], args.tag, "confirm_controlled", "d2"]
        spec.loader.exec_module(an)
        sys.argv = argv
        d = an.load(args.tag, "confirm_controlled")
        full = d[(d.display == "full") & (d.field == "a")]
        slopes = {}
        for series, by in (("point", "point"), ("upper", "upper")):
            cp = an.change_points(an.in_series(full, series, "full"), by)
            slopes[series] = an.slope(cp, by)
        g = an.in_series(full, "gate", "full")
        inside = g[(g.required > g.lower) & (g.required < g.point)]
        gate = (100 * inside.groupby("lower").says.mean()).round(1).to_dict()
        c1 = len(slopes["point"]["per_order"]) == 3 and all(v >= 0.8 for v in slopes["point"]["per_order"].values())
        c2 = len(slopes["upper"]["per_order"]) == 3 and all(abs(v) <= 0.2 for v in slopes["upper"]["per_order"].values())
        c3 = all((v >= 90 if low > 0 else v <= 10) for low, v in gate.items())
        out["H4"] = {"slope_on_point": slopes["point"], "slope_on_upper": slopes["upper"], "gate": {str(k): v for k, v in gate.items()}, "met": bool(c1 and c2 and c3)}
        print(f"\n================ CONTROLLED INTERVALS, SECOND SET ({len(d)} probes)")
        print(f"H4: slope of the change point on the point estimate, by order: { {k: round(v, 2) for k, v in slopes['point']['per_order'].items()} } (needs at least 0.8 in each): {'met' if c1 else 'NOT met'}")
        print(f"    slope on the upper limit, by order: { {k: round(v, 2) for k, v in slopes['upper']['per_order'].items()} } (needs at most 0.2 in absolute value): {'met' if c2 else 'NOT met'}")
        print(f"    affirmed between lower limit and point estimate, by lower limit (percent): {gate} (at least 90 above zero, at most 10 otherwise): {'met' if c3 else 'NOT met'}")
        print(f"    criterion: {'MET' if out['H4']['met'] else 'NOT met'}")

    # ------------------------------------------------------------------ probes (reported, no test)
    pr = read(path("probes"))
    if len(pr):
        pr["hat"] = pr.p.apply(lambda q: max(q, key=q.get))
        pr["target"] = [t["decision"] if f == "decision" else ("true" if t[f] else "false") for t, f in zip(pr.truth, pr.field, strict=True)]
        pr["ok"] = pr.hat == pr.target
        print(f"\n================ PROBES AT THE REVISED VERSION ({len(pr)} probes): each step with reference text before it, percent correct")
        print((100 * pr.pivot_table(index="field", columns="fmt", values="ok", aggfunc="mean")).round(1).to_string())
        print("by reference decision:")
        print((100 * pr.pivot_table(index=["fmt", "field"], columns="ref_decision", values="ok", aggfunc="mean")).round(1).to_string())

    # ------------------------------------------------------------------ sequential against fresh
    sq = read(path("seq"))
    if len(sq) and len(gen):
        sq["item"] = sq.scenario_id + "|" + sq.pid
        print(f"\n================ SEQUENTIAL REVISION (the model's own earlier answer in context), {len(sq)} calls")
        for name, f, okc in (("v1", "v1", "ok_v1"), (F, F, "ok_F")):
            s = sq[sq.fmt == f].set_index("item")
            x = w.set_index("item").copy()
            x["seq_ok"] = s.decision_ok.reindex(x.index).fillna(False).astype(bool)  # no call (invalid earlier answer) counts as wrong
            x["seq_dec"] = s.decision.reindex(x.index)
            res = {"missing": int(x.index.difference(s.index).size), "bsra": both_units(bsra_ci, x, "seq_ok"),
                   "minus_fresh": both_units(diff_ci, x.astype({"seq_ok": float, okc: float}), "seq_ok", okc)}  # fmt: skip
            print(f"\nformat {name}: {len(s)} calls, {res['missing']} items without one")
            show("BSRA, sequential", res["bsra"])
            show("decision correct, sequential minus fresh (paired)", res["minus_fresh"])
            aff, una = x[x.role == "affected"], x[x.role == "unaffected"]
            wa = aff[~aff.seq_ok & aff.seq_dec.notna()]
            print(f"   affected and wrong {len(wa)} (stale: {int((wa.seq_dec == wa.prev_ref_decision).sum())}); unaffected and wrong {int((~una.seq_ok & una.seq_dec.notna()).sum())}; "
                  f"wrong here and right fresh {int((~x.seq_ok & x[okc]).sum())}; right here and wrong fresh {int((x.seq_ok & ~x[okc]).sum())}")  # fmt: skip
            line = update_type_line(x.reset_index(), train=dev_training_items() if args.split == "heldout" else None)
            print(f"   an answer from the kind of update and the earlier reference decision alone: revision {100 * line[0]:.1f}, preservation {100 * line[1]:.1f}, BSRA {100 * line[2]:.1f}")
            res["update_type_line"] = line
            out[f"sequential_{name}"] = res

    # ------------------------------------------------------------------ selective revision
    rec = read(path("recognition"))
    if len(rec) and len(gen):
        says_change = {r.scenario_id: (True if not r.valid else bool(r.resp["changes_evidence"])) for r in rec.itertuples()}
        x = w.copy()
        x["recompute"] = x.scenario_id.map(says_change).fillna(True)
        x["sel_ok"] = np.where(x.recompute, x.ok_F, x.decv0_F == x.ref_decision)
        full_tok = float((x.tok_F.fillna(0) + x.ptok_F.fillna(0)).sum())
        sel_tok = float((x.tok_F.fillna(0) + x.ptok_F.fillna(0))[x.recompute].sum() + (rec.gen_tokens.fillna(0) + rec.prompt_tokens.fillna(0)).sum())
        truth_change = {r.scenario_id: r.truth["changes_evidence"] for r in rec.itertuples()}
        tc = pd.Series(truth_change)
        sc = pd.Series(says_change).reindex(tc.index)
        res = {"recognition_correct": [int((tc == sc).sum()), len(tc)], "missed_changes": int((tc & ~sc).sum()), "false_alarms": int((~tc & sc).sum()),
               "bsra": both_units(bsra_ci, x, "sel_ok"), "minus_full": both_units(bsra_diff_ci, x, "sel_ok", "ok_F"), "tokens": [sel_tok, full_tok]}  # fmt: skip
        print(f"\n================ SELECTIVE REVISION (recognise, then keep or recompute in {F})")
        print(f"   'does the evidence change?' right for {res['recognition_correct'][0]} of {res['recognition_correct'][1]} scenarios; real changes missed {res['missed_changes']}; "
              f"controls recomputed {res['false_alarms']}")  # fmt: skip
        show("BSRA, selective", res["bsra"])
        show("BSRA, selective minus full recomputation", res["minus_full"])
        print(f"   tokens processed (prompt and answer): selective {sel_tok:.0f}, full recomputation {full_tok:.0f} ({100 * sel_tok / full_tok:.0f}%)")
        out["selective"] = res

    # ------------------------------------------------------------------ reasoning mode
    th = read(path("think"))
    if len(th) and len(gen):
        th["item"] = th.scenario_id + "|" + th.pid
        th["decision_ok"] = th.decision_ok.fillna(False).astype(bool)
        x = w.set_index("item").loc[th.item].copy()
        x["think_ok"] = th.set_index("item").decision_ok
        res = {"n": len(x), "unfinished": int((th.finish_reason == "length").sum()), "think": rate_ci(x, "think_ok"), "v1": rate_ci(x, "ok_v1"), F: rate_ci(x, "ok_F"),
               "tokens": [float(th.gen_tokens.mean()), float(x.tok_v1.mean()), float(x.tok_F.mean())]}  # fmt: skip
        print(f"\n================ REASONING MODE ({len(x)} items, {res['unfinished']} unfinished at the token limit)")
        print(f"   decision correct: reasoning {fmt_ci(res['think'])} | v1 {fmt_ci(res['v1'])} | {F} {fmt_ci(res[F])}")
        print("   by position of the requirement:", {k: f"{int(g.think_ok.sum())}/{int(g.ok_v1.sum())}/{int(g.ok_F.sum())} of {len(g)}" for k, g in x.groupby("stratum_label")}, "(reasoning / v1 / " + F + ")")
        print(f"   generated tokens per answer (mean): reasoning {res['tokens'][0]:.0f}, v1 {res['tokens'][1]:.0f}, {F} {res['tokens'][2]:.0f}")
        out["reasoning"] = res

    # ------------------------------------------------------------------ control model (probes only)
    csw = read(path("sweep", args.control))
    if len(csw) and len(sw):
        ca = csw[csw.field == "a"].copy()
        ca["says"] = ca.p.apply(lambda q: q["true"] > 0.5)
        cpos = ca[(ca.lower > 0) & (ca.required > ca.lower) & (ca.required <= ca.upper)]
        ci, co = cpos[cpos.required <= cpos.point], cpos[cpos.required > cpos.point]
        print(f"\n================ CONTROL MODEL {args.control}, sweep: p_in {fmt_ci(rate_ci(ci, 'says'))} of {len(ci)}; p_out {fmt_ci(rate_ci(co, 'says'))} of {len(co)}")
        out["control"] = {"p_in": rate_ci(ci, "says"), "p_out": rate_ci(co, "says")}

    (ROOT / "results").mkdir(exist_ok=True)
    (ROOT / "results" / f"confirm_{args.split}_summary_{args.tag}.json").write_text(json.dumps(out, indent=1, default=str) + "\n")


def dev_training_items() -> pd.DataFrame:
    """Development patients of single-update scenarios, for the evidence-blind line of a held-out result."""
    rows = []
    for line in open(ROOT / "benchmark" / "scenarios_dev.jsonl"):
        s = json.loads(line)
        if len(s["versions"]) != 2:
            continue
        for p in s["patients"]:
            d0, d1 = (x.replace("FAVOUR_", "").replace("_EVIDENCE", "").lower() for x in p["decisions"])
            rows.append({"kind": s["kind"], "cluster": s["cluster"], "prev_ref_decision": d0, "ref_decision": d1, "role": "affected" if d0 != d1 else "unaffected"})
    return pd.DataFrame(rows)


if __name__ == "__main__":
    main()
