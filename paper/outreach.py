"""The short pieces meant for other researchers: an abstract, an outline of a five-minute talk, and a draft email.
All three are written from the analysis summaries, with the same discipline as the manuscript's tables: a sentence
that states a finding appears only if the frozen analysis licensed it, a hypothesis that failed is reported as not
confirmed, and the readings permitted for the two other models are the ones protocol section 2 fixed in advance.

    python paper/outreach.py --split heldout --fmt v3m     # after the confirmatory analysis has been run
    python paper/outreach.py --split dev --fmt v3m         # a trial on the rehearsal; every piece says so

Writes paper/ABSTRACT_<split>.md, paper/TALK_<split>.md and paper/EMAIL_<split>.md. The email is a draft for the
author to edit and send himself or herself: it holds placeholders in square brackets, says that the work is
independent and not affiliated with Google DeepMind, and promises nothing. Nothing is sent from here.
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

TITLE = "A stated rule, a significance reflex: where a medical foundation model's decisions go wrong when the evidence changes"
NOT_AFFILIATED = "Independent research; not affiliated with, endorsed by or conducted with Google or Google DeepMind."
OTHER = {"medgemma2-e4b-udq4kxl": "a second 4-bit conversion of the same model", "gemma4-e4b-udq4kxl": "the Gemma 4 E4B base model in that conversion's recipe"}


def p(x: float) -> str:
    return rt.pct(x)


def est(r: dict) -> float:
    return r["cluster"][0]


def interval(r: dict, unit: str = "") -> str:
    e, lo, hi = r["cluster"]
    return f"{p(e)}{unit}, 95% CI {p(lo)} to {p(hi)}" if (lo, hi) != (e, e) else f"{p(e)}{unit}"


class Findings:
    """The sentences the frozen analysis licenses, in plain words, each with its numbers."""

    def __init__(self, S: dict, others: dict[str, dict], fmt: str):
        self.S, self.others, self.F = S, others, fmt
        self.heldout = S.get("split") == "heldout"
        self.H1 = S.get("H1", {})
        seq = S.get("H1_sequence", [])
        self.licensed = [bool(step["licensed"]) for step in seq] + [False] * (4 - len(seq))

    def setting(self) -> str:
        S = self.S
        return (f"{S['items']['n']} patient decisions from {S['units']['clusters']} evidence clusters"
                + (", held out until a protocol was frozen and then run once" if self.heldout else " on development topics (a rehearsal, not a confirmatory result)"))

    def h1(self, lead: str = "") -> str:
        """The H1 sentence; ``lead`` (for example "On 632 decisions, ") is put in front of it."""
        S = self.S
        v1, f = est(S["v1"]["bsra"]), est(S["F"]["bsra"])
        d = interval(self.H1["difference"], " points")
        w = lead + ("w" if lead else "W")
        if self.licensed[0]:
            text = f"{w}riting each condition of the rule with its numbers before evaluating it raised BSRA from {p(v1)} to {p(f)} (difference {d})."
        else:
            text = f"{w}riting each condition of the rule before evaluating it did not raise BSRA detectably ({p(v1)} against {p(f)}; difference {d})."
        extra = []
        if self.licensed[1]:
            extra.append(f"a generic reasoning field before the answer ({p(est(S['R']['bsra']))})")
        if self.licensed[2]:
            extra.append(f"the same numbers placed side by side without the condition ({p(est(S['K']['bsra']))}), so writing the condition is what helps")
        if extra:
            text += " It also beat " + " and ".join(extra) + "."
        if self.licensed[3]:
            text += " Under it more than 90% of decisions followed the stated rule, both those that should change and those that should not."
        return text

    def failure(self) -> str:
        S = self.S
        parts = []
        H2, H3, H4, rep = S.get("H2", {}), S.get("H3", {}), S.get("H4", {}), S.get("controlled_v1")
        if H2.get("tested") and H2.get("met"):
            parts.append(f"The default format affirmed “lower limit at or above the requirement” for most requirements between the lower limit and "
                         f"the point estimate when the interval excluded zero ({p(est(H2['p_in']))}%), for fewer above the point estimate ({p(est(H2['p_out']))}%), and rarely when "
                         f"the interval included zero ({p(est(H2['p_in_lower_limit_not_above_zero']))}%).")  # fmt: skip
        if rep and rep.get("met"):
            sl = ", ".join(f"{v:.2f}" for v in rep["point_series"]["slope_by_order"].values())
            parts.append(f"On a second set of controlled intervals, fixed before it was run, the requirement at which the first comparison changes followed the point estimate "
                         f"(slopes {sl}) and not the upper limit.")  # fmt: skip
        if H3.get("tested") and H3.get("met"):
            parts.append(f"The default format affirmed “upper limit below the requirement” at only {p(est(H3['p_b']))}% of the requirements where that is true.")
        if H4.get("tested") and H4.get("met"):
            parts.append(f"Where its error could go either way it went towards the intervention ({H4['to_intervention']} of {H4['errors']}).")
        if not parts:
            return "None of the hypotheses about how the default format fails was confirmed."
        if H2.get("met") and rep and rep.get("met"):
            parts.append("In place of the stated rule the model applies the conventional reading of a trial: the result is significant and its point estimate clears "
                         "the patient's requirement.")
        return " ".join(parts)

    def unconfirmed(self) -> list[str]:
        names = {"H2": "the first comparison following the point estimate", "H3": "the second comparison being rarely affirmed",
                 "H4": "errors leaning to the intervention", "H5": "revision with the history in context"}  # fmt: skip
        out = []
        for k, what in names.items():
            h = self.S.get(k, {})
            if h.get("evaluable") is False:
                out.append(f"{what} (not evaluable)")
            elif h.get("tested") is False:
                out.append(f"{what} (not tested)")
            elif not h.get("met"):
                out.append(f"{what} (not confirmed)")
        rep = self.S.get("controlled_v1")
        if rep is not None and not rep.get("met"):
            out.append("the functional form on new controlled numbers (not replicated)")
        return out

    def h5(self) -> str:
        H5 = self.S.get("H5", {})
        if not H5 or H5.get("evaluable") is False:
            return "The sequential condition (earlier evidence and the model's own earlier answer in context) is not evaluable in this run."
        b, d = interval(H5["bsra_sequential"]), interval(H5["minus_fresh"], " points")
        if H5.get("met"):
            return f"With the earlier evidence and its own earlier answer in context the format held (BSRA {b}; {d} against a prompt without that history)."
        failed = [txt for ok, txt in ((H5.get("above_line"), "beating an answer that ignores the revised numbers"), (H5.get("not_disturbed"), "excluding a loss of 5 points"))
                  if not ok]  # fmt: skip
        return (f"With the earlier evidence and its own earlier answer in context (BSRA {b}; {d} against a prompt without that history) the criterion was not met: "
                f"{' and '.join(failed)} {'were' if len(failed) > 1 else 'was'} not established.")  # fmt: skip

    def others_text(self) -> str:
        if not self.others:
            return ""
        verdicts = {t: o.get("pattern", {}).get("verdict", "no verdict") for t, o in self.others.items()}
        bits = [f"{OTHER.get(t, t)}: {v}" for t, v in verdicts.items()]
        conv, base = verdicts.get("medgemma2-e4b-udq4kxl"), verdicts.get("gemma4-e4b-udq4kxl")
        reading = []
        if conv == "same pattern":
            reading.append("the pattern is not a property of one conversion file")
        if base == "same pattern":
            reading.append("it is not specific to the medical tuning")
        if base == "applies the rule" and conv == "same pattern":
            reading.append("the difference is attributed to the medical tuning")
        return "Probes of two other models: " + "; ".join(bits) + "." + (" By the readings fixed in advance, " + " and ".join(reading) + "." if reading else "")


def abstract(fd: Findings) -> str:
    S = fd.S
    rec = S.get("recognition", {})
    lines = [f"# {TITLE}\n", f"_{NOT_AFFILIATED}_\n"]
    if not fd.heldout:
        lines.append("**Trial on development topics: not a confirmatory result.**\n")
    text = [
        "A model that supports clinical decisions must revise exactly the decisions an evidence update affects and keep the rest.",
        "From published meta-analyses (195 questions) we built scenarios of evidence change with hypothetical patients, a deterministic reference and one rule on the "
        "95% interval of the absolute risk reduction. MedGemma 2 E4B (4-bit, local, frozen) answered with a derivation scored step by step; the endpoint was balanced "
        "selective revision accuracy (BSRA).",
        fd.h1(lead=f"On {fd.setting()}, "),
        fd.failure(),
        fd.h5(),
    ]
    if rec:
        text.append(f"The model recognised {rec['changes_recognised'][0]} of {rec['changes_recognised'][1]} real changes.")
    oth = fd.others_text()
    if oth:
        text.append(oth)
    nc = fd.unconfirmed()
    if nc:
        text.append("Not confirmed, or not tested: " + "; ".join(nc) + ".")
    text.append("This measures one failure and its remedy in one small model; it is not a clinical evaluation.")
    body = " ".join(text)
    lines.append(body)
    lines.append(f"\n_{len(body.split())} words._")
    return "\n".join(lines) + "\n"


def talk(fd: Findings) -> str:
    S = fd.S
    pos = S.get("by_position", {})
    head = "" if fd.heldout else "**Trial on development topics: not a confirmatory result.**\n\n"

    def slide(n: int, title: str, bullets: list[str], notes: str) -> str:
        return f"## Slide {n}. {title}\n\n" + "\n".join(f"- {b}" for b in bullets) + f"\n\n> Notes (about 35 seconds): {notes}\n"

    fmt_rows = [f"{name}: BSRA {p(est(S[k]['bsra']))}" for k, name in (("v1", "default object"), ("R", "reasoning field first"), ("K", "numbers side by side"), ("F", "each condition written")) if k in S]
    posA, posC = pos.get("A", {}), pos.get("C", {})
    rep = S.get("controlled_v1")
    slides = [
        slide(1, "A stated rule, a significance reflex", ["What a frozen medical foundation model does with a patient's decision when the evidence changes", "[Name], [affiliation]",
                                                        NOT_AFFILIATED],
              "One question: when a study is added, withdrawn or corrected, does the model change exactly the decisions it should, and keep the others? I will show where it goes wrong, why, and a cheap fix, all measured on one laptop under a protocol frozen before the test."),
        slide(2, "The task", ["Evidence: pooled estimate, 95% interval, absolute risk reduction at the patient's risk", "Rule: intervention if lower limit ≥ requirement; comparator if upper limit < requirement; else insufficient",
                              "Score each step: numbers read, the two comparisons, the decision", "Endpoint: BSRA = mean of correct revision and correct preservation"],
              "Each decision is a computation with a deterministic answer, so nothing needs a judge model. The model writes a small derivation, and I can see exactly which link breaks. BSRA rewards a model only if it both changes the decisions that should change and keeps the ones that should not; never changing scores fifty."),
        slide(3, "Design", ["195 questions from published meta-analyses; 2,082 evidence-change scenarios; reference recomputed in R", "MedGemma 2 E4B, 4-bit, local, weights frozen",
                            f"Developed on 36 topics; then protocol, code and every request frozen by one hash; {fd.setting()}", "Two rounds of adversarial review before the freeze"],
              "Everything was developed on a small set of topics. Then I froze the hypotheses, the code and every prompt with one hash and ran the held-out topics exactly once. The analysis refuses to run if a single hashed file changes."),
        slide(4, "The fix and its controls", [*fmt_rows, fd.h1()],
              "The default format asks for the answer fields directly. Writing each condition with its numbers before the boolean changes that. The two controls matter: a generic reasoning field and the same numbers side by side, so the effect is not just more tokens or proximity."),
        slide(5, "What the model does instead of the rule", [fd.failure(),
                                                             f"Requirement between lower limit and point estimate: default {posA.get('v1', '?')} of {posA.get('n', '?')} correct" if posA else "",
                                                             f"Requirement above the upper limit: default {posC.get('v1', '?')} of {posC.get('n', '?')} correct" if posC else ""],
              ("This is the interesting part. The model reads the numbers correctly and its decision follows its own comparisons; the comparisons are wrong in a specific way. "
               + ("It asks whether the result is significant and whether the point estimate clears the requirement: the answer tracks the point estimate, not the limit the rule names."
                  + (" That held again on fresh controlled numbers." if rep and rep.get("met") else "")
                  if S.get("H2", {}).get("met") and rep and rep.get("met") else
                  "On development topics it read the first comparison as 'significant, and the point estimate clears the requirement'; on held-out material that description was "
                  "not confirmed in full, and the slide shows what was."))),
        slide(6, "Revision in context, and other models", [fd.h5(), fd.others_text() or "No other model was analysed.",
                                                          f"Changes recognised: {S.get('recognition', {}).get('changes_recognised', ['?', '?'])[0]} of {S.get('recognition', {}).get('changes_recognised', ['?', '?'])[1]}"],
              "With its own earlier answer in context, does the model anchor? And is this a property of one file or of the medical tuning? The other two models were only probed, and the readings were fixed before the run."),
        slide(7, "Inside the model (development, descriptive)", ["The rule's comparison is linearly readable at the answer position from the middle layers on",
                                                                 "Patching: the answer is fixed at that position between layers 18 and 30",
                                                                 "The strength of 'true' follows the rule's comparison (no overlap), but does not cross one half"],
              "With open weights I can look inside. The model is not blind to the rule's comparison: the strength of its answer moves with it by a large amount. It just never moves far enough to flip the answer against the significance reading. Descriptive, on controlled prompts."),
        slide(8, "Limits and next steps", ["One 4-bit model, one rule, hypothetical patients; controlled evidence changes", "No clinician or statistician review yet",
                                           "Next: full-precision and 26B weights (script ready), other rules, review by a clinician and a statistician"],
              "This is a measurement of one failure and its remedy, not a clinical evaluation. What I would do next needs more hardware than a laptop: the same probes on the full-precision weights and the larger checkpoint. Everything, including every model output, is in the repository."),
    ]
    return f"# Five-minute talk: {TITLE}\n\n{head}" + "\n".join(s.replace("\n- \n", "\n") for s in slides)


def email(fd: Findings) -> str:
    head = "" if fd.heldout else "**Trial on development topics: do not send. The results paragraph below is not a confirmatory result.**\n\n"
    S = fd.S
    hook = fd.h1()
    fail = fd.failure()
    return f"""# Draft email (edit and send yourself; nothing is sent from here)

