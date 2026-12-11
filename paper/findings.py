"""What the frozen analysis licenses, as sentences. One source for the two-page summary, the abstract, the talk,
the draft email and section 7, so that no two pieces can say different things about the same verdict.

Every method reads the summary that analysis/confirm.py stored and nothing else. The rules, from protocol section 6:

  * a sentence of H1's fixed order appears as a claim only if the order licensed it; when the ingredient sentence is
    not licensed, the gain is stated for the format, with no claim about what in it helps;
  * the contrast with the generic reasoning field is always reported, in the analysis's own words (more accurate,
    less accurate, not distinguished);
  * a hypothesis that failed, was not tested or was not evaluable is named as such in every piece that reports the
    ones that held;
  * every interval is given for both units of inference and at the level its criterion uses (95% for H1 and its
    further sentences, 98.75% for H2 to H5);
  * the readings of the two other models are those protocol section 2 fixed, and they presuppose that the main
    model itself shows the pattern.

Names for a reader who has not seen the protocol: "the default format" is v1 (the numbers read, two booleans, the
decision), "the written-condition format" is v3m, "the same numbers side by side without the condition" is v3mn, "a
reasoning field before the answer" is v1r; "the lower-limit check" is comparison a and "the upper-limit check" is
comparison b.
"""

from __future__ import annotations

import csv
import importlib.util
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
_spec = importlib.util.spec_from_file_location("results_tables", ROOT / "paper" / "results_tables.py")
rt = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(rt)

TITLE_SPECIFIC = "A stated rule, a significance reflex: where a medical foundation model's decisions go wrong when the evidence changes"
TITLE_NEUTRAL = "Revising the right decisions when the evidence changes: a frozen-protocol test of a medical foundation model"
NOT_AFFILIATED = "Independent research; not affiliated with, endorsed by or conducted with Google or Google DeepMind."
OTHER_TAGS = ("medgemma2-e4b-udq4kxl", "gemma4-e4b-udq4kxl")
OTHER = {"medgemma2-e4b-udq4kxl": "a second 4-bit conversion of MedGemma 2 E4B", "gemma4-e4b-udq4kxl": "the Gemma 4 E4B base model"}
RULE = ("intervention if the lower 95% limit of the absolute risk reduction is at or above the patient's required benefit, comparator if the upper limit is "
        "below it, otherwise insufficient")  # fmt: skip
RULE_SHORT = "intervention if the lower 95% limit of the absolute risk reduction reaches the patient's required benefit, comparator if the upper limit is below it, otherwise insufficient"
BSRA_SHORT = "BSRA averages correct changes and correct non-changes (never changing scores 50)"
BSRA = "BSRA, the mean of two shares of correct decisions at the revised version: among the decisions that should change, and among those that should stay (never changing scores 50)"  # fmt: skip


def author() -> dict:
    """The author's name, affiliation and role from paper/author.json; empty if the file is not there."""
    path = Path(__file__).resolve().parent / "author.json"
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
EXAMPLE = "“8.0 >= 9.5”"
REVIEWED_BY = "language-model agents briefed by the author (not independent experts)"
WORDS = {"heldout": ("confirmed", "not confirmed"), "dev": ("criterion met on development topics", "criterion not met on development topics")}
POSITION = {"A": "requirement between the lower limit and the point estimate, lower limit above zero", "B": "the same, lower limit not above zero",
            "C": "requirement above the upper limit", "D": "requirement between the point estimate and the upper limit", "E": "requirement at or below the lower limit"}  # fmt: skip
# what each hypothesis tests, in the words of the sentence it licenses (protocol section 6)
H_TESTS = {
    "H2": "in intervals that exclude zero, the lower-limit check is wrongly affirmed for most requirements between the lower limit and the point estimate, for fewer "
          "than half of those above it, and more often than in intervals that include zero",
    "H3": "the upper-limit check is affirmed for fewer than half of the requirements that lie above the upper limit",
    "H4": "where the default format errs on an item whose evidence is insufficient, it errs towards the intervention",
    "H5": "with the earlier evidence, its own earlier answer and the update notice in context, the written-condition format does better than the answer that gives, "
          "for each kind of update and earlier decision, the revised decision most frequent in development (not the best answer that ignores the revised numbers), "
          "and loses no more than 5 points of BSRA against a prompt without that history",
}  # fmt: skip
H_SHORT = {"H2": "the lower-limit check on real evidence", "H3": "the upper-limit check affirmed for fewer than half of the requirements above the upper limit",
           "H4": "errors on items with insufficient evidence leaning to the intervention", "H5": "revision with the history in context"}  # fmt: skip
ARMS = {"v1b": "the lower-limit field under another name", "v1c": "its definition written with >=", "v1s": "the two checks asked in the other order",
        "neutral": "the same numbers as a manufacturing problem, with no clinical word"}  # fmt: skip
FURTHER = {1: "that the written-condition format is more accurate than a generic reasoning field", 2: "that writing the condition is what helps",
           3: "that more than 90% of decisions follow the rule under the written-condition format"}  # fmt: skip


def p(x: float) -> str:
    return rt.pct(x)


def est(r: dict) -> float:
    return r["cluster"][0]


