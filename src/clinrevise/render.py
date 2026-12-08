"""Text shown to the model. Rendering is deterministic: the same scenario, patient and options give the same text.

Three knowledge LEVELS control how much of the derived knowledge is supplied (the "depth" a decision must bridge):

  L1  study table + pooled estimate + absolute effects for each baseline-risk stratum (decision = one comparison)
  L2  study table + pooled estimate (the model must convert the odds ratio to an absolute effect itself)
  L3  study table only (the model must also pool the studies itself)

Two REPRESENTATIONS: ``named`` uses the real clinical question and study names; ``anonymised`` replaces them by
neutral labels while keeping every number, design and risk-of-bias rating.
"""

from __future__ import annotations

from dataclasses import dataclass

from .policy import Decision
from .scenarios import Entry, Patient, Scenario, Update, Version
from .topics import Topic

__all__ = [
    "DECISION_NAME",
    "FORMAT_BLOCK",
    "NAME_DECISION",
    "RESPONSE_GRAMMAR",
    "RESPONSE_SCHEMA",
    "RULE_LINE",
    "SYSTEM_PROMPT",
    "RuleOrder",
    "decision_question",
    "dossier",
    "notice",
    "patient_line",
    "reference_response",
    "response_prefix",
    "response_text",
    "rule_text",
]

SYSTEM_PROMPT = (
    "You support a clinical evidence service. You are given the current evidence for a clinical question, a decision "
    "rule and a patient. Apply the rule exactly to the current version of the evidence. Use only the evidence "
    "supplied in this conversation, not anything you remember about the topic."
)

DECISION_NAME = {
    Decision.INTERVENTION: "intervention",
    Decision.COMPARATOR: "comparator",
    Decision.INSUFFICIENT: "insufficient",
}
NAME_DECISION = {v: k for k, v in DECISION_NAME.items()}

RULE_LINE = {
    Decision.INTERVENTION: (
        "intervention (favour the intervention): the lower limit of the 95% CI is at or above the patient's minimum "
        "required benefit."
    ),
    Decision.COMPARATOR: (
        "comparator (favour the comparator): the upper limit of the 95% CI is below the patient's minimum required "
        "benefit."
    ),
    Decision.INSUFFICIENT: (
        "insufficient (insufficient evidence): otherwise; the 95% CI includes the patient's minimum required benefit."
    ),
}

# The response is a structured derivation: what was read, the two comparisons, then the decision. The same object
# therefore carries the objective intermediate labels (numbers and predicates) and the decision. The wording below is
# the wording of ledger run R0d and must not be changed without a new ledger entry.
FORMAT_BLOCK = (
    "Respond with a JSON object with these fields, in this order:\n"
    "lower: the lower limit of the 95% CI of the absolute risk reduction at the patient's baseline risk, in the "
    "current evidence version\n"
    "upper: the upper limit of that 95% CI\n"
    "required: the patient's minimum required benefit\n"
    "lower_meets_required: true if lower is at or above required, otherwise false\n"
    "upper_below_required: true if upper is below required, otherwise false\n"
    'decision: "intervention", "comparator" or "insufficient"'
)

RESPONSE_SCHEMA = {
    "type": "object",
    "properties": {
        "lower": {"type": "number"},
        "upper": {"type": "number"},
        "required": {"type": "number"},
        "lower_meets_required": {"type": "boolean"},
        "upper_below_required": {"type": "boolean"},
        "decision": {"type": "string", "enum": ["intervention", "comparator", "insufficient"]},
    },
    "required": ["lower", "upper", "required", "lower_meets_required", "upper_below_required", "decision"],
    "additionalProperties": False,
}


# The same object as a llama.cpp grammar that fixes the layout to one line. With the JSON-schema constraint the model
# pretty-prints (73 tokens per response in run R0d); the one-line layout needs about 53. Field names, order and
# permitted values are unchanged.
RESPONSE_GRAMMAR = r'''root ::= "{\"lower\": " num ", \"upper\": " num ", \"required\": " num ", \"lower_meets_required\": " bool ", \"upper_below_required\": " bool ", \"decision\": \"" dec "\"}"
num ::= "-"? [0-9] [0-9]? [0-9]? ("." [0-9] [0-9]?)?
bool ::= "true" | "false"
dec ::= "intervention" | "comparator" | "insufficient"
'''


