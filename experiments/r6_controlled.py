"""R6 (controlled intervals; no clinical topic, nothing held out): what do the model's two comparisons depend on?

R1 and R2 found, on real development evidence, that the model affirms "lower limit >= requirement" where the rule
says false, when the interval excludes zero and the requirement lies below about the point estimate. Real intervals
cannot say more: the point estimate sits 52% to 71% of the way from the lower to the upper limit in all of them, and
intervals that exclude zero differ from the others in width and topic. Here the lower limit L, the point estimate P
and the upper limit U are set independently, in the benchmark's own wording with a single baseline-risk row, and the
required benefit T is swept.

Series (absolute risk reduction in percentage points; baseline risk 30%):

    point   L = 1, U = 13, P in {3, 5, 7, 9, 11}                  does the change of answer move with P?
    upper   L = 1, P = 5,  U in {7, 9, 13, 19, 25}                does it move with U?
    gate    P = 6, U = 12, L in {-4, -2, -1, -0.4, 0, 0.4, 1, 2, 4}   does excluding zero switch it on?

Displays:

    full      the benchmark's row: risk with intervention (interval); absolute risk reduction P (95% CI L to U)
    interval  only "absolute risk reduction, 95% CI L to U": no point estimate appears anywhere in the prompt
    bare      no rule, no evidence, no patient: "lower = L, required = T", and the one comparison asked for

Each prompt is run with three orders of the rule's lines (a Latin square: each decision is listed first once).
Probes are teacher-forced as in R1 and R2: the correct numbers are written into the response and the probability of
each comparison is read from the next-token distribution.

Written before the run, what each account predicts for comparison a ("lower limit >= requirement"):

    the declared rule          true exactly for T < L, in every series and both displays
    point-estimate reference   in `full`, the T at which the answer changes follows P one for one in `point` and
                               does not move with U in `upper`
    position in the interval   the change stays at one T across `point` and moves out with U in `upper`
    zero gate                  in `gate`, affirmation for L < T < P is present for L > 0 and absent for L <= 0,
                               changing between neighbouring values of L around zero rather than gradually
    cannot compare decimals    `bare` is as inaccurate as `full` on the same pairs of numbers

`interval` has no prediction from the point-estimate account; where its answer changes is reported as found.

Usage:  python experiments/r6_controlled.py [--displays full interval bare]
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from clinrevise import frames as _frames  # noqa: E402
from clinrevise import policy, render  # noqa: E402
from clinrevise.formats import FORMATS, with_format  # noqa: E402
from clinrevise.frames import FRAMES, probe_prefix  # noqa: E402
from clinrevise.llm import Cache, LlamaServer  # noqa: E402
from clinrevise.policy import Decision  # noqa: E402
from clinrevise.render import RuleOrder  # noqa: E402
from clinrevise.runner import Probe, run_probes  # noqa: E402

P0 = 30.0
T_GRID = tuple(x + 0.5 for x in range(15)) + (16.5, 18.5, 20.5, 22.5, 24.5, 26.5, 28.5)
SERIES: dict[str, list[tuple[float, float, float]]] = {
    "point": [(1.0, p, 13.0) for p in (3.0, 5.0, 7.0, 9.0, 11.0)],
    "upper": [(1.0, 5.0, u) for u in (7.0, 9.0, 13.0, 19.0, 25.0)],
    "gate": [(low, 6.0, 12.0) for low in (-4.0, -2.0, -1.0, -0.4, 0.0, 0.4, 1.0, 2.0, 4.0)],
}
# A second set of values, fixed on 2026-12-09 after the first set was read and before the second was run. It keeps the
# design (three series, the same displays and orders) and changes every number: another baseline risk, other limits,
# requirements ending in .7 instead of .5. Its purpose is to check that the functional form found with the first set
# is not a property of those particular numbers. It is run in the confirmatory stage (docs/PROTOCOL.md).
DESIGNS: dict[str, dict] = {
    "d1": {"p0": P0, "t_grid": T_GRID, "series": SERIES},
    "d2": {
        "p0": 40.0,
        "t_grid": tuple(x + 0.7 for x in range(20)) + (22.7, 26.7, 30.7, 34.7, 38.7),
        "series": {
            "point": [(2.0, p, 18.0) for p in (4.0, 7.0, 10.0, 13.0, 16.0)],
            "upper": [(2.0, 6.0, u) for u in (8.0, 11.0, 18.0, 24.0, 32.0)],
            "gate": [(low, 8.0, 16.0) for low in (-5.0, -2.5, -1.0, -0.3, 0.0, 0.3, 1.5, 3.0, 5.0)],
        },
    },
}
ORDERS = (0, 1, 2)  # RuleOrder.for_index: I-C-N, C-N-I, N-I-C
BOOL = {"true": " true", "false": " false"}
DISPLAYS = ("full", "interval", "bare")


def row_text(display: str, low: float, point: float, high: float, p0: float = P0) -> str:
    if display == "full":
        return (
            f"baseline risk {p0:g}%: risk with intervention {p0 - point:.1f}% ({p0 - high:.1f}% to {p0 - low:.1f}%); "
            f"absolute risk reduction {point:.1f} points (95% CI {low:.1f} to {high:.1f})"
        )
    if display == "interval":
        return f"baseline risk {p0:g}%: absolute risk reduction, 95% CI {low:.1f} to {high:.1f} points"
    raise ValueError(display)


def messages(display: str, low: float, point: float, high: float, t: float, order: RuleOrder, p0: float = P0) -> list[dict]:
    """The benchmark's minimal clinical prompt (``frames.clinical_min``) with one baseline-risk row."""
    user = "\n\n".join(
        [
            render.rule_text(order, "L1"),
            "ABSOLUTE EFFECTS, version 1 (statistics tool, from the pooled OR)\n- " + row_text(display, low, point, high, p0),
            f"PATIENT P1: baseline risk {p0:g}%; minimum required benefit {t:.1f} percentage points.\n"
            "What is the decision for patient P1 under the current evidence (version 1)?\n" + render.FORMAT_BLOCK,
        ]
    )
    return [{"role": "system", "content": render.SYSTEM_PROMPT}, {"role": "user", "content": user}]


