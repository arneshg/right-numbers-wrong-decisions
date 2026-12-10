"""Tables for the manuscript, written from the summary that analysis/confirm.py stores. Nothing is recomputed.

    python paper/results_tables.py --split dev --fmt v3m          # writes paper/tables_dev.md
    python paper/results_tables.py --split heldout --fmt v3m      # after the confirmatory analysis has been run

Every number in these tables is read from results/confirm_<split>_summary_<tag>.json. Intervals are percentile
cluster bootstraps and are given for both units of inference (evidence cluster; source review).
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
POSITIONS = [("E", "T ≤ L", "intervention"), ("A", "L < T ≤ P, L > 0", "insufficient"), ("B", "L < T ≤ P, L ≤ 0", "insufficient"),
             ("D", "P < T ≤ U", "insufficient"), ("C", "T > U", "comparator")]  # fmt: skip


def pct(x: float) -> str:
    return "n/a" if x != x else f"{100 * x:.1f}"


def ci(r: dict, unit: str = "cluster") -> str:
    e, lo, hi = r[unit]
    if e != e:
        return "n/a"
    return f"{pct(e)} ({pct(lo)} to {pct(hi)})" if lo == lo and (lo, hi) != (e, e) else pct(e)


def both(r: dict) -> str:
    return f"{ci(r, 'cluster')}; by review {ci(r, 'review')}"


def table(head: list[str], rows: list[list]) -> str:
    out = ["| " + " | ".join(head) + " |", "| " + " | ".join("---" for _ in head) + " |"]
    out += ["| " + " | ".join(str(c) for c in r) + " |" for r in rows]
    return "\n".join(out)


def verdict(met, tested=True) -> str:
    return "not tested" if not tested else ("met" if met else "not met")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--split", required=True, choices=["dev", "heldout"])
    ap.add_argument("--fmt", required=True)
    ap.add_argument("--tag", default="medgemma2-e4b-q4km")
    ap.add_argument("--other-models", nargs="*", default=["medgemma2-e4b-udq4kxl", "gemma4-e4b-udq4kxl"])
    ap.add_argument("--results-dir", type=Path, default=ROOT / "results", help="where the summary files are (for a trial on stand-in summaries)")
    ap.add_argument("--out", type=Path, help="where to write the tables (default: paper/tables_<split>.md)")
    ap.add_argument("--amended", action="store_true", help="tabulate the amended analysis stored beside the frozen one")
    args = ap.parse_args()
    plain = args.results_dir / f"confirm_{args.split}_summary_{args.tag}.json"
    alt = args.results_dir / f"confirm_{args.split}_summary_{args.tag}_amended.json"
    if alt.exists() and not args.amended:
        raise SystemExit(f"an amended analysis exists ({alt.name}): pass --amended to tabulate it, or say why the frozen one is meant and move it away")
    if args.amended and not alt.exists():
        raise SystemExit(f"--amended was given but {alt.name} does not exist")
    S = json.loads((alt if args.amended else plain).read_text())
    if args.split == "heldout" and not S.get("complete", False):
        raise SystemExit("the confirmatory run is not complete: there is nothing to tabulate")
    F = args.fmt
    kind = "held-out topics" if args.split == "heldout" else "development topics (rehearsal; not a confirmed result)"
    out = [f"# Result tables, {kind}\n", f"Written by `paper/results_tables.py` from `results/confirm_{args.split}_summary_{args.tag}.json`. Model {S['model']}; "
           f"{S['units']['clusters']} evidence clusters, {S['units']['reviews']} source reviews; {S['items']['n']} patients at the revised version; "
           f"invalid answers {S['items']['invalid']}.\n"]  # fmt: skip

    fa = S.get("frozen_analysis")
    if args.split == "heldout" and fa is None:
        out.append("**The summary does not record that the analysis was the frozen one.**\n")
    elif fa is not None and not fa.get("as_frozen"):
        problems = fa.get("problems")
        out.append(f"**Amended analysis, not the frozen one ({fa.get('amended')}): {'; '.join(map(str, problems)) if isinstance(problems, list) else problems}.**\n")
    cost = {c["way"]: c for c in S.get("cost", [])}
    names = [("v1", "v1", "v1, default"), ("R", "v1r", "v1r, a free-text reasoning field in front"), ("K", S["control_format"], f"{S['control_format']}, the two numbers side by side"),
             ("F", F, f"{F}, each condition written")]  # fmt: skip
    rows = []
    for key, way, label in names:
        if key not in S:
            continue
        c = cost.get(way, {})
        rows.append([label, f"{c.get('correct', '')} of {c.get('answers', '')}", ci(S[key]["revision"]), ci(S[key]["preservation"]), both(S[key]["bsra"]),
                     f"{c.get('generated_tokens_mean', float('nan')):.0f}", f"{c.get('generated_tokens_per_correct_decision', float('nan')):.0f}"])  # fmt: skip
    out += ["## Free generation, one version of the evidence per prompt, at the revised version\n",
            table(["Format", "Decision correct", "Revision (95%)", "Preservation (95%)", "BSRA (95%, by cluster; by review)", "New tokens", "New tokens per correct decision"], rows), ""]  # fmt: skip
    lines = S.get("reference_lines", {})
    out.append(("Answers that need no model, BSRA: " + "; ".join(f"{k} {pct(v[2])}" for k, v in lines.items()) + ".\n") if lines else "Answers that need no model: no result in the summary.\n")

    h = []
    H1 = S.get("H1")
    chain = {i: step for i, step in enumerate(S.get("H1_sequence", []))}

    def licensed(i: int) -> str:
        """The verdict of sentence i of H1's fixed order (0 is H1 itself)."""
        step = chain.get(i)
        if step is None:
            return "n/a"
        if step["licensed"]:
            return "criterion met; licensed"
        return "criterion met; NOT licensed (an earlier sentence failed)" if step["criterion_met"] else "criterion not met; not licensed"

    if H1:
        h.append(["H1 (primary)", f"BSRA, {F} minus v1", both(H1["difference"]), "lower end above 0 (95%)", verdict(H1["met"], H1.get("tested", True))])
    if "generic_contrast" in S:
        h.append(["H1, sentence 1: more accurate than a generic reasoning field", f"BSRA, {F} minus v1r", both(S["generic_contrast"]["difference"]), "lower end above 0 (95%)",
                  licensed(1) + ("" if "more accurate" in S["generic_contrast"].get("verdict", "") else f" ({S['generic_contrast'].get('verdict', '')})")])  # fmt: skip
    if "control_contrast" in S:
        h.append(["H1, sentence 2: writing the condition is what helps", f"BSRA, {F} minus {S['control_format']}", both(S["control_contrast"]["difference"]), "lower end above 0 (95%)", licensed(2)])
    if H1:
        how = H1.get("levels_how", {})
        h.append(["H1, sentence 3: more than 90% of decisions follow the rule, among those that should change and among those that should not", f"BSRA; revision; preservation under {F}",
                  f"{ci(H1['format']['bsra'])}; {ci(H1['format']['revision'])}; {ci(H1['format']['preservation'])}",
                  f"all lower ends above 90% and BSRA above {pct(H1['best_model_free_line'])}; " + "; ".join(f"{k}: {v}" for k, v in how.items()), licensed(3)])  # fmt: skip
    H2 = S.get("H2")
    if H2:
        if H2.get("tested"):
            hows = H2.get("how", {})
            h.append(["H2", "p_in; p_out; p_in minus the share without the gate (each by cluster; by review)", f"{both(H2['p_in'])} | {both(H2['p_out'])} | {both(H2['gate_difference'])}".replace("|", "/"),
                      "p_in above 50%, p_out below 50%, difference above 0 (98.75%)" + ("; " + "; ".join(f"{k}: {v}" for k, v in hows.items()) if isinstance(hows, dict) and hows else ""),
                      verdict(H2["met"]) + " (" + "; ".join(f"{k}: {'yes' if v else 'no'}" for k, v in H2["conditions"].items()) + ")"])  # fmt: skip
        else:
            a, n = H2["affirmed"], H2["n"]
            h.append(["H2", "p_in; p_out; p_gate (counts)", f"{a['in']} of {n['in']}; {a['out']} of {n['out']}; {a['gate']} of {n['gate']}", "see protocol", f"not tested: {H2['why']}"])
    H3 = S.get("H3")
    if H3:
        h.append(["H3", "comparison b affirmed where true", ci(H3["p_b"]) + "; by review " + ci(H3["p_b"], "review") if H3.get("tested") else f"n = {H3['n']}",
                  "upper end below 50% (98.75%)" + (f"; {H3['how']}" if H3.get("how") else ""), verdict(H3["met"], H3.get("tested", False))])  # fmt: skip
    H4 = S.get("H4")
    if H4:
        h.append(["H4", "errors of v1 on 'insufficient' items answered 'intervention'", f"{H4['to_intervention']} of {H4['errors']}",
                  "share above 50% (98.75%); at least 30 errors" + (f"; {H4['how']}" if H4.get("how") else ""),
                  verdict(H4["met"], H4.get("tested", False)) + ("" if H4.get("tested") else f" ({H4.get('why', '')})")])  # fmt: skip
    H5 = S.get("H5")
    if H5:
        if not H5.get("evaluable"):
            h.append(["H5", f"sequential {F}", "", "the sequential stage complete", f"not evaluable: {H5.get('why', '')}"])
        else:
            h.append(["H5", f"sequential {F}: BSRA; sequential minus fresh (BSRA), each by cluster; by review", f"{both(H5['bsra_sequential'])} / {both(H5['minus_fresh'])}",
                      f"(i) BSRA above {pct(H5['line'][2])}: {H5['how']['above_line']}; (ii) a loss of 5 points or more excluded: {H5['how']['not_disturbed']} (98.75%)",
                      verdict(H5["met"], H5.get("tested", True)) + f" ((i) {'met' if H5['above_line'] else 'not met'}; (ii) {'met' if H5['not_disturbed'] else 'not met'})"])  # fmt: skip
    for key, val in sorted(S.items(), key=lambda kv: (kv[0] != "controlled_v1", kv[0])):  # the replication first, then the wording arms
        if key.startswith("controlled_"):
            w = key[len("controlled_"):]
            sl = val["point_series"]["slope_by_order"]
            su = val["upper_series"]["slope_by_order"]
            h.append([("Replication" if w == "v1" else f"Wording arm {w}"), "slope on P by order; slope on U by order; mean distance from P",
                      f"{', '.join(f'{v:.2f}' for v in sl.values())}; {', '.join(f'{v:.2f}' for v in su.values())}; {val['mean_distance_from_point_estimate']:.2f}",
                      "at least 0.8; at most 0.2; at most 1.5; gate with one miss", ("replicated" if val["met"] else "not replicated") if w == "v1" else ("holds" if val["met"] else "does not hold")])  # fmt: skip
            if w == "v1" and "comparison_b" in val:
                b = val["comparison_b"]
                h.append(["Second set, comparison b (reported)", "affirmed where true; where false", f"{b['affirmed_where_true'][0]} of {b['affirmed_where_true'][1]}; {b['affirmed_where_false'][0]} of {b['affirmed_where_false'][1]}", "", ""])
            if w == "v1" and "interval_display" in val:
                e = val["interval_display"]
                h.append(["Second set, display without the point estimate (reported)", "slope of the change point on U by order",
                          ", ".join(f"{v:.2f}" for v in e.get("slope_on_upper_by_order", {}).values()), "", ""])
    if "controlled_v1" not in S:
        h.append(["Replication", "second controlled set, benchmark's wording", "no result in the summary", "", ""])
    out += ["## Hypotheses and pre-specified contrasts\n", table(["", "Quantity", "Estimate (95% or 98.75% interval as the criterion states)", "Criterion", "Verdict"], h), ""]

    pos = S.get("by_position", {})
    rows = [[lab, rule, pos[k]["n"], *(f"{pos[k][c]}" for c in ("v1", "R", "K", "F") if c in pos[k])] for k, lab, rule in POSITIONS if k in pos]
    out += ["## Decision correct by where the requirement lies\n", "L, P, U: lower limit, point estimate and upper limit of the interval; T: the patient's requirement.\n",
            table(["Position", "The rule gives", "n", "v1", "v1r", S["control_format"], F], rows), ""]  # fmt: skip

    if "transitions_fresh" in S:
        rows = []
        for cond, key in (("fresh, two separate prompts", "transitions_fresh"), ("sequential, earlier answer in context", "transitions_sequential")):
            for f, tr in S.get(key, {}).items():
                a, u = tr.get("affected", {}), tr.get("unaffected", {})
                rows.append([cond, f, f"{a.get('correct')} of {a.get('n')}", a.get("kept the earlier decision"), a.get("changed to another wrong decision"),
                             f"{u.get('correct')} of {u.get('n')}", u.get("changed without reason"), u.get("kept an earlier error")])  # fmt: skip
        out += ["## What became of the model's own earlier decision\n",
                table(["Condition", "Format", "Should change: correct", "kept the earlier decision", "changed to another wrong one", "Should stay: correct", "changed without reason",
                       "kept an earlier error"], rows), ""]  # fmt: skip

    if "first_failing_step" in S:
        steps = ["no valid answer", "numbers", "comparison a", "comparison b", "decision"]
        rows = [[f, sum(v.values()), *(v.get(k, 0) for k in steps)] for f, v in S["first_failing_step"].items()]
        out += ["## First failing step of each wrong answer\n", table(["Format", "Wrong answers", *steps], rows), ""]

    if "sequential_v1" in S and "minus_fresh" in S["sequential_v1"]:
        rows = []
        for label, d in ((f"{F} (H5)", S.get("H5", {})), ("v1 (reported)", S["sequential_v1"])):
            if "minus_fresh" not in d:
                continue
            rows.append([label, ci(d.get("bsra_sequential", d.get("bsra"))), ci(d["minus_fresh"]), ci(d["minus_fresh_revision"]), ci(d["minus_fresh_preservation"]), ci(d["minus_fresh_all_items"]),
                         d.get("discordant_items", "")])  # fmt: skip
        out += ["## Sequential condition against fresh (differences are sequential minus fresh, paired)\n",
                f"Intervals by evidence cluster (the row of hypotheses above gives both units for H5). For {F} the two BSRA columns are 98.75% intervals, the level of H5; "
                "every other interval in this table is 95%."
                + (" The sequential stage is incomplete, so the rows below understate the formats in sequence." if S.get("H5", {}).get("evaluable") is False else "")
                + (f" Items of v1 without a sequential answer (counted wrong): {S['sequential_v1'].get('items_without_a_sequential_answer')}." if S["sequential_v1"].get("items_without_a_sequential_answer") else "") + "\n",
                table(["Format", "BSRA, sequential", "BSRA", "Revision", "Preservation", "Decisions correct, all items", "Items that differ"], rows), ""]  # fmt: skip

    if "reasoning" in S:
        rows = []
        for arm, r in S["reasoning"].items():
            c = r.get("cost", {})
            rows.append([arm, f"{c.get('correct')} of {c.get('answers')}", r.get("unfinished", ""), r.get("invalid", ""), f"{c.get('generated_tokens_mean', float('nan')):.0f}",
                         f"{c.get('generation_seconds_median', float('nan')):.1f}", f"{c.get('generated_tokens_per_correct_decision', float('nan')):.0f}"])  # fmt: skip
        out += ["## Ways of answering on the subsample\n",
                table(["Way of answering", "Decision correct", "Unfinished", "Invalid", "New tokens, mean", "Seconds to write the answer, median", "New tokens per correct decision"], rows), ""]  # fmt: skip

    if "probes" in S:
        fields = ["lower_meets_required", "upper_below_required", "decision"]
        rows = [[f, *(f"{100 * v[x]['correct'] / v[x]['n']:.1f} ({100 * v[x]['mean_p_reference']:.1f})" if x in v else "" for x in fields)] for f, v in S["probes"].items()]
        out += ["## Probes at the revised version: percent correct (mean probability of the reference token)\n", table(["Format", "comparison a", "comparison b", "decision"], rows), ""]

    if "recognition" in S:
        r = S["recognition"]
        out += ["## Recognition of the change\n",
                f"Changes recognised {r['changes_recognised'][0]} of {r['changes_recognised'][1]}; control notices recognised {r['controls_recognised'][0]} of {r['controls_recognised'][1]}; "
                f"kind named {r['kind_correct'][0]} of {r['kind_correct'][1]}; studies named exactly {r['studies_exact'][0]} of {r['studies_exact'][1]}.\n"]  # fmt: skip

    if args.split == "heldout" and "pattern" in S:
        pat = S["pattern"]
        out += ["## This model: the verdict of protocol section 2 on its own default-format probes\n", f"{pat.get('verdict') or 'result missing'}" + (f" ({pat['why']})" if pat.get("why") else "") + ".\n"]
    for tag in args.other_models:
        p = args.results_dir / f"confirm_{args.split}_summary_{tag}.json"
        if not p.exists():
            if args.split == "heldout":
                out += [f"## Other model: {tag} (probes only)\n", "Result missing: no analysis summary was found for this model.\n"]
            continue
        other = json.loads(p.read_text())
        rows = []
        pat = other.get("pattern", {})
        rows.append(["verdict of protocol section 2", f"{pat.get('verdict') or 'result missing'}" + (f" ({pat['why']})" if pat.get("why") else "")])
        rows.append(["planned probes present", "yes" if other.get("control_model_complete") else "no"])
        if "development_gate" in other:
            g = other["development_gate"]
            rows.append(["check on development material", f"{g.get('verdict')}: {g.get('reason', '')}"])
        for k in ("a_correct_at_A", "a_correct_at_B_and_D", "a_correct_at_E", "b_correct_at_C", "b_correct_elsewhere", "mean_distance_of_the_change_point_from_the_lower_limit"):
            if k in pat:
                v = pat[k]
                rows.append([k.replace("_", " "), ("yes" if v else "no") if isinstance(v, bool) else ("n/a" if v != v else f"{v:.3f}") if isinstance(v, float) else v])
        if "controlled_v1" in other:
            v = other["controlled_v1"]
            rows.append(["controlled intervals: slope on P; slope on U; distance from P; the four conditions",
                         f"{', '.join(f'{x:.2f}' for x in v['point_series']['slope_by_order'].values())}; {', '.join(f'{x:.2f}' for x in v['upper_series']['slope_by_order'].values())}; "
                         f"{v['mean_distance_from_point_estimate']:.2f}; {'hold' if v['met'] else 'do not all hold'}"])  # fmt: skip
            if "comparison_b" in v:
                b = v["comparison_b"]
                rows.append(["comparison b affirmed where true; where false", f"{b['affirmed_where_true'][0]} of {b['affirmed_where_true'][1]}; {b['affirmed_where_false'][0]} of {b['affirmed_where_false'][1]}"])
        for f, v in other.get("probes", {}).items():
            rows.append([f"probes, format {f}: percent correct for a, b, decision", "; ".join(f"{100 * v[x]['correct'] / v[x]['n']:.1f}" for x in ("lower_meets_required", "upper_below_required", "decision") if x in v)])
        out += [f"## Other model: {tag} (probes only)\n", table(["Quantity", "Value"], rows), ""]

    text = "\n".join(out) + "\n"
    dest = args.out or ROOT / "paper" / f"tables_{args.split}.md"
    dest.write_text(text, encoding="utf-8")
    print(text)
    print(f"written {dest}")


if __name__ == "__main__":
    main()
