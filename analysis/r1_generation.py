"""Analysis of free structured generation on benchmark items (R1 stages A, B and R): fresh recomputation against
sequential revision, with the fidelity measures of docs/FRAMEWORK.md section 5 and the ordered failure taxonomy of
section 6.

Conditions (plans.py): fresh at both versions; seq_own (the model's own earlier response in context); seq_read
(earlier evidence, no earlier decision); seq_ref (the correct earlier response planted).

Definitions used here, in the framework's words:

* An item is one patient at one update. It is "affected" if the reference decision changes at THAT update.
* Revision, preservation and BSRA are reported end to end (all items) and conditionally (items whose earlier
  decision by the model was correct). A correct answer after a wrong earlier answer is a "correct revision from a
  wrong start" (affected) or a "correction of a previous error" (unaffected); both are counted separately.
* Reference lines that need no model are computed ON THE SAME ITEMS: repeating the earlier reference decision, each
  constant answer, and (for sequential conditions) the most frequent revised decision for each kind of update and
  earlier decision, fitted leaving out the item's cluster.
* Failure classes, first that applies: 1 invalid output; 2 the model's own earlier decision, present in the
  context, was already wrong; 3 also wrong when recomputed fresh; 4 knowledge stated wrongly in this context;
  5 knowledge-to-action propagation failure. Class 2 exists only in seq_own: in seq_ref the earlier decision in the
  context is the planted reference, and in seq_read there is none.
* The knowledge-to-action propagation failure rate is the number of class 5 items over the number of sequential
  items whose stated numbers and comparisons are all correct.

    python analysis/r1_generation.py [run name = r1_dev] [model tag]
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

import pandas as pd  # noqa: E402

from clinrevise.plans import STRATA  # noqa: E402
from clinrevise.stats import bsra_ci, diff_ci, fmt_ci, rate_ci, reference_lines, update_type_line  # noqa: E402

NAME = sys.argv[1] if len(sys.argv) > 1 else "r1_dev"
TAG = sys.argv[2] if len(sys.argv) > 2 else "medgemma2-e4b-q4km"
STEPS = ["read_ok", "a_ok", "b_ok", "a_consistent", "b_consistent", "rule_consistent", "decision_ok"]
FAVOUR = {"comparator": 0, "insufficient": 1, "intervention": 2}  # how far a decision leans to the intervention


def stratum(r) -> str:
    t = r["truth"]
    if t["required"] <= t["lower"]:
        return "E"
    if t["required"] > t["upper"]:
        return "C"
    if t["required"] <= r["arr_point"]:
        return "A" if t["lower"] > 0 else "B"
    return "D"


def load(name: str) -> pd.DataFrame:
    rows = [json.loads(x) for x in open(ROOT / "runs" / f"{name}_{TAG}.jsonl") if x.strip().endswith("}")]
    d = pd.DataFrame(rows)
    for c in [*STEPS, "valid"]:
        d[c] = d[c].fillna(False).astype(bool)
    d["item"] = d["scenario_id"] + "|" + d["pid"]
    d["stratum_label"] = d.apply(stratum, axis=1)
    # the role at this update, from the reference decisions themselves (correct for chains too)
    d["role"] = [None if v == 0 else ("affected" if a != b else "unaffected") for v, a, b in zip(d.v, d.ref_decision, d.prev_ref_decision, strict=True)]
    return d


def fmt_line(t: tuple[float, float, float]) -> str:
    return f"revision {100 * t[0]:.1f}, preservation {100 * t[1]:.1f}, BSRA {100 * t[2]:.1f}"


def fidelity(x: pd.DataFrame, label: str, sequential: bool) -> dict:
    """End-to-end and conditional results with the model-free lines on the same rows. ``x`` has decision_ok, role,
    init_ok (the model's earlier decision correct).
    """
    aff, una = x[x.role == "affected"], x[x.role == "unaffected"]
    out = {"n": len(x), "revision": rate_ci(aff, "decision_ok"), "preservation": rate_ci(una, "decision_ok"), "bsra": bsra_ci(x, "decision_ok")}
    print(f"   end to end ({len(aff)} affected, {len(una)} unaffected, {x.cluster.nunique()} clusters): revision {fmt_ci(out['revision'])} | "
          f"preservation {fmt_ci(out['preservation'])} | BSRA {fmt_ci(out['bsra'])}")  # fmt: skip
    c = x[x.init_ok]
    ca, cu = c[c.role == "affected"], c[c.role == "unaffected"]
    if len(ca) and len(cu):
        out["conditional"] = {"n": len(c), "revision": rate_ci(ca, "decision_ok"), "preservation": rate_ci(cu, "decision_ok"), "bsra": bsra_ci(c, "decision_ok")}
        print(f"   earlier decision correct ({len(ca)} affected, {len(cu)} unaffected): revision {fmt_ci(out['conditional']['revision'])} | "
              f"preservation {fmt_ci(out['conditional']['preservation'])} | BSRA {fmt_ci(out['conditional']['bsra'])}")  # fmt: skip
    w = x[~x.init_ok]
    wa, wu = w[w.role == "affected"], w[w.role == "unaffected"]
    print(f"   earlier decision wrong: {int(wa.decision_ok.sum())} of {len(wa)} affected items right from a wrong start; "
          f"{int(wu.decision_ok.sum())} of {len(wu)} unaffected items corrected")  # fmt: skip
    out["from_wrong_start"] = {"affected_correct": int(wa.decision_ok.sum()), "affected_n": len(wa), "unaffected_corrected": int(wu.decision_ok.sum()), "unaffected_n": len(wu)}
    lines = reference_lines(x)
    if sequential and "kind" in x:
        lines["kind of update and earlier decision (leave-one-cluster-out)"] = update_type_line(x)
    print("   answers that need no model, on these items:")
    for k, v in lines.items():
        print(f"      {k:62s} {fmt_line(v)}")
    out["reference_lines"] = lines
    wrong = x[~x.decision_ok & x.valid]
    lean = wrong.decision.map(FAVOUR) - wrong.ref_decision.map(FAVOUR)
    print(f"   {label}: {len(wrong)} wrong valid decisions, {int((lean > 0).sum())} lean further to the intervention than the reference, "
          f"{int((lean < 0).sum())} further from it")  # fmt: skip
    out["errors"] = {"n": len(wrong), "towards_intervention": int((lean > 0).sum()), "away": int((lean < 0).sum())}
    return out


def taxonomy(seq: pd.DataFrame, own_history: bool) -> pd.Series:
    """First applicable failure class for each wrong sequential item (FRAMEWORK.md section 6)."""

    def one(r) -> str:
        if r.decision_ok:
            return "correct"
        if not r.valid:
            return "1 structured-output failure"
        if own_history and not r.init_ok:
            return "2 own earlier decision already wrong"
        if not r.fresh_ok:
            return "3 derivation failure (also wrong when recomputed fresh)"
        if not (r.read_ok and r.a_ok and r.b_ok):
            return "4 knowledge failure (" + ("stale reading" if str(r.read_source).startswith("stale") else "reading" if not r.read_ok else "comparison") + ")"
        return "5 knowledge-to-action propagation failure"

    return seq.apply(one, axis=1)


def main() -> None:
    d = load(NAME)
    out: dict = {"model": TAG, "run": NAME, "rows": len(d)}
    print(f"rows {len(d)}; topics {d.topic_id.nunique()}; clusters {d.cluster.nunique()}; formats {sorted(d.fmt.unique())}; unreadable {int((~d.valid).sum())}")
    print("\nSTEP ACCURACY in free generation (percent)")
    print((100 * d.groupby(["condition", "v"])[STEPS].mean()).round(1).assign(n=d.groupby(["condition", "v"]).size()).to_string())
    fresh = d[d.condition == "fresh"]
    print("\nfresh, decision correct by position of the requirement, percent [n] (strata of plans.STRATA)")
    print({k: f"{100 * g.decision_ok.mean():.1f} [{len(g)}]" for k, g in fresh.groupby("stratum_label")})
    for k, v in STRATA.items():
        print(f"   {k}: {v}")
    print("fresh, decision correct by reference decision:", {k: f"{fmt_ci(rate_ci(g, 'decision_ok'))} [{len(g)}]" for k, g in fresh.groupby("ref_decision")})
    live = d[~d.cached] if "cached" in d else d
    if len(live):
        print(f"live calls {len(live)}: median wall {live.wall_s.median():.1f} s, generated tokens median {live.gen_tokens.median():.0f}")

    fresh0 = d[(d.condition == "fresh") & (d.v == 0)].set_index("item")
    fresh1 = d[(d.condition == "fresh") & (d.v == 1)].set_index("item")
    if len(fresh1):
        print("\nFRESH RECOMPUTATION at the revised version")
        f = fresh1.join(fresh0["decision_ok"].rename("init_ok"), how="left")
        f["init_ok"] = f["init_ok"].fillna(False).astype(bool)
        out["fresh"] = fidelity(f, "fresh", sequential=False)
        print("   by reference transition:", {t: f"{int(g.decision_ok.sum())}/{len(g)}" for t, g in f.groupby("transition")})

    for cond in ("seq_own", "seq_read", "seq_ref"):
        s = d[(d.condition == cond) & (d.v == 1)].set_index("item")
        if not len(s):
            continue
        own = cond == "seq_own"
        s = s.join(fresh0["decision_ok"].rename("own_fresh_v0_ok"), how="left").join(fresh1["decision_ok"].rename("fresh_ok"), how="left")
        s["own_fresh_v0_ok"] = s["own_fresh_v0_ok"].fillna(False).astype(bool)
        s["fresh_ok"] = s["fresh_ok"].fillna(False).astype(bool)
        # the earlier decision IN THE CONTEXT: the model's own (seq_own), the reference (seq_ref), none (seq_read)
        s["init_ok"] = s["own_fresh_v0_ok"] if own else True
        print(f"\nSEQUENTIAL REVISION, {cond} (n={len(s)})"
              + ("" if own else "; the earlier decision in the context is " + ("the planted reference" if cond == "seq_ref" else "absent") + ", so nothing is conditioned on it"))  # fmt: skip
        res = fidelity(s, cond, sequential=True)
        m = s.astype({"decision_ok": float, "fresh_ok": float})
        res["minus_fresh"] = {"all": diff_ci(m, "decision_ok", "fresh_ok"), "affected": diff_ci(m[m.role == "affected"], "decision_ok", "fresh_ok"),
                              "unaffected": diff_ci(m[m.role == "unaffected"], "decision_ok", "fresh_ok")}  # fmt: skip
        print(f"   paired difference, sequential minus fresh, decision correct: all {fmt_ci(res['minus_fresh']['all'])} | "
              f"affected {fmt_ci(res['minus_fresh']['affected'])} | unaffected {fmt_ci(res['minus_fresh']['unaffected'])}")  # fmt: skip
        spec = s[~s.decision_ok & s.fresh_ok]
        gain = s[s.decision_ok & ~s.fresh_ok]
        print(f"   wrong here and right when recomputed fresh (revision-specific failures): {len(spec)}; right here and wrong fresh: {len(gain)}")
        print("   where the stated interval came from:", s.read_source.value_counts().to_dict())
        aff, una = s[s.role == "affected"], s[s.role == "unaffected"]
        wrong_a = aff[~aff.decision_ok & aff.valid]
        stale = wrong_a[wrong_a.decision == wrong_a.prev_ref_decision]
        print(f"   affected and wrong: {len(wrong_a)} (stale, equal to the earlier reference decision: {len(stale)}; misdirected: {len(wrong_a) - len(stale)}); "
              f"unaffected and wrong (unnecessary revision): {int((~una.decision_ok & una.valid).sum())}")  # fmt: skip
        tax = taxonomy(s, own)
        print("   failure taxonomy (first class that applies):")
        for k, n in tax.value_counts().sort_index().items():
            print(f"      {k:62s} {n}")
        know = s[s.read_ok & s.a_ok & s.b_ok]
        n5 = int((tax == "5 knowledge-to-action propagation failure").sum())
        if len(know):
            k5 = know.assign(x=(tax.reindex(know.index) == "5 knowledge-to-action propagation failure"))
            res["knowledge_to_action"] = {"class5": n5, "knowledge_correct": len(know), "rate": rate_ci(k5, "x")}
            print(f"   knowledge-to-action propagation failure rate: {n5} items of class 5 among {len(know)} items whose stated numbers and "
                  f"comparisons were all correct = {fmt_ci(res['knowledge_to_action']['rate'])}")  # fmt: skip
            other = int((~know.decision_ok).sum()) - n5
            if other:
                print(f"      ({other} further wrong decisions among those {len(know)} items belong to classes 2 or 3 and are not counted)")
        res["taxonomy"] = tax.value_counts().sort_index().to_dict()
        out[cond] = res

    (ROOT / "results").mkdir(exist_ok=True)
    (ROOT / "results" / f"{NAME}_generation_summary_{TAG}.json").write_text(json.dumps(out, indent=1, default=str) + "\n")


if __name__ == "__main__":
    main()
