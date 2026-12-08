"""Check that the activation tool reproduces the model server: the probability of " true" at the answer position
computed by tools/actx must equal the probability recorded by the teacher-forced probes of R2 for the same prompt."""

from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
stem = sys.argv[1] if len(sys.argv) > 1 else "runs/acts/sweep_clinical_full_a"
tag = sys.argv[2] if len(sys.argv) > 2 else "medgemma2-e4b-q4km"
tsv = pd.read_csv(ROOT / f"{stem}.tsv", sep="\t", quoting=3)
tsv.columns = [c.strip() for c in tsv.columns]
pt = next(c for c in tsv.columns if c.startswith("p[") and "true" in c)
rows = [json.loads(x) for x in open(ROOT / "runs" / f"r2_sweep_{tag}.jsonl") if x.strip().endswith("}")]
frame = "clinical_full" if "clinical_full" in stem else "clinical_min" if "clinical_min" in stem else "neutral_min"
ref = {f"T{r['topic_id']}_s{r['stratum']}_T{r['required']:.1f}": r["p"]["true"] for r in rows if r["frame"] == frame and r["field"] == "a"}
m = tsv[tsv.id.isin(ref)].copy()
m["server"] = m.id.map(ref)
d = (m[pt] - m.server).abs()
print(f"prompts compared {len(m)} of {len(tsv)}; |difference in P(true)|: median {d.median():.2e}, 99th percentile {d.quantile(0.99):.2e}, max {d.max():.2e}")
print(f"same side of 0.5: {((m[pt] > 0.5) == (m.server > 0.5)).mean():.4f}; top token is a boolean in {(tsv.top_piece.str.strip().isin(['true', 'false'])).mean():.4f}")
shape = (ROOT / f"{stem}.shape")
if shape.exists():
    n, L, D = map(int, shape.read_text().split())
    a = np.memmap(ROOT / f"{stem}.f32", dtype=np.float32, mode="r", shape=(n, L, D))
    norms = np.linalg.norm(a[: min(n, 200)], axis=2).mean(axis=0)
    print(f"activations: {n} prompts x {L} layers x {D}; finite {bool(np.isfinite(a[: min(n, 200)]).all())}; mean residual norm at layers 0, 10, 20, 30, 41: "
          + ", ".join(f"{norms[i]:.1f}" for i in (0, 10, 20, 30, L - 1)))
sys.exit(0 if d.quantile(0.99) < 0.02 else 1)
