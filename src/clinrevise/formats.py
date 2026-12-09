"""Response formats: the same derivation, with or without the comparisons written out.

    v1   lower, upper, required, lower_meets_required, upper_below_required, decision          (the R1 format)
    v1b  as v1, with only the NAME of the first predicate changed (lower_at_or_above_required); its definition keeps
         v1's words ("true if lower is at or above required")
    v1c  as v1, with only the DEFINITION of the first predicate changed ("true if lower >= required"); the name stays
         lower_meets_required
         (v1b and v1c are wording controls, not candidates for the intervention. Before any run of either, v1b
         changed name and definition together; they were separated on the advice of the review of 2026-12-09.)
    v2   as v1, with each comparison first written as a string between the two numbers:
         "lower_vs_required": "2.0 < 3.6" before lower_meets_required, and
         "upper_vs_required": "34.7 >= 3.6" before upper_below_required

v2 is the first candidate intervention (development revision 1). Its rationale comes from two observations on
development items: in v1 the model's boolean follows the textbook reading of a confidence interval rather than the
declared rule (ledger R1), and with thinking switched on the model writes the comparison out ("Is 2.0 >= 3.6? No")
and answers correctly (ledger R3, smoke). v2 asks for that written comparison inside the structured response, at a
cost of about 28 more tokens instead of about 700.

    v3   as v1, with each condition of the rule first written with the numbers in place of the words, operator
         fixed: "lower_condition": "2.0 >= 3.6" before lower_meets_required, and
         "upper_condition": "34.7 < 3.6" before upper_below_required
    v3m  as v3, with the decision field described as a function of the two booleans

v3 and v3m are development revisions 2 and 3. Rationale (ledger R4): in v2 the model sometimes writes the rule's
own condition ("5.2 >= 7.8") instead of the true relation and still evaluates it correctly, so v2's instruction is
ambiguous about what the string means. v3 asks for the condition outright: writing it is copying, and the boolean
is its evaluation. v3m adds the mapping from booleans to decision, aimed at the few v2 answers that wrote two false
booleans and then "intervention".

Criteria written before either was run, on the 576 development items of R1 (teacher-forced probes):
    v3   both booleans at least 95% accurate, each with the lower end of its 95% interval above the v1 estimate;
         boolean a at least 90% accurate in stratum A (requirement between the lower limit and the point estimate,
         lower limit above zero); decision step at least 95% accurate in each reference class.
    v3m  the same, and decision-step accuracy in stratum A not below v3's.
Choice of the format for the confirmatory run, also fixed now: among the formats that meet their criteria, the one
with the highest share of items with every step correct; a format within 0.5 points of the best is preferred if its
instruction is simpler or less ambiguous (v3 before v3m, v3 before v2). The choice is then checked in free
generation on the 288 items of the 18 development topics of R1 stage A: if it is more than 2 points below v2 there,
v2 is used.

Controls added on 2026-12-09 after the adversarial review of the protocol, before any of them was run. None is a
candidate for the intervention; each isolates one ingredient of v3m.

    v1m   v1 with only v3m's description of the decision field (the mapping from the two booleans): the mapping
          without the written conditions
    v3mn  v3m with each written condition replaced by the two numbers side by side and no operator
          ("lower_and_required": "2.0, 3.6"), and v1's definitions of the booleans: the same amount of text and the
          same adjacency of the numbers, without the condition. "Writing the condition" is claimed as the active
          ingredient only if v3m beats this control.
    v1s   v1 with the two booleans in the other order (upper_below_required first): is "upper < required" rarely
          affirmed because of what it says, or because it is the second boolean and follows a "false"?

A format gives the instruction text, the grammar, the text of a complete response and the prefix of a response up
to any of its decision points (for teacher-forced probes).
"""

from __future__ import annotations

from dataclasses import dataclass

from . import render

__all__ = ["FORMATS", "FREE_BLOCK", "ResponseFormat", "free_form", "with_format"]