def iv(r: dict, level: str, unit: str = "", paren: bool = True) -> str:
    """An estimate with its interval under both units of inference, at the level its criterion uses. With ``paren``
    false the interval follows a semicolon, for use inside a parenthesis."""
    e, lo, hi = r["cluster"]
    _, lo2, hi2 = r["review"]
    if e != e:
        return "n/a"

    def flat(a: float, b: float) -> bool:
        return a != a or (a, b) == (e, e)

    if flat(lo, hi) and flat(lo2, hi2):
        return f"{p(e)}{unit}"
    inner = f"{level} interval {p(lo)} to {p(hi)} by evidence cluster, {p(lo2)} to {p(hi2)} by source review"
    return f"{p(e)}{unit} ({inner})" if paren else f"{p(e)}{unit}; {inner}"


def load(results_dir: Path, split: str, tag: str, other_tags: list[str] | tuple[str, ...], amended: bool = False) -> tuple[dict, dict[str, dict | None]]:
    """The main summary and, for every expected other model, its summary or None if the file is missing.

    An amended analysis is stored beside the frozen summary under another name. If one exists, the pieces are not
    written from the frozen summary as if nothing had happened: the caller has to say which one is meant."""
    plain = results_dir / f"confirm_{split}_summary_{tag}.json"
    alt = results_dir / f"confirm_{split}_summary_{tag}_amended.json"
    if alt.exists() and not amended:
        raise SystemExit(f"an amended analysis exists ({alt.name}): pass --amended to write the pieces from it, or say why the frozen one is meant and move it away")
    if amended and not alt.exists():
        raise SystemExit(f"--amended was given but {alt.name} does not exist")
    S = json.loads((alt if amended else plain).read_text())
    others: dict[str, dict | None] = {}
    for t in other_tags:
        q = results_dir / f"confirm_{split}_summary_{t}.json"
        others[t] = json.loads(q.read_text()) if q.exists() else None
    return S, others


def check(S: dict, fmt: str) -> None:
    """Stop on a summary from which the pieces could not be written without contradicting each other."""
    if S.get("H1") and not S.get("H1_sequence"):
        raise SystemExit("stale summary: H1 is present and H1_sequence is not; run the frozen analysis again")
    if S.get("format") and S["format"] != fmt:
        raise SystemExit(f"the summary was written for format {S['format']}, not for {fmt}")


def planned(split: str, stage: str) -> int | None:
    """The number of calls the stored plan holds for a stage, or None if the plan does not say."""
    path = ROOT / "benchmark" / f"confirm_plan_{split}.json"
    try:
        plan = json.loads(path.read_text())
    except (OSError, json.JSONDecodeError):
        return None
    stages = (plan.get("body") or plan).get("stages") or {}
    n = (stages.get(stage) or {}).get("n")
    return int(n) if isinstance(n, int) else None


def case_rows(case: str | None) -> list[dict]:
    """The patients of the worked example, from the table figures/fig_case.py wrote beside its figure (empty if absent).
    """
    path = ROOT / "figures" / "out" / f"fig_case_{case}.csv"
    if not case or not path.exists():
        return []
    with open(path, encoding="utf-8", newline="") as fh:
        return [r for r in csv.DictReader(fh) if r.get("patient")]


