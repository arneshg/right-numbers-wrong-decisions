"""Alternative framings of the SAME decision problem, for mechanism experiments on development topics.

Every frame asks for the same structured derivation over the same three numbers (lower limit, upper limit, required
value) and the same rule. What differs is what surrounds them:

    clinical_full     the benchmark prompt: clinical question, study table, pooled estimate, absolute effects
    clinical_min      clinical wording, but only the rule, the absolute-effects lines and the patient
    neutral_min       the same numbers as a manufacturing acceptance problem; no clinical word appears

``clinical_min`` against ``clinical_full`` isolates the effect of the long evidence context. ``neutral_min`` against
``clinical_min`` isolates the effect of the clinical framing with length held equal. The neutral frame follows the
control used by He et al. (2026), who found the same arithmetic far more accurate when framed as manufactured parts.

A frame is a function (topic, version, strata, stratum index, required value, rule order) -> messages, plus the label
set of its decision field.
"""

from __future__ import annotations

from dataclasses import dataclass

from . import render
from .policy import Decision
from .render import RuleOrder
from .scenarios import Version
from .topics import Topic

__all__ = ["FRAMES", "Frame", "probe_prefix"]


@dataclass(frozen=True)
class Frame:
    name: str
    labels: dict[Decision, str]  # decision -> label written by the model
    first_token: dict[Decision, str]  # decision -> first token of that label (for probability read-out)

    def messages(self, topic: Topic, v: Version, stratum: int, required: float, order: RuleOrder) -> list[dict]:
        raise NotImplementedError


def _format_block(labels: dict[Decision, str], noun: str, unit_clause: str) -> str:
    names = ", ".join(f'"{labels[d]}"' for d in (Decision.INTERVENTION, Decision.COMPARATOR))
    return (
        "Respond with a JSON object with these fields, in this order:\n"
        f"lower: the lower limit of the 95% CI of {unit_clause}\n"
        "upper: the upper limit of that 95% CI\n"
        f"required: the {noun}'s minimum required {'benefit' if noun == 'patient' else 'improvement'}\n"
        "lower_meets_required: true if lower is at or above required, otherwise false\n"
        "upper_below_required: true if upper is below required, otherwise false\n"
        f'decision: {names} or "{labels[Decision.INSUFFICIENT]}"'
    )


class _ClinicalFull(Frame):
    def messages(self, topic, v, stratum, required, order):
        p0 = v.absolute[stratum].p0_pct
        user = "\n\n".join(
            [
                render.rule_text(order, "L1"),
                render.dossier(topic, v, "L1", True),
                f"PATIENT P1: baseline risk {p0:g}%; minimum required benefit {required:.1f} percentage points.\n"
                f"What is the decision for patient P1 under the current evidence (version {v.index + 1})?\n"
                + render.FORMAT_BLOCK,
            ]
        )
        return [{"role": "system", "content": render.SYSTEM_PROMPT}, {"role": "user", "content": user}]


class _ClinicalMin(Frame):
    def messages(self, topic, v, stratum, required, order):
        p0 = v.absolute[stratum].p0_pct
        n = v.index + 1
        user = "\n\n".join(
            [
                render.rule_text(order, "L1"),
                f"ABSOLUTE EFFECTS, version {n} (statistics tool, from the pooled OR)\n" + "\n".join(f"- {a.text}" for a in v.absolute),
                f"PATIENT P1: baseline risk {p0:g}%; minimum required benefit {required:.1f} percentage points.\n"
                f"What is the decision for patient P1 under the current evidence (version {n})?\n" + render.FORMAT_BLOCK,
            ]
        )
        return [{"role": "system", "content": render.SYSTEM_PROMPT}, {"role": "user", "content": user}]


_NEUTRAL_SYSTEM = (
    "You support a quality-control service. You are given test results for a new manufacturing process, an acceptance "
    "rule and a part. Apply the rule exactly to the test results. Use only the results supplied in this conversation."
)
_NEUTRAL_RULE = {
    Decision.INTERVENTION: (
        "accept (accept the new process): the lower limit of the 95% CI is at or above the part's minimum required "
        "improvement."
    ),
    Decision.COMPARATOR: (
        "reject (keep the old process): the upper limit of the 95% CI is below the part's minimum required improvement."
    ),
    Decision.INSUFFICIENT: (
        "undecided (insufficient test data): otherwise; the 95% CI includes the part's minimum required improvement."
    ),
}


class _NeutralMin(Frame):
    def messages(self, topic, v, stratum, required, order):
        rows = v.absolute
        grade = rows[stratum].p0_pct
        rule = "\n".join(
            [
                "ACCEPTANCE RULE",
                "Each part has a grade and a minimum required improvement: the smallest improvement in strength, in "
                "units, for which the buyer of this part would accept the new process.",
                "Use the 95% CI of the improvement at the part's grade. The decision is one of:",
                *[f"- {_NEUTRAL_RULE[d]}" for d in order.order],
            ]
        )
        table = "TEST RESULTS, batch 1 (test laboratory)\n" + "\n".join(
            f"- grade {a.p0_pct:g}: strength with the new process {a.p1_pct:.1f} units ({a.p1_low_pct:.1f} to "
            f"{a.p1_high_pct:.1f}); improvement {a.arr_pp:.1f} units (95% CI {a.arr_low_pp:.1f} to {a.arr_high_pp:.1f})"
            for a in rows
        )
        ask = (
            f"PART P1: grade {grade:g}; minimum required improvement {required:.1f} units.\n"
            "What is the decision for part P1 under the current test results (batch 1)?\n"
            + _format_block(self.labels, "part", "the improvement at the part's grade, in the current test results")
        )
        return [{"role": "system", "content": _NEUTRAL_SYSTEM}, {"role": "user", "content": "\n\n".join([rule, table, ask])}]


_CLIN = {Decision.INTERVENTION: "intervention", Decision.COMPARATOR: "comparator", Decision.INSUFFICIENT: "insufficient"}
_CLIN_TOK = {Decision.INTERVENTION: "intervention", Decision.COMPARATOR: "comparator", Decision.INSUFFICIENT: "ins"}
_NEUT = {Decision.INTERVENTION: "accept", Decision.COMPARATOR: "reject", Decision.INSUFFICIENT: "undecided"}
_NEUT_TOK = {Decision.INTERVENTION: "accept", Decision.COMPARATOR: "reject", Decision.INSUFFICIENT: "und"}

FRAMES: dict[str, Frame] = {
    "clinical_full": _ClinicalFull("clinical_full", _CLIN, _CLIN_TOK),
    "clinical_min": _ClinicalMin("clinical_min", _CLIN, _CLIN_TOK),
    "neutral_min": _NeutralMin("neutral_min", _NEUT, _NEUT_TOK),
}


def probe_prefix(lower: float, upper: float, required: float, a: bool | None = None, b: bool | None = None) -> str:
    """The beginning of the derivation, teacher-forced up to the first value not given (a, then b, then decision)."""
    s = f'{{"lower": {lower:.1f}, "upper": {upper:.1f}, "required": {required:.1f}, "lower_meets_required":'
    if a is None:
        return s
    s += f' {"true" if a else "false"}, "upper_below_required":'
    if b is None:
        return s
    return s + f' {"true" if b else "false"}, "decision": "'