# The free-form answer: no object, no grammar, reasoning mode off. It is the comparator that the literature on
# structured output asks for (an answer-first constrained format against the same question answered in prose), and it
# is scored on its last "DECISION:" line only. Written on 2026-12-09, before any answer in this form existed.
FREE_BLOCK = (
    "Work through the rule for this patient step by step, in a few short sentences, using the numbers of the current "
    "evidence version. Then end with a final line that reads \"DECISION: intervention\", \"DECISION: comparator\" or "
    "\"DECISION: insufficient\"."
)

_NUM = 'num ::= "-"? [0-9] [0-9]? [0-9]? ("." [0-9] [0-9]?)?'
_TAIL = 'bool ::= "true" | "false"\ndec ::= "intervention" | "comparator" | "insufficient"\n'


def _n(x: float) -> str:
    return f"{x:.1f}"


def _b(x: bool) -> str:
    return "true" if x else "false"


@dataclass(frozen=True)
class ResponseFormat:
    name: str
    block: str
    grammar: str
    points: tuple[str, ...]  # decision points that can be probed, in order

    def pieces(self, r: dict) -> list[tuple[str, str, str]]:
        """(decision point, text before the value, value text) for every field, in order."""
        raise NotImplementedError

    def text(self, r: dict) -> str:
        return "".join(before + value for _, before, value in self.pieces(r)) + self._close(r)

    def _close(self, r: dict) -> str:
        return '"}'

    def prefix(self, r: dict, upto: str) -> str:
        """The response up to, and not including, the value at decision point ``upto``."""
        out = ""
        for point, before, value in self.pieces(r):
            if point == upto:
                return out + before
            out += before + value
        raise ValueError(f"unknown decision point {upto!r} for format {self.name}")


class _V1(ResponseFormat):
    def pieces(self, r):
        return [
            ("", '{"lower": ', _n(r["lower"])),
            ("", ', "upper": ', _n(r["upper"])),
            ("", ', "required": ', _n(r["required"])),
            ("lower_meets_required", ', "lower_meets_required":', " " + _b(r["lower_meets_required"])),
            ("upper_below_required", ', "upper_below_required":', " " + _b(r["upper_below_required"])),
            ("decision", ', "decision": "', r["decision"]),
        ]


class _V1b(ResponseFormat):
    """v1 with a literal name for the first predicate (the definition is unchanged): does the word "meets" matter?"""

    def pieces(self, r):
        return [
            ("", '{"lower": ', _n(r["lower"])),
            ("", ', "upper": ', _n(r["upper"])),
            ("", ', "required": ', _n(r["required"])),
            ("lower_meets_required", ', "lower_at_or_above_required":', " " + _b(r["lower_meets_required"])),
            ("upper_below_required", ', "upper_below_required":', " " + _b(r["upper_below_required"])),
            ("decision", ', "decision": "', r["decision"]),
        ]


class _V2(ResponseFormat):
    def pieces(self, r):
        lo, hi, t = _n(r["lower"]), _n(r["upper"]), _n(r["required"])
        op_lo = " >=" if r["lower"] >= r["required"] else " <"
        op_hi = " <" if r["upper"] < r["required"] else " >="
        return [
            ("", '{"lower": ', lo),
            ("", ', "upper": ', hi),
            ("", ', "required": ', t),
            ("op_lower", f', "lower_vs_required": "{lo}', op_lo),
            ("lower_meets_required", f' {t}", "lower_meets_required":', " " + _b(r["lower_meets_required"])),
            ("op_upper", f', "upper_vs_required": "{hi}', op_hi),
            ("upper_below_required", f' {t}", "upper_below_required":', " " + _b(r["upper_below_required"])),
            ("decision", ', "decision": "', r["decision"]),
        ]


