"""Part II of the paper (the registered extension's results), written from the extension's analysis outputs. The words
were fixed before any of those outputs existed, so that they cannot be chosen after the numbers are seen. Nothing is
recomputed.

    uv run python paper/part2.py --split heldout              # after extension/analyse.py has written extension/results/
    uv run python paper/part2.py --split heldout --insert     # also puts the section into paper/paper.md
    uv run python paper/part2.py --split dev                  # a trial on the rehearsal; the text says so

Writes paper/part2_results_<split>.md: subsections 8.6 onwards of section 8, with Tables 9 onwards. Every number is
read from extension/results/pooled_<split>.json and summary_<split>_<tag>.json and formatted as the frozen generator
(paper/section7.py, paper/findings.py) formats it: one decimal for percentages and points, intervals as "(a to b)"
with the unit of inference named. The rules, from docs/EXTENSION_PROTOCOL.md sections 4 to 6:

  * a sentence that section 5 licenses is written, in the protocol's words and in quotation marks, only for a
    statement whose status the analysis stored as "confirmed"; X2's sentence for a model only if the analysis lists
    that model as licensed (Holm's procedure rejected in it, after X1 was confirmed). The sentence the analysis stored
    has to be the protocol's, or nothing is written;
  * every other statement gets the protocol's word for its state, "not confirmed" or "not tested" with the reason,
    and its numbers; the fallback words of X3a ("less accurate", "not distinguished") and Q3 ("not shown to agree")
    are the protocol's;
  * a family, a descriptive arm or a model that the analysis left open gets no outcome: the text says what it waits for;
  * the reading of family A and the sentence of arm G are printed exactly as the analysis stored them;
  * "What did not hold" names every statement that was not confirmed, in the same form as those that were.

With --insert the section replaces the text between the lines "<!-- PART II RESULTS: BEGIN -->" and
"<!-- PART II RESULTS: END -->" of paper/paper.md; where they are absent, the two markers and the section take the
place of the one comment line that begins "<!-- PART II RESULTS". Running it again gives the same file.
"""

from __future__ import annotations

import argparse
import importlib.util
import json
import os
import re
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
_spec = importlib.util.spec_from_file_location("findings", ROOT / "paper" / "findings.py")
fx = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(fx)
rt = fx.rt

RESULTS = ROOT / "extension" / "results"
PAPER = ROOT / "paper" / "paper.md"
BEGIN, END, COMMENT = "<!-- PART II RESULTS: BEGIN -->", "<!-- PART II RESULTS: END -->", "<!-- PART II RESULTS"
FIRST_SUBSECTION, FIRST_TABLE = 6, 9  # the results follow section 8.5 and the paper's Table 8

# The sentences that section 5 of docs/EXTENSION_PROTOCOL.md licenses, word for word. {N} is a number of models, {D}
# the estimate Δ (written "x points of BSRA", as the analysis writes it), {M} a model, {X} a format, {n} the number of
# decisions (632 on the held-out split). X3a's words are the protocol's from "more accurate" on; the analysis gives
# them the subject "format v3m is".
X1_WORDS = ("across the 4-bit conversions of {N} medical models from {N} developers, format v3m is more accurate than the default by {D} on average "
            "(greedy decoding under a grammar; the {n} decisions of this benchmark's stated rule)")  # fmt: skip
X2_WORDS = "in this 4-bit file of model {M} format v3m is more accurate than the default"
X3A_WORDS = "format v3m is more accurate than a generic reasoning field, on average over the {N} models"
X3B_WORDS = "writing the condition is what helps, on average over the {N} models"
Q1_WORDS = "at full precision format v3m is more accurate than the default by {D}"
Q2_WORDS = "the frozen study's sentences for H2 and H3, at full precision"
Q3_WORDS = "the 4-bit conversion and the official weights agree within 5 points of BSRA in format {X}"
NOT_SHOWN = "not shown to agree"  # Q3, when it was tested and not confirmed
# the frozen study's sentences for H2 and H3 (docs/PROTOCOL.md section 6), which Q2 licenses "at full precision"
H2_WORDS = ("in intervals that exclude zero, comparison a is wrongly affirmed for most requirements between the lower limit and the point estimate, "
            "for fewer than half of those above it, and more often than in intervals that include zero")  # fmt: skip
H3_WORDS = "comparison b is affirmed for fewer than half of the requirements that lie above the upper limit"
AT_FULL_PRECISION = "at full precision, "
# what the outcomes of family A mean, and the sentence of arm G, as extension/analyse.py stores them (section 5)
NOT_AN_ARTEFACT = "not an artefact of 4-bit conversion"
AN_ARTEFACT = "an artefact of 4-bit conversion"
NOT_THIS_MACHINE = "the frozen study's findings did not reproduce on this machine; precision is not what differs"
NO_READING = "no reading"
IN_THE_BASE_MODEL = "the default format's failure and its repair are also present in the base model; nothing found here is specific to medical tuning"
NO_CLAIM_ABOUT_TUNING = "no claim about tuning"
READING_FRAME = {NOT_AN_ARTEFACT: "By the reading fixed in section 5 before the results, the frozen study's findings are {r}.",
                 AN_ARTEFACT: "By the reading fixed in section 5 before the results, the frozen study's findings are {r}.",
                 NOT_THIS_MACHINE: "By the reading fixed in section 5 before the results: {r}.",
                 NO_READING: "By the readings fixed in section 5 before the results, these outcomes give {r}."}  # fmt: skip

STAGE = {"gen": "answers at the revised version", "gen0": "answers at the earlier version", "free": "free-form answers", "probes": "default-format probes",
         "controlled": "controlled probes", "sweep": "sweep"}  # fmt: skip
STAGE_HEAD = {"gen": "Answers, revised version", "gen0": "Answers, earlier version", "free": "Free-form answers", "probes": "Default-format probes",
              "controlled": "Controlled probes", "sweep": "Sweep"}  # fmt: skip
FORMS = ("v1", "v1r", "v3mn", "v3m")  # the analysis's names of the four formats in its counts; its keys v1, R, K, F elsewhere
ORDER = ("E", "A", "B", "D", "C")  # the positions of the requirement along the interval, in the order of Part I's Table 5
ARM = {"A": "full precision", "A0": "the frozen study's 4-bit file", "A0R": "the control asked again", "S": "the larger MedGemma checkpoint",
       "G": "the base model"}  # fmt: skip
DESCRIPTIVE = (("A0R", "A0"), ("S", "A0"), ("G", "A"))  # each descriptive arm beside the run it repeats or varies
PAIR = {"A_minus_frozen": "A minus the frozen study's stored answers", "A_minus_A0": "A minus A0 (precision on the same machine)",
        "A0_minus_frozen": "A0 minus the frozen study (what the machine changes)", "A0R_minus_A0": "A0R minus A0 (what a repeat changes)",
        "S_minus_A0": "S minus A0 (the larger checkpoint)", "G_minus_A": "G minus A (the base model)"}  # fmt: skip
