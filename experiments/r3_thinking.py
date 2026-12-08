"""R3 (development topics only): does MedGemma 2's native reasoning mode remove the derivation failures?

The structured derivation gives the model no room to reason before each value. This run asks the same question
with thinking switched on (the mode the model card presents as the model's reasoning capability), unconstrained
output, greedy decoding. The final JSON object is scored field by field exactly as in R1.

The sample is stratified on the REFERENCE, not on the model's earlier answers, so that it is not selected on
failure:

    A  requirement between the lower limit and the point estimate, lower limit above zero   (insufficient)
    B  requirement between the lower limit and the point estimate, lower limit not above zero (insufficient)
    C  requirement above the upper limit                                                     (comparator)
    D  requirement between the point estimate and the upper limit                            (insufficient)
    E  requirement at or below the lower limit                                               (intervention)

Items are fresh prompts at version 1 of development `withdraw_hi` and `add_new` scenarios, drawn with a fixed seed,
at most two per topic and stratum.

Usage:  python experiments/r3_thinking.py --per-stratum 8
"""

from __future__ import annotations

import argparse
import json
import random
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

import pandas as pd  # noqa: E402

from clinrevise import plans, render  # noqa: E402
from clinrevise.llm import Cache, LlamaServer  # noqa: E402
from clinrevise.runner import run_calls  # noqa: E402
from clinrevise.topics import eligible_topics  # noqa: E402

SEED = 20261209


def stratum_of(sc, p, v: int) -> str:
    ab = sc.versions[v].absolute[p.stratum]
    t = p.threshold_pp
    if t <= ab.arr_low_pp:
        return "E"
    if t > ab.arr_high_pp:
        return "C"
    if t <= ab.arr_pp:
        return "A" if ab.arr_low_pp > 0 else "B"
    return "D"


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", type=int, default=8089)
    ap.add_argument("--model", default=str(ROOT.parent / "models" / "medgemma-2-E4B-it-Q4_K_M.gguf"))
    ap.add_argument("--model-sha256", default="dd1faa93f7ad4c163101340870d38a33d16d1006701290d96fc515fe5341da6f")
    ap.add_argument("--tag", default="medgemma2-e4b-q4km")
    ap.add_argument("--per-stratum", type=int, default=8)
    ap.add_argument("--max-tokens", type=int, default=1500)
    ap.add_argument("--name", default="r3_thinking")
    args = ap.parse_args()

    topics = eligible_topics()
    items = plans.all_scenarios(topics, split="dev", kinds=["withdraw_hi", "add_new"])
    pool: dict[str, list] = {k: [] for k in "ABCDE"}
    for t, sc in items:
        for p in sc.patients:
            pool[stratum_of(sc, p, 0)].append((t, sc, p))
    rng = random.Random(SEED)
    chosen = []
    for k in "ABCDE":
        rng.shuffle(pool[k])
        per_topic: dict[int, int] = {}
        picked = []
        for t, sc, p in pool[k]:
            if per_topic.get(t.topic_id, 0) >= 2:
                continue
            per_topic[t.topic_id] = per_topic.get(t.topic_id, 0) + 1
            picked.append((t, sc, p))
            if len(picked) == args.per_stratum:
                break
        print(f"stratum {k}: {len(pool[k])} available, {len(picked)} drawn", flush=True)
        chosen += [(k, x) for x in picked]

    calls = []
    for k, (t, sc, p) in chosen:
        one = plans.calls_fresh([(t, sc)], (0,), mode="think", max_tokens=args.max_tokens)
        c = next(c for c in one if c.meta["pid"] == p.pid)
        c.meta["stratum_label"] = k
        calls.append(c)
        # the same item as a structured derivation, for a paired comparison
        s = next(c for c in plans.calls_fresh([(t, sc)], (0,), mode="struct") if c.meta["pid"] == p.pid)
        s.meta["stratum_label"] = k
        calls.append(s)

    cache = Cache(ROOT / "runs" / "cache" / f"{args.tag}.jsonl")
    server = LlamaServer.connect(f"http://127.0.0.1:{args.port}", args.model, args.tag, cache, sha256=args.model_sha256)
    print("model:", json.dumps(server.identity.__dict__), flush=True)
    res = run_calls(server, calls, ROOT / "runs" / f"{args.name}_{args.tag}.jsonl", every=5)

    df = pd.DataFrame(res.values())
    cols = ["valid", "read_ok", "a_ok", "b_ok", "rule_consistent", "decision_ok"]
    for c in cols:
        df[c] = df[c].fillna(False).astype(bool)
    print("\naccuracy by mode and stratum (n):")
    print(df.groupby(["mode", "stratum_label"])[cols].mean().round(2).assign(n=df.groupby(["mode", "stratum_label"]).size()).to_string())
    th = df[df["mode"] == "think"]
    print(f"\nthinking: generated tokens median {th['gen_tokens'].median():.0f}, max {th['gen_tokens'].max():.0f}; "
          f"wall median {th['wall_s'].median():.0f} s; finish reasons {th['finish_reason'].value_counts().to_dict()}")  # fmt: skip
    print(render.DECISION_NAME and "done")


if __name__ == "__main__":
    main()