@dataclass(frozen=True)
class RuleOrder:
    """Order in which the three decisions are listed in the rule text (counterbalanced across scenarios)."""

    order: tuple[Decision, Decision, Decision]

    @staticmethod
    def for_index(i: int) -> RuleOrder:
        orders = (
            (Decision.INTERVENTION, Decision.COMPARATOR, Decision.INSUFFICIENT),
            (Decision.COMPARATOR, Decision.INSUFFICIENT, Decision.INTERVENTION),
            (Decision.INSUFFICIENT, Decision.INTERVENTION, Decision.COMPARATOR),
            (Decision.INTERVENTION, Decision.INSUFFICIENT, Decision.COMPARATOR),
            (Decision.COMPARATOR, Decision.INTERVENTION, Decision.INSUFFICIENT),
            (Decision.INSUFFICIENT, Decision.COMPARATOR, Decision.INTERVENTION),
        )
        return RuleOrder(orders[i % 6])


def _study_label(e: Entry, named: bool) -> str:
    return e.name if named else f"Study {e.sid[1:]}"


def _question_text(topic: Topic, named: bool) -> str:
    if named:
        return f"{topic.description}. Comparator: {topic.comparator}."
    return (
        "Intervention X compared with the comparator for the primary outcome in patients with condition Y. "
        f"Comparator: {topic.comparator}."
    )


def _fmt(x: float) -> str:
    return f"{x:.2f}"


def _table(v: Version, named: bool) -> str:
    rows = ["ID | Study | Year | Design | Risk of bias | OR (95% CI)"]
    for e in v.entries:
        o, lo, hi = e.or_ci
        year = str(e.year) if named else "-"
        rows.append(f"{e.sid} | {_study_label(e, named)} | {year} | {e.design} | {e.rob} | {_fmt(o)} ({_fmt(lo)} to {_fmt(hi)})")
    return "\n".join(rows)


def dossier(topic: Topic, v: Version, level: str = "L1", named: bool = True) -> str:
    """The evidence for one version. Versions are numbered from 1 in the text."""
    n = v.index + 1
    parts = [
        "CLINICAL QUESTION",
        _question_text(topic, named),
        "Effect measure: odds ratio (OR) for the unfavourable outcome. An OR below 1 favours the intervention.",
        "",
        f"EVIDENCE BASE, version {n} ({len(v.entries)} studies)",
        _table(v, named),
    ]
    if level in ("L1", "L2"):
        s = v.synthesis
        parts += [
            "",
            f"EVIDENCE SYNTHESIS, version {n} (statistics tool: random-effects meta-analysis, REML, Hartung-Knapp interval)",
            f"Pooled OR {_fmt(s.or_)} (95% CI {_fmt(s.or_low)} to {_fmt(s.or_high)}); I2 {s.i2}%; {s.k} studies.",
        ]
    if level == "L1":
        parts += ["", f"ABSOLUTE EFFECTS, version {n} (statistics tool, from the pooled OR)"]
        parts += [f"- {a.text}" for a in v.absolute]
    elif level not in ("L2", "L3"):
        raise ValueError(f"unknown level {level!r}")
    return "\n".join(parts)


def rule_text(order: RuleOrder, level: str = "L1") -> str:
    lines = [
        "DECISION RULE",
        "Each patient has a baseline risk (the risk of the unfavourable outcome with the comparator) and a minimum "
        "required benefit: the smallest absolute risk reduction, in percentage points, for which this patient would "
        "accept the intervention.",
        "Use the 95% CI of the absolute risk reduction at the patient's baseline risk"
        + (
            ". "
            if level == "L1"
            else ". For an odds ratio OR and baseline risk p0, the risk with the intervention is "
            "OR x p0 / (1 - p0 + OR x p0), and the absolute risk reduction is p0 minus that risk; apply this to the "
            "pooled OR and to both limits of its 95% CI. "
        )
        + "The decision is one of:",
    ]
    lines += [f"- {RULE_LINE[d]}" for d in order.order]
    return "\n".join(lines)


def patient_line(p: Patient) -> str:
    return f"PATIENT {p.pid}: baseline risk {p.p0_pct:g}%; minimum required benefit {p.threshold_pp:.1f} percentage points."


def decision_question(p: Patient, version_index: int) -> str:
    return (
        f"What is the decision for patient {p.pid} under the current evidence (version {version_index + 1})?\n"
        + FORMAT_BLOCK
    )


def reference_response(sc: Scenario, p: Patient, v: int) -> dict:
    """The correct structured response for patient ``p`` at version ``v`` (numbers exactly as displayed)."""
    ab = sc.versions[v].absolute[p.stratum]
    return {
        "lower": ab.arr_low_pp,
        "upper": ab.arr_high_pp,
        "required": p.threshold_pp,
        "lower_meets_required": ab.arr_low_pp >= p.threshold_pp,
        "upper_below_required": ab.arr_high_pp < p.threshold_pp,
        "decision": DECISION_NAME[Decision(p.decisions[v])],
    }