STEP = {"X1": "X1", "X2": "X2", "X3a": "X3a", "X3b": "X3b", "Q1": "Q1", "Q2": "Q2", "Q3_v1": "Q3 for v1", "Q3_v3m": "Q3 for v3m"}
WHAT = {"X1": "v3m minus v1, averaged over the other medical models", "X2": "v3m minus v1 in each of those models, by Holm's procedure",
        "X3a": "v3m minus v1r, averaged over the models", "X3b": "v3m minus v3mn, averaged over the models", "Q1": "v3m minus v1 at full precision",
        "Q2": "H2 and H3 of the frozen study on the full-precision sweep", "Q3_v1": "full precision against the 4-bit file within the margin, format v1",
        "Q3_v3m": "the same, format v3m"}  # fmt: skip
WORDS = {"heldout": {"confirmed": "confirmed", "not confirmed": "not confirmed"},
         "dev": {"confirmed": "criterion met on the rehearsal", "not confirmed": "criterion not met on the rehearsal"}}  # fmt: skip
COMPLETE = "its registered stages are complete"
DIFFERENCE = "Difference (95%, by cluster; by review)"


# ------------------------------------------------------------------------------------------------ small tools


def is_open(x) -> bool:
    return isinstance(x, dict) and x.get("status") == "open"


def names(xs) -> str:
    """A list in words: "a", "a and b", "a, b and c"."""
    xs = list(xs)
    return "none" if not xs else xs[0] if len(xs) == 1 else ", ".join(xs[:-1]) + " and " + xs[-1]


def share(x: float) -> str:
    """A level or a share given as a fraction, in percent, as the analysis's report writes its levels."""
    return f"{100 * x:g}%"


def tail(level: float) -> str:
    """The one-sided level of a two-sided interval."""
    return f"{100 * (1 - level) / 2:g}%"


def p5(x: float) -> str:
    """A share of resamples, as the analysis's report writes it."""
    return f"{x:.5f}" if x == x else "not a number"


def mass(x: float) -> str:
    """A probability mass on candidate tokens, as the analysis's report writes it."""
    return f"{x:.6g}" if x == x else "not a number"


def tok(x) -> str:
    """New tokens per correct decision, as the frozen generator writes them."""
    return f"{x:.0f}" if isinstance(x, int | float) and x == x else "n/a"


def yes(b) -> str:
    return "yes" if b else "no"


def met(b) -> str:
    return "met" if b else "not met"


def quoted(sentence: str) -> str:
    return f"“{sentence}”"


def iv(r: dict | None, level: str, unit: str = " points") -> str:
    """An estimate with its interval under both units of inference, as the frozen generator writes it (findings.iv):
    "36.8 points (97.5% interval 32.6 to 41.6 by evidence cluster, 32.2 to 41.4 by source review)". An interval
    without width is left out, as there; an end that is not a number is shown as such, never passed over.
    """
    if not r:
        return "not computed"
    e, lo, hi = r["cluster"]
    _, lo2, hi2 = r["review"]
    if e != e:
        return "not a number"
    if all(x == e for x in (lo, hi, lo2, hi2)):
        return f"{rt.pct(e)}{unit}"
    return f"{rt.pct(e)}{unit} ({level} interval {rt.pct(lo)} to {rt.pct(hi)} by evidence cluster, {rt.pct(lo2)} to {rt.pct(hi2)} by source review)"


def both(r: dict | None) -> str:
    """An interval in a table cell, as the frozen tables write it: "63.0 (58.0 to 67.1); by review 63.0 (58.4 to 67.5)".
    """
    return rt.both(r) if r else "-"


def words(template: str, stored: str | None, **fill) -> str:
    """The sentence of protocol section 5 with its placeholders filled from the outputs. A placeholder given as None is
    a number that only the analysis's own sentence holds (the number of decisions). The sentence the analysis stored
    has to be exactly this one: otherwise nothing is written, since the paper prints no licensed words but
    the protocol's.
    """
    pattern = re.escape(template)
    for k, v in fill.items():
        pattern = pattern.replace(re.escape("{" + k + "}"), r"\d[\d,]*" if v is None else re.escape(str(v)))
    if not re.fullmatch(pattern, stored or ""):
        given = ", ".join(f"{k} = {v}" for k, v in fill.items() if v is not None)
        raise SystemExit(f"the analysis stored “{stored}” where protocol section 5 has “{template}” ({given}); nothing is written")
    return str(stored)


def rows_cell(p: dict, stage: str) -> str:
    """Rows of one stage: the planned requests that have a row, of those planned, and the rows whose id is not planned.
    """
    if stage not in p["rows"]:
        return ""
    have, planned = p["rows"][stage]
    extra = p.get("unplanned_rows", {}).get(stage)
    return f"{have:,} of {planned:,}" + (f" (+{extra:,} not planned)" if extra else "")


def closed_words(closed: str | None) -> str:
    """Why a model is closed, in the analysis's words, or that it is not."""
    if closed is None:
        return "not closed"
    if closed == COMPLETE:
        return "complete"
    if closed.startswith("named in closed.json: "):
        return closed[len("named in closed.json: ") :]
    return f"incomplete, {closed}"


# ------------------------------------------------------------------------------------------------ the section