class Findings:
    """The sentences the frozen analysis licenses, in plain words, each with its numbers."""

    def __init__(self, S: dict, others: dict[str, dict | None], fmt: str):
        self.S, self.others, self.F = S, others, fmt
        self.K = S.get("control_format", "the control format")
        self.split = S.get("split", "heldout")
        self.heldout = self.split == "heldout"
        self.H1 = S.get("H1", {})
        self.seq = S.get("H1_sequence", [])
        pad = [False] * (4 - len(self.seq))
        self.licensed = [bool(step.get("licensed")) for step in self.seq] + pad
        self.criterion = [bool(step.get("criterion_met")) for step in self.seq] + pad
        self.rep = S.get("controlled_v1")
        self.words = WORDS[self.split]

    # ------------------------------------------------------------------ status of the analysis itself
    def amended_note(self) -> str:
        """A banner for every piece when the summary is not the frozen analysis's. The frozen analysis always records
        that it was; a held-out summary without that record did not come from it."""
        fa = self.S.get("frozen_analysis")
        if fa is None:
            return "The summary does not record that the analysis was the frozen one." if self.heldout else ""
        if fa.get("as_frozen"):
            return ""
        problems = fa.get("problems")
        problems = "; ".join(str(x) for x in problems) if isinstance(problems, list) else str(problems)
        return f"Amended analysis, not the frozen one ({fa.get('amended')}): {problems}."

    def as_frozen(self) -> bool:
        return self.amended_note() == ""

    def verdict(self, h: dict | None, short: bool = False) -> str:
        """The protocol's word for a hypothesis; with ``short`` the reason for "not tested" or "not evaluable" is left out."""
        if not h:
            return "no result" if short else "no result in the summary"
        if h.get("evaluable") is False:
            return "not evaluable" if short else f"not evaluable ({h.get('why') or 'no reason recorded'})"
        if h.get("tested") is False:
            return "not tested" if short else f"not tested ({h.get('why') or 'too few contributing units'})"
        return self.words[0] if h.get("met") else self.words[1]

    def held(self, key: str) -> bool:
        h = self.S.get(key, {})
        return bool(h) and h.get("evaluable") is not False and h.get("tested") is not False and bool(h.get("met"))

    def specific(self) -> bool:
        """Whether the development description of the lower-limit check held: H2 on real evidence and the replication.
        """
        return bool(self.heldout and self.held("H2") and self.rep and self.rep.get("met"))

    def title(self) -> str:
        return TITLE_SPECIFIC if self.specific() else TITLE_NEUTRAL

    def setting(self, short: bool = False) -> str:
        S = self.S
        n, c = S["items"]["n"], S["units"]["clusters"]
        if self.heldout and short:
            return f"{n} held-out patient decisions ({c} evidence clusters), run once under a protocol frozen beforehand"
        if self.heldout:
            return f"{n} held-out patient decisions from {c} evidence clusters (topics that share studies count as one cluster), run once under a protocol frozen beforehand"
        return f"{n} patient decisions from {c} evidence clusters on development topics (a rehearsal, not a confirmatory result)"

    def where(self) -> str:
        return "held-out topics" if self.heldout else "these development topics"

    # ------------------------------------------------------------------ numbers
    def bsra(self, key: str) -> str:
        return p(est(self.S[key]["bsra"])) if key in self.S else "n/a"

    def tokens(self, key: str) -> str:
        ways = {"v1": "v1", "R": "v1r", "K": self.K, "F": self.F}
        c = {c["way"]: c for c in self.S.get("cost", [])}.get(ways[key], {})
        v = c.get("generated_tokens_per_correct_decision")
        return f"{v:.0f}" if isinstance(v, (int, float)) and v == v else "n/a"

    def best_line(self) -> tuple[str, str] | None:
        lines = self.S.get("reference_lines", {})
        if not lines:
            return None
        name, v = max(lines.items(), key=lambda kv: kv[1][2] if kv[1][2] == kv[1][2] else -1)
        return name, p(v[2])

    # ------------------------------------------------------------------ H1 and its fixed order
    def h1(self, lead: str = "", define: bool = False, third: bool = True) -> str:
        """The H1 sentences (see ``_h1``), followed, when H1 was tested and not confirmed, by the contrast with the
        generic reasoning field in the protocol's words, so that no piece is silent about it."""
        text = self._h1(lead, define, third)
        if self.H1 and self.H1.get("tested") is not False and not self.licensed[0] and self.generic_verdict():
            text += " " + self.generic_verdict()
        return text

    def _h1(self, lead: str = "", define: bool = False, third: bool = True) -> str:
        """The H1 sentences. ``lead`` (for example "On 632 decisions, ") is put in front; ``define`` adds an example of
        a written condition for a reader who has not been told what the format is; with ``third`` false the third
        further sentence (the 90% levels) is left out when it is licensed, for a short piece.
        """
        S, H1 = self.S, self.H1
        if not H1 or "v1" not in S or "F" not in S:
            return "The primary comparison has no result in the summary."
        v1, f = self.bsra("v1"), self.bsra("F")
        d = iv(H1["difference"], "95%", " points", paren=False)
        eg = f" (for example {EXAMPLE})" if define else ""

        def start(s: str) -> str:
            return lead + s if lead else s[0].upper() + s[1:]

        if H1.get("tested") is False:
            return start(f"the primary hypothesis was not tested ({H1.get('why') or 'too few contributing units'}); BSRA was {v1} in the default format and {f} in the "
                         f"written-condition format{eg}.")  # fmt: skip
        if not self.licensed[0]:
            return start(f"a format that writes each condition of the rule with its numbers{eg} before evaluating it did not raise BSRA detectably ({v1} in the default "
                         f"format against {f}; difference {d}).")  # fmt: skip
        one = "in prompts showing one version of the evidence, "
        if self.licensed[2]:
            text = [start(f"{one}writing each condition of the rule with its numbers{eg} before evaluating it raised BSRA from {v1} to {f} (difference {d}).")]
        else:
            text = [start(f"{one}a format that writes each condition of the rule with its numbers{eg} before evaluating it raised BSRA from {v1} to {f} (difference {d}).")]
        R, K = self.bsra("R"), self.bsra("K")
        gc = S.get("generic_contrast", {})
        if self.licensed[1] and self.licensed[2]:
            text.append(f"It was more accurate than a reasoning field before the answer ({R}) and than the same numbers placed side by side without the condition ({K}), "
                        "so writing the condition is what helps.")  # fmt: skip
        else:
            if self.licensed[1]:
                text.append(f"It was more accurate than a reasoning field before the answer ({R}).")
            elif gc:
                if "less accurate" in gc.get("verdict", ""):
                    text.append(f"It was less accurate than a reasoning field before the answer ({R}).")
                else:
                    text.append(f"It was not distinguished from a reasoning field before the answer ({R}): it is one sufficient remedy among those tried, at "
                                f"{self.tokens('F')} new tokens per correct decision against {self.tokens('R')}.")  # fmt: skip
            if "K" in S:
                if self.criterion[2]:
                    text.append(f"Its difference from the same numbers placed side by side without the condition ({K}) met its own criterion, but in the fixed order of "
                                "the protocol no claim about which part of the format helps is licensed.")  # fmt: skip
                else:
                    text.append(f"It was not shown to be more accurate than the same numbers placed side by side without the condition ({K}), so no claim is made about "
                                "which part of the format helps.")  # fmt: skip
        if self.licensed[3] and third:
            text.append("Under it more than 90% of the decisions followed the stated rule, among those that should change and among those that should not.")
        return " ".join(text)

    def sentence_states(self) -> list[tuple[str, str]]:
        """Each sentence of H1's fixed order with its state, in the protocol's words."""
        out = []
        for i, step in enumerate(self.seq):
            if step.get("licensed"):
                state = "licensed"
            elif step.get("criterion_met"):
                state = "criterion met, not licensed (an earlier sentence failed)"
            else:
                state = "criterion not met" if i else self.words[1]
            out.append((step.get("sentence", ""), state))
        return out

    def generic_verdict(self) -> str:
        """The contrast with the generic reasoning field when the first further sentence is not licensed, as protocol
        section 6 words it: "less accurate", or "not distinguished" with the format described as one sufficient remedy
        among those tried and its cost (the latter only if H1 itself held, since otherwise it is no remedy). A contrast
        whose own criterion was met after an earlier sentence failed is not stated as a finding: the list of sentences
        already shows it as "criterion met, not licensed"."""
        gc = self.S.get("generic_contrast")
        if not gc or self.licensed[1] or self.H1.get("tested") is False:
            return ""
        v = gc.get("verdict", "")
        if "more accurate" in v:
            return ""
        word = "less accurate than" if "less accurate" in v else "not distinguished from"
        text = f"The written-condition format was {word} a generic reasoning field before the answer ({self.bsra('F')} against {self.bsra('R')})"
        if word == "not distinguished from" and self.licensed[0]:
            text += f"; it is one sufficient remedy among those tried, at {self.tokens('F')} new tokens per correct decision against {self.tokens('R')}"
        return text + "."

    # ------------------------------------------------------------------ how the default format fails
    def h2_sentence(self) -> str:
        H2 = self.S["H2"]
        return (f"In the default format, on the real evidence of {self.where()}, the lower-limit check (“lower limit ≥ requirement”) was wrongly affirmed for most "
                f"requirements between the lower limit and the point estimate when the interval excluded zero ({p(est(H2['p_in']))}%), for fewer than half of those above "
                f"the point estimate ({p(est(H2['p_out']))}%), and less often when the interval included zero ({p(est(H2['p_in_lower_limit_not_above_zero']))}%).")  # fmt: skip

    def wording_arms(self) -> tuple[list[str], list[str]]:
        """The wording arms of the second controlled set in which the four conditions hold, and those in which they do not."""
        held, failed = [], []
        for k, v in sorted(self.S.items()):
            if k.startswith("controlled_") and k != "controlled_v1" and isinstance(v, dict):
                (held if v.get("met") else failed).append(k[len("controlled_") :])
        return held, failed

    def arms_restriction(self) -> str:
        """The reading protocol section 6 fixes when a wording arm fails: the finding is stated for the benchmark's wording only."""
        held, failed = self.wording_arms()
        if not failed:
            return ""
        text = "This is stated for the benchmark's wording only: the four conditions did not all hold under " + "; ".join(ARMS.get(a, a) for a in failed)
        return text + (" (they held under " + "; ".join(ARMS.get(a, a) for a in held) + ")." if held else ".")

    def arms_clause(self) -> str:
        """The restriction if an arm failed; otherwise one sentence saying that every arm held (nothing if there is none)."""
        held, failed = self.wording_arms()
        if failed:
            return self.arms_restriction()
        return ("The four conditions also held under every other wording tried (" + "; ".join(ARMS.get(a, a) for a in held) + ").") if held else ""

    def rep_sentence(self, arms: bool = True) -> str:
        sl = ", ".join(f"{v:.2f}" for v in self.rep["point_series"]["slope_by_order"].values())
        text = (f"On a second set of controlled intervals, fixed before it was run, the requirement at which the default format's answer to the lower-limit check changes "
                f"followed the point estimate (slopes {sl}) and not the upper limit (a pre-specified replication on the author's numbers, with no error rate).")  # fmt: skip
        clause = self.arms_clause() if arms else self.arms_restriction()
        return text + (" " + clause if clause else "")

    def h3_sentence(self) -> str:
        H3 = self.S["H3"]
        return (f"In the default format the upper-limit check (“upper limit < requirement”) was affirmed for fewer than half of the requirements above the upper limit, "
                f"where it is true ({p(est(H3['p_b']))}%).")  # fmt: skip

    def h4_sentence(self) -> str:
        H4 = self.S["H4"]
        return f"Where the default format erred on an item whose evidence is insufficient, it erred towards the intervention ({H4['to_intervention']} of {H4['errors']})."

    def reading_sentence(self) -> str:
        return ("In the default format, then, the lower-limit check behaves as the conventional reading of a trial would: the result is significant and its point "
                "estimate clears the patient's requirement.")  # fmt: skip

    def failure(self) -> str:
        """Every confirmed description of how the default format fails; one sentence saying so if none was."""
        parts = []
        if self.held("H2"):
            parts.append(self.h2_sentence())
        if self.rep and self.rep.get("met"):
            parts.append(self.rep_sentence())
        if self.held("H3"):
            parts.append(self.h3_sentence())
        if self.held("H4"):
            parts.append(self.h4_sentence())
        if not parts:
            return "None of the pre-specified descriptions of how the default format fails was confirmed."
        if self.held("H2") and self.rep and self.rep.get("met"):
            parts.append(self.reading_sentence())
        return " ".join(parts)

    def strongest(self) -> str:
        """The strongest confirmed description of the failure in one sentence with its numbers, for a short piece."""
        if self.held("H2") and self.rep and self.rep.get("met"):
            H2 = self.S["H2"]
            text = (f"In the default format, on the real evidence of {self.where()}, the lower-limit check (“lower limit ≥ requirement”) was wrongly affirmed for "
                    f"{p(est(H2['p_in']))}% of the requirements between the lower limit and the point estimate when the interval excluded zero, for "
                    f"{p(est(H2['p_out']))}% of those above the point estimate and for {p(est(H2['p_in_lower_limit_not_above_zero']))}% when the interval included zero; "
                    "on a second set of controlled intervals the change of answer followed the point estimate (a pre-specified replication, with no error rate).")  # fmt: skip
            return text + (" " + self.arms_restriction() if self.arms_restriction() else "")
        if self.held("H3"):
            return self.h3_sentence()
        if self.held("H2"):
            return self.h2_sentence()
        if self.rep and self.rep.get("met"):
            return self.rep_sentence(arms=False)
        if self.held("H4"):
            return self.h4_sentence()
        return "None of the pre-specified descriptions of how the default format fails was confirmed."

    def failure_compact(self) -> str:
        """The confirmed descriptions of the failure in as few sentences as they need, for the abstract."""
        parts = []
        if self.held("H2") and self.rep and self.rep.get("met"):
            parts.append(self.strongest())
        elif self.held("H2"):
            parts.append(self.h2_sentence())
        elif self.rep and self.rep.get("met"):
            parts.append(self.rep_sentence())
        if self.held("H3"):
            parts.append(self.h3_sentence())
        if self.held("H4"):
            parts.append(self.h4_sentence())
        return " ".join(parts) if parts else "None of the pre-specified descriptions of how the default format fails was confirmed."

    def unconfirmed(self, skip: tuple[str, ...] = ()) -> list[str]:
        """Everything pre-specified that did not hold, each named by what it tests and with the protocol's word for its state."""
        out = []
        if self.H1 and self.H1.get("tested") is False:
            out.append("the three further sentences about the written-condition format: not tested, since H1 was not")
        elif self.H1:
            for i in (1, 2, 3):
                if not self.licensed[i]:
                    state = "criterion met, not licensed" if self.criterion[i] else "criterion not met"
                    out.append(f"{FURTHER[i]}: {state}" + ("" if self.licensed[0] else " (H1 was not confirmed)"))
        for k, what in H_SHORT.items():
            if k in skip:
                continue
            h = self.S.get(k)
            if not self.held(k):
                out.append(f"{k} ({what}): {self.verdict(h)}")
        if self.rep is None:
            out.append("the replication of the functional form on new controlled numbers: no result in the summary")
        elif not self.rep.get("met"):
            out.append("the replication of the functional form on new controlled numbers: not replicated")
        else:
            failed = self.wording_arms()[1]
            if failed:
                out.append("the replication under other wordings (" + "; ".join(ARMS.get(a, a) for a in failed) + "): the four conditions did not all hold")
        return out

    def scoreboard(self) -> str:
        """Every secondary hypothesis, the replication and the other models with the protocol's word for each, confirmed
        or not, in one sentence. Reasons are left to the summary and section 7."""
        names = {"H2": "lower-limit check on real evidence", "H3": "upper-limit check affirmed for under half of the requirements where it is true",
                 "H4": "errors on insufficient-evidence items lean to the intervention", "H5": "history in context"}  # fmt: skip
        bits = [f"{k} ({what}) {self.verdict(self.S.get(k), short=True)}" for k, what in names.items()]
        failed_arms = self.wording_arms()[1]
        held_word = "held (no error rate" + ("; in the benchmark's wording only, not under: " + ", ".join(ARMS.get(a, a) for a in failed_arms) if failed_arms else "") + ")"
        bits.append("replication on new controlled numbers " + ("has no result" if self.rep is None else held_word if self.rep.get("met") else "did not hold"))
        if self.H1 and self.licensed[0] and not self.licensed[3]:
            bits.append(f"{FURTHER[3]}: {'criterion met, not licensed' if self.criterion[3] else 'criterion not met'}")
        text = "Secondary hypotheses: " + "; ".join(bits) + "."
        return text + (" " + self.pattern_line() if self.pattern_line() else "")

    def pattern_line(self) -> str:
        """The verdict fixed in advance for the probe pattern of each model, and the reading it permits, in one or two
        sentences; nothing where there is no verdict to give (a rehearsal without the other models)."""
        if not (self.others and (self.heldout or any(o is not None for o in self.others.values()))):
            return ""
        short = {"medgemma2-e4b-udq4kxl": "second 4-bit conversion", "gemma4-e4b-udq4kxl": "Gemma 4 E4B base model"}
        v = self.other_verdicts()
        text = f"Probe pattern by verdicts fixed in advance: this model, {self.main_verdict()}; " + "; ".join(f"{short.get(t, t)}, {x}" for t, x in v.items()) + "."
        readings = self.other_readings()
        if readings:
            text += " Permitted reading: " + " and ".join(readings) + " (4-bit conversion in general is not excluded)."
        return text

    def unconfirmed_line(self, skip: tuple[str, ...] = ()) -> str:
        nc = self.unconfirmed(skip)
        return ("Not confirmed, or not tested: " + "; ".join(nc) + ".") if nc else ""

    # ------------------------------------------------------------------ H5
    def h5(self, short: bool = False) -> str:
        H5 = self.S.get("H5", {})
        ctx = "With the earlier evidence, its own earlier answer and the update notice in context"
        if not H5:
            return "Revision with the history in context (H5) has no result in the summary."
        if H5.get("evaluable") is False:
            return f"Revision with the history in context (H5) was not evaluable: {H5.get('why') or 'no reason recorded'}."
        b, d = iv(H5["bsra_sequential"], "98.75%"), iv(H5["minus_fresh"], "98.75%", " points")
        line = p(H5["line"][2])
        scored = f"{ctx}, the written-condition format scored a BSRA of {b}; the difference from a prompt without that history was {d}."
        if H5.get("tested") is False:
            return f"{scored} H5 was not tested ({H5.get('why') or 'too few contributing units'})."
        if H5.get("met") and short:
            return (f"{ctx}, the written-condition format lost no more than 5 points of BSRA (difference {iv(H5['minus_fresh'], '98.75%', ' points', paren=False)}) and did "
                    f"better than an answer built only from the kind of update and the earlier decision ({p(est(H5['bsra_sequential']))} against {line}).")  # fmt: skip
        if H5.get("met"):
            return (f"{scored} It did better than an answer built only from the kind of update and the earlier decision, which scores {line}, and lost no more than 5 points "
                    "of BSRA against a prompt without that history.")  # fmt: skip
        failed = []
        if not H5.get("above_line"):
            failed.append(f"it was not shown to do better than an answer built only from the kind of update and the earlier decision, which scores {line}")
        if not H5.get("not_disturbed"):
            few = "not decided" in str(H5.get("how", {}).get("not_disturbed", ""))
            failed.append("a loss of 5 points of BSRA could not be excluded" + (" (too few units contribute to decide it)" if few else ""))
        return f"{scored} Verdict on H5: {self.words[1]}, because {' and '.join(failed)}."

    def h5_numbers(self) -> str:
        """The numbers behind H5 in one sentence, for a piece that states the verdict elsewhere."""
        H5 = self.S.get("H5", {})
        if not H5 or H5.get("evaluable") is False or "minus_fresh" not in H5:
            return ""
        return (f"H5 in numbers: with the history in context the written-condition format scored a BSRA of {p(est(H5['bsra_sequential']))}; the difference from a prompt "
                f"without it was {iv(H5['minus_fresh'], '98.75%', ' points')}; the answer built only from the kind of update and the earlier decision scores {p(H5['line'][2])}.")  # fmt: skip

    # ------------------------------------------------------------------ recognition, other models
    def recognition(self) -> str:
        rec = self.S.get("recognition")
        if not rec:
            return ""
        return (f"Asked what a notice changes, the model recognised {rec['changes_recognised'][0]} of {rec['changes_recognised'][1]} notices that changed the evidence "
                f"and {rec['controls_recognised'][0]} of {rec['controls_recognised'][1]} that did not.")  # fmt: skip

    def other_verdicts(self) -> dict[str, str]:
        """The verdict of protocol section 2 for every expected other model; a missing file or pattern is said to be
        missing.
        """
        out = {}
        for t, o in self.others.items():
            out[t] = "result missing" if o is None else o.get("pattern", {}).get("verdict") or "result missing"
        return out

    def main_verdict(self) -> str:
        return self.S.get("pattern", {}).get("verdict") or "result missing"

    def other_readings(self) -> list[str]:
        """The readings protocol section 2 permits. Each presupposes that the main model itself shows the pattern."""
        v = self.other_verdicts()
        conv, base, main = v.get("medgemma2-e4b-udq4kxl"), v.get("gemma4-e4b-udq4kxl"), self.main_verdict()
        if main != "same pattern":
            return []
        out = []
        if conv == "same pattern":
            out.append("the pattern is not a property of one conversion file")
        if base == "same pattern":
            out.append("the pattern is not specific to the medical tuning")
        if base == "applies the rule" and conv == "same pattern":
            out.append("the difference between the base model and the medical model is attributed to the medical tuning")
        return out

    def others_text(self) -> str:
        if not self.others:
            return ""
        if not self.heldout and all(o is None for o in self.others.values()):
            return "The two other models were not part of the rehearsal."
        v = self.other_verdicts()
        bits = [f"{OTHER.get(t, t)}, {x}" for t, x in v.items()]
        text = f"By the verdicts fixed in advance for the default format's probes: this model, {self.main_verdict()}; " + "; ".join(bits) + "."
        readings = self.other_readings()
        if readings:
            return text + " Permitted reading: " + " and ".join(readings) + "; nothing here excludes 4-bit conversion in general as a cause."
        return text + " No conclusion is drawn from the other models."


