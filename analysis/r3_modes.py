"""Paired comparison of answering modes on the same stratified development items (R3 and R4 stage G).

    struct v1   structured derivation, no reasoning before each value            (about 51 generated tokens)
    think       MedGemma 2 thinking mode, unconstrained, greedy; final object scored
    struct v2   structured derivation with each comparison written out first     (about 80 generated tokens)

Strata are defined on the reference position of the patient's requirement (plans.STRATA), never on model output.
An answer that cannot be read (for example a thinking run that reaches its token limit) counts as wrong.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

import pandas as pd  # noqa: E402

from clinrevise.plans import STRATA  # noqa: E402
from clinrevise.stats import diff_ci, fmt_ci, rate_ci  # noqa: E402

TAG = sys.argv[1] if len(sys.argv) > 1 else "medgemma2-e4b-q4km"
COLS = ["read_ok", "a_ok", "b_ok", "rule_consistent", "decision_ok"]


def load(name: str) -> pd.DataFrame:
    p = ROOT / "runs" / f"{name}_{TAG}.jsonl"
    if not p.exists():
        return pd.DataFrame()
    rows = [json.loads(x) for x in open(p) if x.strip().endswith("}")]
    d = pd.DataFrame(rows)
    for c in COLS + ["valid"]:
        if c in d:
            d[c] = d[c].fillna(False).astype(bool)
    d["item"] = d["scenario_id"] + "|" + d["pid"]
    return d


def main() -> None:
    r3 = load("r3_thinking")
    g2 = load("r4_explicit_gen")
    parts = {}
    if len(r3):
        parts["struct v1"] = r3[r3["mode"] == "struct"]
        parts["think"] = r3[r3["mode"] == "think"]
    if len(g2):
        parts["struct v2"] = g2
    if not parts:
        print("no results yet")
        return
    print("items per mode:", {k: len(v) for k, v in parts.items()})
    for label in STRATA:
        print(f"\nstratum {label}: {STRATA[label]}")
        rows = []
        for mode, d in parts.items():
            s = d[d["stratum_label"] == label]
            if not len(s):
                continue
            rows.append({"mode": mode, "n": len(s), "clusters": s.cluster.nunique(), "unreadable": int((~s.valid).sum()),
                         **{c: f"{int(s[c].sum())}/{len(s)}" for c in COLS},
                         "tokens (median)": int(s.gen_tokens.median()), "seconds (median)": round(float(s.wall_s.median()), 1)})  # fmt: skip
        print(pd.DataFrame(rows).to_string(index=False))
    print("\nall strata together: decision correct, percent (95% cluster-bootstrap interval)")
    for mode, d in parts.items():
        print(f"   {mode:10s} {fmt_ci(rate_ci(d, 'decision_ok'))}   n={len(d)}   unreadable {int((~d.valid).sum())}   "
              f"tokens per answer (mean) {d.gen_tokens.mean():.0f}")  # fmt: skip
    base = parts.get("struct v1")
    for mode in ("think", "struct v2"):
        if base is not None and mode in parts:
            m = base.set_index("item")[["decision_ok", "cluster"]].join(parts[mode].set_index("item")["decision_ok"].rename("other"), how="inner")
            m = m.astype({"decision_ok": float, "other": float})
            print(f"   paired difference, {mode} minus struct v1 (n={len(m)}): {fmt_ci(diff_ci(m, 'other', 'decision_ok'))} points")
    th = parts.get("think")
    if th is not None and len(th):
        print("\nthinking mode: finish reasons", th.finish_reason.value_counts().to_dict())
        bad = th[~th.valid]
        for _, r in bad.iterrows():
            tail = (r.reasoning or "")[-260:].replace("\n", " | ")
            print(f"   unreadable {r.scenario_id} {r.pid} [{r.stratum_label}] reference {r.ref_decision}: ...{tail}")


if __name__ == "__main__":
    main()