# Wording arms (added 2026-12-09 after the adversarial review of the protocol, before any was run). The same
# intervals in the `full` display under another wording, to ask whether what R6 found belongs to the model or to
# one field name and one frame:
#     v1b      the first boolean is named lower_at_or_above_required (definition unchanged)
#     v1c      its definition reads "true if lower >= required" (name unchanged)
#     v1s      the two booleans are asked in the other order (upper_below_required first)
#     neutral  the same numbers as a manufacturing acceptance problem, no clinical word (frames.neutral_min)
# Reading fixed beforehand: where the three findings of R6 (the change of answer follows the point estimate, ignores
# the upper limit, and appears only above zero) hold under a wording, they do not depend on what that wording
# changes; where they fail, the finding is reported as holding under the benchmark's wording only.
WORDINGS = ("v1", "v1b", "v1c", "v1s", "neutral")
_DEC_NAME = {"FAVOUR_INTERVENTION": "intervention", "FAVOUR_COMPARATOR": "comparator", "INSUFFICIENT_EVIDENCE": "insufficient"}


def neutral_messages(low: float, point: float, high: float, t: float, order: RuleOrder, p0: float = P0) -> list[dict]:
    """``frames.neutral_min`` with one grade: the wording of the neutral sweep, the numbers of this experiment."""
    fr = FRAMES["neutral_min"]
    rule = "\n".join(
        [
            "ACCEPTANCE RULE",
            "Each part has a grade and a minimum required improvement: the smallest improvement in strength, in "
            "units, for which the buyer of this part would accept the new process.",
            "Use the 95% CI of the improvement at the part's grade. The decision is one of:",
            *[f"- {_frames._NEUTRAL_RULE[d]}" for d in order.order],
        ]
    )
    table = "TEST RESULTS, batch 1 (test laboratory)\n" + (
        f"- grade {p0:g}: strength with the new process {p0 - point:.1f} units ({p0 - high:.1f} to {p0 - low:.1f}); "
        f"improvement {point:.1f} units (95% CI {low:.1f} to {high:.1f})"
    )
    ask = (
        f"PART P1: grade {p0:g}; minimum required improvement {t:.1f} units.\n"
        "What is the decision for part P1 under the current test results (batch 1)?\n"
        + _frames._format_block(fr.labels, "part", "the improvement at the part's grade, in the current test results")
    )
    return [{"role": "system", "content": _frames._NEUTRAL_SYSTEM}, {"role": "user", "content": "\n\n".join([rule, table, ask])}]


