"""The short pieces meant for other researchers: an abstract, an outline of a five-minute talk, and a draft email.
All three are written from the analysis summaries through paper/findings.py, with the same discipline as the
manuscript's tables: a sentence that states a finding appears only if the frozen analysis licensed it, everything
pre-specified that did not hold is named as not confirmed in the same piece, intervals are given for both units of
inference, and the readings permitted for the two other models are the ones protocol section 2 fixed in advance.
Titles and fixed remarks that presuppose a result (a "remedy", a "significance reflex") are used only when the
verdicts support them.

    python paper/outreach.py --split heldout --fmt v3m     # after the confirmatory analysis has been run
    python paper/outreach.py --split dev --fmt v3m         # a trial on the rehearsal; every piece says so

Writes paper/ABSTRACT_<split>.md, paper/TALK_<split>.md and paper/EMAIL_<split>.md. The email is a draft for the
author to edit and send himself or herself: it holds placeholders in square brackets, says that the work is
independent and not affiliated with Google or Google DeepMind, and promises nothing. Nothing is sent from here.

For the held-out split the talk and the email also state Part II, the registered extension, from the pooled output of
its analysis (extension/results/pooled_heldout.json, through findings.Part2): one slide with a compact table and one
paragraph, each step with its stored status and a claim only for a confirmed one. Without that file, or for the
rehearsal, both are written for Part I alone, as before. The abstract is Part I's.
"""

from __future__ import annotations

import argparse
import importlib.util
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
_spec = importlib.util.spec_from_file_location("findings", ROOT / "paper" / "findings.py")
fx = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(fx)

CASES = {"heldout": "T138-withdraw_hi", "dev": "T20-withdraw_hi"}
FORMATS = (("v1", "default format"), ("R", "reasoning field before the answer"), ("K", "same numbers, no condition"), ("F", "each condition written"))


def banner(fd: fx.Findings, what: str) -> list[str]:
    out = []
    if not fd.heldout:
        out.append(f"**Trial on development topics: {what}**\n")
    if fd.amended_note():
        out.append(f"**{fd.amended_note()}**\n")
    return out


def abstract(fd: fx.Findings) -> str:
    lines = [f"# {fd.title()}\n", f"_{fx.NOT_AFFILIATED}_\n", *banner(fd, "not a confirmatory result.")]
    text = [
        "A model that supports clinical decisions must change exactly the decisions an evidence update changes and keep the rest.",
        f"From 195 questions with published meta-analytic data we built evidence-change scenarios with hypothetical patients and a stated rule: {fx.RULE_SHORT}.",
        "MedGemma 2 E4B (4-bit, run locally, weights unchanged) answered in JSON under a grammar, by default with two booleans and then the decision; the format under "
        f"test first writes each condition of the rule with its numbers (for example {fx.EXAMPLE}).",
        f"{fx.BSRA_SHORT}.",
        fd.h1(lead=f"On {fd.setting(short=True)}, "),
        fd.strongest(),
        fd.scoreboard(),
        "Evidence changes are mostly controlled perturbations of real meta-analyses, not historical events; one small model in one 4-bit conversion, one rule; not a "
        "clinical evaluation.",
    ]
    body = " ".join(x for x in text if x)
    lines.append(body)
    lines.append(f"\n_{len(body.split())} words._")
    return "\n".join(lines) + "\n"


def case_notes(rows: list[dict]) -> tuple[str, str]:
    """A count for the slide and a description of each patient of the worked example for the notes."""
    if not rows:
        return "", ""
    ok = lambda r, k: str(r.get(k, "")).strip().lower() == "true"  # noqa: E731
    v1 = sum(ok(r, "v1_after_ok") for r in rows)
    f = sum(ok(r, "v3m_after_ok") for r in rows)
    count = f"After the change: default format {v1} of {len(rows)} decisions correct, written-condition format {f} of {len(rows)}"
    notes = []
    changing = [r for r in rows if r["rule_before"] != r["rule_after"]][:1]
    staying = [r for r in rows if r["rule_before"] == r["rule_after"]][:1]
    for r in changing + staying:  # by a fixed rule: the first patient whose decision should change, then the first whose decision should stay
        moved = r["rule_before"] != r["rule_after"]
        notes.append(f"Patient {r['patient']} (baseline risk {float(r['baseline_risk']):.0f}%, requires {r['requirement']} points): the rule gives {r['rule_before']} before and "
                     f"{r['rule_after']} after, so the decision {'should change' if moved else 'should stay'}. Default format after the change: {r['v1_after']} "
                     f"({'correct' if ok(r, 'v1_after_ok') else 'wrong'}; it wrote {r['v1_after_wrote']}). Written-condition format: {r['v3m_after']} "
                     f"({'correct' if ok(r, 'v3m_after_ok') else 'wrong'}; it wrote {r['v3m_after_wrote']}).")  # fmt: skip
    return count, " ".join(notes)


