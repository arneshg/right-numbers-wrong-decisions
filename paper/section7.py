"""Section 7 of the manuscript (confirmatory results), written from the analysis summaries. Nothing is recomputed.

    python paper/section7.py --split heldout --fmt v3m     # after the confirmatory analysis has been run
    python paper/section7.py --split dev --fmt v3m         # a trial on the rehearsal; the text says so

Writes paper/section7_<split>.md, to be pasted under "## 7. Confirmatory results". Every number is read from
results/confirm_<split>_summary_<tag>.json (and the summaries of the two other models). The verdict words are the
protocol's: confirmed, not confirmed, not tested, not evaluable; a sentence of H1's fixed order appears as a claim
only if the order licensed it. The forecast of protocol section 8 is set beside the result, as the protocol fixed it
before the run. An incomplete run is reported as incomplete and nothing else is written about it.
"""

from __future__ import annotations

import argparse
import importlib.util
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
_spec = importlib.util.spec_from_file_location("findings", ROOT / "paper" / "findings.py")
fx = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(fx)
rt = fx.rt

# protocol section 8: decision correct by position, v1 and the chosen format (lower, upper), written before the rehearsal
FORECAST = {"v1": {"A": (0.0, 0.25), "B": (0.95, 1.0), "C": (0.0, 0.25), "D": (0.95, 1.0), "E": (0.95, 1.0)},
            "F": {"A": (0.90, 1.0), "B": (0.95, 1.0), "C": (0.90, 1.0), "D": (0.95, 1.0), "E": (0.95, 1.0)}}  # fmt: skip
FORECAST_BSRA_V1 = (0.54, 0.68)  # the range protocol section 8 decides on; its table implies 53.8 to 67.5 on the held-out items
POSITION_NAMES = {"A": "between the lower limit and the point estimate, lower limit above zero", "B": "the same, lower limit not above zero",
                  "C": "above the upper limit", "D": "between the point estimate and the upper limit", "E": "at or below the lower limit"}  # fmt: skip
NAN3 = {"cluster": [float("nan")] * 3, "review": [float("nan")] * 3}


def pct1(x: float) -> str:
    return rt.pct(x)


def run_facts(runs_dir: Path, split: str, tag: str) -> str:
    p = runs_dir / f"confirm_{split}_runinfo_{tag}.jsonl"
    if not p.exists():
        return ""
    rows = []
    for line in p.read_text(encoding="utf-8", errors="replace").splitlines():
        try:
            row = json.loads(line)
        except json.JSONDecodeError:  # a line torn by an interrupted write is skipped, as the analysis does
            continue
        if isinstance(row, dict) and "started" in row and "plan_sha256" in row:
            rows.append(row)
    if not rows:
        return ""
    first, last = rows[0], rows[-1]
    return f"Stages started between {first['started']} and {last['started']} under plan `{first['plan_sha256'][:16]}…`."


