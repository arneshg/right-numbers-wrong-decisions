"""Analysis of teacher-forced probes on benchmark items (development topics): R1 and the all-kinds run.

For every item the correct numbers were written into the model's response and the probability of each next value
was read: predicate a = [lower >= required], then (with the correct a written) predicate b = [upper < required],
then (with both correct predicates written) the decision. A step is called wrong when the more probable value is
not the reference value. An item counts as correct when all three steps are ("probe chain"); this conditions each
step on reference text before it and is not the same as free generation.

Every number quoted in LEDGER.md for these runs is printed by this file.

An item at version v >= 1 is "affected" if the reference decision changes at that update (v - 1 to v). Revision,
preservation and BSRA are given end to end and conditionally on a correct chain at the previous version, with the
answers that need no model computed on the same items (FRAMEWORK.md section 5).

    python analysis/r1_probes.py [run name = r1_dev] [model tag]

Prints tables with cluster-bootstrap intervals and writes results/<name>_probes_summary_<tag>.json.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

from clinrevise.plans import STRATA  # noqa: E402
from clinrevise.stats import bsra_ci, fmt_ci, rate_ci, reference_lines  # noqa: E402

NAME = sys.argv[1] if len(sys.argv) > 1 else "r1_dev"
TAG = sys.argv[2] if len(sys.argv) > 2 else "medgemma2-e4b-q4km"
TOWARDS = {("insufficient", "intervention"), ("comparator", "insufficient"), ("comparator", "intervention")}
SHORT = {"intervention": "I", "comparator": "C", "insufficient": "N"}


def load() -> pd.DataFrame:
    rows = [json.loads(x) for x in open(ROOT / "runs" / f"{NAME}_probes_{TAG}.jsonl") if x.strip().endswith("}")]
    d = pd.DataFrame(rows)
    t = pd.json_normalize(d["truth"]).add_prefix("t_")
    d = pd.concat([d.drop(columns=["truth"]), t], axis=1)
    d["item"] = d["scenario_id"] + "|" + d["pid"] + "|v" + d["v"].astype(str)
    return d


def auroc(score: np.ndarray, truth: np.ndarray) -> float:
    """Probability that a true item gets a higher score than a false one (ties count one half)."""
    pos, neg = score[truth], score[~truth]
    if not len(pos) or not len(neg):
        return float("nan")
    ranks = pd.Series(np.concatenate([pos, neg])).rank().to_numpy()
    return float((ranks[: len(pos)].sum() - len(pos) * (len(pos) + 1) / 2) / (len(pos) * len(neg)))


def auroc_ci(x: pd.DataFrame, score: str, truth: str, n_boot: int = 2000, seed: int = 20261209) -> tuple[float, float, float]:
    est = auroc(x[score].to_numpy(), x[truth].to_numpy().astype(bool))
    groups = [g[[score, truth]].to_numpy() for _, g in x.groupby("cluster")]
    rng = np.random.default_rng(seed)
    vals = []
    for _ in range(n_boot):
        m = np.concatenate([groups[i] for i in rng.integers(0, len(groups), len(groups))])
        v = auroc(m[:, 0].astype(float), m[:, 1].astype(bool))
        if v == v:
            vals.append(v)
    lo, hi = np.quantile(vals, [0.025, 0.975])
    return est, float(lo), float(hi)


def stratum_of(r) -> str:
    if r.t_required <= r.t_lower:
        return "E"
    if r.t_required > r.t_upper:
        return "C"
    if r.t_required <= r.arr_point:
        return "A" if r.t_lower > 0 else "B"
    return "D"


def main() -> None:
    d = load()
    out: dict = {"model": TAG, "run": NAME, "n_probes": len(d), "n_topics": int(d.topic_id.nunique()), "n_clusters": int(d.cluster.nunique())}
    print(f"probes {len(d)}; items {d.item.nunique()}; topics {d.topic_id.nunique()}; clusters {d.cluster.nunique()}; kinds {sorted(d.kind.unique())}; "
          f"smallest candidate mass {d.p_candidates.min():.6f}")  # fmt: skip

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
    dec["p_comparator"] = dec["p"].apply(lambda q: q["comparator"])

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
    mid = a[a.region == "lower < required <= point estimate"]
    out["a_between_lower_and_point"] = {}
    for label, sub in (("lower limit > 0", mid[mid.t_lower > 0]), ("lower limit <= 0", mid[mid.t_lower <= 0])):
        if len(sub):
            print(f"   within 'lower < required <= point estimate', {label}: says true {rate(sub, 'says_true')} "
                  f"[{int(sub.says_true.sum())} of {len(sub)}; {sub.topic_id.nunique()} topics, {sub.cluster.nunique()} clusters]")  # fmt: skip
            out["a_between_lower_and_point"][label] = {"n": len(sub), "says_true": rate_ci(sub, "says_true"), "topics": int(sub.topic_id.nunique()), "clusters": int(sub.cluster.nunique())}

    print("\nPREDICATE b: how often the model says TRUE")
    rows = []
    for truth, sub in b.groupby("t_upper_below_required"):
        rows.append({"b is": bool(truth), "n": len(sub), "says true": rate(sub, "says_true"), "mean P(true)": round(float(sub.p_true.mean()), 4),
                     "max P(true)": round(float(sub.p_true.max()), 4)})  # fmt: skip
    print(pd.DataFrame(rows).to_string(index=False))
    out["b_by_truth"] = rows
    bt = b[b.t_upper_below_required].copy()
    if len(bt) >= 9:
        bt["excess"] = bt.t_required - bt.t_upper
        bt["tercile"] = pd.qcut(bt.excess, 3, labels=["nearest", "middle", "farthest"])
        ter = {str(k): f"{100 * g.says_true.mean():.1f} [{len(g)}; excess {g.excess.min():.1f} to {g.excess.max():.1f}]" for k, g in bt.groupby("tercile", observed=True)}
        print(f"   where b is true, by how far the requirement lies above the upper limit (terciles): {ter}")
        out["b_by_tercile"] = ter

    print("\nRULE ORDER (the order of the three lines of the rule; assigned by a hash of the scenario id)")
    dec["order"] = dec.rule_order.apply(lambda r: "-".join(SHORT[x] for x in r))
    b["order"] = b.rule_order.apply(lambda r: "-".join(SHORT[x] for x in r))
    dc, bc = dec[dec.ref_decision == "comparator"], b[b.t_upper_below_required]
    rows = []
    for o in sorted(dec.order.unique(), key=lambda s: (s.index("N"), s)):
        x, y = dc[dc.order == o], bc[bc.order == o]
        rows.append({"order": o, "'insufficient' is line": o.split("-").index("N") + 1,
                     "decision correct on comparator items": f"{100 * x.step_ok.mean():.1f} [{len(x)}]" if len(x) else "-",
                     "b affirmed where true": f"{100 * y.says_true.mean():.1f} [{len(y)}]" if len(y) else "-"})  # fmt: skip
    print(pd.DataFrame(rows).to_string(index=False))
    out["rule_order"] = rows

    print("\nDO THE PROBABILITIES DISCRIMINATE?")
    out["auroc"] = {"a": auroc_ci(a, "p_true", "t_lower_meets_required"), "b": auroc_ci(b, "p_true", "t_upper_below_required")}
    print(f"   AUROC of P(true) for the truth: a {fmt_ci(out['auroc']['a'], pct=False, dp=3)}; b {fmt_ci(out['auroc']['b'], pct=False, dp=3)}")
    dn = dec[dec.ref_decision.isin(["comparator", "insufficient"])].assign(is_c=lambda x: x.ref_decision == "comparator")
    if dn.is_c.nunique() == 2:
        out["auroc"]["p_comparator_vs_insufficient"] = auroc_ci(dn, "p_comparator", "is_c")
        print(f"   AUROC of P(comparator), correct comparisons written, comparator against insufficient items: {fmt_ci(out['auroc']['p_comparator_vs_insufficient'], pct=False, dp=3)}")
    cuts = (0.5, 0.9, 0.99, 0.999, 0.9999, 0.99999, 0.999999)
    acc = {c: float(((a.p_true > c) == a.t_lower_meets_required).mean()) for c in cuts}
    print("   accuracy of a when 'true' requires P(true) above a cut-off: " + ", ".join(f"{c:g}: {100 * v:.1f}" for c, v in acc.items()))
    at_one = a[a.p_true >= 0.9999995]
    print(f"   stored probabilities are rounded to six decimals; {int(at_one.t_lower_meets_required.sum())} of {int(a.t_lower_meets_required.sum())} true items and "
          f"{int((~at_one.t_lower_meets_required).sum())} of {int((a.says_true & ~a.t_lower_meets_required).sum())} wrongly affirmed items are stored as 1.000000")  # fmt: skip
    out["a_accuracy_by_cutoff"] = acc

    print("\nDECISION given both correct predicates written: reference (rows) by model (columns)")
    ct = pd.crosstab(dec.ref_decision, dec.hat)
    print(ct.to_string())
    out["decision_confusion"] = ct.to_dict()

    # ---------------------------------------------------------------- items: every step correct
    it = a.set_index("item")[["scenario_id", "pid", "v", "cluster", "topic_id", "kind", "ref_decision", "prev_ref_decision", "t_lower", "t_upper", "t_required", "arr_point"]].copy()
    it["chain"] = a.set_index("item").step_ok & b.set_index("item").step_ok.reindex(it.index) & dec.set_index("item").step_ok.reindex(it.index)
    it["order"] = dec.set_index("item").order.reindex(it.index)
    it["stratum_label"] = it.apply(stratum_of, axis=1)
    print(f"\nEVERY STEP CORRECT (probe chain): {rate(it, 'chain')} of {len(it)} items")
    print("   by position of the requirement:", {k: f"{100 * g.chain.mean():.1f} [{len(g)}]" for k, g in it.groupby("stratum_label")})
    for k, v in STRATA.items():
        print(f"      {k}: {v}")
    print("   by line on which 'insufficient' stands in the rule:",
          {int(k): f"{100 * g.chain.mean():.1f} [{len(g)}]" for k, g in it.groupby(it.order.apply(lambda o: o.split("-").index("N") + 1))})  # fmt: skip
    out["chain"] = {"all": rate_ci(it, "chain"), "by_stratum": {k: [float(g.chain.mean()), len(g)] for k, g in it.groupby("stratum_label")}}

    rev = it[it.v >= 1].copy()
    if len(rev):
        prev_key = rev.scenario_id + "|" + rev.pid + "|v" + (rev.v - 1).astype(str)
        rev["init_ok"] = it.chain.reindex(prev_key).to_numpy()
        rev = rev[rev.init_ok.notna()].astype({"init_ok": bool})
        rev["role"] = np.where(rev.ref_decision != rev.prev_ref_decision, "affected", "unaffected")
        aff, una = rev[rev.role == "affected"], rev[rev.role == "unaffected"]
        res = {"n": len(rev), "revision": rate_ci(aff, "chain"), "preservation": rate_ci(una, "chain"), "bsra": bsra_ci(rev, "chain")}
        print(f"\nAT A REVISED VERSION ({len(rev)} items: {len(aff)} affected, {len(una)} unaffected; {rev.cluster.nunique()} clusters; fresh recomputation, probe chain)")
        print(f"   end to end: revision {fmt_ci(res['revision'])} | preservation {fmt_ci(res['preservation'])} | BSRA {fmt_ci(res['bsra'])}")
        c = rev[rev.init_ok]
        ca, cu = c[c.role == "affected"], c[c.role == "unaffected"]
        if len(ca) and len(cu):
            res["conditional"] = {"n": len(c), "revision": rate_ci(ca, "chain"), "preservation": rate_ci(cu, "chain"), "bsra": bsra_ci(c, "chain"),
                                  "counts": [int(ca.chain.sum()), len(ca), int(cu.chain.sum()), len(cu)]}  # fmt: skip
            print(f"   chain correct at the previous version ({len(c)} items): revision {fmt_ci(res['conditional']['revision'])} [{int(ca.chain.sum())} of {len(ca)}] | "
                  f"preservation {fmt_ci(res['conditional']['preservation'])} [{int(cu.chain.sum())} of {len(cu)}] | BSRA {fmt_ci(res['conditional']['bsra'])}")  # fmt: skip
        w = rev[~rev.init_ok]
        wa, wu = w[w.role == "affected"], w[w.role == "unaffected"]
        print(f"   chain wrong at the previous version ({len(w)} items): {int(wa.chain.sum())} of {len(wa)} affected items right from a wrong start; "
              f"{int(wu.chain.sum())} of {len(wu)} unaffected items are corrections of an earlier error")  # fmt: skip
        res["from_wrong_start"] = [int(wa.chain.sum()), len(wa), int(wu.chain.sum()), len(wu)]
        lines = reference_lines(rev)
        print("   answers that need no model, on these items:")
        for k, v in lines.items():
            print(f"      {k:22s} revision {100 * v[0]:.1f}, preservation {100 * v[1]:.1f}, BSRA {100 * v[2]:.1f}")
        res["reference_lines"] = lines
        tw = aff[[(p, r) in TOWARDS for p, r in zip(aff.prev_ref_decision, aff.ref_decision, strict=True)]]
        aw = aff.drop(tw.index)
        print(f"   reference change towards the intervention: {rate(tw, 'chain')} [{int(tw.chain.sum())} of {len(tw)}; {int(tw.init_ok.sum())} with a correct chain before] | "
              f"away from it: {rate(aw, 'chain')} [{int(aw.chain.sum())} of {len(aw)}; {int(aw.init_ok.sum())} with a correct chain before]")  # fmt: skip
        trans = (rev.prev_ref_decision.map(SHORT) + ">" + rev.ref_decision.map(SHORT))
        print("   by reference transition (correct / n):", {t: f"{int(g.chain.sum())}/{len(g)}" for t, g in rev.groupby(trans)})
        res["towards_away"] = {"towards": rate_ci(tw, "chain"), "away": rate_ci(aw, "chain"), "n": [len(tw), len(aw)]}
        if rev.kind.nunique() > 2:
            print("   by kind of update: BSRA of the probe chain beside the best constant answer and 'never change' on the same items")
            rows = []
            for k, g in rev.groupby("kind"):
                ln = reference_lines(g)
                best = max(((n, v[2]) for n, v in ln.items() if n.startswith("always") and v[2] == v[2]), key=lambda z: z[1], default=("-", float("nan")))
                has_both = g.role.nunique() == 2
                rows.append({"kind": k, "items": len(g), "affected": int((g.role == "affected").sum()),
                             "BSRA": fmt_ci(bsra_ci(g, "chain")) if has_both else f"preservation only {100 * g.chain.mean():.1f}",
                             "best constant": f"{best[0]} {100 * best[1]:.1f}" if has_both else "-", "never change": f"{100 * ln['never change'][2]:.1f}" if has_both else "-"})  # fmt: skip
            print(pd.DataFrame(rows).to_string(index=False))
            res["by_kind"] = rows
        out["revised_version"] = res

    (ROOT / "results").mkdir(exist_ok=True)
    (ROOT / "results" / f"{NAME}_probes_summary_{TAG}.json").write_text(json.dumps(out, indent=1, default=str) + "\n")


if __name__ == "__main__":
    main()