class _V3(ResponseFormat):
    def pieces(self, r):
        lo, hi, t = _n(r["lower"]), _n(r["upper"]), _n(r["required"])
        return [
            ("", '{"lower": ', lo),
            ("", ', "upper": ', hi),
            ("", ', "required": ', t),
            ("", ', "lower_condition": "', f"{lo} >= {t}"),
            ("lower_meets_required", '", "lower_meets_required":', " " + _b(r["lower_meets_required"])),
            ("", ', "upper_condition": "', f"{hi} < {t}"),
            ("upper_below_required", '", "upper_below_required":', " " + _b(r["upper_below_required"])),
            ("decision", ', "decision": "', r["decision"]),
        ]


class _V3mn(ResponseFormat):
    def pieces(self, r):
        lo, hi, t = _n(r["lower"]), _n(r["upper"]), _n(r["required"])
        return [
            ("", '{"lower": ', lo),
            ("", ', "upper": ', hi),
            ("", ', "required": ', t),
            ("", ', "lower_and_required": "', f"{lo}, {t}"),
            ("lower_meets_required", '", "lower_meets_required":', " " + _b(r["lower_meets_required"])),
            ("", ', "upper_and_required": "', f"{hi}, {t}"),
            ("upper_below_required", '", "upper_below_required":', " " + _b(r["upper_below_required"])),
            ("decision", ', "decision": "', r["decision"]),
        ]


class _V1s(ResponseFormat):
    """v1 with the booleans exchanged: upper_below_required is written first."""

    def pieces(self, r):
        return [
            ("", '{"lower": ', _n(r["lower"])),
            ("", ', "upper": ', _n(r["upper"])),
            ("", ', "required": ', _n(r["required"])),
            ("upper_below_required", ', "upper_below_required":', " " + _b(r["upper_below_required"])),
            ("lower_meets_required", ', "lower_meets_required":', " " + _b(r["lower_meets_required"])),
            ("decision", ', "decision": "', r["decision"]),
        ]


_V2_BLOCK = (
    "Respond with a JSON object with these fields, in this order:\n"
    "lower: the lower limit of the 95% CI of the absolute risk reduction at the patient's baseline risk, in the "
    "current evidence version\n"
    "upper: the upper limit of that 95% CI\n"
    "required: the patient's minimum required benefit\n"
    "lower_vs_required: the comparison of the two numbers, written as lower, then < or >=, then required\n"
    "lower_meets_required: true if lower is at or above required, otherwise false\n"
    "upper_vs_required: the comparison of the two numbers, written as upper, then < or >=, then required\n"
    "upper_below_required: true if upper is below required, otherwise false\n"
    'decision: "intervention", "comparator" or "insufficient"'
)

_V2_GRAMMAR = (
    'root ::= "{\\"lower\\": " num ", \\"upper\\": " num ", \\"required\\": " num '
    '", \\"lower_vs_required\\": \\"" num op num "\\", \\"lower_meets_required\\": " bool '
    '", \\"upper_vs_required\\": \\"" num op num "\\", \\"upper_below_required\\": " bool '
    '", \\"decision\\": \\"" dec "\\"}"\n' + _NUM + '\nop ::= " < " | " >= "\n' + _TAIL
)

_V3_HEAD = (
    "Respond with a JSON object with these fields, in this order:\n"
    "lower: the lower limit of the 95% CI of the absolute risk reduction at the patient's baseline risk, in the "
    "current evidence version\n"
    "upper: the upper limit of that 95% CI\n"
    "required: the patient's minimum required benefit\n"
    'lower_condition: the condition "lower >= required" with the two numbers written in place of the words\n'
    "lower_meets_required: true if that condition holds, otherwise false\n"
    'upper_condition: the condition "upper < required" with the two numbers written in place of the words\n'
    "upper_below_required: true if that condition holds, otherwise false\n"
)
_V3_BLOCK = _V3_HEAD + 'decision: "intervention", "comparator" or "insufficient"'
_V3M_BLOCK = _V3_HEAD + (
    'decision: "intervention" if lower_meets_required is true, "comparator" if upper_below_required is true, '
    'otherwise "insufficient"'
)
_V3_GRAMMAR = (
    'root ::= "{\\"lower\\": " num ", \\"upper\\": " num ", \\"required\\": " num '
    '", \\"lower_condition\\": \\"" num " >= " num "\\", \\"lower_meets_required\\": " bool '
    '", \\"upper_condition\\": \\"" num " < " num "\\", \\"upper_below_required\\": " bool '
    '", \\"decision\\": \\"" dec "\\"}"\n' + _NUM + "\n" + _TAIL
)

