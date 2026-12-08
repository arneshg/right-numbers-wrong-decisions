"""From a relative effect and a patient's baseline risk to absolute effects.

Convention used throughout the benchmark (it is the convention of the source dataset): the odds ratio refers to
the UNFAVOURABLE outcome (the occurrence of an undesirable event, or the non-occurrence of a desirable one), so an
odds ratio below 1 favours the intervention. ``p0`` is the patient's risk of the unfavourable outcome under the
comparator.

For an odds ratio OR and baseline risk p0 the risk under the intervention is

    p1 = OR * p0 / (1 - p0 + OR * p0)

and the absolute risk reduction is ARR = p0 - p1 (positive = benefit). Because p1 is strictly increasing in OR,
a confidence interval for OR maps to an interval for ARR by transforming its limits (the upper OR limit gives the
lower ARR limit). The baseline risk is treated as known, which is the convention of GRADE summary-of-findings
tables; uncertainty in p0 is not propagated.
"""

from __future__ import annotations

import math
from dataclasses import asdict, dataclass

__all__ = ["AbsoluteEffect", "absolute_effect", "arr_from_or", "nnt", "risk_from_or", "risk_from_rr"]


def _check_p(p0: float) -> None:
    if not (0.0 < p0 < 1.0):
        raise ValueError("baseline risk must lie strictly between 0 and 1")


def risk_from_or(odds_ratio: float, p0: float) -> float:
    """Risk under the intervention implied by an odds ratio and the comparator risk p0."""
    _check_p(p0)
    if not (odds_ratio > 0.0 and math.isfinite(odds_ratio)):
        raise ValueError("odds ratio must be positive and finite")
    return odds_ratio * p0 / (1.0 - p0 + odds_ratio * p0)


def risk_from_rr(risk_ratio: float, p0: float) -> float:
    """Risk under the intervention implied by a risk ratio (capped at 1). Provided for completeness."""
    _check_p(p0)
    if not (risk_ratio > 0.0 and math.isfinite(risk_ratio)):
        raise ValueError("risk ratio must be positive and finite")
    return min(1.0, risk_ratio * p0)


def arr_from_or(odds_ratio: float, p0: float) -> float:
    """Absolute risk reduction p0 - p1 (positive when the intervention lowers the risk)."""
    return p0 - risk_from_or(odds_ratio, p0)


def nnt(arr: float) -> float:
    """Number needed to treat for one additional patient to benefit; infinite when ARR is zero."""
    return math.inf if arr == 0.0 else 1.0 / arr


@dataclass(frozen=True)
class AbsoluteEffect:
    """Absolute effect for one baseline risk. Risks and reductions are proportions (0.05 = 5 percentage points)."""

    p0: float
    odds_ratio: float
    or_low: float
    or_high: float
    p1: float
    p1_low: float  # risk under intervention at the favourable (lower) OR limit
    p1_high: float  # risk under intervention at the unfavourable (upper) OR limit
    arr: float
    arr_low: float  # least favourable plausible reduction (from the upper OR limit)
    arr_high: float  # most favourable plausible reduction (from the lower OR limit)

    def as_dict(self) -> dict:
        return asdict(self)


def absolute_effect(odds_ratio: float, or_low: float, or_high: float, p0: float) -> AbsoluteEffect:
    """Absolute effect and its interval for baseline risk ``p0`` from an odds ratio and its interval."""
    if not (or_low <= odds_ratio <= or_high):
        raise ValueError("need or_low <= odds_ratio <= or_high")
    p1 = risk_from_or(odds_ratio, p0)
    p1_lo = risk_from_or(or_low, p0)
    p1_hi = risk_from_or(or_high, p0)
    return AbsoluteEffect(
        p0=p0, odds_ratio=odds_ratio, or_low=or_low, or_high=or_high, p1=p1, p1_low=p1_lo, p1_high=p1_hi,
        arr=p0 - p1, arr_low=p0 - p1_hi, arr_high=p0 - p1_lo,
    )  # fmt: skip
