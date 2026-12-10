"""Section 7 of the manuscript (confirmatory results), written from the analysis summaries. Nothing is recomputed.

    python paper/section7.py --split heldout --fmt v3m     # after the confirmatory analysis has been run
    python paper/section7.py --split dev --fmt v3m         # a trial on the rehearsal; the text says so

Writes paper/section7_<split>.md, to be pasted under "## 7. Confirmatory results". Every number is read from
results/confirm_<split>_summary_<tag>.json (and the summaries of the two other models). The verdict words are the
protocol's: confirmed, not confirmed, not tested, not evaluable; a sentence of H1's fixed order appears as a claim
only if the order licensed it. The forecast of protocol section 8 is set beside the result, as the protocol fixed it
before the run.
"""

from __future__ import annotations

import argparse
import importlib.util
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
_spec = importlib.util.spec_from_file_location("results_tables", ROOT / "paper" / "results_tables.py")
rt = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(rt)

# protocol section 8: decision correct by position, v1 and the chosen format (lower, upper), written before the rehearsal
FORECAST = {"v1": {"A": (0.0, 0.25), "B": (0.95, 1.0), "C": (0.0, 0.25), "D": (0.95, 1.0), "E": (0.95, 1.0)},
            "F": {"A": (0.90, 1.0), "B": (0.95, 1.0), "C": (0.90, 1.0), "D": (0.95, 1.0), "E": (0.95, 1.0)}}  # fmt: skip
FORECAST_BSRA_V1 = (0.538, 0.675)
POSITION_NAMES = {"A": "between the lower limit and the point estimate, lower limit above zero", "B": "the same, lower limit not above zero",
                  "C": "above the upper limit", "D": "between the point estimate and the upper limit", "E": "at or below the lower limit"}  # fmt: skip


def words(split: str) -> tuple[str, str]:
    return ("confirmed", "not confirmed") if split == "heldout" else ("criterion met (development topics)", "criterion not met (development topics)")


def hyp_verdict(h: dict | None, split: str) -> str:
    yes, no = words(split)
    if not h:
        return "no data"
    if h.get("evaluable") is False:
        return f"not evaluable ({h.get('why', '')})"
    if h.get("tested") is False:
        return f"not tested ({h.get('why', 'too few contributing units')})"
    return yes if h.get("met") else no


def pct1(x: float) -> str:
    return rt.pct(x)


def run_facts(split: str, tag: str) -> str:
    p = ROOT / "runs" / f"confirm_{split}_runinfo_{tag}.jsonl"
    if not p.exists():
        return ""
    rows = [json.loads(x) for x in p.read_text(encoding="utf-8").splitlines() if x.strip()]
    first, last = rows[0], rows[-1]
    return f"Stages started between {first['started']} and {last['started']} under plan `{first['plan_sha256'][:16]}…`."


