"""Development pilot (development topics only).

Question: given everything it needs (level L1), does the model decide correctly from the current evidence alone,
and what does conversational history do to the revised decision?

Stage A  fresh decisions at version 1 and version 2 (full recomputation).
Stage B  sequential revision at version 2 with (i) the model's own version-1 decision in the earlier turn,
         (ii) the earlier evidence but no earlier decision, (iii) each letter A, B, C planted as the earlier decision.

Usage:  python experiments/dev_pilot.py --n-topics 12 --kinds withdraw_hi add_new irrelevant_admin
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

import pandas as pd  # noqa: E402

from clinrevise import plans  # noqa: E402
from clinrevise.llm import Cache, LlamaServer  # noqa: E402
from clinrevise.runner import run_calls  # noqa: E402
from clinrevise.topics import eligible_topics  # noqa: E402


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", type=int, default=8089)
    ap.add_argument("--model", default=str(ROOT.parent / "models" / "medgemma-2-E4B-it-Q4_K_M.gguf"))
    ap.add_argument("--model-sha256", default=None)
    ap.add_argument("--tag", default="medgemma2-e4b-q4km")
    ap.add_argument("--n-topics", type=int, default=12)
    ap.add_argument("--kinds", nargs="+", default=["withdraw_hi", "add_new", "irrelevant_admin"])
    ap.add_argument("--level", default="L1")
    ap.add_argument("--anon", action="store_true")
    ap.add_argument("--mode", default="direct")
    ap.add_argument("--name", default="dev_pilot")
    ap.add_argument("--stages", default="AB")
    args = ap.parse_args()

    topics = eligible_topics()
    dev = [t for t in topics if t.split == "dev"][: args.n_topics]
    keep = {t.topic_id for t in dev}
    items = [(t, s) for t, s in plans.all_scenarios(topics, split="dev", kinds=args.kinds) if t.topic_id in keep]
    print(f"development topics {len(dev)}, scenarios {len(items)}, patient items {sum(len(s.patients) for _, s in items)}")

    cache = Cache(ROOT / "runs" / "cache" / f"{args.tag}.jsonl")
    server = LlamaServer.connect(f"http://127.0.0.1:{args.port}", args.model, args.tag, cache, sha256=args.model_sha256)
    print("model:", json.dumps(server.identity.__dict__))
    out = ROOT / "runs" / f"{args.name}_{args.tag}.jsonl"
    named = not args.anon

    res = {}
    if "A" in args.stages:
        res = run_calls(server, plans.calls_fresh(items, (0, 1), level=args.level, named=named, mode=args.mode), out)
    if "B" in args.stages:
        rep = "named" if named else "anon"

        def own(sc, p):
            r = res.get(f"{sc.scenario_id}|{p.pid}|fresh|v0|{args.level}|{rep}|{args.mode}")
            return [r["letter"]] if r and r["valid"] else None

        calls = plans.calls_sequential(items, own, condition="seq_own", level=args.level, named=named, mode=args.mode)
        calls += plans.calls_sequential(items, lambda sc, p: ["-"], condition="seq_read", history="read",
                                        level=args.level, named=named, mode=args.mode)  # fmt: skip
        for letter in "ABC":
            calls += plans.calls_sequential(items, lambda sc, p, x=letter: [x], condition=f"seq_anchor_{letter}",
                                            level=args.level, named=named, mode=args.mode)  # fmt: skip
        res = run_calls(server, calls, out)

    df = pd.DataFrame(res.values())
    df = df[df["level"] == args.level]
    print(f"\nrows {len(df)}; invalid outputs {int((~df['valid']).sum())}; live calls {server.calls}; cache hits {server.cache_hits}")
    live = df[~df["cached"]]
    if len(live):
        print(f"timing (live calls): median wall {live['wall_s'].median():.2f} s; prompt tokens median {live['prompt_tokens'].median():.0f}; "
              f"evaluated per call median {live['prompt_n_evaluated'].median():.0f}")  # fmt: skip
    v1 = df[df["v"] == 1]
    print("\naccuracy at version 2 by condition and role (n):")
    tab = v1.groupby(["condition", "role"])["correct"].agg(["mean", "size"]).unstack("role")
    print(tab.round(3).to_string())
    f0 = df[(df["v"] == 0) & (df["condition"] == "fresh")]
    print(f"\nfresh accuracy at version 1: {f0['correct'].mean():.3f} (n={len(f0)})")


if __name__ == "__main__":
    main()
