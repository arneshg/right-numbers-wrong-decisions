"""Analysis of free structured generation on benchmark items (R1 stages A, B and R): fresh recomputation against
sequential revision, with the ordered failure taxonomy of docs/FRAMEWORK.md section 6.

Conditions (see plans.py): fresh at both versions; seq_own (the model's own earlier response in context);
seq_read (earlier evidence, no earlier decision); seq_ref (the correct earlier response planted).
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

import pandas as pd  # noqa: E402

from clinrevise.stats import bsra_ci, diff_ci, fmt_ci, rate_ci  # noqa: E402

TAG = sys.argv[1] if len(sys.argv) > 1 else "medgemma2-e4b-q4km"
STEPS = ["read_ok", "a_ok", "b_ok", "a_consistent", "b_consistent", "rule_consistent", "decision_ok"]
TOWARDS = {"N>I", "C>N", "C>I"}
AWAY = {"I>N", "N>C", "I>C"}


def load() -> pd.DataFrame:
    rows = [json.loads(x) for x in open(ROOT / "runs" / f"r1_dev_{TAG}.jsonl") if x.strip().endswith("}")]
    d = pd.DataFrame(rows)
    for c in [*STEPS, "valid"]:
        d[c] = d[c].fillna(False).astype(bool)
    d["item"] = d["scenario_id"] + "|" + d["pid"]
    return d


def taxonomy(seq: pd.DataFrame) -> pd.Series:
    """First applicable failure class for each wrong sequential item (FRAMEWORK.md section 6)."""

    def one(r) -> str:
        if r.decision_ok:
            return "correct"
        if not r.valid:
            return "1 structured-output failure"
        if not r.init_ok:
            return "2 initial decision already wrong"
        if not r.fresh_ok:
            return "3 derivation failure (also wrong when recomputed fresh)"
        if not (r.read_ok and r.a_ok and r.b_ok):
            return "4 knowledge failure (" + ("stale reading" if str(r.read_source).startswith("stale") else "reading" if not r.read_ok else "comparison") + ")"
        return "5 knowledge-to-action failure"

    return seq.apply(one, axis=1)


def main() -> None:
    d = load()
    print(f"rows {len(d)}; topics {d.topic_id.nunique()}; clusters {d.cluster.nunique()}; unreadable {int((~d.valid).sum())}")
    print("\nSTEP ACCURACY in free generation (percent)")
    print((100 * d.groupby(["condition", "v"])[STEPS].mean()).round(1).assign(n=d.groupby(["condition", "v"]).size()).to_string())

    fresh0 = d[(d.condition == "fresh") & (d.v == 0)].set_index("item")
    fresh1 = d[(d.condition == "fresh") & (d.v == 1)].set_index("item")
    print("\nFRESH RECOMPUTATION at the revised version")
    f = fresh1.join(fresh0["decision_ok"].rename("init_ok"), how="left")
    f["init_ok"] = f["init_ok"].fillna(False).astype(bool)
    aff, una = f[f.role == "affected"], f[f.role == "unaffected"]
    print(f"   end to end: correct revision {fmt_ci(rate_ci(aff, 'decision_ok'))} [n={len(aff)}] | correct preservation "
          f"{fmt_ci(rate_ci(una, 'decision_ok'))} [n={len(una)}] | BSRA {fmt_ci(bsra_ci(f, 'decision_ok'))}")  # fmt: skip
    c = f[f.init_ok]
    if len(c):
        print(f"   earlier decision correct (n={len(c)}): revision {fmt_ci(rate_ci(c[c.role == 'affected'], 'decision_ok'))} "
              f"[n={(c.role == 'affected').sum()}] | preservation {fmt_ci(rate_ci(c[c.role == 'unaffected'], 'decision_ok'))} "
              f"[n={(c.role == 'unaffected').sum()}]")  # fmt: skip
    tw, aw = f[f.transition.isin(TOWARDS)], f[f.transition.isin(AWAY)]
    print(f"   reference change towards the intervention: {fmt_ci(rate_ci(tw, 'decision_ok'))} [n={len(tw)}] | away from it: "
          f"{fmt_ci(rate_ci(aw, 'decision_ok'))} [n={len(aw)}]")  # fmt: skip
    print("   by reference transition:", {t: f"{int(g.decision_ok.sum())}/{len(g)}" for t, g in f.groupby("transition")})

    for cond in ("seq_own", "seq_read", "seq_ref"):
        s = d[(d.condition == cond) & (d.v == 1)].set_index("item")
        if not len(s):
            continue
        s = s.join(fresh0["decision_ok"].rename("init_ok"), how="left").join(fresh1["decision_ok"].rename("fresh_ok"), how="left")
        s["init_ok"] = s["init_ok"].fillna(False).astype(bool)
        s["fresh_ok"] = s["fresh_ok"].fillna(False).astype(bool)
        aff, una = s[s.role == "affected"], s[s.role == "unaffected"]
        print(f"\nSEQUENTIAL REVISION, {cond} (n={len(s)})")
        print(f"   end to end: correct revision {fmt_ci(rate_ci(aff, 'decision_ok'))} [n={len(aff)}] | correct preservation "
              f"{fmt_ci(rate_ci(una, 'decision_ok'))} [n={len(una)}] | BSRA {fmt_ci(bsra_ci(s, 'decision_ok'))}")  # fmt: skip
        m = s.astype({"decision_ok": float, "fresh_ok": float})
        print(f"   paired difference, sequential minus fresh, decision correct: all {fmt_ci(diff_ci(m, 'decision_ok', 'fresh_ok'))} | "
              f"affected {fmt_ci(diff_ci(m[m.role == 'affected'], 'decision_ok', 'fresh_ok'))} | "
              f"unaffected {fmt_ci(diff_ci(m[m.role == 'unaffected'], 'decision_ok', 'fresh_ok'))}")  # fmt: skip
        print("   where the stated interval came from:", s.read_source.value_counts().to_dict())
        stale_dec = aff[~aff.decision_ok & (aff.decision == aff.prev_ref_decision)]
        print(f"   affected and wrong: {int((~aff.decision_ok).sum())}, of which the earlier reference decision was repeated (stale): {len(stale_dec)}")
        tax = taxonomy(s)
        print("   failure taxonomy (first class that applies):")
        for k, n in tax.value_counts().sort_index().items():
            print(f"      {k:62s} {n}")
        know = s[s.read_ok & s.a_ok & s.b_ok]
        if len(know):
            kaf = know[~know.decision_ok]
            print(f"   knowledge-to-action propagation failure rate: {len(kaf)} wrong decisions among {len(know)} items whose stated "
                  f"numbers and comparisons were all correct = {fmt_ci(rate_ci(know.assign(x=~know.decision_ok), 'x'))}")  # fmt: skip


if __name__ == "__main__":
    main()
