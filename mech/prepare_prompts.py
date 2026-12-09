"""Write the prompt file for the activation tool (tools/actx.cpp) from the threshold sweep of R2.

Each prompt is the conversation rendered with the model's own chat template, followed by the reference derivation
up to the value of interest, exactly as in the teacher-forced probes. The last token of a prompt is therefore the
position at which the model produces that value, and the residual stream recorded there is what the value is
computed from.

    python mech/prepare_prompts.py --field a --frame clinical_full      # needs the model server for the template

Outputs under runs/acts/ (not committed; rebuilt from this script):
    sweep_<frame>_<field>.prompts   records "### <id> <n_bytes>\\n<text>\\n" for actx
    sweep_<frame>_<field>.index.csv one row per prompt, in the same order, with the reference quantities
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "experiments"))

from r2_sweep import t_grid  # noqa: E402

from clinrevise import policy  # noqa: E402
from clinrevise.frames import FRAMES, probe_prefix  # noqa: E402
from clinrevise.llm import Cache, LlamaServer  # noqa: E402
from clinrevise.render import RuleOrder  # noqa: E402
from clinrevise.scenarios import base_version  # noqa: E402
from clinrevise.topics import eligible_topics  # noqa: E402


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", type=int, default=8089)
    ap.add_argument("--model", default=str(ROOT.parent / "models" / "medgemma-2-E4B-it-Q4_K_M.gguf"))
    ap.add_argument("--model-sha256", default="dd1faa93f7ad4c163101340870d38a33d16d1006701290d96fc515fe5341da6f")
    ap.add_argument("--tag", default="medgemma2-e4b-q4km")
    ap.add_argument("--frame", default="clinical_full")
    ap.add_argument("--field", default="a", choices=["a", "b", "decision"])
    ap.add_argument("--split", default="dev", choices=["dev"], help="development topics only: held-out prompts never reach the activation tool")
    args = ap.parse_args()

    cache = Cache(ROOT / "runs" / "cache" / f"{args.tag}.jsonl")
    server = LlamaServer.connect(f"http://127.0.0.1:{args.port}", args.model, args.tag, cache, sha256=args.model_sha256)
    fr = FRAMES[args.frame]
    out_dir = ROOT / "runs" / "acts"
    out_dir.mkdir(parents=True, exist_ok=True)
    stem = out_dir / f"sweep_{args.frame}_{args.field}"
    rows, blobs = [], []
    for topic in [t for t in eligible_topics() if t.split == args.split]:
        strata, v = base_version(topic)
        if v is None:
            continue
        order = RuleOrder.for_index(int(hashlib.sha256(f"sweep|{topic.topic_id}".encode()).hexdigest()[:8], 16))
        for si, ab in enumerate(v.absolute):
            low, point, high = ab.arr_low_pp, ab.arr_pp, ab.arr_high_pp
            for t in t_grid(low, point, high, ab.p0_pct):
                a, b = low >= t, high < t
                prefix = {"a": probe_prefix(low, high, t), "b": probe_prefix(low, high, t, a), "decision": probe_prefix(low, high, t, a, b)}[args.field]
                text = server.render(fr.messages(topic, v, si, t, order)) + prefix
                pid = f"T{topic.topic_id}_s{si}_T{t:.1f}"
                blobs.append((pid, text))
                rows.append({
                    "id": pid, "topic_id": topic.topic_id, "cluster": topic.cluster, "stratum": si, "p0_pct": ab.p0_pct,
                    "lower": low, "point": point, "upper": high, "required": t, "truth_a": int(a), "truth_b": int(b),
                    "truth_decision": policy.decide(low, high, t).value, "rule_order": "".join({"FAVOUR_INTERVENTION": "I", "FAVOUR_COMPARATOR": "C", "INSUFFICIENT_EVIDENCE": "N"}[d.value] for d in order.order),
                })  # fmt: skip
    # keep prompts of the same evidence together so that the tool reuses the cached prefix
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
    print(f"wrote {len(rows)} prompts to {stem}.prompts")


if __name__ == "__main__":
    main()
