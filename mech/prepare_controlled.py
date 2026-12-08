"""Prompt file for the activation tool (tools/actx.cpp): a factorial grid of controlled intervals.

R6 found that the first comparison is answered as "the lower limit is above zero and the requirement is below the
point estimate". Its series vary one quantity at a time. For reading and steering the model's internal state the
quantities must vary independently of each other, so this grid crosses them:

    lower limit L      -3, -1, -0.4, 0.4, 1, 2, 3, 4  (three below zero, five above; the larger ones give cases in
                                                      which the comparison is really true)
    point estimate P   5, 7, 9, 11
    upper limit U      15
    requirement T      0.5, 1.5, ..., 13.5
    rule order         the three orders of R6

Each prompt is the conversation of R6's `full` display rendered with the model's chat template, followed by the
reference derivation up to the first comparison, exactly as in the teacher-forced probes. The last token is the
position at which the model produces that comparison. The tool records the residual stream there and the
probability of " true", so the behaviour on these prompts is measured in the same pass.

    python mech/prepare_controlled.py            # needs the model server for the chat template (no generation)

Outputs under runs/acts/ (not committed; rebuilt from this script):
    controlled_a.prompts     records "### <id> <n_bytes>\\n<text>\\n" for actx
    controlled_a.index.csv   one row per prompt, in the same order, with every design variable
"""

from __future__ import annotations

import argparse
import csv
import importlib.util
import itertools
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from clinrevise.frames import probe_prefix  # noqa: E402
from clinrevise.llm import Cache, LlamaServer  # noqa: E402
from clinrevise.render import RuleOrder  # noqa: E402

_spec = importlib.util.spec_from_file_location("r6_controlled_experiment", ROOT / "experiments" / "r6_controlled.py")
_r6 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_r6)

LOWER = (-3.0, -1.0, -0.4, 0.4, 1.0, 2.0, 3.0, 4.0)
POINT = (5.0, 7.0, 9.0, 11.0)
UPPER = 15.0
T_GRID = tuple(x + 0.5 for x in range(14))


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", type=int, default=8089)
    ap.add_argument("--model", default=str(ROOT.parent / "models" / "medgemma-2-E4B-it-Q4_K_M.gguf"))
    ap.add_argument("--model-sha256", default="dd1faa93f7ad4c163101340870d38a33d16d1006701290d96fc515fe5341da6f")
    ap.add_argument("--tag", default="medgemma2-e4b-q4km")
    args = ap.parse_args()

    cache = Cache(ROOT / "runs" / "cache" / f"{args.tag}.jsonl")
    server = LlamaServer.connect(f"http://127.0.0.1:{args.port}", args.model, args.tag, cache, sha256=args.model_sha256)
    out_dir = ROOT / "runs" / "acts"
    out_dir.mkdir(parents=True, exist_ok=True)
    stem = out_dir / "controlled_a"
    rows, blobs = [], []
    for oi, low, point, t in itertools.product(_r6.ORDERS, LOWER, POINT, T_GRID):
        order = RuleOrder.for_index(oi)
        text = server.render(_r6.messages("full", low, point, UPPER, t, order)) + probe_prefix(low, UPPER, t)
        pid = f"o{oi}_L{low:.1f}_P{point:.1f}_T{t:.1f}"
        blobs.append((pid, text))
        rows.append({
            "id": pid, "order_index": oi, "lower": low, "point": point, "upper": UPPER, "required": t,
            "declared_true": int(low >= t), "lower_above_zero": int(low > 0), "below_point": int(t < point),
            "heuristic_true": int(low > 0 and t < point),
        })  # fmt: skip
    # keep prompts with a common beginning together so that the tool reuses the cached prefix
    order_ix = sorted(range(len(blobs)), key=lambda i: blobs[i][1])
    with open(f"{stem}.prompts", "wb") as fh:
        for i in order_ix:
            pid, text = blobs[i]
            data = text.encode("utf-8")
            fh.write(f"### {pid} {len(data)}\n".encode() + data + b"\n")
    with open(f"{stem}.index.csv", "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0]))
        w.writeheader()
        for i in order_ix:
            w.writerow(rows[i])
    n = len(rows)
    print(f"wrote {n} prompts to {stem}.prompts; declared true {sum(r['declared_true'] for r in rows)}, "
          f"heuristic true {sum(r['heuristic_true'] for r in rows)}, the two differ in {sum(r['declared_true'] != r['heuristic_true'] for r in rows)}")  # fmt: skip


if __name__ == "__main__":
    main()
