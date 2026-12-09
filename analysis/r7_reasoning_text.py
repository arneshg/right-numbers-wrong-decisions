"""What the free-text reasoning field of format v1r mentions (rehearsal or held-out items stage).

A count by string matching, not a judgement of the text: for each answer in format v1r, does the reasoning sentence
contain the lower limit, the upper limit and the requirement as the answer itself states them? Given by reference
decision and by whether the decision is correct. Reasoning text is not scored anywhere; this describes it.

    python analysis/r7_reasoning_text.py [split = dev] [model tag]
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
SPLIT = sys.argv[1] if len(sys.argv) > 1 else "dev"
TAG = sys.argv[2] if len(sys.argv) > 2 else "medgemma2-e4b-q4km"


def mentions(text: str, value: float) -> bool:
    forms = {f"{value:.1f}", f"{value:g}"}
    return any(f in text for f in forms)


def main() -> None:
    rows = []
    for line in open(ROOT / "runs" / f"confirm_{SPLIT}_items_{TAG}.jsonl", encoding="utf-8"):
        r = json.loads(line)
        if r.get("fmt") != "v1r" or not r.get("valid"):
            continue
        text, o = r["resp"]["reasoning"], r["resp"]
        rows.append({"reference": r["truth"]["decision"], "decision": o["decision"], "correct": bool(r["decision_ok"]),
                     "lower": mentions(text, o["lower"]), "upper": mentions(text, o["upper"]), "required": mentions(text, o["required"]),
                     "names comparator": "comparator" in text.lower(), "tokens": r["gen_tokens"]})  # fmt: skip
    d = pd.DataFrame(rows)
    print(f"format v1r, split {SPLIT}: {len(d)} valid answers; decision correct {int(d.correct.sum())}")
    print("share of reasoning sentences that contain each number as the answer states it, and the word 'comparator' (percent) [n]:")
    g = d.groupby(["reference", "correct"])[["lower", "upper", "required", "names comparator"]].mean().mul(100).round(1)
    print(g.assign(n=d.groupby(["reference", "correct"]).size()).to_string())
    print("\nall answers:", d[["lower", "upper", "required", "names comparator"]].mean().mul(100).round(1).to_dict())
    print("decisions given on items whose reference is 'comparator':", d[d.reference == "comparator"].decision.value_counts().to_dict())


if __name__ == "__main__":
    main()
