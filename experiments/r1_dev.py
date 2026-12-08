"""R1 (development topics only): where does a correct reading of the evidence fail to become a correct decision?

Stages, each resumable and cached:

  A  fresh structured derivations at version 1 and version 2 (full recomputation, no history)
  P  teacher-forced probes on the fresh prompts: with the correct numbers already written, the probability of each
     comparison; with the correct comparisons already written, the probability of each decision
  B  sequential revision at version 2 with the model's own version-1 response as its earlier turn
  R  sequential with the earlier evidence read but no earlier decision; and with the correct earlier response planted

Usage:  python experiments/r1_dev.py --stages AP --n-topics 18 --kinds withdraw_hi add_new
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
from clinrevise.llm import Cache, LlamaServer  # noqa: E402
from clinrevise.runner import Probe, run_calls, run_probes  # noqa: E402
from clinrevise.topics import eligible_topics  # noqa: E402

MODEL_SHA = "dd1faa93f7ad4c163101340870d38a33d16d1006701290d96fc515fe5341da6f"
BOOL = {"true": " true", "false": " false"}
DEC = {"intervention": "intervention", "comparator": "comparator", "insufficient": "ins"}


def fresh_probes(items, versions, level, named) -> list[Probe]:
    """Probes on the fresh prompt with the reference derivation teacher-forced up to each decision point."""
    out = []
    rep = "named" if named else "anon"
    for t, sc in items:
        order = conditions.rule_order_for(sc)
        for v in versions if versions is not None else range(len(sc.versions)):
            if v >= len(sc.versions):
                continue
            for p in sc.patients:
                ref = render.reference_response(sc, p, v)
                msgs = conditions.fresh(t, sc, p, v, level=level, named=named, order=order)
                base = plans.item_meta(sc, p, v, condition="fresh", level=level, representation=rep)
                base.pop("tables")
                base["truth"] = ref
                for fld, cands in (("lower_meets_required", BOOL), ("upper_below_required", BOOL), ("decision", DEC)):
                    out.append(
                        Probe(
                            probe_id=f"{sc.scenario_id}|{p.pid}|fresh|v{v}|{level}|{rep}|probe:{fld}",
                            messages=msgs, prefill=render.response_prefix(ref, fld), candidates=cands,
                            meta={**base, "field": fld},
                        )  # fmt: skip
                    )
    return out


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", type=int, default=8089)
    ap.add_argument("--model", default=str(ROOT.parent / "models" / "medgemma-2-E4B-it-Q4_K_M.gguf"))
    ap.add_argument("--model-sha256", default=MODEL_SHA)
    ap.add_argument("--tag", default="medgemma2-e4b-q4km")
    ap.add_argument("--n-topics", type=int, default=18)
    ap.add_argument("--kinds", nargs="+", default=["withdraw_hi", "add_new"])
    ap.add_argument("--level", default="L1")
    ap.add_argument("--anon", action="store_true")
    ap.add_argument("--name", default="r1_dev")
    ap.add_argument("--stages", default="AP")
    ap.add_argument("--fmt", default="v1", help="response format (formats.py) for the generation stages; use a separate --name for another format")
    ap.add_argument("--all-versions", action="store_true", help="stage P: probe every version of every scenario (chains have up to five)")
    args = ap.parse_args()

    topics = eligible_topics()
    dev = [t for t in topics if t.split == "dev"][: args.n_topics]
    keep = {t.topic_id for t in dev}
    items = [(t, s) for t, s in plans.all_scenarios(topics, split="dev", kinds=args.kinds) if t.topic_id in keep]
    n_items = sum(len(s.patients) for _, s in items)
    print(f"development topics {len(dev)}, scenarios {len(items)}, patient items {n_items}", flush=True)

    cache = Cache(ROOT / "runs" / "cache" / f"{args.tag}.jsonl")
    server = LlamaServer.connect(f"http://127.0.0.1:{args.port}", args.model, args.tag, cache, sha256=args.model_sha256)
    print("model:", json.dumps(server.identity.__dict__), flush=True)
    named = not args.anon
    rep = "named" if named else "anon"
    out = ROOT / "runs" / f"{args.name}_{args.tag}.jsonl"
    probes_out = ROOT / "runs" / f"{args.name}_probes_{args.tag}.jsonl"

    res: dict = {}
    if "A" in args.stages:
        print(f"stage A: fresh derivations, format {args.fmt}", flush=True)
        res = run_calls(server, plans.calls_fresh(items, (0, 1), level=args.level, named=named, fmt=args.fmt,
                                                  max_tokens=160 if args.fmt == "v1" else 220), out)  # fmt: skip
    if "P" in args.stages:
        print("stage P: teacher-forced probes", flush=True)
        run_probes(server, fresh_probes(items, None if args.all_versions else (0, 1), args.level, named), probes_out)
    if "B" in args.stages or "R" in args.stages:
        from clinrevise.formats import FORMATS

        mt = 160 if args.fmt == "v1" else 220
        sfx = "" if args.fmt == "v1" else f"|{args.fmt}"
        res = res or run_calls(server, plans.calls_fresh(items, (0, 1), level=args.level, named=named, fmt=args.fmt, max_tokens=mt), out)

        def own(sc, p):
            r = res.get(f"{sc.scenario_id}|{p.pid}|fresh|v0|{args.level}|{rep}|struct{sfx}")
            return [r["content"].strip()] if r and r["valid"] else None

        calls = []
        if "B" in args.stages:
            calls += plans.calls_sequential(items, own, condition="seq_own", level=args.level, named=named, fmt=args.fmt, max_tokens=mt)
        if "R" in args.stages:
            calls += plans.calls_sequential(items, lambda sc, p: ["-"], condition="seq_read", history="read",
                                            level=args.level, named=named, fmt=args.fmt, max_tokens=mt)  # fmt: skip
            calls += plans.calls_sequential(
                items, lambda sc, p: [FORMATS[args.fmt].text(render.reference_response(sc, p, 0))], condition="seq_ref",
                level=args.level, named=named, fmt=args.fmt, max_tokens=mt,
            )  # fmt: skip
        print(f"stage {'B' if 'B' in args.stages else ''}{'R' if 'R' in args.stages else ''}: sequential revision", flush=True)
        res = run_calls(server, calls, out)

    df = pd.DataFrame(res.values())
    if len(df):
        cols = ["read_ok", "a_ok", "b_ok", "a_consistent", "b_consistent", "rule_consistent", "decision_ok"]
        print(f"\nrows {len(df)}; invalid {int((~df['valid']).sum())}; live calls {server.calls}; cache hits {server.cache_hits}")
        live = df[~df["cached"]]
        if len(live):
            print(f"live calls: median wall {live['wall_s'].median():.1f} s; generated tokens median {live['gen_tokens'].median():.0f}")
        print(df.groupby(["condition", "v"])[cols].mean().round(3).assign(n=df.groupby(["condition", "v"]).size()).to_string())


if __name__ == "__main__":
    main()