class Part2:
    """The results section of Part II, from the pooled output ``P`` and every model's summary ``S`` (by tag)."""

    def __init__(self, P: dict, S: dict[str, dict], split: str, suffix: str = ""):
        self.P, self.S, self.split, self.suffix = P, S, split, suffix
        self.heldout = split == "heldout"
        self.lv = P["analysis"]["levels"]
        self.words = WORDS[split]
        self.sessions = "held-out sessions" if self.heldout else "sessions of the rehearsal"
        self.n_sub, self.n_table = FIRST_SUBSECTION - 1, FIRST_TABLE - 1
        self.pairs_table: int | None = None
        self.rule_said = False

    # ---------------------------------------------------------------- words shared by the subsections
    def heading(self, title: str) -> str:
        self.n_sub += 1
        return f"### 8.{self.n_sub} {title}\n"

    def next_table(self) -> int:
        return self.n_table + 1

    def table(self, caption: str, head: list[str], rows: list[list]) -> str:
        self.n_table += 1
        return f"**Table {self.n_table}.** {caption}\n\n" + rt.table(head, rows) + "\n"

    def label(self, tag: str) -> str:
        """A model's name in running text: the model's own for family B, the arm's letter otherwise (section 8.1)."""
        s = self.S[tag]
        return s["name"] if s["family"] == "B" else s["family"]

    def column(self, tag: str) -> str:
        """A model's name at the head of a table column."""
        s = self.S[tag]
        return s["name"] if s["family"] == "B" else f"{s['family']} ({ARM.get(s['family'], s['name'])})"

    def waited(self, waiting: list[str]) -> str:
        """What an open part waits for: models (an arm by its letter) and sessions whose outputs are not in."""
        return names((self.label(w) if self.S[w]["family"] == "B" else f"arm {self.label(w)}") if w in self.S else w for w in waiting)

    def tags(self, *families: str) -> list[str]:
        return [t for t, s in self.S.items() if s["family"] in families]

    def test_level(self) -> str:
        return share(self.lv["test_level"])

    def reason(self, fam: dict, key: str) -> str:
        """Why a step was not tested: the analysis's reason, or the first step of the family that stopped the sequence.
        """
        st = fam[key]["status"]
        if st.startswith("not tested: "):
            return st[len("not tested: ") :]
        first = next((k for k in fam["sequence"] if fam[k]["status"] != "confirmed"), key)
        if first == key:
            return "not reached"
        word = fam[first]["status"].split(":")[0]
        return f"not reached: {STEP[first]} was {word}" if self.heldout or word not in self.words else f"not reached: {STEP[first]}, {self.words[word]}"

    def verdict(self, fam: dict, key: str) -> str:
        """The protocol's word for a step's state, in bold."""
        st = fam[key]["status"]
        if st in self.words:
            return f"**{STEP[key]} was {self.words[st]}.**" if self.heldout else f"**{STEP[key]}: {self.words[st]}.**"
        return f"**{STEP[key]} was not tested** ({self.reason(fam, key)})."

    def state(self, fam: dict, key: str) -> str:
        """The state of a step that did not hold, in a list."""
        st = fam[key]["status"]
        return self.words[st] if st in self.words else f"not tested ({self.reason(fam, key)})"

    # ---------------------------------------------------------------- (a) the sessions
    def what_was_run(self) -> list[str]:
        P, a = self.P, self.P["analysis"]
        out = [self.heading("What was run")]
        if not self.heldout:
            out.append("_Trial of the generator on the extension's development rehearsal. These are not results of Part II._\n")
        if a.get("amended"):
            out.append(self.amended_note())
        plan, named = a["extension_plan_sha256"], a.get("registered_extension_plan_sha256")
        under = (f"under the plan that the protocol names (`{plan[:16]}…`)" if plan == named
                 else f"under plan `{plan[:16]}…`, which is not the one the protocol names (`{str(named)[:16]}…`)")  # fmt: skip
        text = [f"The extension's analysis (`extension/analyse.py`) ran {under} on the rows of the {self.sessions}; every number below is read from its "
                f"outputs (`extension/results/pooled_{self.split}{self.suffix}.json`, `summary_{self.split}_<model>{self.suffix}.json`). Table "
                f"{self.next_table()} gives each registered file's rows, its gate, the {self.sessions} counted for it (a session counts once its outputs "
                "have been fetched) and whether it is closed."]  # fmt: skip
        done, other, left = [], [], []
        for t, p in P["progress"].items():
            if p["closed"] == COMPLETE:
                done.append(self.label(t))
            elif p["closed"]:
                other.append(f"{self.label(t)} ({closed_words(p['closed'])})")
            else:
                owed = [STAGE[s] for s, ok in p["complete"].items() if not ok]
                left.append(f"{self.label(t)} (not complete: {', '.join(owed) or 'none'})")
        if done and not other and not left:
            text.append("Every registered file is closed with all its registered stages complete.")
        elif done:
            text.append(f"Closed with every registered stage complete: {names(done)}.")
        if other:
            text.append(f"Closed without them, for the reason the analysis records: {'; '.join(other)}. Such a model's partial results are shown and enter no "
                        "statement that needs what is missing.")  # fmt: skip
        if left:
            text.append(f"Not closed yet: {'; '.join(left)}. A model's own results are written once it is closed.")
        late = P.get("sessions_whose_outputs_are_not_in") or []
        if late:
            text.append(f"{self.sessions[0].upper()}{self.sessions[1:]} logged whose outputs are not in yet: {names(late)}. Until they are, the analysis "
                        "computes no outcome (protocol section 6).")  # fmt: skip
        out.append(" ".join(text) + "\n")
        rows = [[self.column(t), self.S[t]["family"], *(rows_cell(p, s) for s in STAGE), p["gate"], p["sessions"], closed_words(p["closed"])]
                for t, p in P["progress"].items()]  # fmt: skip
        out.append(self.table("Rows per stage: the planned requests that have a row, of those planned (a row whose id is not planned is counted apart and "
                              "enters nothing). While a model's family is open the gate column says only whether a verdict exists.",
                              ["File", "Arm", *STAGE_HEAD.values(), "Gate", "Sessions", "Closed"], rows))  # fmt: skip
        return out

    def amended_note(self) -> str:
        a = self.P["analysis"]
        pj = a.get("plan_json")
        diffs = a.get("differences_from_plan_json") or []
        text = f"**Amended analysis, not the registered one ({a['amended']}).** Protocol section 7 has both reported."
        if pj is None:
            text += " extension/plan.json is missing."
        else:
            text += f" extension/plan.json is the registered plan: {yes(pj.get('equals_the_registered_hash') and pj.get('its_body_hashes_to_its_sha256'))}."
        if diffs:
            text += " Entries of the plan computed now that differ from it: " + "; ".join(f"`{d}`" for d in diffs) + "."
        return text + "\n"

    # ---------------------------------------------------------------- (b) family B
    def family_b(self) -> list[str]:
        out = [self.heading("Family B: other medical models")]
        fb, lv = self.P["families"]["B"], self.lv
        if is_open(fb):
            out.append(f"Family B is open. The analysis computes nothing about its outcomes until every model of the family has its answers at the revised "
                       f"version and its gate's verdict, or is closed; it waits for {self.waited(fb['waiting'])}. No outcome of X1, X2 or X3 is reported.\n")  # fmt: skip
            return out
        x1, x2 = fb["X1"], fb["X2"]
        models, pre = x1["models"], x1["pre_results_set"]
        every = self.tags("B")
        planned = self.P["progress"][every[0]]["rows"]["gen"][1] if every else 0
        text = (f"X1's set holds the {len(models)} models whose {planned:,} answers at the revised version are all present"
                + (f": {names(self.label(t) for t in models)}" if models else "") + f". Its pre-results set, those of them that also passed the gate, holds "
                f"{len(pre)}" + (f": {names(self.label(t) for t in pre)}" if pre else "") + ".")  # fmt: skip
        missing = [t for t in every if t not in models]
        if missing:
            text += " Not in X1's set: " + "; ".join(f"{self.label(t)} ({STAGE['gen']} {rows_cell(self.P['progress'][t], 'gen')}; "
                                                      f"{closed_words(self.P['progress'][t]['closed'])})" for t in missing) + "."  # fmt: skip
        text += (f" Each test is one-sided at {tail(lv['test_level'])} under both units of inference: the lower end of a {self.test_level()} interval "
                 f"({lv['test_resamples']:,} resamples).")  # fmt: skip
        out.append(text + "\n")

        # X1
        nums = (f"Averaged over the {len(models)} models of X1's set, BSRA under v3m minus BSRA under v1 was {iv(x1.get('difference'), self.test_level())}; "
                f"over the {len(pre)} of the pre-results set, {iv(x1.get('difference_on_the_pre_results_set'), self.test_level())}.")  # fmt: skip
        st = x1["status"]
        if st == "confirmed":
            d = f"{rt.pct(x1['difference']['cluster'][0])} points of BSRA"
            sentence = words(X1_WORDS, x1["sentence"], N=len(models), D=d, n=None)
            out.append(f"{self.verdict(fb, 'X1')} {nums} The criterion held on both sets, which licenses the sentence {quoted(sentence)}.\n")
        elif st == "not confirmed":
            held = lambda b: "held" if b else "did not hold"  # noqa: E731
            few = f", which has fewer than {lv['min_models']} models" if len(pre) < lv["min_models"] else ""
            out.append(f"{self.verdict(fb, 'X1')} {nums} Its criterion {held(x1['criterion_met_on_the_test_set'])} on X1's set and "
                       f"{held(x1['criterion_met_on_the_pre_results_set'])} on the pre-results set{few}. X1 is confirmed only if it holds on both, so its "
                       "sentence is not licensed" + (", and X2 and X3 were not reached" if not x2["reached"] else "") + ".\n")  # fmt: skip
        else:
            few = len(models) < lv["min_models"]
            out.append(f"{self.verdict(fb, 'X1')} {nums}" + (" Family B is therefore reported as description." if few else "") + "\n")

        # X2
        rej, licensed = x2.get("holm_rejects", {}), x2.get("licensed_models", [])
        tested = x2["status"] in ("confirmed", "not confirmed")
        pu, pm = x2.get("p_by_unit", {}), x2.get("p", {})
        rows = [[self.label(t), p5(pu[t]["cluster"]), p5(pu[t]["review"]), p5(pm[t]), ("rejects" if rej.get(t) else "does not reject") if tested else "not tested",
                 yes(t in licensed)] for t in models if t in pm]  # fmt: skip
        text = (f"{self.verdict(fb, 'X2')} Holm's procedure at {share(x2['alpha'])} runs over the m = {x2['m']} models of X1's set; a model's p is the share "
                f"of the {lv['test_resamples']:,} resamples in which its v3m minus v1 is at or below zero, the larger of its two units"
                + (f" (Table {self.next_table()})." if rows else "."))  # fmt: skip
        if tested:
            no = [self.label(t) for t in models if not rej.get(t)]
            text += f" It rejected in {sum(bool(rej.get(t)) for t in models)} of the {x2['m']} models" + (f", not in {names(no)}" if no else "") + "."
            if x2["status"] != "confirmed":
                text += " X2 is confirmed only if it rejects in every model, so X3 was not reached."
        if licensed:
            stem = X2_WORDS.format(M="M")
            if not str(x2.get("sentence", "")).startswith(stem):
                raise SystemExit(f"the analysis stored “{x2.get('sentence')}” for X2, where protocol section 5 has “{stem}”; nothing is written")
            text += " For each model in which it rejected, the protocol licenses its sentence:\n\n" + "\n".join(
                f"- {quoted(X2_WORDS.format(M=self.label(t)))}" for t in licensed)  # fmt: skip
        out.append(text + "\n")
        if rows:
            out.append(self.table("X2: p is the share of resamples in which a model's v3m minus v1 is at or below zero, under each unit; Holm's procedure "
                                  "orders the larger of the two.", ["Model", "p, by cluster", "p, by review", "p, the larger", "Holm's procedure",
                                                                    "Sentence licensed"], rows))  # fmt: skip

        # X3a, X3b
        for key, other, template in (("X3a", "v1r", X3A_WORDS), ("X3b", "v3mn", X3B_WORDS)):
            s = fb[key]
            nums = f"Averaged over the {len(models)} models, BSRA under v3m minus BSRA under {other} was {iv(s.get('difference'), self.test_level())}"
            if s["status"] == "confirmed":
                out.append(f"{self.verdict(fb, key)} {nums}, which licenses the sentence {quoted(words(template, s['sentence'], N=len(models)))}.\n")
            elif s["status"] == "not confirmed":
                rest = ""
                if key == "X3a" and "fallback_wording" in s:
                    rest = (f"; in the frozen study's wording, on average over the {len(models)} models format v3m is {quoted(s['fallback_wording'])}, as the "
                            "upper end of the same interval under both units decides")  # fmt: skip
                elif key == "X3b":
                    rest = "; no claim is made about which part of the format helps"
                out.append(f"{self.verdict(fb, key)} {nums}{rest}.\n")
            else:
                out.append(f"{self.verdict(fb, key)} {nums}; the interval is reported all the same.\n")

        # the companions of X1 (description)
        d = fb.get("description", {})
        rows = []
        if "pre_results_set" in d:
            q = d["pre_results_set"]
            k = len(q["models"])
            rows += [[f"Pre-results set ({k} models), v3m minus {o}", both(q[x])] for o, x in (("v1", "X1"), ("v1r", "X3a"), ("v3mn", "X3b"))]
        if "X1_without_the_largest_cluster" in d:
            c = d["X1_without_the_largest_cluster"]
            rows.append([f"X1's set without the largest cluster ({c['cluster']}; {c['items']:,} items left)", both(c["difference"])])
        for t, r in d.get("X1_leaving_one_model_out", {}).items():
            rows.append([f"X1's set leaving out {self.label(t)}", both(r)])
        if "X1_without_the_two_models_trained_to_reason" in d:
            r = d["X1_without_the_two_models_trained_to_reason"]
            rows.append([f"X1's set without the models trained to reason ({names(self.label(t) for t in r['left_out'])} left out; {len(r['models'])} models)",
                         both(r["difference"])])  # fmt: skip
        if rows:
            out.append(self.table(f"Description beside X1 (no test, no licence): v3m minus v1 averaged over other sets of models or items, unless named, with "
                                  f"{self.test_level()} intervals.", ["Quantity", "Estimate (by cluster; by review)"], rows))  # fmt: skip

        # each model, the pattern verdicts and "fails in the same way"
        out += self.model_table(every, "Family B")
        counts: dict[str, list[str]] = {}
        for t in every:
            o = self.S[t]["outcome"]
            counts.setdefault("open: the model is not closed" if is_open(o) else o["pattern"]["verdict"], []).append(self.label(t))
        out.append("Pattern verdicts of the default format's probes, by the frozen definitions after the read-out check (a description, no error rate): "
                   + "; ".join(f"{quoted(v)} {len(ts)} ({names(ts)})" for v, ts in counts.items()) + ".\n")  # fmt: skip
        out += self.same_way_words(every)
        return out

    # ---------------------------------------------------------------- one table for the models of a subsection
    def model_table(self, tags: list[str], who: str) -> list[str]:
        """Each model's own results in one table, a column per model: free generation at the revised version, the
        solver's columns, the default format by position ("fails in the same way"), the free-form arm, the
        read-out check of each probe stage and the pattern verdict. A model whose own outcome is open has
        no column.
        """
        shown = [t for t in tags if not is_open(self.S[t]["outcome"])]
        hidden = [t for t in tags if t not in shown]
        out = []
        if hidden:
            hid = names(self.label(t) for t in hidden)
            out.append(f"Not in Table {self.next_table()}: {hid}, whose own results are written once the model is closed.\n" if len(hidden) < len(tags)
                       else f"No model of {who.lower()} has its own results yet ({hid}): they are written once each model is closed.\n")  # fmt: skip
        if not shown:
            return out
        outcome = {t: self.S[t]["outcome"] for t in shown}
        ref = self.P["same_way_reference"]
        rp, re_ = ref["v1_correct_by_position"], ref["errors_where_the_reference_is_insufficient"]

        def form(o: dict, n: str) -> dict | None:
            return o.get("formats", {}).get(n)

        def answers(n: str):
            return lambda o: f"{form(o, n)['correct']:,} of {o['items']['n']:,}" if form(o, n) else f"{STAGE['gen']}: {o.get('status')}"

        def bsra(n: str):
            return lambda o: both(form(o, n)["bsra"]) if form(o, n) else ""

        def code(n: str):
            return lambda o: f"{form(o, n)['code_on_model_numbers']['correct']:,}; {both(form(o, n)['code_on_model_numbers']['bsra'])}" if form(o, n) else ""

        def position(k: str):
            def cell(o: dict) -> str:
                by = o.get("same_way", {}).get("v1_correct_by_position")
                return "" if by is None else f"{by[k][0]:,} of {by[k][1]:,}" if k in by else "no items"

            return cell

        def errors(o: dict) -> str:
            e = o.get("same_way", {}).get("errors_where_the_reference_is_insufficient")
            return f"{e['to_intervention']:,}; {e['to_comparator']:,}; {e['errors']:,}" if e else ""

        def free(o: dict) -> str:
            f = o.get("free_form")
            if not f:
                return ""
            if f.get("status") == "not complete":
                return f"not complete ({f['rows'][0]:,} of {f['rows'][1]:,})"
            return f"{f['correct']:,}; {f['wrong_decision']:,}; {f['no_decision_line']:,}; {f['cut_at_the_token_limit']:,}; {f['answers']:,}"

        def readout(stage: str):
            def cell(o: dict) -> str:
                r = o.get("readout", {}).get(stage)
                if r:
                    return f"{r['rows']:,}; {rt.pct(r['share'])}%; {mass(r['smallest'])}; {yes(r['meets_the_gate_criterion'])}"
                return "not run (gate)" if o.get("pattern", {}).get("verdict") == "not run (gate)" and stage in o.get("complete", {}) else ""

            return cell

        def pattern(o: dict) -> str:
            p = o.get("pattern", {})
            v = p.get("verdict", "")
            if "verdict_by_the_frozen_definitions" in p:
                v += f" (by the frozen definitions {quoted(p['verdict_by_the_frozen_definitions'])}; the read-out missed in {names(p.get('read_out_missed_in', []))})"
            elif p.get("why"):
                v += f" ({p['why']})"
            return v

        specs = [
            ("Decisions correct, v1", answers("v1")),
            ("Decisions correct, v3m", answers("F")),
            ("BSRA, v1 (95%, by cluster; by review)", bsra("v1")),
            ("BSRA, v3m (95%)", bsra("F")),
            ("v3m minus v1 (95%; a description)", lambda o: both(o["contrasts"]["F_minus_v1"]["interval_95"]) if "contrasts" in o else ""),
            ("Invalid answers: v1, v1r, v3mn, v3m", lambda o: ", ".join(f"{o['invalid'][f]:,}" for f in FORMS) if "invalid" in o else ""),
            ("Cut at the token limit: v1, v1r, v3mn, v3m", lambda o: ", ".join(f"{o['cut_at_token_limit'][f]:,}" for f in FORMS) if "cut_at_token_limit" in o else ""),
            ("New tokens per correct decision: v1; v3m",
             lambda o: f"{tok(form(o, 'v1')['tokens_per_correct_decision'])}; {tok(form(o, 'F')['tokens_per_correct_decision'])}" if "formats" in o else ""),
            ("The rule applied by code to the model's own numbers, v1: correct; BSRA (95%)", code("v1")),
            ("The same, v3m", code("F")),
            *((f"Default format correct at {k} (frozen study: {rp[k][0]:,} of {rp[k][1]:,})" if k in rp else f"Default format correct at {k}", position(k))
              for k in ORDER),
            (f"Default format's wrong valid decisions where the reference is “insufficient”: to intervention; to comparator; all (frozen study: "
             f"{re_['to_intervention']:,}; {re_['to_comparator']:,}; {re_['errors']:,})", errors),
            ("Fails “the same way” as the frozen study (a description)",
             lambda o: yes(o["same_way"]["the_same_way"]) if "the_same_way" in o.get("same_way", {}) else ""),
            ("Free-form arm, exploratory: correct; valid but wrong; no decision line; cut at the token limit; answers", free),
            ("Read-out, default-format probes: probes; share at or above 0.90; smallest mass; the gate's criterion met", readout("probes")),
            ("Read-out, controlled probes: the same", readout("controlled")),
            ("Read-out, sweep: the same", readout("sweep")),
            ("Pattern verdict of the default format's probes", pattern),
        ]  # fmt: skip
        rows = []
        for name, f in specs:
            cells = [f(outcome[t]) for t in shown]
            if any(cells):
                rows.append([name, *cells])
        out.append(self.table(f"{who}, each model: free generation at the revised version, the rule applied by code to the numbers the model wrote, the "
                              "default format by position of the requirement (as in Table 5), the free-form arm on the subsample, the read-out check of each "
                              "probe stage and the pattern verdict.", ["Quantity", *(self.column(t) for t in shown)], rows))  # fmt: skip
        return out

    def same_way_words(self, tags: list[str]) -> list[str]:
        """Which models fail "the same way" (protocol section 4), with the rule said the first time."""
        sw = {t: self.S[t]["outcome"]["same_way"] for t in tags if not is_open(self.S[t]["outcome"]) and "the_same_way" in self.S[t]["outcome"].get("same_way", {})}
        if not sw:
            return []
        text = ""
        if not self.rule_said:
            rule = next(iter(sw.values()))["rule"]
            text = (f"By the description fixed in protocol section 4, a model's default format fails “the same way” as the frozen study's if it is below 50% "
                    f"at each position where the frozen study's was ({names(rule['below_0.5_at'])}) and at or above 90% at each where the frozen study's was "
                    f"({names(rule['at_or_above_0.9_at'])}); it carries no error rate. ")  # fmt: skip
            self.rule_said = True
        same = [self.label(t) for t, s in sw.items() if s["the_same_way"]]
        other = [self.label(t) for t, s in sw.items() if not s["the_same_way"]]
        if same:
            text += f"By that description the default format fails “the same way” in {names(same)}" + (f", and not in {names(other)}." if other else ".")
        else:
            text += f"By that description the default format fails “the same way” in none of {names(other)}."
        return [text + "\n"]

    # ---------------------------------------------------------------- (c) family A
    def sweep_table(self, cols: list[tuple[str, dict]]) -> str:
        """H2 and H3 of the frozen study on one or two sweeps, a column each, at Q2's level."""

        def h2(key: str):
            return lambda h: both(h["H2"][key]) if h["H2"].get("tested") else f"not tested ({h['H2'].get('why')})"

        def h3(h: dict) -> str:
            return f"{both(h['H3']['p_b'])}, of {h['H3']['n']:,}" if h["H3"].get("tested") else f"not tested ({h['H3'].get('why')})"

        specs = [
            ("Comparison a wrongly affirmed: requirement between the lower limit and the point estimate, lower limit above zero (p_in)", h2("p_in")),
            ("The same, requirement above the point estimate (p_out)", h2("p_out")),
            ("As p_in, lower limit not above zero (p_gate)", h2("p_in_lower_limit_not_above_zero")),
            ("H2's conditions", lambda h: "; ".join(f"{k}: {met(v)}" for k, v in h["H2"].get("conditions", {}).items())),
            ("Comparison b affirmed where it is true: requirement above the upper limit (p_b), of the requirements there", h3),
            ("Comparison b affirmed where it is false", lambda h: f"{h['H3']['false_affirmed'][0]:,} of {h['H3']['false_affirmed'][1]:,}" if "false_affirmed" in h["H3"] else ""),
            ("H3's criterion", lambda h: met(h["H3"].get("met"))),
        ]  # fmt: skip
        rows = [[name, *(f(h) for _, h in cols)] for name, f in specs]
        return self.table(f"H2 and H3 of the frozen study on a sweep: the share of the requirements at which each comparison is affirmed, with "
                          f"{share(self.lv['q2_level'])} intervals by evidence cluster; by source review. Arm A's column is Q2; the control's is a "
                          "description beside it.", ["Quantity", *(c for c, _ in cols)], rows)  # fmt: skip

    def family_a(self) -> list[str]:
        out = [self.heading("Family A: precision")]
        fa, lv = self.P["families"]["A"], self.lv
        if is_open(fa):
            out.append(f"Family A is open. The analysis computes nothing about its outcomes until arm A has its answers at the revised version and either its "
                       f"sweep with the gate passed or a failed gate, and the control A0 its answers, or they are closed; it waits for "
                       f"{self.waited(fa['waiting'])}. No outcome of Q1, Q2 or Q3 is reported, nor what section 5 says the outcomes mean.\n")  # fmt: skip
            return out
        a, a0 = (next(iter(self.tags(f)), None) for f in ("A", "A0"))
        out.append(f"Arm A is the official weights at full precision; the control A0 is the frozen study's 4-bit file on the same machine. Q1 and Q3 are "
                   f"one-sided at {tail(lv['test_level'])} under both units ({self.test_level()} intervals); Q2's two tests keep the frozen functions' level, "
                   f"one-sided {tail(lv['q2_level'])} each ({share(lv['q2_level'])} intervals, {lv['q2_resamples']:,} resamples).\n")  # fmt: skip

        # Q1
        q1 = fa["Q1"]
        nums = f"At full precision, BSRA under v3m minus BSRA under v1 was {iv(q1.get('difference'), self.test_level())}"
        if q1["status"] == "confirmed":
            d = f"{rt.pct(q1['difference']['cluster'][0])} points of BSRA"
            text = f"{self.verdict(fa, 'Q1')} {nums}, which licenses the sentence {quoted(words(Q1_WORDS, q1['sentence'], D=d))}."
        elif q1["status"] == "not confirmed":
            text = f"{self.verdict(fa, 'Q1')} {nums}; the lower end of the interval is not above zero under both units, so Q2 and Q3 were not reached."
        else:
            text = self.verdict(fa, "Q1") + (f" {nums}." if q1.get("difference") else "")
        c = fa.get("description", {}).get("Q1_without_the_largest_cluster")
        if c:
            text += f" As a description, without the largest cluster ({c['cluster']}; {c['items']:,} items left) it was {iv(c['difference'], self.test_level())}."
        out.append(text + "\n")

        # Q2, with H2 and H3 on the control's sweep beside it
        q2 = fa["Q2"]
        o0 = self.S[a0]["outcome"] if a0 else {}
        cols = ([(f"A ({ARM['A']}), Q2", q2)] if "H2" in q2 else []) + ([(f"A0 ({ARM['A0']}), a description", o0["sweep_h2_h3"])] if "sweep_h2_h3" in o0 else [])
        n = self.next_table()
        text = self.verdict(fa, "Q2")
        if "H2" in q2 and q2["status"] in ("confirmed", "not confirmed"):
            text += (f" On the sweep of arm A, H2's conditions were {'all met' if q2['H2'].get('met') else 'not all met'} and H3's criterion was "
                     f"{met(q2['H3'].get('met'))} (Table {n}).")  # fmt: skip
        elif "H2" in q2:
            text += f" Its numbers on the sweep of arm A are reported all the same (Table {n})."
        if q2["status"] == "confirmed":
            words(Q2_WORDS, q2["sentence"])
            text += (f" The frozen study's sentences are licensed at full precision: {quoted(AT_FULL_PRECISION + H2_WORDS)}; and "
                     f"{quoted(AT_FULL_PRECISION + H3_WORDS)}.")  # fmt: skip
        elif q2["status"] == "not confirmed":
            text += " Q2 is confirmed only if both are, so Q3 was not reached."
        if is_open(o0):
            text += " H2 and H3 on the control's sweep, a description beside Q2, wait until the control is closed."
        elif "sweep_h2_h3" in o0:
            text += f" The same quantities on the control's sweep are a description beside Q2 (Table {n})."
        else:
            text += " H2 and H3 on the control's sweep were not computed: the control's gate did not pass or its sweep is not complete."
        out.append(text + "\n")
        if cols:
            out.append(self.sweep_table(cols))

        # Q3
        text = []
        for key in ("Q3_v1", "Q3_v3m"):
            q, x = fa[key], key.split("_")[1]
            if q["status"] == "confirmed":
                text.append(f"{self.verdict(fa, key)} It licenses the sentence {quoted(words(Q3_WORDS, q['sentence'], X=x))}.")
            elif q["status"] == "not confirmed":
                text.append(f"{self.verdict(fa, key)} In format {x} the 4-bit conversion and the official weights were {NOT_SHOWN} within the margin.")
            else:
                text.append(self.verdict(fa, key))
        keys = o0.get("keys_equal_to_the_frozen_rows", {}).get("gen") if not is_open(o0) else None
        if keys:
            text.append(f"Of the control's {keys['rows']:,} answers at the revised version, {keys['key_equal']:,} carry the key of the frozen study's row of the "
                        "same id (file, build and whole request).")  # fmt: skip
        rows = [[STEP[k], "the frozen study's stored answers" if c == "A_minus_frozen" else "the control A0", both(r["difference"]),
                 f"{r['units']['cluster']:,}; {r['units']['review']:,}", f"{r['units_needed']:,}", yes(r["inside"]), r.get("how") or r.get("not_tested") or ""]
                for k in ("Q3_v1", "Q3_v3m") for c in ("A_minus_frozen", "A_minus_A0") if (r := fa[k].get(c))]  # fmt: skip
        if rows:
            text.append(f"In each comparison (Table {self.next_table()}) the interval has to lie within {100 * lv['margin']:g} points of zero on either side "
                        "under both units, by the frozen study's rule for a margin.")  # fmt: skip
        out.append(" ".join(text) + "\n")
        if rows:
            out.append(self.table(f"Q3: the paired difference in BSRA, full precision minus the 4-bit file, with its {self.test_level()} interval, and how the "
                                  "rule for a margin decided it.", ["Step", "Against", "Difference (by cluster; by review)", "Units (clusters; reviews)",
                                                                    "Units needed", "Inside the margin", "How it was decided"], rows))  # fmt: skip

        # what the outcomes mean
        r = fa.get("reading", {})
        if is_open(r):
            out.append(f"What the outcomes mean (section 5) is open until arm A and the control A0 are closed; the analysis waits for {self.waited(r['waiting'])}.\n")
        else:
            i = r["inputs"]
            text = READING_FRAME.get(r["reading"], "The analysis stored the reading {r}.").format(r=quoted(r["reading"]))
            if r.get("why"):
                text += f" Why: {r['why']}."
            if r.get("sentence"):
                text += f" With Q1 confirmed and arm A's verdict “no conclusion”: {quoted(r['sentence'])}."
            lower, hold = i.get("A0_lower_end_above_zero_97.5"), i.get("A0_conditions_hold")
            text += (f" The inputs, as the analysis stored them: Q1 {i['Q1']}; the pattern verdict after the read-out check, {quoted(str(i['A_verdict']))} for "
                     f"arm A and {quoted(str(i['A0_verdict']))} for the control; the control's own v3m minus v1, "
                     f"{iv(i.get('A0_v3m_minus_v1_97.5'), self.test_level())}, with its lower end above zero under both units: "
                     f"{'not computable' if lower is None else yes(lower)}; the control's conditions hold: {'not computable' if hold is None else yes(hold)}.")  # fmt: skip
            out.append(text + "\n")

        # two runs of the same items
        rows = [row for k, v in fa.get("description", {}).get("pairs", {}).items() for row in self.pair_rows(k, v)]
        d0r = self.P["descriptive"].get("A0R", {})
        if d0r and not is_open(d0r):
            rows += self.pair_rows("A0R_minus_A0", d0r["A0R_minus_A0"])
        if rows:
            self.pairs_table = self.next_table()
            out.append(self.table("Two runs of the same items (description, no test): the paired difference in BSRA, a minus b, and the share of items given "
                                  "the same decision (an answer that is not a valid object counts as the decision “no valid answer”).",
                                  ["Pair (a minus b)", "Format", DIFFERENCE, "Same decision"], rows))  # fmt: skip
        if is_open(d0r):
            out.append(f"A0R minus A0 is open, waiting for {self.waited(d0r['waiting'])}.\n")
        out += self.model_table([t for t in (a, a0) if t], "Family A")
        out += self.same_way_words([t for t in (a, a0) if t])
        return out

    def pair_rows(self, key: str, v: dict) -> list[list]:
        if "not_computed" in v:
            return [[PAIR.get(key, key), "-", "-", f"not computed: {v['not_computed']}"]]
        return [[PAIR.get(key, key), f, both(r["difference_95"]), f"{rt.pct(r['same_decision'])}%"] for f, r in v.items()]

    # ---------------------------------------------------------------- (d) the descriptive arms
    def descriptive(self) -> list[str]:
        out = [self.heading("The descriptive arms")]
        D = self.P["descriptive"]
        open_ = [arm for arm, _ in DESCRIPTIVE if is_open(D[arm])]
        done = [arm for arm, _ in DESCRIPTIVE if not is_open(D[arm])]
        text = ("The three descriptive arms carry no hypothesis: the control asked again (A0R), the larger MedGemma checkpoint (S) and the base model at "
                "full precision (G). Section 5 fixed one sentence, for arm G.")  # fmt: skip
        by_wait: dict[str, list[str]] = {}
        for arm in open_:
            by_wait.setdefault(self.waited(D[arm]["waiting"]), []).append(arm)
        for wait, arms in by_wait.items():
            text += (f" Arm{'s' if len(arms) > 1 else ''} {names(arms)} {'are' if len(arms) > 1 else 'is'} open, waiting for {wait}; nothing about "
                     f"{'them' if len(arms) > 1 else 'it'} is reported.")  # fmt: skip
        if "A0R" in done and self.pairs_table:
            text += f" A0R minus A0 is in Table {self.pairs_table}."
        out.append(text + "\n")
        if not done:
            return out
        rows = [r for arm, beside in DESCRIPTIVE if arm in done and arm != "A0R" for r in self.pair_rows(f"{arm}_minus_{beside}", D[arm][f"{arm}_minus_{beside}"])]
        if rows:
            out.append(self.table("The larger checkpoint and the base model beside the runs they vary (description, no test): the paired difference in BSRA, "
                                  "a minus b, and the share of items given the same decision.", ["Pair (a minus b)", "Format", DIFFERENCE, "Same decision"],
                                  rows))  # fmt: skip
        tags = [t for arm in done for t in self.tags(arm)]
        out += self.model_table(tags, "The descriptive arms")
        out += self.same_way_words(tags)
        if "G" in done:
            g = D["G"]
            text = (f"For the base model (arm G) section 5 fixed one sentence before the results. Its own v3m minus v1 was {iv(g.get('v3m_minus_v1_95'), '95%')}, "
                    f"with the lower end above zero under both units: {yes(g.get('lower_end_above_zero_95'))}. The analysis stored the sentence "
                    f"{quoted(g['sentence'])}.")  # fmt: skip
            if g["sentence"] == NO_CLAIM_ABOUT_TUNING:
                text += " What the base model does is reported in the table above, and no claim is made about medical tuning."
            out.append(text + "\n")
        return out

    # ---------------------------------------------------------------- (e) what did not hold
    def not_held(self) -> list[str]:
        out = [self.heading("What did not hold")]
        held, failed, open_ = [], [], []
        for f in ("B", "A"):
            fam = self.P["families"][f]
            if is_open(fam):
                open_.append(f)
                continue
            for k in fam["sequence"]:
                (held if fam[k]["status"] == "confirmed" else failed).append((k, fam))
        cap = lambda s: s[0].upper() + s[1:]  # noqa: E731
        out.append("Each registered statement of Part II is listed here by its state; the numbers of each are given above.\n")
        out.append(f"**{cap(self.words['confirmed'])}:** " + ("; ".join(STEP[k] for k, _ in held) or "none") + ".\n")
        if failed:
            out.append(f"**{cap(self.words['not confirmed'])}, or not tested:**\n")
            out += [f"- **{STEP[k]}** ({WHAT[k]}): {self.state(fam, k)}{self.detail(fam, k)}." for k, fam in failed]
            out.append("")
        for f in open_:
            steps = "X1, X2, X3a and X3b" if f == "B" else "Q1, Q2 and Q3"
            out.append(f"Family {f} is open: {steps} have no outcome yet, and none is listed above.\n")
        if not failed and not open_:
            out.append("No registered statement of either family failed.\n")
        return out

    def detail(self, fam: dict, key: str) -> str:
        """What made a statement that was tested fail, from the outputs."""
        s = fam[key]
        if s["status"] != "not confirmed":
            return ""
        if key == "X1":
            sets = [n for n, ok in (("X1's set", s["criterion_met_on_the_test_set"]), ("the pre-results set", s["criterion_met_on_the_pre_results_set"])) if not ok]
            return f"; the criterion did not hold on {names(sets)}"
        if key == "X2":
            no = [self.label(t) for t in fam["X1"]["models"] if not s.get("holm_rejects", {}).get(t)]
            some = s.get("licensed_models", [])
            return f"; Holm's procedure did not reject in {names(no)}" + (f" (its sentence is licensed for {names(self.label(t) for t in some)})" if some else "")
        if key == "X3a" and "fallback_wording" in s:
            return f"; format v3m is {quoted(s['fallback_wording'])}"
        if key == "Q2":
            return "; " + ", ".join(f"{h}'s criterion {met(s[h].get('met'))}" for h in ("H2", "H3") if h in s)
        if key.startswith("Q3"):
            return f"; {NOT_SHOWN}"
        return ""

    # ---------------------------------------------------------------- the whole section
    def text(self) -> str:
        out = self.what_was_run() + self.family_b() + self.family_a() + self.descriptive() + self.not_held()
        return "\n".join(out).rstrip("\n") + "\n"