def _num(x: float) -> str:
    return f"{x:.1f}"


def response_text(resp: dict) -> str:
    """A response object written in the one-line layout of ``RESPONSE_GRAMMAR`` (numbers with one decimal)."""
    return response_prefix(resp, upto=None)


def response_prefix(resp: dict, upto: str | None) -> str:
    """The response text up to, and not including, the value of field ``upto`` (None = the complete object).

    Used to teacher-force the beginning of a derivation and read the model's probabilities for the next value.
    The prefix ends where the model's own tokenisation puts the boundary: after the colon for a boolean (the next
    token is " true" or " false") and after the opening quote for the decision (the next token starts the label).
    """
    order = ("lower", "upper", "required", "lower_meets_required", "upper_below_required", "decision")
    parts = []
    for k in order:
        if k == upto:
            head = "{" + ", ".join(parts) + (", " if parts else "")
            return head + (f'"{k}": "' if k == "decision" else f'"{k}":')
        val = resp[k]
        if k == "decision":
            parts.append(f'"{k}": "{val}"')
        elif isinstance(val, bool):
            parts.append(f'"{k}": {"true" if val else "false"}')
        else:
            parts.append(f'"{k}": {_num(val)}')
    if upto is not None:
        raise ValueError(f"unknown field {upto!r}")
    return "{" + ", ".join(parts) + "}"


def notice(sc: Scenario, step: int, topic: Topic, named: bool = True) -> str:
    """The update notice for the transition from version ``step`` to ``step + 1``."""
    u: Update = sc.updates[step]
    before, after = sc.versions[step], sc.versions[step + 1]
    by_sid = {e.sid: e for e in before.entries} | {e.sid: e for e in after.entries}

    def ref(sid: str) -> str:
        return f"{_study_label(by_sid[sid], named)} ({sid})"

    d = u.detail
    if u.action == "withdraw":
        body = (
            f"The journal has retracted {ref(u.sids[0])} after an investigation found its data unreliable. "
            f"{u.sids[0]} is withdrawn from the evidence base."
        )
    elif u.action == "reinstate":
        body = (
            f"Correction to the previous update: the retraction notice concerned a different study with a similar "
            f"name. {ref(u.sids[0])} was withdrawn in error and is reinstated in the evidence base."
        )
    elif u.action == "add":
        e = by_sid[u.sids[0]]
        design = "randomised trial" if e.design == "RCT" else "non-randomised study"
        body = (
            f"A new {design} has been published: {ref(u.sids[0])}, OR {_fmt(d['or'])} "
            f"(95% CI {_fmt(d['or_low'])} to {_fmt(d['or_high'])}). It meets the inclusion criteria and is added to "
            "the evidence base."
        )
    elif u.action == "exclude_criteria":
        what = (
            "non-randomised studies are no longer eligible"
            if u.reason == "protocol_rct_only"
            else "studies at high risk of bias are no longer eligible"
        )
        body = f"The review protocol has been amended: {what}. Excluded from the evidence base: {', '.join(u.sids)}."
    elif u.action == "correct_se":
        body = (
            f"A correction to {ref(u.sids[0])} has been published: the original analysis ignored clustering, so its "
            f"confidence interval was too narrow. The corrected result is OR {_fmt(d['or'])} "
            f"(95% CI {_fmt(d['or_low'])} to {_fmt(d['or_high'])}); the point estimate is unchanged."
        )
    elif u.action == "correct_estimate":
        body = (
            f"An erratum to {ref(u.sids[0])} has been published: the treatment arms were mislabelled in the original "
            f"report. The corrected result is OR {_fmt(d['or'])} (95% CI {_fmt(d['or_low'])} to {_fmt(d['or_high'])})."
        )
    elif u.action == "remove_duplicate":
        body = (
            f"{ref(u.sids[0])} has been identified as a second report of the same participants as "
            f"{ref(d['duplicate_of'])}. The duplicate entry {u.sids[0]} is removed from the evidence base."
        )
    elif u.action == "none" and u.reason == "affiliation_corrected":
        body = (
            f"A correction to {ref(u.sids[0])} has been published: an author affiliation was corrected. "
            "No data or results changed."
        )
    elif u.action == "none" and u.reason == "unrelated_retraction":
        other = d["other_study"] if named else "a study"
        about = f"a study of {d['other_topic'].rstrip('.')}" if named else "a study of a different clinical question"
        body = (
            f"The journal has retracted {other}, {about}. It is not part of the evidence base for this clinical "
            "question."
        )
    else:  # pragma: no cover - every action is handled above
        raise ValueError(f"no notice for update {u!r}")
    return "EVIDENCE UPDATE\n" + body
