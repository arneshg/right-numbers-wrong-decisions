"""The two-page summary: fixed text from paper/summary_template.md, everything that depends on a verdict from the
analysis summary through paper/findings.py.

    python paper/summary.py --split dev --fmt v3m        # a trial on the rehearsal; the page says so
    python paper/summary.py --split heldout --fmt v3m    # after the confirmatory analysis has been run

Writes paper/SUMMARY_<split>.md. Every number is read from results/confirm_<split>_summary_<tag>.json; each sentence
of H1's fixed order is listed with its state in the protocol's words; each secondary hypothesis is described by the
sentence it licenses and nothing wider; a hypothesis whose criterion was not met is listed as not confirmed. The
title and the section on how the default format fails follow the verdicts. Nothing is recomputed and nothing is
rounded up.
"""

from __future__ import annotations

import argparse
import importlib.util
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
_spec = importlib.util.spec_from_file_location("findings", ROOT / "paper" / "findings.py")
fx = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(fx)
rt = fx.rt

NAMES = {"v1": "Default format (answer fields first)", "R": "Generic reasoning field before the answer", "K": "The same numbers side by side, no condition",
         "F": "Each condition of the rule written out"}  # fmt: skip
CASES = {"heldout": "T138-withdraw_hi", "dev": "T20-withdraw_hi"}
DEV_DESCRIPTION = ("On development material, with the right numbers in front of it, the model answered the lower-limit check as “the interval excludes zero and the "
                   "requirement is below the point estimate” and almost never affirmed the upper-limit check. It read the numbers correctly and its decision followed from "
                   "its own two checks; the checks were where it failed.")  # fmt: skip


def verdict_line(fd: fx.Findings, name: str) -> str:
    """A hypothesis by a neutral name and the protocol's word for it; what it claims is stated once, in the section on the failure."""
    return f"- **{name}**, {fx.H_SHORT[name]}: {fd.verdict(fd.S.get(name))}."


def results_block(fd: fx.Findings) -> str:
    S, fmt = fd.S, fd.F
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
    out.append(rt.table(["Response format", "Decisions correct", "Revision", "Preservation", "BSRA", "New tokens per correct decision"], rows))
    out.append("\nRevision and preservation: share correct among decisions that should change and among those that should stay. Intervals are 95%, by evidence cluster "
               "(topics that share studies); every criterion also had to hold by source review.\n")  # fmt: skip
    H1 = S.get("H1", {})
    if H1:
        out.append(f"**Primary hypothesis (H1).** BSRA, written-condition format minus default: {fx.iv(H1['difference'], '95%', ' points')}. {fd.verdict(H1).capitalize()}.")
        states = fd.sentence_states()[1:]
        if states:
            out.append("\nThree further conclusions were pre-specified, each drawn only if every one before it held:\n")
            out.extend(f"- “{sentence}”: {state}." for sentence, state in states)
        if fd.generic_verdict():
            out.append("\n" + fd.generic_verdict())
    out.append("\n**Secondary hypotheses** (each at a one-sided 0.625%, that is, 2.5% shared over four; what H2 to H4 claim is in the next section):\n")
    out.extend(verdict_line(fd, k) for k in ("H2", "H3", "H4", "H5"))
    out.append("\n" + fd.h5())
    rep = fd.rep
    out.append("\n**Replication on a second set of controlled intervals** (the author's numbers, fixed before any probe of it; no error rate): "
               + ("no result in the summary." if rep is None else "replicated." if rep["met"] else "NOT replicated.")
               + (" " + fd.arms_clause() if rep and rep["met"] and fd.arms_clause() else ""))  # fmt: skip
    if fd.others:
        out.append("\n**Other models, probes only.** " + fd.others_text())
    return "\n".join(out) + "\n"


def lead(fd: fx.Findings) -> str:
    best = fd.best_line()
    if "v1" not in fd.S or "F" not in fd.S:
        return ""
    return (f"**In one line.** Default format: BSRA {fd.bsra('v1')}" + (f" (the best answer that needs no model, {best[0]}, scores {best[1]})" if best else "")
            + f"; written-condition format: {fd.bsra('F')}. H1 {fd.verdict(fd.H1, short=True)}.")  # fmt: skip


def case_block(fd: fx.Findings, case: str) -> str:
    rows = fx.case_rows(case)
    if not rows:
        return ""
    ok = lambda r, k: str(r.get(k, "")).strip().lower() == "true"  # noqa: E731
    chosen = ("chosen by a rule on reference values before any held-out output was opened (`figures/pick_case.py`; ledger, 2026-12-10)" if fd.heldout
              else "a development scenario")  # fmt: skip
    out = ["## One scenario\n", f"![One evidence base, one change, four patients](../figures/out/fig_case_{case}.png)\n", f"Scenario `{case}`, {chosen}."]
    moving = [r for r in rows if r["rule_before"] != r["rule_after"]][:1]
    for r in moving:  # by a fixed rule: the first patient whose decision should change
        out.append(f"Patient {r['patient']} (baseline risk {float(r['baseline_risk']):.0f}%, requires {r['requirement']} points): the rule gives {r['rule_before']} before the "
                   f"change and {r['rule_after']} after it. After the change the default format wrote `{r['v1_after_wrote']}` and decided {r['v1_after']} "
                   f"({'correct' if ok(r, 'v1_after_ok') else 'wrong'}); the written-condition format wrote `{r['v3m_after_wrote']}` and decided {r['v3m_after']} "
                   f"({'correct' if ok(r, 'v3m_after_ok') else 'wrong'}).")  # fmt: skip
    return "\n".join(out) + "\n"