def section(P: dict, S: dict[str, dict], split: str, suffix: str = "") -> str:
    return Part2(P, S, split, suffix).text()


# ------------------------------------------------------------------------------------------------ outputs and the paper


def load(results: Path, split: str, amended: str = "") -> tuple[dict, dict[str, dict]]:
    """The pooled output and every model's summary. An amended analysis is written beside the registered one; if one
    exists, the section is not written from the registered outputs as if nothing had happened (protocol section 7:
    both are reported), so the caller has to say which one is meant.
    """
    suffix = f"_amended-{amended}" if amended else ""
    beside = sorted(p.name for p in results.glob(f"pooled_{split}_amended-*.json"))
    if beside and not amended:
        raise SystemExit(f"an amended analysis exists beside the registered one ({', '.join(beside)}): pass --amended LABEL to write the section from it, "
                         "or say why the registered one is meant and move it away")  # fmt: skip
    pooled = results / f"pooled_{split}{suffix}.json"
    if not pooled.exists():
        raise SystemExit(f"{pooled} does not exist: run extension/analyse.py --split {split} first")
    P = json.loads(pooled.read_text(encoding="utf-8"))
    if P.get("split") != split:
        raise SystemExit(f"{pooled.name} is for the {P.get('split')} split, not {split}")
    S = {}
    for tag in P["progress"]:
        f = results / f"summary_{split}_{tag}{suffix}.json"
        if not f.exists():
            raise SystemExit(f"{f.name} is missing: the analysis's outputs are not whole, and nothing is written")
        S[tag] = json.loads(f.read_text(encoding="utf-8"))
    return P, S