def talk(fd: fx.Findings, case: str | None, part2: fx.Part2 | None = None) -> str:
    S = fd.S
    pos = S.get("by_position", {})

    def slide(n: int | str, title: str, seconds: int, bullets: list[str], notes: str) -> str:
        return f"## Slide {n}. {title}\n\n" + "\n".join(f"- {b}" for b in bullets if b) + f"\n\n> Notes (about {seconds} seconds): {notes}\n"

    def held_word(key: str) -> str:
        return f"{key} {fd.verdict(S.get(key), short=True)}"

    rows = fx.case_rows(case)
    count, patients = case_notes(rows)
    best = fd.best_line()
    fmt_rows = [f"{name}: BSRA {fd.bsra(k)}, {fd.tokens(k)} new tokens per correct decision" for k, name in FORMATS if k in S]
    posA, posC = pos.get("A", {}), pos.get("C", {})
    rep = fd.rep
    rep_word = "replication on new controlled numbers: " + ("no result" if rep is None else "replicated" if rep.get("met") else "not replicated")
    steps = S.get("steps", {}).get("v1", {})
    f1 = (f"In the default format the numbers were read correctly in {fx.p(steps['read_ok'])}% of the answers and the decision followed from the model's own two checks in "
          f"{fx.p(steps['rule_consistent'])}%. " if steps else "")  # fmt: skip
    nothing = not (fd.held("H2") or fd.held("H3") or fd.held("H4") or (rep and rep.get("met")))
    res = S.get("reasoning", {})
    arms = (("reasoning", "the model's reasoning mode, greedy"), ("reasoning, model card sampler", "reasoning mode with the model card's sampler"),
            (f"same items, {fd.F}", "the written-condition format on the same items"))  # fmt: skip
    reasoning = "; ".join(f"{name}: {res[arm]['cost']['correct']} of {res[arm]['cost']['answers']} correct at {res[arm]['cost']['generated_tokens_mean']:.0f} new tokens"
                          for arm, name in arms if arm in res and "cost" in res[arm])  # fmt: skip
    failed_here = [x for x in fd.unconfirmed(skip=("H5",)) if x.startswith(("H2", "H3", "H4", "the replication"))]
    lic = fd.licensed
    frozen_note = ("The analysis checks that hash before it reads any output." if fd.as_frozen() else fd.amended_note())
    other_bits = "; ".join(f"{fx.OTHER.get(t, t)}: {v}" for t, v in fd.other_verdicts().items())
    slides = [
        slide(1, "The question", 20,
              ["What a medical foundation model with unchanged weights does with a patient's decision when the evidence behind it changes", (f"{fx.author()['name']}, {fx.author()['affiliation']}" if fx.author() else "[Name], [affiliation]"), fx.NOT_AFFILIATED],
              "One question: when a study is added, withdrawn or corrected, does the model change exactly the decisions it should, and keep the others? I will show where the "
              "default answer goes wrong and what a change of answer format does, measured on one laptop under a protocol frozen before the test."),
        slide(2, "One patient panel, one update", 50,
              [f"Figure: `figures/out/fig_case_{case}.png`" if rows else "Worked example: figure not built yet (`figures/fig_case.py`)",
               ("Scenario chosen by a rule on reference values before any output was opened" if fd.heldout else "A development scenario") if rows else "", count],
              patients or "Describe one scenario: the studies, the pooled estimate before and after the change, four patients and what the rule gives for each."),
        slide(3, "Task, rule, score", 35,
              ["Studies → pooled estimate with 95% interval → absolute risk reduction at the patient's risk → rule → decision",
               "Rule: intervention if lower limit ≥ required benefit; comparator if upper limit < it; else insufficient",
               "BSRA: mean of correct changes and correct non-changes; never changing scores 50" + (f"; best answer that needs no model here ({best[0]}): {best[1]}" if best else "")],
              "Each decision is a computation with a deterministic answer, recomputed independently in R, so nothing needs a judge model. The model writes a small derivation in "
              "JSON: the numbers it read, the two checks as booleans, the decision. Every field has an objective label, so I can see which link breaks."),
        slide(4, "Design", 30,
              ["195 questions from published meta-analyses; 2,082 evidence-change scenarios", "MedGemma 2 E4B, 4-bit, local, weights unchanged; JSON under a grammar, reasoning off",
               f"Developed on 36 topics; protocol, code and every request then frozen by one hash; {fd.setting()}", f"Reviewed before the freeze by {fx.REVIEWED_BY}"],
              f"Everything was developed on a small set of topics. Then the hypotheses, the code and every prompt were bound by one hash, and the other topics were run once. {frozen_note}"),
        slide(5, "Where the default format goes wrong", 45,
              [f"{fx.POSITION['A'].capitalize()}: default format {posA.get('v1', '?')} of {posA.get('n', '?')} correct" if posA else "",
               f"{fx.POSITION['C'].capitalize()}: default format {posC.get('v1', '?')} of {posC.get('n', '?')} correct" if posC else "",
               "; ".join([held_word("H2"), held_word("H3"), held_word("H4"), rep_word])],
              f1 + ("None of the pre-specified descriptions of how the default format fails was confirmed; the slide shows the counts by position." if nothing else fd.failure_compact())
              + (" Not confirmed, or not tested: " + "; ".join(failed_here) + "." if failed_here else "")),
        slide(6, "The written-condition format and its controls", 45,
              [*fmt_rows, f"H1 (written-condition format minus default): {fd.verdict(fd.H1)}", f"On a subsample: {reasoning}" if reasoning else "Reasoning subsample: no result in the summary"],
              fd.h1(define=True)
              + (" Not licensed: " + "; ".join(x for x in fd.unconfirmed() if x.startswith("that ") or x.startswith("the three")) + "." if any(x.startswith(("that ", "the three")) for x in fd.unconfirmed()) else "")),
        slide(7, "History in context, and other models", 30,
              [held_word("H5") + " (earlier evidence, own earlier answer and the notice in context)", f"Pattern in this model: {fd.main_verdict()}; {other_bits}" if fd.others else "",
               fd.recognition() or "Recognition of the change: no result in the summary"],
              fd.h5(short=True) + " " + fd.others_text()),
        *([part2_slide(part2)] if part2 else []),
        slide(9 if part2 else 8, "Limits, and what I would ask", 25,
              ["One small model in one 4-bit conversion, one rule, hypothetical patients; mostly controlled perturbations of real evidence",
               "No clinician or statistician has reviewed it; the reviews so far were by language-model agents",
               "Next: the same probes at full precision and on the 26B checkpoint (script written, never run), other rules"] if not part2 else
              ["Part I: one small model in one 4-bit conversion; Part II's other medical models: these 4-bit files as fixed, not medical models in general",
               "One rule, hypothetical patients; mostly controlled perturbations of real evidence",
               "No clinician or statistician has reviewed it; the reviews so far were by language-model agents",
               "Next: other rules and other prompts"],
              ("Part I measures" if part2 else "This measures") + " one small model under one rule" + (", and one change of format that helped it" if lic[0] else "") + "; it is not a clinical evaluation. "
              + ("What I would do next needs more memory than a laptop has: the same probes on the full-precision weights and the larger checkpoint. " if not part2 else
                 f"Part II has since run the official weights at full precision, the 4-bit files of {part2.n_models()} other medical models, the larger checkpoint and "
                 "the base model (previous slide). ")
              + "Everything, including every model output, is in the repository."),
        slide("B (backup)", "Inside the model (development material, descriptive)", 35,
              ["A linear read-out at the answer position separates “true by the rule” from “true otherwise” from the middle layers on; it may be reading the strength of the answer",
               "Patching: what decides the answer reaches that position between layers 18 and 30",
               "The strength of “true” follows the rule's comparison (no overlap), but does not cross one half"],
              "With open weights one can look inside. On controlled prompts from development, the strength of the model's answer moves with the rule's comparison by a large amount "
              "and still does not flip the answer. This is descriptive: a read-out shows that information is available, not that it is used."),
    ]
    head = "".join(x + "\n" for x in banner(fd, "not a confirmatory result."))
    return f"# Five-minute talk: {fd.title()}\n\n{head}" + "\n".join(slides)