# ---------------------------------------------------------------------- Part II: the registered extension
# Part II's results, read from the pooled output of the registered analysis (extension/analyse.py) and from nothing
# else but the models' display names. A step's claim is written only when the analysis stored its status as
# "confirmed" and its stored sentence is the protocol's (docs/EXTENSION_PROTOCOL.md section 5); every other step is
# given its stored status and its numbers. Without the file every piece is written for Part I alone, as before.
PART2_DIR = ROOT / "extension" / "results"
PART2_WORDS = {"Q1": "at full precision format v3m is more accurate than the default by ", "X1": "across the 4-bit conversions of ",
               "Q3": "the 4-bit conversion and the official weights agree within 5 points of BSRA in format ",
               "G": "the default format's failure and its repair are also present in the base model; nothing found here is specific to medical tuning"}  # fmt: skip


def load_part2(split: str, path: Path | None = None) -> dict | None:
    """The pooled output of Part II's analysis for the held-out pieces; None for the rehearsal or when it is absent."""
    path = path or PART2_DIR / "pooled_heldout.json"
    return json.loads(path.read_text(encoding="utf-8")) if split == "heldout" and path.exists() else None


def ci(r: dict, level: str) -> str:
    """An estimate in points with its interval under both units, compact, for a table cell."""
    (e, lo, hi), (_, lo2, hi2) = r["cluster"], r["review"]
    return f"{p(e)} points ({level}: {p(lo)} to {p(hi)} by cluster, {p(lo2)} to {p(hi2)} by review)"