{head}**Subject:** MedGemma 2 and evidence that changes: a frozen-protocol evaluation (two-page read)

Dear Dr [Surname],

I am a medical student at [institution] and work independently on how medical foundation models handle changes in
evidence. I read [their paper, from docs/outreach/RESEARCHERS.md] and [one sentence on what in it this connects to].

Over the past weeks I built a benchmark from published meta-analytic data and tested MedGemma 2 E4B, run locally, on
whether it revises exactly the patient-level decisions that an evidence update affects. The hypotheses, the code and
every prompt were frozen before the held-out run, which was done once on {S['items']['n']} patient decisions. {hook}
{fail}

A two-page summary, the frozen protocol, every model output and the code are here: [link]. If you could spare 15
minutes, I would value your criticism most on [one specific question for this person, e.g. whether the effect holds
at full precision, which I could not run].

This is independent work and is not affiliated with or endorsed by Google DeepMind.

With thanks,
[Name]
"""


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--split", required=True, choices=["dev", "heldout"])
    ap.add_argument("--fmt", required=True)
    ap.add_argument("--tag", default="medgemma2-e4b-q4km")
    ap.add_argument("--other-models", nargs="*", default=["medgemma2-e4b-udq4kxl", "gemma4-e4b-udq4kxl"])
    ap.add_argument("--results-dir", type=Path, default=ROOT / "results")
    ap.add_argument("--out-dir", type=Path, default=ROOT / "paper")
    args = ap.parse_args()
    S = json.loads((args.results_dir / f"confirm_{args.split}_summary_{args.tag}.json").read_text())
    if args.split == "heldout" and not S.get("complete", False):
        raise SystemExit("the confirmatory run is not complete: there is nothing to write")
    others = {t: json.loads(q.read_text()) for t in args.other_models if (q := args.results_dir / f"confirm_{args.split}_summary_{t}.json").exists()}
    fd = Findings(S, others, args.fmt)
    for name, text in (("ABSTRACT", abstract(fd)), ("TALK", talk(fd)), ("EMAIL", email(fd))):
        dest = args.out_dir / f"{name}_{args.split}.md"
        dest.write_text(text, encoding="utf-8")
        print(f"written {dest} ({len(text.split())} words)")


if __name__ == "__main__":
    main()
