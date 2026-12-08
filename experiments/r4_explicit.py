"""R4 (development topics only): development revision 1 of the intervention, the explicit-comparison format.

Hypothesis. In the R1 format the model's boolean follows the textbook reading of a confidence interval. If the
comparison is first WRITTEN between the two numbers ("2.0 < 3.6"), choosing the operator is a local comparison of
two adjacent numbers, and the boolean that follows can copy it. Prediction: with format v2 the steps that fail in
v1 (lower_meets_required where the requirement lies between the lower limit and the point estimate with a positive
lower limit; upper_below_required where it is true) become accurate.

Success criterion, fixed before the run: on the 576 R1 items, step accuracy of both written operators at least 95%,
and accuracy of both booleans given correct written comparisons at least 95%, with the lower end of the 95%
cluster-bootstrap interval above the corresponding v1 point estimate.

Stages:
  P  teacher-forced probes at every decision point of v2 on the R1 items
  G  free generation with v2 on the stratified sample used by R3 (thinking mode), for a paired comparison

Usage:  python experiments/r4_explicit.py --stages PG
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

import pandas as pd  # noqa: E402

from clinrevise import conditions, plans, render  # noqa: E402
from clinrevise.formats import CANDIDATES, FORMATS, with_format  # noqa: E402
from clinrevise.llm import Cache, LlamaServer  # noqa: E402
from clinrevise.runner import Probe, run_calls, run_probes  # noqa: E402
from clinrevise.topics import eligible_topics  # noqa: E402


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", type=int, default=8089)
    ap.add_argument("--model", default=str(ROOT.parent / "models" / "medgemma-2-E4B-it-Q4_K_M.gguf"))
    ap.add_argument("--model-sha256", default="dd1faa93f7ad4c163101340870d38a33d16d1006701290d96fc515fe5341da6f")
    ap.add_argument("--tag", default="medgemma2-e4b-q4km")
    ap.add_argument("--fmt", default="v2")
    ap.add_argument("--n-topics", type=int, default=36)
    ap.add_argument("--kinds", nargs="+", default=["withdraw_hi", "add_new"])
    ap.add_argument("--per-stratum", type=int, default=8)
    ap.add_argument("--stages", default="PG")
    ap.add_argument("--name", default="r4_explicit")
    args = ap.parse_args()

    fmt = FORMATS[args.fmt]
    topics = eligible_topics()
    dev = [t for t in topics if t.split == "dev"][: args.n_topics]
    keep = {t.topic_id for t in dev}
    items = [(t, s) for t, s in plans.all_scenarios(topics, split="dev", kinds=args.kinds) if t.topic_id in keep]
    cache = Cache(ROOT / "runs" / "cache" / f"{args.tag}.jsonl")
    server = LlamaServer.connect(f"http://127.0.0.1:{args.port}", args.model, args.tag, cache, sha256=args.model_sha256)
    print("model:", json.dumps(server.identity.__dict__), flush=True)

    if "P" in args.stages:
        probes = []
        for t, sc in items:
            order = conditions.rule_order_for(sc)
            for v in (0, 1):
                for p in sc.patients:
                    ref = render.reference_response(sc, p, v)
                    msgs = with_format(conditions.fresh(t, sc, p, v, order=order), fmt)
                    base = plans.item_meta(sc, p, v, condition="fresh", level="L1", representation="named")
                    base.pop("tables")
                    base.update(truth=ref, fmt=fmt.name, stratum_label=plans.stratum_of(sc, p, v))
                    for point in fmt.points:
                        probes.append(
                            Probe(
                                probe_id=f"{sc.scenario_id}|{p.pid}|fresh|v{v}|L1|named|{fmt.name}|probe:{point}",
                                messages=msgs, prefill=fmt.prefix(ref, point), candidates=CANDIDATES[point],
                                meta={**base, "field": point},
                            )  # fmt: skip
                        )
        print(f"stage P: {len(probes)} probes on {len(probes) // len(fmt.points)} items", flush=True)
        run_probes(server, probes, ROOT / "runs" / f"{args.name}_probes_{args.tag}.jsonl")

    if "G" in args.stages:
        sample = plans.stratified_sample(items, args.per_stratum)
        calls = []
        for k, t, sc, p in sample:
            c = next(c for c in plans.calls_fresh([(t, sc)], (0,), fmt=fmt.name, max_tokens=220) if c.meta["pid"] == p.pid)
            c.meta["stratum_label"] = k
            calls.append(c)
        print(f"stage G: {len(calls)} free generations in format {fmt.name}", flush=True)
        res = run_calls(server, calls, ROOT / "runs" / f"{args.name}_gen_{args.tag}.jsonl", every=10)
        df = pd.DataFrame(res.values())
        cols = [c for c in ("read_ok", "cmp_lower_op_ok", "a_ok", "cmp_upper_op_ok", "b_ok", "rule_consistent", "decision_ok") if c in df]
        print(df.groupby("stratum_label")[cols].mean().round(2).assign(n=df.groupby("stratum_label").size()).to_string())
        print(f"generated tokens median {df['gen_tokens'].median():.0f}; wall median {df['wall_s'].median():.1f} s")
    print("done", flush=True)


if __name__ == "__main__":
    main()