class Part2:
    """What Part II's analysis licenses and what it does not, in plain words, each with its numbers."""

    def __init__(self, P: dict, names_dir: Path = PART2_DIR):
        self.P, self.A, self.B, self.D, self.names_dir = P, P["families"]["A"], P["families"]["B"], P.get("descriptive", {}), names_dir

    @staticmethod
    def open_(x) -> bool:
        return isinstance(x, dict) and x.get("status") == "open"

    def name(self, tag: str) -> str:
        try:
            return json.loads((self.names_dir / f"summary_{self.P.get('split', 'heldout')}_{tag}.json").read_text(encoding="utf-8"))["name"]
        except (OSError, KeyError, ValueError):
            return tag

    def ok(self, fam: dict, key: str) -> bool:
        """Confirmed by the stored status, with the stored sentence checked against the protocol's words."""
        step = fam.get(key, {})
        if self.open_(fam) or step.get("status") != "confirmed":
            return False
        words = PART2_WORDS.get(key.split("_")[0])
        if words and not step.get("sentence", "").startswith(words):
            raise SystemExit(f"Part II: the stored sentence of {key} is not the protocol's: {step.get('sentence')!r}")
        return True

    def state(self, fam: dict, key: str) -> str:
        s = fam.get(key, {})
        st = "open" if self.open_(fam) else s.get("status", "no result")
        return f"{st} (not reached)" if st == "not tested" and s.get("reached") is False else st

    def n_models(self) -> int:
        return len(self.B.get("X1", {}).get("models", []))

    def note(self) -> str:
        """A banner when the pooled output is not the registered analysis as frozen."""
        a = self.P.get("analysis", {})
        bits = ([f"an amended analysis ({a['amended']})"] if a.get("amended") else []) + (
            ["the plan's hash is not the registered one"] if a.get("extension_plan_sha256") != a.get("registered_extension_plan_sha256") else [])
        return ("Part II: " + "; ".join(bits) + ".") if bits else ""

    def g_applies(self) -> bool:
        """Arm G's sentence, fixed in advance, applies: the lower end of v3m minus v1 above zero under both units."""
        g = self.D.get("G", {})
        return bool(g) and not self.open_(g) and g.get("lower_end_above_zero_95") is True and g.get("sentence") == PART2_WORDS["G"]

    def q3(self) -> str:
        keys = [k for k in ("Q3_v1", "Q3_v3m") if k in self.A]
        yes = [k for k in keys if self.ok(self.A, k)]
        out = [f"Q3 was confirmed for {' and '.join(k.split('_')[1] for k in yes)} (agreement with the 4-bit file within 5 points of BSRA)"] if yes else []
        out += [f"Q3 for {k.split('_')[1]} was " + ("not shown to agree" if self.A[k].get("status") == "not confirmed" else self.state(self.A, k)) for k in keys if k not in yes]
        return "; ".join(out)

    def base_model(self) -> str:
        g = self.D.get("G", {})
        if not g or self.open_(g) or "v3m_minus_v1_95" not in g:
            return "The base model (Gemma 4 E4B): no result."
        d = iv(g["v3m_minus_v1_95"], "95%", " points", paren=False)
        if self.g_applies():
            return (f"In the base model, Gemma 4 E4B, the failure and its repair are also present (v3m minus v1 {d}; a description), so by the sentence "
                    "fixed in advance nothing found here is specific to medical tuning.")  # fmt: skip
        return f"In the base model, Gemma 4 E4B, v3m minus v1 was {d} (a description); no claim is made about tuning."

    def arms(self) -> str:
        """The two other descriptive arms: the control asked again, and the larger checkpoint."""
        D, out = self.D, []
        a0r = D.get("A0R", {}).get("A0R_minus_A0", {})
        if a0r and not self.open_(D["A0R"]) and "not_computed" not in a0r:
            out.append("The control asked again gave the same decision on " + " and ".join(f"{p(v['same_decision'])}% of items in format {f}" for f, v in a0r.items()) + ".")
        s = D.get("S", {}).get("S_minus_A0", {})
        if s and not self.open_(D["S"]) and "not_computed" not in s:
            out.append("The larger MedGemma 2 checkpoint (26B, 4-bit) minus the 4-bit E4B file: "
                       + "; ".join(f"format {f}, {iv(v['difference_95'], '95%', ' points')}" for f, v in s.items()) + ".")  # fmt: skip
        return " ".join(out)

    def not_held(self) -> list[str]:
        """Every registered step that was not confirmed, with its stored status."""
        return [f"{k.replace('_', ' for ')} {self.state(fam, k)}" for fam in (self.A, self.B) for k in fam.get("sequence", []) if not self.ok(fam, k)]

    def paragraph(self, head: bool = True) -> str:
        """Part II in one short paragraph, for the summary, the email and the talk's notes: each step with its status, a
        claim only for a confirmed one. Without ``head`` the sentence on how Part II was registered is left to the caller."""
        A, B, n = self.A, self.B, self.n_models()

        def num(r: dict, level: str, tail: str = "") -> str:
            first, rest = iv(r, level, " points", paren=False).split(";", 1)
            return first + tail + ";" + rest

        if self.open_(A):
            a = "Family A (the official weights at full precision) is still open: no outcome is reported."
        else:
            q1, q3 = A["Q1"], [k for k in ("Q3_v1", "Q3_v3m") if k in A]
            a = ("With the official weights at full precision, "
                 + (f"Q1 was confirmed (format v3m more accurate than the default by {num(q1['difference'], '97.5%')})" if self.ok(A, "Q1") else
                    f"Q1 was {self.state(A, 'Q1')}" + (f" (v3m minus v1 {num(q1['difference'], '97.5%')})" if q1.get("difference") else ""))
                 + (", and Q2 and Q3 were confirmed (the frozen study's H2 and H3 hold; the 4-bit file agrees within 5 points of BSRA in both formats)."
                    if self.ok(A, "Q2") and q3 and all(self.ok(A, k) for k in q3) else
                    (", Q2 was confirmed (the frozen study's H2 and H3 hold)" if self.ok(A, "Q2") else f", Q2 was {self.state(A, 'Q2')}") + f"; {self.q3()}."))  # fmt: skip
        if self.open_(B):
            b = "Family B (other medical models) is still open: no outcome is reported."
        else:
            x1, x2 = B["X1"], B["X2"]
            rejects = x2.get("holm_rejects", {})
            never = [t for t, v in x2.get("p_by_unit", {}).items() if not rejects.get(t) and v and all(u >= 1.0 for u in v.values())]
            x3 = [k for k in ("X3a", "X3b") if k in B and not self.ok(B, k)]
            b = (f"In the 4-bit files of {n} other medical models, "
                 + (f"X1 was confirmed (format v3m more accurate than the default by {num(x1['difference'], '97.5%', f' on average over these {n} files')})" if self.ok(B, "X1") else
                    f"X1 was {self.state(B, 'X1')}" + (f" (v3m minus v1 on average {num(x1['difference'], '97.5%')})" if x1.get("difference") else ""))
                 + (", X2 was confirmed (in every model)" if self.ok(B, "X2") else
                    (", but" if self.ok(B, "X1") else ";") + f" X2 was {self.state(B, 'X2')}" + (f": Holm's procedure rejected in {sum(map(bool, rejects.values()))} of the {n} models" if rejects else "")
                    + (f", and in {', '.join(map(self.name, never))} no resample favoured the written-condition format" if never else ""))
                 + ("; X3 was not tested (not reached)" if x3 and all(B[k].get("reached") is False for k in x3) else "".join(f"; {k} was {self.state(B, k)}" for k in x3))
                 + ".")  # fmt: skip
        first = "Part II, a registered extension designed after those results were known, was frozen by hash before its own held-out run on the same decisions."
        return " ".join(x for x in (first if head else "", self.note(), a, b, self.base_model()) if x)

    def rows(self) -> list[list[str]]:
        """The compact table of the talk's Part II slide: arm, then status and numbers."""
        A, B, g = self.A, self.B, self.D.get("G", {})
        a = (f"Q1 {self.state(A, 'Q1')}: v3m minus v1 {ci(A['Q1']['difference'], '97.5%')}; Q2 {self.state(A, 'Q2')}; "
             + "; ".join(f"Q3 for {k.split('_')[1]} {self.state(A, k)}" for k in ("Q3_v1", "Q3_v3m") if k in A)) if not self.open_(A) and A["Q1"].get("difference") else self.state(A, "Q1")  # fmt: skip
        rejects = B.get("X2", {}).get("holm_rejects", {})
        b = (f"X1 {self.state(B, 'X1')}: v3m minus v1 {ci(B['X1']['difference'], '97.5%')} on average; X2 {self.state(B, 'X2')}"
             + (f" (Holm's procedure rejects in {sum(map(bool, rejects.values()))} of {self.n_models()})" if rejects else "") + "; "
             + "; ".join(f"{k} {self.state(B, k)}" for k in ("X3a", "X3b") if k in B)) if not self.open_(B) and B["X1"].get("difference") else self.state(B, "X1")  # fmt: skip
        c = ("no result" if not g or self.open_(g) or "v3m_minus_v1_95" not in g else
             f"v3m minus v1 {ci(g['v3m_minus_v1_95'], '95%')}; " + ("the sentence fixed in advance applies: nothing found is specific to medical tuning" if self.g_applies()
                                                                   else "no claim about tuning"))  # fmt: skip
        return [["Official weights, full precision (family A)", a], [f"{self.n_models()} other medical models, 4-bit files (family B)", b],
                ["Base model Gemma 4 E4B, full precision (description)", c]]  # fmt: skip
