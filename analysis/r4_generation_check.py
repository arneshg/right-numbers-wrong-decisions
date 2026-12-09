"""The check of the chosen format in free generation (ledger: "R4, check in free generation").

Prints every count of that ledger entry that analysis/r1_generation.py does not print as a count: the three formats
side by side on the 288 answers of R1 stage A, decisions correct by position of the requirement, the wrong decisions
and the misread numbers of each format, and the answers of format v2 in which the written comparison is false as
arithmetic.

    python analysis/r4_generation_check.py [model tag]
"""

from __future__ import annotations

import json
import re
import statistics
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TAG = sys.argv[1] if len(sys.argv) > 1 else "medgemma2-e4b-q4km"
RUNS = {"v1": "r1_dev", "v2": "r1_dev_v2", "v3m": "r1_dev_v3m"}
CMP = re.compile(r"^(-?\d+(?:\.\d+)?)\s*(<|>=)\s*(-?\d+(?:\.\d+)?)$")


def load(name: str) -> list[dict]:
    return [json.loads(x) for x in open(ROOT / "runs" / f"{name}_{TAG}.jsonl", encoding="utf-8") if x.strip()]


def position(r: dict) -> str:
    t, p = r["truth"], r["arr_point"]
    if t["required"] <= t["lower"]:
        return "E"
    if t["required"] > t["upper"]:
        return "C"
    if t["required"] <= p:
        return "A" if t["lower"] > 0 else "B"
    return "D"


def false_as_arithmetic(text: str) -> bool:
    m = CMP.match(text.strip())
    if not m:
        return False
    a, op, b = float(m.group(1)), m.group(2), float(m.group(3))
    return not ((a < b) if op == "<" else (a >= b))


def main() -> None:
    data = {f: load(name) for f, name in RUNS.items()}
    ids = {f: {r["call_id"].removesuffix(f"|{f}") for r in rows} for f, rows in data.items()}  # the default format's ids carry no suffix
    assert ids["v1"] == ids["v2"] == ids["v3m"], "the three runs must hold the same items"
    print(f"items {len(ids['v1'])}; topics {len({r['topic_id'] for r in data['v1']})}; clusters {len({r['cluster'] for r in data['v1']})}")
    for f, rows in data.items():
        print(f"{f:4s} valid {sum(r['valid'] for r in rows)} | decision correct {sum(bool(r['decision_ok']) for r in rows)} of {len(rows)} | numbers read correctly "
              f"{sum(bool(r['read_ok']) for r in rows)} | decision follows own comparisons {sum(bool(r['rule_consistent']) for r in rows)} | new tokens mean "
              f"{statistics.mean(r['gen_tokens'] for r in rows):.1f} | seconds (prompt and generation) median {statistics.median((r['prompt_ms'] + r['gen_ms']) / 1000 for r in rows):.1f}")  # fmt: skip
    print("\ndecision correct by position of the requirement:")
    for f, rows in data.items():
        by: dict[str, list[int]] = {}
        for r in rows:
            c = by.setdefault(position(r), [0, 0])
            c[0] += bool(r["decision_ok"])
            c[1] += 1
        print(f"   {f:4s} " + ", ".join(f"{k} {v[0]} of {v[1]}" for k, v in sorted(by.items())))
    for f in ("v2", "v3m"):
        print(f"\n{f}: wrong decisions and misread numbers")
        for r in data[f]:
            if not r["decision_ok"] or not r["read_ok"]:
                what = "WRONG  " if not r["decision_ok"] else "misread"
                t = r["truth"]
                print(f"   {what} {r['call_id']} | order {[x[:3] for x in r['rule_order']]} | reference {t['lower']} to {t['upper']}, required {t['required']}, {t['decision']} | "
                      + r["content"].replace("\n", " "))  # fmt: skip
    hits = [r for r in data["v2"] if false_as_arithmetic(r["resp"]["lower_vs_required"]) or false_as_arithmetic(r["resp"]["upper_vs_required"])]
    print(f"\nv2: answers with a written comparison that is false as arithmetic: {len(hits)}; both booleans correct in {sum(bool(r['a_ok'] and r['b_ok']) for r in hits)}; "
          f"decision correct in {sum(bool(r['decision_ok']) for r in hits)}")  # fmt: skip
    for r in hits:
        print(f"   {r['call_id']} | {r['resp']['lower_vs_required']} -> {r['resp']['lower_meets_required']} | {r['resp']['upper_vs_required']} -> {r['resp']['upper_below_required']} | {r['resp']['decision']}")
    best = max(sum(bool(r["decision_ok"]) for r in data[f]) / len(data[f]) for f in ("v2",))
    v3m = sum(bool(r["decision_ok"]) for r in data["v3m"]) / len(data["v3m"])
    print(f"\nrule of formats.py: v3m is replaced by v2 if more than 2 points below it. v3m {100 * v3m:.1f}%, v2 {100 * best:.1f}%: "
          + ("v3m stays" if v3m >= best - 0.02 else "v2 is used"))  # fmt: skip


if __name__ == "__main__":
    main()