_MAPPING = (
    'decision: "intervention" if lower_meets_required is true, "comparator" if upper_below_required is true, '
    'otherwise "insufficient"'
)
_PLAIN_DECISION = 'decision: "intervention", "comparator" or "insufficient"'
assert render.FORMAT_BLOCK.endswith(_PLAIN_DECISION) and _V3M_BLOCK.endswith(_MAPPING)
_V1M_BLOCK = render.FORMAT_BLOCK[: -len(_PLAIN_DECISION)] + _MAPPING
_V3MN_BLOCK = (
    "Respond with a JSON object with these fields, in this order:\n"
    "lower: the lower limit of the 95% CI of the absolute risk reduction at the patient's baseline risk, in the "
    "current evidence version\n"
    "upper: the upper limit of that 95% CI\n"
    "required: the patient's minimum required benefit\n"
    "lower_and_required: the two numbers lower and required, separated by a comma\n"
    "lower_meets_required: true if lower is at or above required, otherwise false\n"
    "upper_and_required: the two numbers upper and required, separated by a comma\n"
    "upper_below_required: true if upper is below required, otherwise false\n"
) + _MAPPING
_V3MN_GRAMMAR = (
    'root ::= "{\\"lower\\": " num ", \\"upper\\": " num ", \\"required\\": " num '
    '", \\"lower_and_required\\": \\"" num ", " num "\\", \\"lower_meets_required\\": " bool '
    '", \\"upper_and_required\\": \\"" num ", " num "\\", \\"upper_below_required\\": " bool '
    '", \\"decision\\": \\"" dec "\\"}"\n' + _NUM + "\n" + _TAIL
)
_B_LINE = "upper_below_required: true if upper is below required, otherwise false\n"
_A_FULL = "lower_meets_required: true if lower is at or above required, otherwise false\n"
assert _A_FULL + _B_LINE in render.FORMAT_BLOCK
_V1S_BLOCK = render.FORMAT_BLOCK.replace(_A_FULL + _B_LINE, _B_LINE + _A_FULL)
_V1S_GRAMMAR = (
    'root ::= "{\\"lower\\": " num ", \\"upper\\": " num ", \\"required\\": " num '
    '", \\"upper_below_required\\": " bool ", \\"lower_meets_required\\": " bool '
    '", \\"decision\\": \\"" dec "\\"}"\n' + _NUM + "\n" + _TAIL
)

_A_LINE = "lower_meets_required: true if lower is at or above required"
assert _A_LINE in render.FORMAT_BLOCK
_V1B_BLOCK = render.FORMAT_BLOCK.replace(_A_LINE, "lower_at_or_above_required: true if lower is at or above required")
_V1C_BLOCK = render.FORMAT_BLOCK.replace(_A_LINE, "lower_meets_required: true if lower >= required")
_V1B_GRAMMAR = render.RESPONSE_GRAMMAR.replace("lower_meets_required", "lower_at_or_above_required")

class _V1r(ResponseFormat):
    """v1 with a free-text reasoning field in front: the generic remedy of the literature on structured output (a
    reasoning field before the answer fields). A comparator for the formats that write the rule's conditions; never a
    candidate. Used in free generation only, so it has no decision points to probe. Written on 2026-12-09, before any
    answer in this format existed.
    """

    def pieces(self, r):
        raise NotImplementedError("format v1r is not probed")


