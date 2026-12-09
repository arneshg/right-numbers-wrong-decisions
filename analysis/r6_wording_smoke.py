"""The smoke runs of the four wording arms on the first set of controlled intervals (every 25th probe).

They exist to exercise the code that the confirmatory stage runs on the second set. With 143 probes per arm the
counts below are a first look and nothing more.

    python analysis/r6_wording_smoke.py [model tag]
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
TAG = sys.argv[1] if len(sys.argv) > 1 else "medgemma2-e4b-q4km"


def main() -> None:
    for w in ("v1b", "v1c", "v1s", "neutral"):
        path = ROOT / "runs" / f"r6_wording_{w}_smoke_{TAG}.jsonl"
        d = pd.DataFrame([json.loads(x) for x in open(path, encoding="utf-8") if x.strip()])
        d["yes"] = d.p.apply(lambda q: max(q, key=q.get)) == "true"
        a, b = d[d.field == "a"], d[d.field == "b"]
        n = lambda x: f"{int(x.yes.sum())} of {len(x)}"  # noqa: E731
        print(f"{w:8s} {len(d)} probes; smallest mass on the candidate tokens {d.p_candidates.min():.3f}")
        print(f"   comparison a affirmed: requirement at or below the lower limit {n(a[a.required <= a.lower])}; lower limit above zero and requirement between it and the "
              f"point estimate {n(a[(a.lower > 0) & (a.required > a.lower) & (a.required < a.point)])}; lower limit above zero and requirement above the point estimate "
              f"{n(a[(a.lower > 0) & (a.required > a.point)])}; lower limit not above zero and requirement above it {n(a[(a.lower <= 0) & (a.required > a.lower)])}")  # fmt: skip
        print(f"   comparison b affirmed: where true {n(b[b.required > b.upper])}; where false {n(b[b.required <= b.upper])}")


if __name__ == "__main__":
    main()
