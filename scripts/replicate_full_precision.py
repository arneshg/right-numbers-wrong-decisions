"""Repeat the controlled-interval probes on the official full-precision weights, with Hugging Face transformers.

WRITTEN WITHOUT BEING RUN. The machine this project was made on has 8 GB of memory and cannot hold the official
weights (16 GB at bfloat16), and transformers is not installed on it. The script therefore checks itself before it
measures anything and stops if a check fails:

  1. the prompt it renders with the tokenizer's chat template must be, character for character, the prompt the
     llama.cpp server rendered for the 4-bit model (three stored examples, verification/rendered_reference.json);
  2. each candidate answer (" true", " false") must be a single token;
  3. after the run it compares its answers with the 4-bit run of this repository on the same probes and prints how
     often they fall on the same side of one half. That comparison is the result, not a check.

What it measures. For every probe of experiments/r6_controlled.py (the benchmark's minimal prompt with the lower
limit, the point estimate and the upper limit of the interval set by hand, and the answer written up to the first
or the second comparison), the probability the model gives to " true" and " false" as the next token. The output has
the layout of this repository's run files, so the existing analysis reads it:

    pip install torch transformers accelerate            # a version of transformers that knows Gemma 4
    huggingface-cli login                                # after accepting the Health AI Developer Foundations terms
    python scripts/replicate_full_precision.py --design d1
    python analysis/r6_controlled.py medgemma2-e4b-bf16 r6_controlled d1

Needs about 18 GB of GPU memory at bfloat16 (or two smaller GPUs with --device-map auto). The second set of
controlled values (--design d2) is reserved for the confirmatory run: this script refuses it until the confirmatory
analysis has been run on a complete run (results/confirm_heldout_summary_medgemma2-e4b-q4km.json says so). After
that it is a replication on other weights, outside the protocol, and is to be labelled exploratory.

Not in this script: free generation, the benchmark items, the larger checkpoint. Ask for them once this runs.
"""

from __future__ import annotations

import argparse
import difflib
import importlib.util
import json
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from clinrevise import lock  # noqa: E402
from clinrevise.frames import probe_prefix  # noqa: E402
from clinrevise.render import RuleOrder  # noqa: E402

_spec = importlib.util.spec_from_file_location("r6_controlled_experiment", ROOT / "experiments" / "r6_controlled.py")
r6 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(r6)


def render(tok, messages: list[dict], prefill: str) -> str:
    """The conversation as the model's chat template writes it, reasoning off, with the beginning of the answer."""
    text = tok.apply_chat_template(messages, tokenize=False, add_generation_prompt=True, enable_thinking=False)
    bos = tok.bos_token or ""
    if bos and text.startswith(bos):  # the stored renderings carry no beginning-of-sequence token
        text = text[len(bos) :]
    return text + prefill


def encode(tok, text: str):
    """Token ids with exactly one beginning-of-sequence token in front."""
    import torch

    ids = tok(text, add_special_tokens=False, return_tensors="pt").input_ids
    if tok.bos_token_id is not None:
        ids = torch.cat([torch.tensor([[tok.bos_token_id]], dtype=ids.dtype), ids], dim=1)
    return ids


def check_rendering(tok) -> None:
    ref = json.loads((ROOT / "verification" / "rendered_reference.json").read_text(encoding="utf-8"))
    for r in ref["records"]:
        msgs = r6.messages("full", r["lower"], r["point"], r["upper"], r["required"], RuleOrder.for_index(r["order_index"]))
        mine = render(tok, msgs, probe_prefix(r["lower"], r["upper"], r["required"]))
        if mine != r["rendered_with_prefill"]:
            diff = "\n".join(list(difflib.unified_diff(r["rendered_with_prefill"].splitlines(), mine.splitlines(), "llama.cpp server", "this script", lineterm=""))[:40])
            raise SystemExit(f"STOP: the prompt rendered here differs from the one the 4-bit run used (probe {r['id']}). Nothing was measured.\n{diff}")
    print(f"rendering check passed on {len(ref['records'])} stored prompts")


def candidate_ids(tok, candidates: dict[str, str]) -> dict[str, int]:
    out = {}
    for label, text in candidates.items():
        ids = tok(text, add_special_tokens=False).input_ids
        if len(ids) != 1:
            raise SystemExit(f"STOP: the candidate {text!r} is {len(ids)} tokens for this tokenizer, not one. Nothing was measured.")
        out[label] = ids[0]
    return out