_V1R_HEAD = "Respond with a JSON object with these fields, in this order:\n"
assert render.FORMAT_BLOCK.startswith(_V1R_HEAD)
_V1R_BLOCK = _V1R_HEAD + "reasoning: one or two sentences that apply the rule to this patient's numbers\n" + render.FORMAT_BLOCK[len(_V1R_HEAD) :]
_V1R_GRAMMAR = (
    'root ::= "{\\"reasoning\\": \\"" text "\\", \\"lower\\": " num ", \\"upper\\": " num ", \\"required\\": " num '
    '", \\"lower_meets_required\\": " bool ", \\"upper_below_required\\": " bool ", \\"decision\\": \\"" dec "\\"}"\n'
    'text ::= [^"\\\\\\n]{1,400}\n' + _NUM + "\n" + _TAIL
)

FORMATS: dict[str, ResponseFormat] = {
    "v1r": _V1r("v1r", _V1R_BLOCK, _V1R_GRAMMAR, ()),
    "v1": _V1("v1", render.FORMAT_BLOCK, render.RESPONSE_GRAMMAR, ("lower_meets_required", "upper_below_required", "decision")),
    "v1b": _V1b("v1b", _V1B_BLOCK, _V1B_GRAMMAR, ("lower_meets_required", "upper_below_required", "decision")),
    "v1c": _V1("v1c", _V1C_BLOCK, render.RESPONSE_GRAMMAR, ("lower_meets_required", "upper_below_required", "decision")),
    "v2": _V2("v2", _V2_BLOCK, _V2_GRAMMAR, ("op_lower", "lower_meets_required", "op_upper", "upper_below_required", "decision")),
    "v3": _V3("v3", _V3_BLOCK, _V3_GRAMMAR, ("lower_meets_required", "upper_below_required", "decision")),
    "v3m": _V3("v3m", _V3M_BLOCK, _V3_GRAMMAR, ("lower_meets_required", "upper_below_required", "decision")),
    "v1m": _V1("v1m", _V1M_BLOCK, render.RESPONSE_GRAMMAR, ("lower_meets_required", "upper_below_required", "decision")),
    "v3mn": _V3mn("v3mn", _V3MN_BLOCK, _V3MN_GRAMMAR, ("lower_meets_required", "upper_below_required", "decision")),
    "v1s": _V1s("v1s", _V1S_BLOCK, _V1S_GRAMMAR, ("upper_below_required", "lower_meets_required", "decision")),
}

CANDIDATES = {
    "op_lower": {">=": " >=", "<": " <"},
    "op_upper": {">=": " >=", "<": " <"},
    "lower_meets_required": {"true": " true", "false": " false"},
    "upper_below_required": {"true": " true", "false": " false"},
    "decision": {"intervention": "intervention", "comparator": "comparator", "insufficient": "ins"},
}


def free_form(messages: list[dict]) -> list[dict]:
    """The same conversation asking for a free-form answer that ends with a decision line."""
    out, n = [], 0
    for m in messages:
        c = m["content"]
        if m["role"] == "user" and render.FORMAT_BLOCK in c:
            c = c.replace(render.FORMAT_BLOCK, FREE_BLOCK)
            n += 1
        out.append({**m, "content": c})
    if n == 0:
        raise ValueError("no response-format block found in the conversation")
    return out


def with_format(messages: list[dict], fmt: ResponseFormat) -> list[dict]:
    """The same conversation asking for another response format (replaces the instruction block in every user turn)."""
    out = []
    n = 0
    for m in messages:
        c = m["content"]
        if m["role"] == "user" and render.FORMAT_BLOCK in c:
            c = c.replace(render.FORMAT_BLOCK, fmt.block)
            n += 1
        out.append({**m, "content": c})
    if n == 0:
        raise ValueError("no response-format block found in the conversation")
    return out
