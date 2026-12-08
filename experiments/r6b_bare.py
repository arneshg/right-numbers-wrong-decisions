"""R6b: can the model order two decimals in one token when nothing else is in the prompt? (no clinical content)

R6's `bare` control for the first comparison did not work: asked "lower = 4.0, required = 0.5 ...
lower_meets_required: true if lower is at or above required", the model answered "false" to every pair, true or
not. The same control for the second comparison was perfect. This run asks whether that was the wording of the
control or a real limit of a one-token comparison.

Variants (each prompt holds two numbers and one field to fill in):

    xy          x, y              x_at_or_above_y: true if x is at or above y, otherwise false
    xy_ge       x, y              x_ge_y: true if x >= y, otherwise false
    lower_ge    lower, required   lower_meets_required: true if lower >= required, otherwise false
    lower_orig  lower, required   lower_meets_required: true if lower is at or above required, otherwise false  (R6)
    xy_below    x, y              x_below_y: true if x is below y, otherwise false

Pairs: every (lower limit, requirement) pair of R6 and the same pair with the two numbers exchanged, so that "true"
and "false" are both frequent; for `xy_below` every (upper limit, requirement) pair of R6 and its exchange.

Written before the run. If with neutral names (`xy`, `xy_ge`) the model is right on at least 95% of the true pairs
and at least 95% of the false pairs, a one-token ordering of two decimals is within its ability, and R6's always
"false" came from that control's wording (`lower_ge` against `lower_orig` then says whether the name or the phrase
is responsible). If not, a one-token comparison of two decimals is unreliable for this model even out of context,
and this control cannot separate the in-context failure of the first comparison from that weakness; the evidence
that the rule is within the model's ability then rests on reasoning mode (R3) and on the written comparison (R4).

Usage:  python experiments/r6b_bare.py
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

import importlib.util  # noqa: E402

from clinrevise.llm import Cache, LlamaServer  # noqa: E402
from clinrevise.runner import Probe, run_probes  # noqa: E402

_spec = importlib.util.spec_from_file_location("r6_controlled_experiment", ROOT / "experiments" / "r6_controlled.py")
_r6 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_r6)

BOOL = {"true": " true", "false": " false"}
VARIANTS = {
    # name: (first name, second name, field, definition, relation)
    "xy": ("x", "y", "x_at_or_above_y", "true if x is at or above y, otherwise false", "ge"),
    "xy_ge": ("x", "y", "x_ge_y", "true if x >= y, otherwise false", "ge"),
    "lower_ge": ("lower", "required", "lower_meets_required", "true if lower >= required, otherwise false", "ge"),
    "lower_orig": ("lower", "required", "lower_meets_required", "true if lower is at or above required, otherwise false", "ge"),
    "xy_below": ("x", "y", "x_below_y", "true if x is below y, otherwise false", "lt"),
}


def pairs(which: str) -> list[tuple[float, float]]:
    """(first number, second number): R6's pairs and their exchanges, without repeats or ties."""
    idx = 0 if which == "ge" else 2
    base = {(iv[idx], t) for ivs in _r6.SERIES.values() for iv in ivs for t in _r6.T_GRID}
    both = base | {(b, a) for a, b in base}
    return sorted(p for p in both if p[0] != p[1])


def build() -> list[Probe]:
    probes = []
    for name, (n1, n2, field, definition, rel) in VARIANTS.items():
        for x, y in pairs(rel):
            truth = (x >= y) if rel == "ge" else (x < y)
            user = f"{n1} = {x:.1f}\n{n2} = {y:.1f}\n\nRespond with a JSON object with one field:\n{field}: {definition}"
            probes.append(
                Probe(
                    f"bare2|{name}|{x:.1f}|{y:.1f}", [{"role": "user", "content": user}], f'{{"{field}":', BOOL,
                    {"variant": name, "first": x, "second": y, "relation": rel, "truth": truth, "exchanged": (x, y) not in _base(rel)},
                )  # fmt: skip
            )
    return probes


def _base(rel: str) -> set[tuple[float, float]]:
    idx = 0 if rel == "ge" else 2
    return {(iv[idx], t) for ivs in _r6.SERIES.values() for iv in ivs for t in _r6.T_GRID}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", type=int, default=8089)
    ap.add_argument("--model", default=str(ROOT.parent / "models" / "medgemma-2-E4B-it-Q4_K_M.gguf"))
    ap.add_argument("--model-sha256", default="dd1faa93f7ad4c163101340870d38a33d16d1006701290d96fc515fe5341da6f")
    ap.add_argument("--tag", default="medgemma2-e4b-q4km")
    ap.add_argument("--name", default="r6b_bare")
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    probes = build()
    by: dict = {}
    for p in probes:
        k = (p.meta["variant"], p.meta["truth"])
        by[k] = by.get(k, 0) + 1
    print(f"probes {len(probes)}: " + ", ".join(f"{v} {'true' if t else 'false'} {n}" for (v, t), n in sorted(by.items())), flush=True)
    if args.dry_run:
        for p in (probes[0], probes[-1]):
            print("\n-----", p.probe_id, "\n" + p.messages[0]["content"] + "\n[response so far]\n" + p.prefill)
        return
    cache = Cache(ROOT / "runs" / "cache" / f"{args.tag}.jsonl")
    server = LlamaServer.connect(f"http://127.0.0.1:{args.port}", args.model, args.tag, cache, sha256=args.model_sha256)
    print("model:", json.dumps(server.identity.__dict__), flush=True)
    res = run_probes(server, probes, ROOT / "runs" / f"{args.name}_{args.tag}.jsonl")
    # the table this run was designed for
    rows: dict = {}
    for r in res.values():
        says = r["p"]["true"] > 0.5
        k = (r["variant"], "true" if r["truth"] else "false")
        a = rows.setdefault(k, [0, 0])
        a[0] += int(says == r["truth"])
        a[1] += 1
    print("\ncorrect / n, by variant and truth of the comparison")
    for name in VARIANTS:
        print(f"   {name:11s} true pairs {rows[name, 'true'][0]}/{rows[name, 'true'][1]}   false pairs {rows[name, 'false'][0]}/{rows[name, 'false'][1]}")
    print("done", flush=True)


if __name__ == "__main__":
    main()
