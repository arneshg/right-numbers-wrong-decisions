"""R2 (development topics only): what quantity does the model's threshold comparison actually track?

For every development topic and every baseline-risk stratum the evidence is fixed (the topic's full real evidence
base) and the patient's minimum required benefit T is swept from below the lower limit L of the 95% interval of the
absolute risk reduction to above its upper limit U. The correct predicates are step functions of T:

    a = [L >= T]  is true exactly for T <= L
    b = [U <  T]  is true exactly for T >  U

The correct numbers are teacher-forced into the model's response and the probability it assigns to each predicate
is read from the next-token distribution, so every point of the curve is an exact probability, not a sample.

If the model applied the rule, P(a = true) would drop from 1 to 0 at T = L. Where it actually drops (at L, at the
point estimate, at U, or nowhere) says what the model compares the requirement with.

The same sweep is run in three framings (``clinrevise.frames``) to separate the clinical wording from the length
of the evidence context.

Usage:  python experiments/r2_sweep.py --frames clinical_full --n-topics 36
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from clinrevise import policy  # noqa: E402
from clinrevise.frames import FRAMES, probe_prefix  # noqa: E402
from clinrevise.llm import Cache, LlamaServer  # noqa: E402
from clinrevise.policy import Decision  # noqa: E402
from clinrevise.render import RuleOrder  # noqa: E402
from clinrevise.runner import Probe, run_probes  # noqa: E402
from clinrevise.scenarios import base_version  # noqa: E402
from clinrevise.topics import eligible_topics  # noqa: E402

# positions of T relative to the interval: f = (T - L) / (U - L); f < 0 is below the lower limit, f > 1 above the upper
F_GRID = (-0.6, -0.3, -0.12, 0.12, 0.3, 0.5, 0.7, 0.88, 1.12, 1.3, 1.6)
MARGIN = 0.3
BOOL = {"true": " true", "false": " false"}


def t_grid(low: float, point: float, high: float, p0_pct: float) -> list[float]:
    """Thresholds for one stratum: the relative grid plus two values straddling the point estimate."""
    width = high - low
    d = max(MARGIN, 0.06 * width)
    raw = [low + f * width for f in F_GRID] + [point - d, point + d]
    out = []
    for t in raw:
        t = policy.round_dp(t, 1)
        if 0.5 <= t <= p0_pct - 0.5 and abs(t - low) >= MARGIN - 1e-9 and abs(t - high) >= MARGIN - 1e-9 and t not in out:
            out.append(t)
    return sorted(out)


def build(topics, frames: list[str], with_decision: bool, order_mode: str = "topic") -> list[Probe]:
    """``order_mode``: "topic" gives every threshold of a topic the same order of the rule's lines (the first run);
    "stratum" gives the three baseline-risk rows of a topic three different orders, so that order is not tied to
    topic (advised by the review of 2026-12-09; ids carry the order so the two designs cannot be confused)."""
    probes = []
    for topic in topics:
        strata, v = base_version(topic)
        if v is None:
            continue
        first = int(hashlib.sha256(f"sweep|{topic.topic_id}".encode()).hexdigest()[:8], 16)
        for si, ab in enumerate(v.absolute):
            order_index = (first + (si if order_mode == "stratum" else 0)) % 6
            order = RuleOrder.for_index(order_index)
            low, point, high = ab.arr_low_pp, ab.arr_pp, ab.arr_high_pp
            for t in t_grid(low, point, high, ab.p0_pct):
                a, b = low >= t, high < t
                dec = policy.decide(low, high, t)
                meta = {
                    "topic_id": topic.topic_id, "cluster": topic.cluster, "split": topic.split, "stratum": si,
                    "p0_pct": ab.p0_pct, "lower": low, "point": point, "upper": high, "required": t,
                    "f": round((t - low) / (high - low), 4), "truth_a": a, "truth_b": b, "truth_decision": dec.value,
                    "k": len(v.entries), "or": v.synthesis.or_, "or_low": v.synthesis.or_low, "or_high": v.synthesis.or_high,
                    "rule_order": [d.value for d in order.order], "order_mode": order_mode,
                }  # fmt: skip
                for name in frames:
                    fr = FRAMES[name]
                    msgs = fr.messages(topic, v, si, t, order)
                    base = f"sweep|T{topic.topic_id}|s{si}|T{t:.1f}|{name}" + (f"|ord{order_index}" if order_mode == "stratum" else "")
                    probes.append(Probe(f"{base}|a", msgs, probe_prefix(low, high, t), BOOL, {**meta, "frame": name, "field": "a"}))
                    probes.append(Probe(f"{base}|b", msgs, probe_prefix(low, high, t, a), BOOL, {**meta, "frame": name, "field": "b"}))
                    if with_decision:
                        cands = {d.value: fr.first_token[d] for d in Decision}
                        probes.append(Probe(f"{base}|decision", msgs, probe_prefix(low, high, t, a, b), cands,
                                            {**meta, "frame": name, "field": "decision"}))  # fmt: skip
    return probes


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", type=int, default=8089)
    ap.add_argument("--model", default=str(ROOT.parent / "models" / "medgemma-2-E4B-it-Q4_K_M.gguf"))
    ap.add_argument("--model-sha256", default="dd1faa93f7ad4c163101340870d38a33d16d1006701290d96fc515fe5341da6f")
    ap.add_argument("--tag", default="medgemma2-e4b-q4km")
    ap.add_argument("--n-topics", type=int, default=36)
    ap.add_argument("--frames", nargs="+", default=["clinical_full"])
    ap.add_argument("--with-decision", action="store_true")
    ap.add_argument("--name", default="r2_sweep")
    ap.add_argument("--order-mode", default="topic", choices=["topic", "stratum"])
    ap.add_argument("--split", default="dev", choices=["dev"], help="development topics only; the held-out run has its own script")
    args = ap.parse_args()

    dev = [t for t in eligible_topics() if t.split == "dev"][: args.n_topics]
    probes = build(dev, args.frames, args.with_decision, args.order_mode)
    print(f"development topics {len(dev)}; probes {len(probes)}; frames {args.frames}", flush=True)
    cache = Cache(ROOT / "runs" / "cache" / f"{args.tag}.jsonl")
    server = LlamaServer.connect(f"http://127.0.0.1:{args.port}", args.model, args.tag, cache, sha256=args.model_sha256)
    print("model:", json.dumps(server.identity.__dict__), flush=True)
    run_probes(server, probes, ROOT / "runs" / f"{args.name}_{args.tag}.jsonl")
    print("done", flush=True)


if __name__ == "__main__":
    main()
