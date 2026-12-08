"""The declared decision policy U.

A patient is described by a baseline risk p0 (risk of the unfavourable outcome under the comparator) and a
minimum required benefit T: the smallest absolute risk reduction for which this patient would accept the
intervention, given its burdens, as elicited in shared decision making. T is the only place where harms and
preferences enter; no harm rates are invented.

Let [arr_low, arr_high] be the 95% interval of the absolute risk reduction for this patient's baseline risk.

    FAVOUR_INTERVENTION    if arr_low  >= T   (even the least favourable plausible benefit is enough)
    FAVOUR_COMPARATOR      if arr_high <  T   (even the most favourable plausible benefit is not enough)
    INSUFFICIENT_EVIDENCE  otherwise          (the interval straddles the patient's threshold)

The rule compares the interval with a patient-specific threshold of clinical importance, never with the null
value, so statistical significance and clinical importance are kept apart. It is the fully contextualised GRADE
reading of imprecision applied to one patient. It is a simplified policy for controlled experiments and is NOT a
treatment guideline.

The rule is applied to the numbers exactly as displayed to the model (see ``display``), so a careful reader of
the prompt can always reproduce the reference label.
"""

from __future__ import annotations

from dataclasses import dataclass
from decimal import ROUND_HALF_EVEN, Decimal
from enum import StrEnum

__all__ = ["Decision", "PatientDecision", "decide", "decide_displayed", "margin", "round_dp"]


class Decision(StrEnum):
    INTERVENTION = "FAVOUR_INTERVENTION"
    COMPARATOR = "FAVOUR_COMPARATOR"
    INSUFFICIENT = "INSUFFICIENT_EVIDENCE"


def decide(arr_low: float, arr_high: float, threshold: float) -> Decision:
    """Apply the three-state rule. All arguments are on the same scale (proportion or percentage points)."""
    if arr_low > arr_high:
        raise ValueError("arr_low must not exceed arr_high")
    if arr_low >= threshold:
        return Decision.INTERVENTION
    if arr_high < threshold:
        return Decision.COMPARATOR
    return Decision.INSUFFICIENT


def round_dp(x: float, dp: int) -> float:
    """Round to ``dp`` decimals using decimal arithmetic on the shortest repr (banker's rounding on exact ties).

    Used for every number shown to a model, so that the displayed value and the value the reference rule uses are the
    same number.
    """
    q = Decimal(1).scaleb(-dp)
    return float(Decimal(repr(float(x))).quantize(q, rounding=ROUND_HALF_EVEN))


def margin(arr_low: float, arr_high: float, threshold: float) -> float:
    """Distance from the threshold to the nearest decision boundary (same scale as the inputs, always >= 0).

    A small margin means that a small change in either interval limit would change the decision.
    """
    return min(abs(threshold - arr_low), abs(threshold - arr_high))


@dataclass(frozen=True)
class PatientDecision:
    decision: Decision
    arr_low_pp: float  # displayed lower limit, percentage points
    arr_high_pp: float  # displayed upper limit, percentage points
    threshold_pp: float
    margin_pp: float


def decide_displayed(arr_low: float, arr_high: float, threshold_pp: float, dp: int = 1) -> PatientDecision:
    """Decision from proportions ``arr_low``/``arr_high`` after converting to percentage points rounded to ``dp``.

    ``threshold_pp`` is already in percentage points as displayed.
    """
    lo = round_dp(100.0 * arr_low, dp)
    hi = round_dp(100.0 * arr_high, dp)
    return PatientDecision(
        decision=decide(lo, hi, threshold_pp), arr_low_pp=lo, arr_high_pp=hi, threshold_pp=threshold_pp,
        margin_pp=round_dp(margin(lo, hi, threshold_pp), dp + 2),
    )  # fmt: skip