def part2_slide(t: fx.Part2) -> str:
    """Part II on one slide: how it was registered, a compact table (full precision; the other medical models; the base
    model), what did not hold, and the paragraph and the other descriptive arms as notes."""
    nh = t.not_held()
    bullets = ["Registered after Part I's results were known; frozen by hash before its own held-out run on the same decisions", t.note(),
               "Not confirmed, or not tested: " + "; ".join(nh) if nh else "Every registered step was confirmed"]  # fmt: skip
    notes = t.paragraph(head=False) + " " + t.arms()
    return ("## Slide 8. Part II: a registered extension\n\n" + "\n".join(f"- {b}" for b in bullets[:2] if b)
            + "\n\n| Part II | Status and numbers |\n| --- | --- |\n" + "\n".join(f"| {a} | {b} |" for a, b in t.rows())
            + f"\n\n- {bullets[2]}\n\n> Notes (about 45 seconds): {notes.strip()}\n")  # fmt: skip


def email(fd: fx.Findings, part2: fx.Part2 | None = None) -> str:
    S = fd.S
    head = "".join(x + "\n" for x in banner(fd, "do not send. The results paragraph below is not a confirmatory result."))
    if fd.heldout:
        run = f"Protocol, code and prompts were frozen before a single run on {S['items']['n']} held-out patient decisions."
        if fd.amended_note():
            run += " " + fd.amended_note()
    else:
        run = f"(Rehearsal on {S['items']['n']} development decisions; not a confirmatory result.)"
    results = " ".join(x for x in [fd.h1(define=True, third=False), fd.strongest(), fd.unconfirmed_line(), fd.pattern_line()] if x)
    who = fx.author()
    signature = f"{who['name']}, {who.get('role', 'medical student')}, {who['affiliation']}" if who else "[Name], medical student, [institution]"
    body = [
        "Dear Dr [Surname],",
        "[One sentence on their paper and what in it this work tests; use only what docs/outreach/RESEARCHERS.md records and the held-out analysis confirmed.] I tested "
        f"whether MedGemma 2 E4B (4-bit, run locally), answering in JSON under a grammar, applies a stated rule to updated evidence: {fx.RULE_SHORT}. {run} "
        f"{fx.BSRA_SHORT}.",
        results,
        *([part2.paragraph()] if part2 else []),
        "The evidence changes are mostly controlled perturbations of real meta-analyses and the patients are hypothetical; this is not a clinical evaluation. Summary, "
        "frozen protocol, every model output and the code: [link]. One line from you on [a question only this person can answer] would help me most.",
        f"{signature}\n{fx.NOT_AFFILIATED}",
    ]
    n = len(" ".join(body[1:-1]).split())
    return ("# Draft email (edit and send yourself; nothing is sent from here)\n\n"
            f"{head}_Each paragraph is one line, so that it pastes into a mail client without ragged breaks. Body: {n} words._\n\n"
            "**Subject:** MedGemma 2 E4B applying a stated rule to updated evidence: " + ("frozen-protocol results" if fd.as_frozen() else "results (amended analysis)")
            + "\n\n" + "\n\n".join(body) + "\n")  # fmt: skip


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--split", required=True, choices=["dev", "heldout"])
    ap.add_argument("--fmt", required=True)
    ap.add_argument("--tag", default="medgemma2-e4b-q4km")
    ap.add_argument("--other-models", nargs="*", default=list(fx.OTHER_TAGS))
    ap.add_argument("--results-dir", type=Path, default=ROOT / "results")
    ap.add_argument("--out-dir", type=Path, default=ROOT / "paper")
    ap.add_argument("--case", help="scenario of the worked example on slide 2 (default: the one fixed for the split)")
    ap.add_argument("--amended", action="store_true", help="write the pieces from the amended analysis stored beside the frozen one")
    ap.add_argument("--part2", type=Path, help="Part II's pooled output (default: extension/results/pooled_heldout.json; held-out split only)")
    args = ap.parse_args()
    S, others = fx.load(args.results_dir, args.split, args.tag, args.other_models, amended=args.amended)
    if args.split == "heldout" and not S.get("complete", False):
        raise SystemExit("the confirmatory run is not complete: there is nothing to write")
    P = fx.load_part2(args.split, args.part2)
    t = fx.Part2(P) if P else None
    fx.check(S, args.fmt)
    fd = fx.Findings(S, others, args.fmt)
    # the worked example is read from the repository's figure table: a trial on other summaries gets it only if asked for
    default_results = args.results_dir.resolve() == (ROOT / "results").resolve()
    case = args.case or (CASES[args.split] if default_results else None)
    for name, text in (("ABSTRACT", abstract(fd)), ("TALK", talk(fd, case, t)), ("EMAIL", email(fd, t))):
        dest = args.out_dir / f"{name}_{args.split}.md"
        dest.write_text(text, encoding="utf-8")
        print(f"written {dest} ({len(text.split())} words)")


if __name__ == "__main__":
    main()