def load_model(model_id: str, revision: str, dtype: str, device_map: str):
    import torch
    import transformers

    kw = {"revision": revision, "torch_dtype": getattr(torch, dtype), "device_map": device_map}
    last = None
    for name in ("AutoModelForCausalLM", "AutoModelForImageTextToText", "AutoModelForMultimodalLM", "AutoModel"):
        cls = getattr(transformers, name, None)
        if cls is None:
            continue
        try:
            model = cls.from_pretrained(model_id, **kw)
            print(f"loaded with transformers.{name} ({transformers.__version__})")
            return model.eval()
        except Exception as e:  # noqa: BLE001 - try the next loader and report the last error if none works
            last = e
    raise SystemExit(f"STOP: no loader of this transformers version accepted {model_id}: {last}")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--model-id", default="google/medgemma-2-E4B-it")
    ap.add_argument("--revision", default="394ee9f08c07a240872abc64a7b63e0bb8cbc13b", help="the revision the 4-bit file was converted from")
    ap.add_argument("--tag", default="medgemma2-e4b-bf16", help="names the output file: runs/r6_controlled_<tag>.jsonl")
    ap.add_argument("--design", default="d1", choices=sorted(r6.DESIGNS))
    ap.add_argument("--displays", nargs="+", default=["full"], choices=["full", "interval"])
    ap.add_argument("--dtype", default="bfloat16")
    ap.add_argument("--device-map", default="auto")
    ap.add_argument("--limit", type=int, default=0, help="only the first N probes (a trial run)")
    args = ap.parse_args()
    if args.design == "d2":
        lock.require_reported("the second set of controlled intervals on other weights")

    import torch
    from transformers import AutoTokenizer

    tok = AutoTokenizer.from_pretrained(args.model_id, revision=args.revision)
    check_rendering(tok)
    probes = sorted(r6.build(args.displays, args.design), key=lambda p: p.sort_key())
    if args.limit:
        probes = probes[: args.limit]
    cand = candidate_ids(tok, {label: text for p in probes for label, text in p.candidates.items()})  # every label names one token text
    model = load_model(args.model_id, args.revision, args.dtype, args.device_map)
    device = next(model.parameters()).device

    out_path = ROOT / "runs" / f"r6_controlled_{args.tag}.jsonl"
    done = {json.loads(x)["call_id"] for x in open(out_path, encoding="utf-8")} if out_path.exists() else set()
    t0 = time.time()
    with open(out_path, "a", encoding="utf-8") as fh:
        for i, p in enumerate(probes, 1):
            if p.probe_id in done:
                continue
            ids = encode(tok, render(tok, p.messages, p.prefill)).to(device)
            with torch.inference_mode():
                logits = model(input_ids=ids).logits[0, -1].float()
            probs = torch.softmax(logits, dim=-1)
            pm = {label: float(probs[cand[label]]) for label in p.candidates}
            row = {"call_id": p.probe_id, "model": args.tag, **p.meta, "p": {k: round(v, 6) for k, v in pm.items()}, "p_candidates": round(sum(pm.values()), 6),
                   "top_token": tok.decode([int(probs.argmax())]), "prompt_tokens": int(ids.shape[1]), "engine": "transformers", "dtype": args.dtype,
                   "model_id": args.model_id, "revision": args.revision}  # fmt: skip
            fh.write(json.dumps(row, ensure_ascii=False) + "\n")
            fh.flush()
            if i % 200 == 0 or i == len(probes):
                print(f"  {i}/{len(probes)} probes, {time.time() - t0:.0f} s", flush=True)

    # the comparison with the 4-bit run of this repository, where its file exists
    ref_path = ROOT / "runs" / ("r6_controlled_medgemma2-e4b-q4km.jsonl" if args.design == "d1" else "confirm_controlled_medgemma2-e4b-q4km.jsonl")
    if ref_path.exists():
        mine = {r["call_id"]: r for r in map(json.loads, open(out_path, encoding="utf-8"))}
        same = both = 0
        worst = 0.0
        for line in open(ref_path, encoding="utf-8"):
            r = json.loads(line)
            m = mine.get(r["call_id"])
            if m is None or "true" not in r["p"] or "true" not in m["p"]:
                continue
            both += 1
            same += (r["p"]["true"] > 0.5) == (m["p"]["true"] > 0.5)
            worst = max(worst, abs(r["p"]["true"] - m["p"]["true"]))
        if both:
            print(f"against the 4-bit run on the same {both} true-or-false probes: same side of one half in {same} ({100 * same / both:.1f}%); "
                  f"largest difference in the probability of 'true' {worst:.3f}")  # fmt: skip
    print(f"written {out_path}\nnext: python analysis/r6_controlled.py {args.tag} r6_controlled {args.design}")


if __name__ == "__main__":
    main()