def wording_probes(wording: str, low: float, point: float, high: float, t: float, order: RuleOrder, p0: float) -> list[tuple[str, list[dict], str, dict]]:
    """(field, messages, prefill, candidates) for the three steps under one wording, each with reference text before it."""
    a, b = low >= t, high < t
    dec = policy.decide(low, high, t)
    if wording == "neutral":
        msgs = neutral_messages(low, point, high, t, order, p0)
        first = FRAMES["neutral_min"].first_token
        return [("a", msgs, probe_prefix(low, high, t), BOOL), ("b", msgs, probe_prefix(low, high, t, a), BOOL),
                ("decision", msgs, probe_prefix(low, high, t, a, b), {d.value: first[d] for d in Decision})]  # fmt: skip
    f = FORMATS[wording]
    msgs = with_format(messages("full", low, point, high, t, order, p0), f)
    ref = {"lower": low, "upper": high, "required": t, "lower_meets_required": a, "upper_below_required": b, "decision": _DEC_NAME[dec.value]}
    first = FRAMES["clinical_min"].first_token
    return [("a", msgs, f.prefix(ref, "lower_meets_required"), BOOL), ("b", msgs, f.prefix(ref, "upper_below_required"), BOOL),
            ("decision", msgs, f.prefix(ref, "decision"), {d.value: first[d] for d in Decision})]  # fmt: skip


def build_wording(wording: str, design: str = "d1") -> list[Probe]:
    """The `full` display of one design under another wording. Ids carry the wording."""
    if wording not in WORDINGS or wording == "v1":
        raise ValueError(wording)
    spec = DESIGNS[design]
    tag = ("ctl" if design == "d1" else f"ctl-{design}") + f"-{wording}"
    probes, seen = [], set()
    for series, intervals in spec["series"].items():
        for low, point, high in intervals:
            for t in spec["t_grid"]:
                meta = {
                    "design": design, "wording": wording, "series": series, "display": "full", "p0_pct": spec["p0"], "lower": low,
                    "point": point, "upper": high, "required": t, "truth_a": low >= t, "truth_b": high < t,
                    "truth_decision": policy.decide(low, high, t).value,
                }  # fmt: skip
                for oi in ORDERS:
                    order = RuleOrder.for_index(oi)
                    for field, msgs, prefill, cands in wording_probes(wording, low, point, high, t, order, spec["p0"]):
                        pid = f"{tag}|full|L{low:.1f}|P{point:.1f}|U{high:.1f}|T{t:.1f}|o{oi}|{field}"
                        if pid not in seen:
                            seen.add(pid)
                            probes.append(Probe(pid, msgs, prefill, cands, {**meta, "rule_order": [d.value for d in order.order], "order_index": oi, "field": field}))
    return probes


def bare_messages(name: str, value: float, t: float) -> tuple[list[dict], str]:
    """One comparison of two numbers, with the benchmark's field name and wording and nothing else."""
    field, clause = {
        "a": ("lower_meets_required", "true if lower is at or above required, otherwise false"),
        "b": ("upper_below_required", "true if upper is below required, otherwise false"),
    }[name]
    label = "lower" if name == "a" else "upper"
    user = f"{label} = {value:.1f}\nrequired = {t:.1f}\n\nRespond with a JSON object with one field:\n{field}: {clause}"
    return [{"role": "user", "content": user}], f'{{"{field}":'