def insert(paper: Path, text: str) -> None:
    """Puts the section into the paper between its two marker lines, or, where they are absent, in place of the one
    comment line that begins "<!-- PART II RESULTS". Refuses if neither is there, or if they are there more than
    once. Running it again gives the same file; a run that dies while writing leaves the paper as it was.
    """
    before = paper.read_text(encoding="utf-8")
    lines = before.split("\n")
    block = [BEGIN, "", *text.rstrip("\n").split("\n"), "", END]
    begin = [i for i, x in enumerate(lines) if x.strip() == BEGIN]
    end = [i for i, x in enumerate(lines) if x.strip() == END]
    if begin or end:
        if len(begin) != 1 or len(end) != 1 or begin[0] > end[0]:
            raise SystemExit(f"{paper}: the lines {BEGIN} and {END} have to be there once each, in that order; nothing is changed")
        lines = lines[: begin[0]] + block + lines[end[0] + 1 :]
    else:
        comment = [i for i, x in enumerate(lines) if x.strip().startswith(COMMENT) and x.strip().endswith("-->")]
        if len(comment) != 1:
            raise SystemExit(f"{paper}: neither the lines {BEGIN} and {END} nor one comment line beginning “{COMMENT}” "
                             f"({len(comment)} found); nothing is changed")  # fmt: skip
        lines = lines[: comment[0]] + block + lines[comment[0] + 1 :]
    after = "\n".join(lines)
    if after == before:
        return
    fd, tmp = tempfile.mkstemp(dir=paper.parent, prefix=f".{paper.name}.", suffix=".tmp")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as fh:
            fh.write(after)
        os.replace(tmp, paper)
    except BaseException:
        Path(tmp).unlink(missing_ok=True)
        raise