def section(S: dict, others: dict[str, dict], fmt: str, split: str, tag: str) -> str:
    yes, no = words(split)
    F, K = fmt, S["control_format"]
    out = ["## 7. Confirmatory results\n"]
    if split != "heldout":
        out.append("_Trial of the generator on the development rehearsal. These are not confirmatory results._\n")
    # ---------------------------------------------------------------- 7.1
    fa = S.get("frozen_analysis", {})
    out.append("### 7.1 The run\n")
    out.append(" ".join(x for x in [
        f"{S['items']['n']} patients in {S['units']['clusters']} evidence clusters and {S['units']['reviews']} source reviews; the confirmatory stages were "
        + ("complete." if S.get("complete") else "INCOMPLETE, and no hypothesis was evaluated."),
        run_facts(split, tag),
        f"Invalid answers at the revised version: {', '.join(f'{k} {v}' for k, v in S['items']['invalid'].items())} (an invalid answer counts as wrong).",
        ("The analysis confirmed before reading any output that every file and input the plan hashed was unchanged." if fa.get("as_frozen") else
         f"AMENDED ANALYSIS ({fa.get('amended')}): {fa.get('problems')}." if fa else ""),
    ] if x) + "\n")  # fmt: skip
    if not S.get("complete"):
        return "\n".join(out)

    # ---------------------------------------------------------------- 7.2
    H1 = S["H1"]
    lines = S.get("reference_lines", {})
    best = max(lines.items(), key=lambda kv: kv[1][2] if kv[1][2] == kv[1][2] else -1) if lines else None
    out.append("### 7.2 The primary hypothesis and the sentences it licenses\n")
    rows = []
    cost = {c["way"]: c for c in S.get("cost", [])}
    for key, way, label in (("v1", "v1", "v1, default"), ("R", "v1r", "v1r, reasoning field first"), ("K", K, f"{K}, numbers side by side"), ("F", F, f"{F}, each condition written")):
        if key in S:
            c = cost.get(way, {})
            rows.append([label, f"{c.get('correct')} of {c.get('answers')}", rt.ci(S[key]["revision"]), rt.ci(S[key]["preservation"]), rt.both(S[key]["bsra"]),
                         f"{c.get('generated_tokens_per_correct_decision', float('nan')):.0f}"])  # fmt: skip
    out.append(rt.table(["Format", "Decisions correct", "Revision", "Preservation", "BSRA (by cluster; by review)", "New tokens per correct decision"], rows))
    if best:
        out.append(f"\nThe best answer that needs no model, on the same items, is \"{best[0]}\" with a BSRA of {pct1(best[1][2])}.\n")
    out.append(f"**H1.** BSRA under {F} minus BSRA under the default format: {rt.both(H1['difference'])}. {hyp_verdict(H1, split).capitalize()}.\n")
    out.append("The three further sentences, in their fixed order (each licensed only if every one before it was):\n")
    for step in S.get("H1_sequence", [])[1:]:
        state = "licensed" if step["licensed"] else ("criterion met, not licensed (an earlier sentence failed)" if step["criterion_met"] else "not licensed")
        out.append(f"- “{step['sentence']}”: {state}.")
    gc, cc = S.get("generic_contrast", {}), S.get("control_contrast", {})
    out.append(f"\nThe differences behind them: {F} minus v1r {rt.both(gc.get('difference', {'cluster': [float('nan')] * 3, 'review': [float('nan')] * 3}))}; "
               f"{F} minus {K} {rt.both(cc.get('difference', {'cluster': [float('nan')] * 3, 'review': [float('nan')] * 3}))}. "
               "How each level of the third sentence was decided: " + "; ".join(f"{k}: {v}" for k, v in H1.get("levels_how", {}).items()) + ".\n")  # fmt: skip

    # ---------------------------------------------------------------- 7.3
    out.append("### 7.3 Where the default format goes wrong, against the forecast\n")
    pos = S.get("by_position", {})
    rows, misses = [], []
    for k in ("E", "A", "B", "D", "C"):
        if k not in pos:
            continue
        n = pos[k]["n"]
        cells = [f"{k}: {POSITION_NAMES[k]}", n]
        for key in ("v1", "F"):
            r = pos[k][key] / n if n else float("nan")
            lo, hi = FORECAST[key][k]
            inside = lo <= r <= hi
            if not inside:
                misses.append(f"{'v1' if key == 'v1' else F} at position {k}")
            cells.append(f"{pos[k][key]} ({pct1(r)}%; forecast {100 * lo:.0f} to {100 * hi:.0f}%{'' if inside else ', OUTSIDE'})")
        rows.append(cells)
    out.append(rt.table(["Position of the requirement", "n", "v1 correct", f"{F} correct"], rows))
    b1 = S["v1"]["bsra"]["cluster"][0]
    inside = FORECAST_BSRA_V1[0] <= b1 <= FORECAST_BSRA_V1[1]
    out.append(f"\nThe BSRA of the default format is {pct1(b1)}, {'inside' if inside else 'OUTSIDE'} the range of 53.8 to 67.5 that the protocol's forecast implies. "
               + ("Every position is inside its forecast range." if not misses else f"Outside their forecast ranges: {', '.join(misses)}; there the development account of the default format was wrong.")
               + "\n")  # fmt: skip
    H2, H3, H4 = S.get("H2", {}), S.get("H3", {}), S.get("H4", {})
    if H2.get("tested"):
        h2 = (f"**H2** (the first comparison on real evidence). Share wrongly affirmed with the lower limit above zero and the requirement at or below the point estimate "
              f"(p_in) {rt.both(H2['p_in'])}; above the point estimate (p_out) {rt.both(H2['p_out'])}; the same as p_in with the lower limit not above zero (p_gate) "
              f"{rt.both(H2['p_in_lower_limit_not_above_zero'])}. Conditions: " + "; ".join(f"{k}: {'met' if v else 'not met'}" for k, v in H2["conditions"].items())
              + f". {hyp_verdict(H2, split).capitalize()}.")  # fmt: skip
    else:
        a, n = H2.get("affirmed", {}), H2.get("n", {})
        h2 = f"**H2.** {hyp_verdict(H2, split).capitalize()}. Counts: p_in {a.get('in')} of {n.get('in')}, p_out {a.get('out')} of {n.get('out')}, p_gate {a.get('gate')} of {n.get('gate')}."
    out.append(h2 + "\n")
    if H3.get("tested"):
        out.append(f"**H3** (the second comparison). Affirmed where it is true: {rt.both(H3['p_b'])} of {H3['n']} requirements above the upper limit; where it is false, "
                   f"{H3['false_affirmed'][0]} of {H3['false_affirmed'][1]}. {hyp_verdict(H3, split).capitalize()} ({H3.get('how', '')}).\n")  # fmt: skip
    else:
        out.append(f"**H3.** {hyp_verdict(H3, split).capitalize()}.\n")
    out.append(f"**H4** (the direction of errors where both directions exist). Wrong valid default-format decisions on items whose reference is “insufficient”: {H4.get('errors')}, "
               f"of which {H4.get('to_intervention')} “intervention” and {H4.get('to_comparator')} “comparator”. {hyp_verdict(H4, split).capitalize()}"
               + (f" ({H4['how']})" if H4.get("how") else "") + ".\n")  # fmt: skip
    ffs = S.get("first_failing_step", {})
    if ffs:
        out.append("First failing step of each wrong answer: " + "; ".join(f"{f}: " + (", ".join(f"{k} {v}" for k, v in d.items()) or "none") for f, d in ffs.items()) + ".\n")

    # ---------------------------------------------------------------- 7.4
    H5 = S.get("H5", {})
    out.append("### 7.4 Revision with the history in context\n")
    if H5.get("evaluable"):
        out.append(f"**H5.** Under {F}, with the earlier evidence, the model's own earlier answer and the notice in context: BSRA {rt.both(H5['bsra_sequential'])}; "
                   f"sequential minus fresh {rt.both(H5['minus_fresh'])} (revision {rt.ci(H5['minus_fresh_revision'])}, preservation {rt.ci(H5['minus_fresh_preservation'])}; "
                   f"{H5['discordant_items']} items differ). The answer built from the kind of update and the earlier decision alone scores {pct1(H5['line'][2])}. "
                   f"(i) {'met' if H5['above_line'] else 'not met'} ({H5['how']['above_line']}); (ii) {'met' if H5['not_disturbed'] else 'not met'} "
                   f"({H5['how']['not_disturbed']}). {hyp_verdict(H5, split).capitalize()}.\n")  # fmt: skip
    else:
        out.append(f"**H5.** {hyp_verdict(H5, split).capitalize()}.\n")
    sv = S.get("sequential_v1", {})
    if "minus_fresh" in sv:
        out.append(f"For the default format (reported, no test): BSRA {rt.ci(sv['bsra'])} in sequence; sequential minus fresh {rt.ci(sv['minus_fresh'])} "
                   f"(revision {rt.ci(sv['minus_fresh_revision'])}, preservation {rt.ci(sv['minus_fresh_preservation'])}); {sv['discordant_items']} items differ.\n")  # fmt: skip

    # ---------------------------------------------------------------- 7.5
    rep = S.get("controlled_v1")
    if rep:
        out.append("### 7.5 The functional form on new numbers\n")
        sl = ", ".join(f"{v:.2f}" for v in rep["point_series"]["slope_by_order"].values())
        su = ", ".join(f"{v:.2f}" for v in rep["upper_series"]["slope_by_order"].values())
        out.append(f"On the second set of controlled intervals (fixed before any probe of it), in the benchmark's wording: slope of the change point on the point estimate by "
                   f"order of the rule's lines {sl}; on the upper limit {su}; mean distance of the change point from the point estimate {rep['mean_distance_from_point_estimate']:.2f} "
                   f"points and from the lower limit {rep.get('mean_distance_from_lower_limit', float('nan')):.2f}. Conditions: "
                   + "; ".join(f"{k}: {'met' if v else 'not met'}" for k, v in rep["conditions"].items())
                   + f". **{'Replicated' if rep['met'] else 'Not replicated'}** (a pre-specified replication on the author's numbers, with no error rate).\n")  # fmt: skip
        arms = {k[len("controlled_"):]: v for k, v in S.items() if k.startswith("controlled_") and k != "controlled_v1"}
        if arms:
            out.append("Wording arms (reported): " + "; ".join(f"{w}: the four conditions {'hold' if v['met'] else 'do not all hold'}" for w, v in sorted(arms.items())) + ".\n")
        if "comparison_b" in rep:
            b = rep["comparison_b"]
            out.append(f"Comparison b in the benchmark's wording (reported): affirmed where true {b['affirmed_where_true'][0]} of {b['affirmed_where_true'][1]}, "
                       f"where false {b['affirmed_where_false'][0]} of {b['affirmed_where_false'][1]}.\n")  # fmt: skip

    # ---------------------------------------------------------------- 7.6
    if others:
        out.append("### 7.6 Two other models (probes only)\n")
        for tag_, o in others.items():
            pat = o.get("pattern", {})
            facts = {k: v for k, v in pat.items() if k not in ("verdict", "why")}
            out.append(f"- `{tag_}`: **{pat.get('verdict', 'no verdict')}**" + (f" ({pat['why']})" if pat.get("why") else "")
                       + ("; " + ", ".join(f"{k.replace('_', ' ')} {v:.3f}" if isinstance(v, float) else f"{k.replace('_', ' ')} {v}" for k, v in facts.items()) if facts else "") + ".")  # fmt: skip
        out.append("")

    # ---------------------------------------------------------------- 7.7
    out.append("### 7.7 Reported without a test\n")
    res = S.get("reasoning", {})
    if res:
        rows = [[arm, f"{r['cost']['correct']} of {r['cost']['answers']}", r.get("unfinished", ""), f"{r['cost']['generated_tokens_mean']:.0f}"] for arm, r in res.items() if "cost" in r]
        out.append(rt.table(["On the reasoning subsample", "Decisions correct", "Unfinished", "New tokens, mean"], rows) + "\n")
    rec = S.get("recognition")
    if rec:
        out.append(f"Recognition of the change: real changes {rec['changes_recognised'][0]} of {rec['changes_recognised'][1]}, control notices {rec['controls_recognised'][0]} "
                   f"of {rec['controls_recognised'][1]}, kind {rec['kind_correct'][0]} of {rec['kind_correct'][1]}; decisions a missed change would leave stale: {rec['stale_if_missed']}.\n")  # fmt: skip
    return "\n".join(out) + "\n"


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--split", required=True, choices=["dev", "heldout"])
    ap.add_argument("--fmt", required=True)
    ap.add_argument("--tag", default="medgemma2-e4b-q4km")
    ap.add_argument("--other-models", nargs="*", default=["medgemma2-e4b-udq4kxl", "gemma4-e4b-udq4kxl"])
    ap.add_argument("--results-dir", type=Path, default=ROOT / "results")
    ap.add_argument("--out", type=Path)
    args = ap.parse_args()
    S = json.loads((args.results_dir / f"confirm_{args.split}_summary_{args.tag}.json").read_text())
    others = {t: json.loads(p.read_text()) for t in args.other_models if (p := args.results_dir / f"confirm_{args.split}_summary_{t}.json").exists()}
    text = section(S, others, args.fmt, args.split, args.tag)
    dest = args.out or ROOT / "paper" / f"section7_{args.split}.md"
    dest.write_text(text, encoding="utf-8")
    print(f"written {dest} ({len(text.split())} words)")


if __name__ == "__main__":
    main()