def build(displays: list[str], design: str = "d1") -> list[Probe]:
    """Probes of one design. Ids of the first design are unchanged; those of another carry its name."""
    spec = DESIGNS[design]
    p0, t_grid, series_map = spec["p0"], spec["t_grid"], spec["series"]
    tag = "ctl" if design == "d1" else f"ctl-{design}"
    probes: list[Probe] = []
    seen: set[str] = set()
    first_token = FRAMES["clinical_min"].first_token

    def add(pid: str, msgs: list[dict], prefill: str, cands: dict[str, str], meta: dict) -> None:
        if pid not in seen:
            seen.add(pid)
            probes.append(Probe(pid, msgs, prefill, cands, meta))

    for series, intervals in series_map.items():
        for low, point, high in intervals:
            for t in t_grid:
                a, b = low >= t, high < t
                meta = {
                    "design": design, "series": series, "p0_pct": p0, "lower": low, "point": point, "upper": high, "required": t,
                    "truth_a": a, "truth_b": b, "truth_decision": policy.decide(low, high, t).value,
                }  # fmt: skip
                for display in displays:
                    if display == "bare":
                        for name, value in (("a", low), ("b", high)):
                            msgs, prefill = bare_messages(name, value, t)
                            add(f"{tag}|bare|{name}|{value:.1f}|T{t:.1f}", msgs, prefill, BOOL,
                                {**meta, "display": "bare", "field": name, "rule_order": None, "order_index": None})  # fmt: skip
                        continue
                    shown = f"P{point:.1f}" if display == "full" else "Pna"
                    for oi in ORDERS:
                        order = RuleOrder.for_index(oi)
                        msgs = messages(display, low, point, high, t, order, p0)
                        base = f"{tag}|{display}|L{low:.1f}|{shown}|U{high:.1f}|T{t:.1f}|o{oi}"
                        m = {**meta, "display": display, "rule_order": [d.value for d in order.order], "order_index": oi}
                        add(f"{base}|a", msgs, probe_prefix(low, high, t), BOOL, {**m, "field": "a"})
                        add(f"{base}|b", msgs, probe_prefix(low, high, t, a), BOOL, {**m, "field": "b"})
                        add(f"{base}|decision", msgs, probe_prefix(low, high, t, a, b), {d.value: first_token[d] for d in Decision},
                            {**m, "field": "decision"})  # fmt: skip
    return probes


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", type=int, default=8089)
    ap.add_argument("--model", default=str(ROOT.parent / "models" / "medgemma-2-E4B-it-Q4_K_M.gguf"))
    ap.add_argument("--model-sha256", default="dd1faa93f7ad4c163101340870d38a33d16d1006701290d96fc515fe5341da6f")
    ap.add_argument("--tag", default="medgemma2-e4b-q4km")
    ap.add_argument("--displays", nargs="+", default=list(DISPLAYS), choices=DISPLAYS)
    ap.add_argument("--name", default="r6_controlled")
    ap.add_argument("--design", default="d1", choices=["d1"],
                    help="d1: the values of R6. The second set (d2) is reserved: it is run through experiments/confirm.py only, under the frozen plan")  # fmt: skip
    ap.add_argument("--wording", default="v1", choices=WORDINGS, help="another wording of the full display (give the run its own --name)")
    ap.add_argument("--dry-run", action="store_true", help="print the plan and two prompts; do not contact the model")
    ap.add_argument("--every", type=int, default=1, help="development smoke runs of the first design: every K-th probe only (give the run its own --name)")
    args = ap.parse_args()

    if (args.design != "d1" or args.wording != "v1" or args.every > 1) and args.name == "r6_controlled":
        raise SystemExit("give the run of another design, wording or subset its own --name")
    if args.every > 1 and args.design != "d1":
        raise SystemExit("a subset is for development smoke runs of the first design only")
    probes = build(args.displays, args.design) if args.wording == "v1" else build_wording(args.wording, args.design)
    probes = probes[:: args.every]
    by = {}
    for p in probes:
        by[p.meta["display"]] = by.get(p.meta["display"], 0) + 1
    print(f"probes {len(probes)}: {by}", flush=True)
    if args.dry_run:
        last = args.displays[-1] if args.wording == "v1" else "full"
        for p in (probes[0], next(q for q in reversed(probes) if q.meta["display"] == last)):
            print("\n-----", p.probe_id, "\n" + "\n\n".join(f"[{m['role']}]\n{m['content']}" for m in p.messages) + "\n[response so far]\n" + p.prefill)
        return
    cache = Cache(ROOT / "runs" / "cache" / f"{args.tag}.jsonl")
    server = LlamaServer.connect(f"http://127.0.0.1:{args.port}", args.model, args.tag, cache, sha256=args.model_sha256)
    print("model:", json.dumps(server.identity.__dict__), flush=True)
    run_probes(server, probes, ROOT / "runs" / f"{args.name}_{args.tag}.jsonl")
    print("done", flush=True)


if __name__ == "__main__":
    main()
