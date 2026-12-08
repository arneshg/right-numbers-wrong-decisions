"""Response formats: the same derivation, with or without the comparisons written out.

    v1   lower, upper, required, lower_meets_required, upper_below_required, decision          (the R1 format)
    v1b  as v1, with the first predicate named literally (lower_at_or_above_required, "true if lower >= required")
    v2   as v1, with each comparison first written as a string between the two numbers:
         "lower_vs_required": "2.0 < 3.6" before lower_meets_required, and
         "upper_vs_required": "34.7 >= 3.6" before upper_below_required

v2 is the first candidate intervention (development revision 1). Its rationale comes from two observations on
development items: in v1 the model's boolean follows the textbook reading of a confidence interval rather than the
declared rule (ledger R1), and with thinking switched on the model writes the comparison out ("Is 2.0 >= 3.6? No")
and answers correctly (ledger R3, smoke). v2 asks for that written comparison inside the structured response, at a
cost of about 28 more tokens instead of about 700.

A format gives the instruction text, the grammar, the text of a complete response and the prefix of a response up
to any of its decision points (for teacher-forced probes).
"""

from __future__ import annotations

from dataclasses import dataclass

from . import render

__all__ = ["FORMATS", "ResponseFormat", "with_format"]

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
    """v1 with a literal name for the first predicate, to test whether "meets" invites a gist reading."""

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

_V1B_BLOCK = render.FORMAT_BLOCK.replace("lower_meets_required: true if lower is at or above required", "lower_at_or_above_required: true if lower >= required")
assert _V1B_BLOCK != render.FORMAT_BLOCK
_V1B_GRAMMAR = render.RESPONSE_GRAMMAR.replace("lower_meets_required", "lower_at_or_above_required")

FORMATS: dict[str, ResponseFormat] = {
    "v1": _V1("v1", render.FORMAT_BLOCK, render.RESPONSE_GRAMMAR, ("lower_meets_required", "upper_below_required", "decision")),
    "v1b": _V1b("v1b", _V1B_BLOCK, _V1B_GRAMMAR, ("lower_meets_required", "upper_below_required", "decision")),
    "v2": _V2("v2", _V2_BLOCK, _V2_GRAMMAR, ("op_lower", "lower_meets_required", "op_upper", "upper_below_required", "decision")),
}

CANDIDATES = {
    "op_lower": {">=": " >=", "<": " <"},
    "op_upper": {">=": " >=", "<": " <"},
    "lower_meets_required": {"true": " true", "false": " false"},
    "upper_below_required": {"true": " true", "false": " false"},
    "decision": {"intervention": "intervention", "comparator": "comparator", "insufficient": "ins"},
}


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