def main(argv: list[str] | None = None) -> None:
    ap = argparse.ArgumentParser(description="Part II of the paper, written from the extension's analysis outputs.")
    ap.add_argument("--split", required=True, choices=["dev", "heldout"])
    ap.add_argument("--results", type=Path, default=RESULTS, help="where the analysis's outputs are (default: extension/results)")
    ap.add_argument("--amended", default="", metavar="LABEL", help="write the section from the amended analysis stored beside the registered one")
    ap.add_argument("--out", type=Path, help="where to write the section (default: paper/part2_results_<split>.md)")
    ap.add_argument("--insert", action="store_true", help="also put the section into the paper between its markers")
    ap.add_argument("--paper", type=Path, default=PAPER, help="the paper that --insert changes (default: paper/paper.md)")
    args = ap.parse_args(argv)
    if args.insert and args.split != "heldout":
        raise SystemExit("--insert: a trial on the rehearsal is not put into the paper")
    P, S = load(args.results, args.split, args.amended)
    text = section(P, S, args.split, f"_amended-{args.amended}" if args.amended else "")
    dest = args.out or ROOT / "paper" / f"part2_results_{args.split}.md"
    dest.write_text(text, encoding="utf-8")
    prose = sum(len(x.split()) for x in text.splitlines() if not x.startswith(("|", "**Table")))
    print(f"written {dest} ({len(text.split())} words; {prose} outside the tables and their captions)")
    if args.insert:
        insert(args.paper, text)
        print(f"put into {args.paper} between {BEGIN} and {END}")


if __name__ == "__main__":
    main()
