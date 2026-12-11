"""The two-page summary: fixed text from paper/summary_template.md, everything that depends on a verdict from the
analysis summary through paper/findings.py.

    python paper/summary.py --split dev --fmt v3m        # a trial on the rehearsal; the page says so
    python paper/summary.py --split heldout --fmt v3m    # after the confirmatory analysis has been run

Writes paper/SUMMARY_<split>.md. Every number is read from results/confirm_<split>_summary_<tag>.json; each sentence
of H1's fixed order is listed with its state in the protocol's words; each secondary hypothesis is described by the
sentence it licenses and nothing wider; a hypothesis whose criterion was not met is listed as not confirmed. The
title and the section on how the default format fails follow the verdicts. Nothing is recomputed and nothing is
rounded up. The page has to fit two pages (about 900 words).

For the held-out split, Part II (the registered extension) follows Part I under its own heading, read from
extension/results/pooled_heldout.json through findings.Part2: each step with its stored status, a claim only for a
confirmed one, and a line naming what was not confirmed. Without that file the summary is Part I's alone.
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

NAMES = {"v1": "Default (answer fields first)", "R": "Reasoning field before the answer", "K": "Same numbers side by side, no condition",
         "F": "Each condition written out"}  # fmt: skip
CASES = {"heldout": "T138-withdraw_hi", "dev": "T20-withdraw_hi"}
DEV_DESCRIPTION = ("On development material, with the right numbers in front of it, the model answered the lower-limit check as “the interval excludes zero and the "
                   "requirement is below the point estimate” and almost never affirmed the upper-limit check. It read the numbers correctly and its decision followed from "
                   "its own two checks; the checks were where it failed.")  # fmt: skip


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
        rows.append([NAMES[key], f"{c.get('correct', '')} of {c.get('answers', '')}", rt.ci(S[key]["bsra"]),
                     f"{c.get('generated_tokens_per_correct_decision', float('nan')):.0f}"])  # fmt: skip
    out.append(rt.table(["Response format", "Correct", "BSRA", "Tokens per correct decision"], rows))
    best = fd.best_line()
    out.append("\n95% intervals by evidence cluster; every criterion also had to hold by source review."
               + (f" The best answer that needs no model ({best[0]}) scores {best[1]}." if best else "") + "\n")  # fmt: skip
    H1 = S.get("H1", {})
    if H1:
        out.append(f"**Primary hypothesis (H1).** BSRA, written-condition format minus default: {fx.iv(H1['difference'], '95%', ' points')}. {fd.verdict(H1).capitalize()}.")
        states = fd.sentence_states()[1:]
        if states:
            out.append("Further sentences, in fixed order: " + "; ".join(f"“{sentence}”, {state}" for sentence, state in states) + ".")
        if fd.generic_verdict():
            out.append("\n" + fd.generic_verdict())
    groups: dict[str, list[str]] = {}
    for k in ("H2", "H3", "H4", "H5"):
        groups.setdefault(fd.verdict(fd.S.get(k), short=True), []).append(k)
    out.append("\n**Secondary hypotheses** (one-sided 0.625% each; H5: revision with the history in context): " + "; ".join(f"{', '.join(ks)} {v}" for v, ks in groups.items())
               + ".")  # fmt: skip
    if not fd.held("H5"):
        out.append(fd.h5(short=True))  # why it failed, with the number it failed against
    if fd.others:
        line = fd.pattern_line()
        out.append("\n**Other models, probes only, by verdicts fixed in advance:** " + line.split(": ", 1)[1] if line else "\n**Other models, probes only.** " + fd.others_text())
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
    chosen = "fixed in advance" if fd.heldout else "a development scenario"
    v1, f = sum(ok(r, "v1_after_ok") for r in rows), sum(ok(r, "v3m_after_ok") for r in rows)
    return (f"**Worked example** ([figure](../figures/out/fig_case_{case}.png); scenario `{case}`, {chosen}): after the change the default format decided "
            f"{v1} of {len(rows)} patients correctly, the written-condition format {f} of {len(rows)}.\n")  # fmt: skip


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
    out = [fd.failure()]
    nc = not_held(fd)
    if nc:
        out.append("\n**Not confirmed, or not tested:** " + "; ".join(nc) + ".")
    return "\n".join(out) + "\n"


def part2_block(t: fx.Part2 | None) -> str:
    """Part II under its own heading, after everything of Part I: each step with its stored status, a licensed sentence
    only for a confirmed one, and what did not hold named as plainly as what did.
    """
    if t is None:
        return ""
    out = ["## Part II: a registered extension, designed after Part I and frozen before its own held-out run\n", t.paragraph(head=False)]
    nh = t.not_held()
    if "X3a not tested (not reached)" in nh and "X3b not tested (not reached)" in nh:
        nh = [x for x in nh if not x.startswith(("X3a", "X3b"))] + ["X3a and X3b not tested (not reached)"]
    out.append("\n**Not confirmed, or not tested, in Part II:** " + ("; ".join(nh) if nh else "none") + ". Details: section 8 of `paper/paper.md`.")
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
    ap.add_argument("--part2", type=Path, help="Part II's pooled output (default: extension/results/pooled_heldout.json; held-out split only)")
    args = ap.parse_args()
    S, others = fx.load(args.results_dir, args.split, args.tag, args.other_models, amended=args.amended)
    if args.split == "heldout" and not S.get("complete", False):
        raise SystemExit("the confirmatory run is not complete: there is nothing to summarise")
    fx.check(S, args.fmt)
    fd = fx.Findings(S, others, args.fmt)
    default_results = args.results_dir.resolve() == (ROOT / "results").resolve()
    case = args.case or (CASES[args.split] if default_results else None)  # a trial on other summaries shows the worked example only if asked
    template = (ROOT / "paper" / "summary_template.md").read_text(encoding="utf-8")
    marks = ("<!-- TITLE -->", "<!-- STATUS -->", "<!-- CASE -->", "<!-- RESULTS -->", "<!-- FAILURE -->", "<!-- PART2 -->")
    assert all(template.count(m) == 1 for m in marks), "the template must hold each mark exactly once"
    P = fx.load_part2(args.split, args.part2)
    t = fx.Part2(P) if P else None
    status = (f"Confirmatory result on held-out topics ({S['items']['n']} patient decisions; {S['units']['clusters']} evidence clusters), protocol frozen before the run."
              if args.split == "heldout" else
              f"**Rehearsal on development topics ({S['items']['n']} patient decisions). Not a confirmed result: the formats were designed on these topics.**")  # fmt: skip
    if fd.amended_note():
        status = f"**{fd.amended_note()}** " + status
    if t:
        status = f"**Part I.** {status} **Part II**, a registered extension, follows."
    fill = {"<!-- TITLE -->": fd.title().split(":")[0] if fd.specific() else fd.title(), "<!-- STATUS -->": status,
            "<!-- CASE -->": case_block(fd, case) if case else "", "<!-- RESULTS -->": results_block(fd), "<!-- FAILURE -->": failure_block(fd)}  # fmt: skip
    text = template.replace("<!-- PART2 -->\n\n", part2_block(t) + "\n" if t else "")
    text = text.replace("<!-- PART2 -->", "")
    for mark, value in fill.items():
        text = text.replace(mark, value)
    dest = args.out or ROOT / "paper" / f"SUMMARY_{args.split}.md"
    dest.write_text(text, encoding="utf-8")
    print(f"written {dest} ({len(text.split())} words)")


if __name__ == "__main__":
    main()