def section(S: dict, others: dict[str, dict | None], fmt: str, split: str, tag: str, runs_dir: Path) -> str:
    fd = fx.Findings(S, others, fmt)
    F, K = fmt, S.get("control_format", "the control format")
    names = {"v1": "default format (v1)", "F": f"written-condition format ({F})", "K": f"same numbers side by side ({K})", "R": "reasoning field first (v1r)"}
    out = ["## 7. Confirmatory results\n"]
    if split != "heldout":
        out.append("_Trial of the generator on the development rehearsal. These are not confirmatory results._\n")
    units = S.get("units", {})
    if not S.get("complete"):
        out.append(f"The confirmatory stages were INCOMPLETE ({units.get('clusters', '?')} evidence clusters and {units.get('reviews', '?')} source reviews in the split); "
                   "no hypothesis was evaluated (protocol section 9).\n")  # fmt: skip
        return "\n".join(out)

    numbers = iter(range(1, 20))

    def heading(title: str) -> str:
        return f"### 7.{next(numbers)} {title}\n"

    # ---------------------------------------------------------------- the run
    fa = S.get("frozen_analysis", {})
    out.append(heading("The run"))
    invalid = S.get("items", {}).get("invalid", {})
    out.append(" ".join(x for x in [
        f"{S['items']['n']} patients in {units['clusters']} evidence clusters and {units['reviews']} source reviews; the confirmatory stages were complete.",
        run_facts(runs_dir, split, tag),
        (f"Invalid answers at the revised version: {', '.join(f'{names.get(k, k)} {v}' for k, v in invalid.items())} (an invalid answer counts as wrong)." if invalid else ""),
        ("The analysis confirmed before reading any output that every file and input the plan hashed was unchanged." if fa.get("as_frozen") else fd.amended_note() if fa else ""),
    ] if x) + "\n")  # fmt: skip

    # ---------------------------------------------------------------- H1
    H1 = S["H1"]
    best = fd.best_line()
    out.append(heading("The primary hypothesis and the sentences it licenses"))
    rows = []
    cost = {c["way"]: c for c in S.get("cost", [])}
    for key, way, label in (("v1", "v1", "v1, default"), ("R", "v1r", "v1r, reasoning field first"), ("K", K, f"{K}, numbers side by side"), ("F", F, f"{F}, each condition written")):
        if key in S:
            c = cost.get(way, {})
            rows.append([label, f"{c.get('correct')} of {c.get('answers')}", rt.ci(S[key]["revision"]), rt.ci(S[key]["preservation"]), rt.both(S[key]["bsra"]),
                         f"{c.get('generated_tokens_per_correct_decision', float('nan')):.0f}"])  # fmt: skip
    out.append(rt.table(["Format", "Decisions correct", "Revision (95%)", "Preservation (95%)", "BSRA (95%, by cluster; by review)", "New tokens per correct decision"], rows))
    if best:
        out.append(f"\nThe best answer that needs no model, on the same items, is \"{best[0]}\" with a BSRA of {best[1]}.\n")
    out.append(f"**H1.** BSRA under {F} minus BSRA under the default format: {rt.both(H1['difference'])} (95%). {fd.verdict(H1).capitalize()}.\n")
    out.append("The three further sentences, in their fixed order (each licensed only if every one before it was):\n")
    for sentence, state in fd.sentence_states()[1:]:
        out.append(f"- “{sentence}”: {state}.")
    gc, cc = S.get("generic_contrast", {}), S.get("control_contrast", {})
    how = "; ".join(f"{k}: {v}" for k, v in H1.get("levels_how", {}).items())
    out.append(f"\nThe differences behind them (95%): {F} minus v1r {rt.both(gc.get('difference', NAN3))}; {F} minus {K} {rt.both(cc.get('difference', NAN3))}. "
               + (fd.generic_verdict() + " " if gc else "") + (f"How each level of the third sentence was decided: {how}." if how else "") + "\n")  # fmt: skip

    # ---------------------------------------------------------------- the default format against the forecast
    out.append(heading("Where the default format goes wrong, against the forecast"))
    pos = S.get("by_position", {})
    rows, misses = [], {"v1": [], "F": []}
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
                misses[key].append(f"position {k}")
            cells.append(f"{pos[k][key]} ({pct1(r)}%; forecast {100 * lo:.0f} to {100 * hi:.0f}%{'' if inside else ', OUTSIDE'})")
        rows.append(cells)
    out.append(rt.table(["Position of the requirement", "n", "v1 correct", f"{F} correct"], rows))
    b1 = S["v1"]["bsra"]["cluster"][0]
    inside = FORECAST_BSRA_V1[0] <= b1 <= FORECAST_BSRA_V1[1]
    text = (f"\nThe BSRA of the default format is {pct1(b1)}, {'inside' if inside else 'OUTSIDE'} the range of 54 to 68 on which protocol section 8 decides (its table "
            "implies 53.8 to 67.5)" + ("." if inside else "; in that respect the development account of the default format was wrong."))  # fmt: skip
    if misses["v1"]:
        text += f" Outside the forecast for the default format: {', '.join(misses['v1'])}; there the development account of the default format was wrong."
    if misses["F"]:
        text += f" Below the forecast for format {F}: {', '.join(misses['F'])}."
    if not misses["v1"] and not misses["F"]:
        text += " Every position is inside its forecast range for both formats."
    out.append(text + "\n")
    H2, H3, H4 = S.get("H2", {}), S.get("H3", {}), S.get("H4", {})
    where = ("the share of requirements at which comparison a is wrongly affirmed with the lower limit above zero and the requirement at or below the point estimate (p_in)",
             "with the requirement above the point estimate (p_out)", "as p_in but with the lower limit not above zero (p_gate)")  # fmt: skip
    if H2.get("tested"):
        hows = H2.get("how", {})
        h2 = (f"**H2** (comparison a, “lower limit ≥ requirement”, on real evidence; 98.75% intervals). {where[0].capitalize()}: {rt.both(H2['p_in'])}; {where[1]}: "
              f"{rt.both(H2['p_out'])}; {where[2]}: {rt.both(H2['p_in_lower_limit_not_above_zero'])}. Conditions: "
              + "; ".join(f"{k}: {'met' if v else 'not met'}" for k, v in H2["conditions"].items())
              + (". How each was decided: " + "; ".join(f"{k}: {v}" for k, v in hows.items()) if isinstance(hows, dict) and hows else "")
              + f". {fd.verdict(H2).capitalize()}.")  # fmt: skip
    elif H2:
        a, n = H2.get("affirmed", {}), H2.get("n", {})
        h2 = (f"**H2** (comparison a, “lower limit ≥ requirement”, on real evidence). {fd.verdict(H2).capitalize()}. Counts: {where[0]}: {a.get('in')} of {n.get('in')}; "
              f"{where[1]}: {a.get('out')} of {n.get('out')}; {where[2]}: {a.get('gate')} of {n.get('gate')}.")  # fmt: skip
    else:
        h2 = "**H2.** No result in the summary."
    out.append(h2 + "\n")
    if H3.get("tested"):
        out.append(f"**H3** (comparison b, “upper limit < requirement”; 98.75% interval). Affirmed at {pct1(H3['p_b']['cluster'][0])}% of the {H3['n']} requirements above "
                   f"the upper limit, where it is true ({rt.both(H3['p_b'])}); where it is false, at {H3['false_affirmed'][0]} of {H3['false_affirmed'][1]}. {fd.verdict(H3).capitalize()}"
                   + (f" ({H3['how']})" if H3.get("how") else "") + ".\n")  # fmt: skip
    else:
        out.append(f"**H3.** {fd.verdict(H3).capitalize()}.\n")
    out.append(f"**H4** (the direction of errors where both directions exist). Wrong valid default-format decisions on items whose reference is “insufficient”: {H4.get('errors')}, "
               f"of which {H4.get('to_intervention')} “intervention” and {H4.get('to_comparator')} “comparator”. {fd.verdict(H4).capitalize()}"
               + (f" ({H4['how']})" if H4.get("how") and H4.get("tested") else "") + ".\n")  # fmt: skip
    ffs = S.get("first_failing_step", {})
    if ffs:
        out.append("First failing step of each wrong answer: " + "; ".join(f"{f}: " + (", ".join(f"{k} {v}" for k, v in d.items()) or "none") for f, d in ffs.items()) + ".\n")

    # ---------------------------------------------------------------- H5
    H5 = S.get("H5", {})
    out.append(heading("Revision with the history in context"))
    if H5.get("evaluable"):
        out.append(f"**H5.** Under {F}, with the earlier evidence, the model's own earlier answer and the notice in context: BSRA {rt.both(H5['bsra_sequential'])} (98.75%); "
                   f"sequential minus fresh {rt.both(H5['minus_fresh'])} (98.75%); beside it at 95%: revision {rt.ci(H5['minus_fresh_revision'])}, preservation "
                   f"{rt.ci(H5['minus_fresh_preservation'])}; {H5['discordant_items']} items differ. The answer built from the kind of update and the earlier decision alone scores "
                   f"{pct1(H5['line'][2])}. Criterion (i), BSRA above that answer: {'met' if H5['above_line'] else 'not met'} ({H5['how']['above_line']}). Criterion (ii), a loss of "
                   f"5 points of BSRA excluded: {'met' if H5['not_disturbed'] else 'not met'} ({H5['how']['not_disturbed']}). {fd.verdict(H5).capitalize()}.\n")  # fmt: skip
    else:
        out.append(f"**H5.** {fd.verdict(H5).capitalize()}.\n")
    sv = S.get("sequential_v1", {})
    if "minus_fresh" in sv:
        missing = sv.get("items_without_a_sequential_answer", 0)
        incomplete = H5.get("evaluable") is False
        out.append(("The sequential stage is incomplete, so the following understates the default format in sequence. " if incomplete else "")
                   + f"For the default format (reported, no test; 95% intervals): BSRA {rt.ci(sv['bsra'])} in sequence; sequential minus fresh {rt.ci(sv['minus_fresh'])} "
                   f"(revision {rt.ci(sv['minus_fresh_revision'])}, preservation {rt.ci(sv['minus_fresh_preservation'])}); {sv['discordant_items']} items differ"
                   + (f"; {missing} items have no sequential answer and count as wrong" if missing else "") + ".\n")  # fmt: skip

    # ---------------------------------------------------------------- the replication
    rep = S.get("controlled_v1")
    out.append(heading("The functional form on new numbers"))
    if rep:
        sl = ", ".join(f"{v:.2f}" for v in rep["point_series"]["slope_by_order"].values())
        su = ", ".join(f"{v:.2f}" for v in rep["upper_series"]["slope_by_order"].values())
        out.append(f"On the second set of controlled intervals (fixed before any probe of it), in the benchmark's wording: slope of the change point on the point estimate by "
                   f"order of the rule's lines {sl}; on the upper limit {su}; mean distance of the change point from the point estimate {rep['mean_distance_from_point_estimate']:.2f} "
                   f"points and from the lower limit {rep.get('mean_distance_from_lower_limit', float('nan')):.2f}. Conditions: "
                   + "; ".join(f"{k}: {'met' if v else 'not met'}" for k, v in rep["conditions"].items())
                   + f". **{'Replicated' if rep['met'] else 'Not replicated'}** (a pre-specified replication on the author's numbers, with no error rate).\n")  # fmt: skip
        if "comparison_b" in rep:
            b = rep["comparison_b"]
            out.append(f"Comparison b in the benchmark's wording (reported): affirmed where true {b['affirmed_where_true'][0]} of {b['affirmed_where_true'][1]}, "
                       f"where false {b['affirmed_where_false'][0]} of {b['affirmed_where_false'][1]}.\n")  # fmt: skip
    else:
        out.append("The replication has no result in the summary.\n")
    arms = {k[len("controlled_"):]: v for k, v in S.items() if k.startswith("controlled_") and k != "controlled_v1"}
    if arms:
        out.append("Wording arms (reported): " + "; ".join(f"{w}: the four conditions {'hold' if v['met'] else 'do not all hold'}" for w, v in sorted(arms.items())) + ".\n")

    # ---------------------------------------------------------------- the other models
    if others:
        out.append(heading("Two other models (probes only)"))
        main = S.get("pattern", {})
        out.append(f"- this model (`{tag}`): **{fd.main_verdict()}**" + (f" ({main['why']})" if main.get("why") else "") + ".")
        for tag_, o in others.items():
            if o is None:
                out.append(f"- {fx.OTHER.get(tag_, tag_)} (`{tag_}`): **result missing**.")
                continue
            pat = o.get("pattern", {})
            facts = {k: v for k, v in pat.items() if k not in ("verdict", "why")}
            out.append(f"- {fx.OTHER.get(tag_, tag_)} (`{tag_}`): **{pat.get('verdict') or 'result missing'}**" + (f" ({pat['why']})" if pat.get("why") else "")
                       + ("; " + ", ".join(f"{k.replace('_', ' ')} {v:.3f}" if isinstance(v, float) else f"{k.replace('_', ' ')} {v}" for k, v in facts.items()) if facts else "") + ".")  # fmt: skip
        readings = fd.other_readings()
        out.append("\n" + ("By the readings protocol section 2 fixed: " + " and ".join(readings) + "; nothing here excludes 4-bit conversion in general as a cause."
                           if readings else "By the readings protocol section 2 fixed, no conclusion is drawn from the other models.") + "\n")  # fmt: skip

    # ---------------------------------------------------------------- reported without a test
    out.append(heading("Reported without a test"))
    res = S.get("reasoning", {})
    if res:
        rows = [[arm, f"{r['cost']['correct']} of {r['cost']['answers']}", r.get("unfinished", ""), f"{r['cost']['generated_tokens_mean']:.0f}"] for arm, r in res.items() if "cost" in r]
        out.append(rt.table(["On the reasoning subsample", "Decisions correct", "Unfinished", "New tokens, mean"], rows) + "\n")
    rec = S.get("recognition")
    if rec:
        out.append(f"Recognition of the change: notices that changed the evidence {rec['changes_recognised'][0]} of {rec['changes_recognised'][1]}, control notices "
                   f"{rec['controls_recognised'][0]} of {rec['controls_recognised'][1]}, kind {rec['kind_correct'][0]} of {rec['kind_correct'][1]}; decisions a missed change "
                   f"would leave stale: {rec['stale_if_missed']}.\n")  # fmt: skip
    return "\n".join(out) + "\n"


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--split", required=True, choices=["dev", "heldout"])
    ap.add_argument("--fmt", required=True)
    ap.add_argument("--tag", default="medgemma2-e4b-q4km")
    ap.add_argument("--other-models", nargs="*", default=list(fx.OTHER_TAGS))
    ap.add_argument("--results-dir", type=Path, default=ROOT / "results")
    ap.add_argument("--runs-dir", type=Path, help="where the run-info file is (default: runs/ beside the default results, nothing for a trial on other summaries)")
    ap.add_argument("--out", type=Path)
    args = ap.parse_args()
    S, others = fx.load(args.results_dir, args.split, args.tag, args.other_models)
    default_results = args.results_dir.resolve() == (ROOT / "results").resolve()
    runs_dir = args.runs_dir or (ROOT / "runs" if default_results else args.results_dir)  # a trial on stand-in summaries never opens the real run files
    text = section(S, others, args.fmt, args.split, args.tag, runs_dir)
    dest = args.out or ROOT / "paper" / f"section7_{args.split}.md"
    dest.write_text(text, encoding="utf-8")
    print(f"written {dest} ({len(text.split())} words)")


if __name__ == "__main__":
    main()