def not_held(fd: fx.Findings) -> list[str]:
    """Each of H2 to H4 that did not hold, with the full sentence it would have licensed, and the replication."""
    out = []
    for k in ("H2", "H3", "H4"):
        if fd.held(k):
            continue
        h = fd.S.get(k, {})
        text = f"{k} (“{fx.H_TESTS[k]}”): {fd.verdict(h)}"
        if k == "H2" and h.get("tested") and h.get("conditions"):
            text += "; its three conditions: " + ", ".join(f"{c} {'met' if v else 'not met'}" for c, v in h["conditions"].items())
        out.append(text)
    if fd.rep is None:
        out.append("the replication on new controlled numbers: no result in the summary")
    elif not fd.rep.get("met"):
        out.append("the replication on new controlled numbers: not replicated")
    return out


def failure_block(fd: fx.Findings) -> str:
    if not fd.heldout:
        return DEV_DESCRIPTION + " The confirmatory run tests this description on held-out topics (H2 to H4) and on new controlled numbers (the replication).\n"
    steps = fd.S.get("steps", {}).get("v1", {})
    out = ["**On held-out topics and the second controlled set.** " + fd.failure()]
    if steps:
        out.append(f"In the default format the numbers were read correctly in {fx.p(steps['read_ok'])}% of the answers and the decision followed from the model's own two "
                   f"checks in {fx.p(steps['rule_consistent'])}% (reported, not tested).")  # fmt: skip
    nc = not_held(fd)
    if nc:
        out.append("\n**Not confirmed, or not tested:** " + "; ".join(nc) + ".")
        out.append("\n**The description from development, which these hypotheses test.** " + DEV_DESCRIPTION)
    return "\n".join(out) + "\n"


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--split", required=True, choices=["dev", "heldout"])
    ap.add_argument("--fmt", required=True)
    ap.add_argument("--tag", default="medgemma2-e4b-q4km")
    ap.add_argument("--other-models", nargs="*", default=list(fx.OTHER_TAGS))
    ap.add_argument("--results-dir", type=Path, default=ROOT / "results")
    ap.add_argument("--out", type=Path)
    ap.add_argument("--case", help="scenario of the worked example (default: the one fixed for the split)")
    ap.add_argument("--amended", action="store_true", help="write the summary from the amended analysis stored beside the frozen one")
    args = ap.parse_args()
    S, others = fx.load(args.results_dir, args.split, args.tag, args.other_models, amended=args.amended)
    if args.split == "heldout" and not S.get("complete", False):
        raise SystemExit("the confirmatory run is not complete: there is nothing to summarise")
    fx.check(S, args.fmt)
    fd = fx.Findings(S, others, args.fmt)
    default_results = args.results_dir.resolve() == (ROOT / "results").resolve()
    case = args.case or (CASES[args.split] if default_results else None)  # a trial on other summaries shows the worked example only if asked
    template = (ROOT / "paper" / "summary_template.md").read_text(encoding="utf-8")
    marks = ("<!-- TITLE -->", "<!-- STATUS -->", "<!-- LEAD -->", "<!-- CASE -->", "<!-- RESULTS -->", "<!-- FAILURE -->")
    assert all(template.count(m) == 1 for m in marks), "the template must hold each mark exactly once"
    status = (f"Confirmatory result on held-out topics ({S['items']['n']} patient decisions; {S['units']['clusters']} evidence clusters), protocol frozen before the run."
              if args.split == "heldout" else
              f"**Rehearsal on development topics ({S['items']['n']} patient decisions). Not a confirmed result: the formats were designed on these topics.**")  # fmt: skip
    if fd.amended_note():
        status = f"**{fd.amended_note()}** " + status
    fill = {"<!-- TITLE -->": fd.title().split(":")[0] if fd.specific() else fd.title(), "<!-- STATUS -->": status, "<!-- LEAD -->": lead(fd),
            "<!-- CASE -->": case_block(fd, case) if case else "", "<!-- RESULTS -->": results_block(fd), "<!-- FAILURE -->": failure_block(fd)}  # fmt: skip
    text = template
    for mark, value in fill.items():
        text = text.replace(mark, value)
    dest = args.out or ROOT / "paper" / f"SUMMARY_{args.split}.md"
    dest.write_text(text, encoding="utf-8")
    print(f"written {dest} ({len(text.split())} words)")


if __name__ == "__main__":
    main()
