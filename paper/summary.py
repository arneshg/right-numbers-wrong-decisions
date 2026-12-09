"""The two-page summary: fixed text from paper/summary_template.md, the results block from the analysis summary.

    python paper/summary.py --split dev --fmt v3m        # a trial on the rehearsal; the page says so
    python paper/summary.py --split heldout --fmt v3m    # after the confirmatory analysis has been run

Writes paper/SUMMARY_<split>.md. Every number in the results block is read from
results/confirm_<split>_summary_<tag>.json; the sentences about H1 are the ones the fixed order licensed, word for
word, and a hypothesis whose criterion was not met is listed as not confirmed. Nothing is recomputed and nothing is
rounded up.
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

NAMES = {"v1": "Default object (answer fields first)", "R": "Generic reasoning field first", "K": "The two numbers side by side", "F": "Each condition of the rule written out"}


WORDS = {"heldout": ("confirmed", "NOT confirmed"), "dev": ("criterion met on development topics", "criterion not met on development topics")}


def verdict_line(name: str, h: dict | None, what: str, split: str = "heldout") -> str:
    if not h:
        return f"- **{name}** ({what}): no data."
    if h.get("evaluable") is False:
        return f"- **{name}** ({what}): not evaluable. {h.get('why', '')}."
    if h.get("tested") is False:
        return f"- **{name}** ({what}): not tested. {h.get('why', 'Too few contributing units')}."
    return f"- **{name}** ({what}): {WORDS[split][0] if h.get('met') else WORDS[split][1]}."


def results_block(S: dict, fmt: str, others: dict[str, dict]) -> str:
    split = S.get("split", "heldout")
    yes, no = WORDS[split]
    out = []
    rows = []
    cost = {c["way"]: c for c in S.get("cost", [])}
    ways = {"v1": "v1", "R": "v1r", "K": S["control_format"], "F": fmt}
    for key in ("v1", "R", "K", "F"):
        if key not in S:
            continue
        c = cost.get(ways[key], {})
        rows.append([NAMES[key], f"{c.get('correct', '')} of {c.get('answers', '')}", rt.ci(S[key]["revision"]), rt.ci(S[key]["preservation"]), rt.ci(S[key]["bsra"]),
                     f"{c.get('generated_tokens_per_correct_decision', float('nan')):.0f}"])  # fmt: skip
    out.append(rt.table(["Response format", "Decisions correct", "Revision", "Preservation", "BSRA (95% interval)", "New tokens per correct decision"], rows))
    lines = S.get("reference_lines", {})
    if lines:
        best = max(lines.items(), key=lambda kv: kv[1][2] if kv[1][2] == kv[1][2] else -1)
        out.append(f"\nBest answer that needs no model ({best[0]}): BSRA {rt.pct(best[1][2])}. Intervals are cluster bootstraps over evidence clusters; every criterion also had to hold over source reviews.\n")
    H1 = S.get("H1", {})
    if H1:
        out.append(f"**Primary hypothesis.** BSRA, {fmt} minus default: {rt.both(H1['difference'])}. " + ((yes if H1.get("met") else no).capitalize() + "."))
        said = H1.get("licensed_sentences", [])
        out.append("Sentences licensed, in their fixed order: " + ("; ".join(f"“{x}”" for x in said) if said else "none") + ".")
        not_said = [s["sentence"] for s in S.get("H1_sequence", []) if not s["licensed"]]
        if not_said:
            out.append("Not licensed: " + "; ".join(f"“{x}”" for x in not_said) + ".")
    out.append("\n**Secondary hypotheses** (each at a one-sided 0.625%):\n")
    out.append(verdict_line("H2", S.get("H2"), "on real evidence the first comparison is affirmed below the point estimate, not above it, and only when the interval excludes zero", split))
    out.append(verdict_line("H3", S.get("H3"), "the second comparison is affirmed at fewer than half of the requirements where it is true", split))
    out.append(verdict_line("H4", S.get("H4"), "errors on undecidable items go to the intervention", split))
    out.append(verdict_line("H5", S.get("H5"), "with the earlier evidence and its own earlier answer in context, the format still beats an evidence-blind answer and loses no more than 5 points", split))
    rep = S.get("controlled_v1")
    if rep:
        sl = ", ".join(f"{v:.2f}" for v in rep["point_series"]["slope_by_order"].values())
        su = ", ".join(f"{v:.2f}" for v in rep["upper_series"]["slope_by_order"].values())
        out.append(f"\n**Replication on a second set of controlled intervals** (fixed before any probe of it; no error rate): {'replicated' if rep['met'] else 'NOT replicated'}. "
                   f"Slope of the change point on the point estimate {sl}; on the upper limit {su}; mean distance from the point estimate {rep['mean_distance_from_point_estimate']:.2f} points.")  # fmt: skip
    for tag, o in others.items():
        pat = o.get("pattern", {})
        out.append(f"\n**Other model, probes only: {tag}.** Verdict: {pat.get('verdict', 'none')}" + (f" ({pat['why']})" if pat.get("why") else "") + ".")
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
    if args.split == "heldout" and not S.get("complete", False):
        raise SystemExit("the confirmatory run is not complete: there is nothing to summarise")
    others = {}
    for tag in args.other_models:
        p = args.results_dir / f"confirm_{args.split}_summary_{tag}.json"
        if p.exists():
            others[tag] = json.loads(p.read_text())
    template = (ROOT / "paper" / "summary_template.md").read_text(encoding="utf-8")
    assert template.count("<!-- RESULTS -->") == 1 and template.count("<!-- STATUS -->") == 1
    status = (f"Confirmatory result on held-out topics ({S['items']['n']} patient decisions; {S['units']['clusters']} evidence clusters), protocol frozen before the run."
              if args.split == "heldout" else
              f"**Rehearsal on development topics ({S['items']['n']} patient decisions). Not a confirmed result: the formats were designed on these topics.**")  # fmt: skip
    text = template.replace("<!-- STATUS -->", status).replace("<!-- RESULTS -->", results_block(S, args.fmt, others))
    dest = args.out or ROOT / "paper" / f"SUMMARY_{args.split}.md"
    dest.write_text(text, encoding="utf-8")
    print(f"written {dest} ({len(text.split())} words)")


if __name__ == "__main__":
    main()
