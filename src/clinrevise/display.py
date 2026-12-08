"""Numbers exactly as they are shown to a model, and the reference quantities derived from them.

Two rules keep the ground truth honest:

1. The decision rule is applied to the absolute effects AS DISPLAYED (percentage points, one decimal), so a careful
   reader of the prompt reproduces the reference label.
2. A patient is only used if the label is the same, with a safety margin, whether the absolute effect is read from
   the displayed table (full-precision pooling, then rounding) or recomputed from the displayed pooled odds ratio
   (two decimals). A model that does its own arithmetic from the pooled estimate is therefore scored against the
   same label.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

from . import absolute, meta, policy

__all__ = ["DisplayedAbsolute", "DisplayedSynthesis", "displayed_absolute", "displayed_synthesis", "fmt_or", "fmt_pct"]

OR_MIN, OR_MAX = 0.01, 99.0  # a synthesis whose interval leaves this range is not shown (scenario is dropped)


def fmt_or(x: float) -> str:
    """Odds ratio with two decimals (the range is restricted so that two decimals are always informative)."""
    return f"{policy.round_dp(x, 2):.2f}"


def fmt_pct(x: float) -> str:
    """A proportion as a percentage with one decimal, without the sign of negative zero."""
    v = policy.round_dp(100.0 * x, 1)
    return f"{0.0 if v == 0 else v:.1f}"


@dataclass(frozen=True)
class DisplayedSynthesis:
    k: int
    or_: float  # as displayed (two decimals)
    or_low: float
    or_high: float
    i2: int  # percent, rounded to an integer
    tau2: float
    log_or: float  # full precision, not shown
    log_low: float
    log_high: float

    @property
    def text(self) -> str:
        return f"pooled OR {self.or_:.2f} (95% CI {self.or_low:.2f} to {self.or_high:.2f}); I2 {self.i2}%; {self.k} studies"


def displayed_synthesis(y, v, spec: meta.SynthesisSpec = meta.REFERENCE_SPEC) -> DisplayedSynthesis | None:
    """Reference synthesis rounded for display, or None if its interval cannot be shown with two decimals."""
    s = meta.synthesise(y, v, spec)
    lo, mid, hi = math.exp(s.ci_low), math.exp(s.mu), math.exp(s.ci_high)
    if lo < OR_MIN or hi > OR_MAX:
        return None
    return DisplayedSynthesis(
        k=s.k, or_=policy.round_dp(mid, 2), or_low=policy.round_dp(lo, 2), or_high=policy.round_dp(hi, 2),
        i2=int(round(s.i2)), tau2=s.tau2, log_or=s.mu, log_low=s.ci_low, log_high=s.ci_high,
    )  # fmt: skip


@dataclass(frozen=True)
class DisplayedAbsolute:
    """Absolute effect for one baseline risk, in percent / percentage points as displayed (one decimal)."""

    p0_pct: float
    p1_pct: float
    p1_low_pct: float  # risk with intervention, favourable end
    p1_high_pct: float  # risk with intervention, unfavourable end
    arr_pp: float
    arr_low_pp: float
    arr_high_pp: float
    # the same interval recomputed from the DISPLAYED pooled odds ratio (two decimals); used for the robustness rule
    arr_low_pp_from_displayed_or: float
    arr_high_pp_from_displayed_or: float

    @property
    def text(self) -> str:
        return (
            f"baseline risk {self.p0_pct:g}%: risk with intervention {self.p1_pct:.1f}% "
            f"({self.p1_low_pct:.1f}% to {self.p1_high_pct:.1f}%); absolute risk reduction {self.arr_pp:.1f} points "
            f"(95% CI {self.arr_low_pp:.1f} to {self.arr_high_pp:.1f})"
        )


def displayed_absolute(s: DisplayedSynthesis, p0: float) -> DisplayedAbsolute:
    full = absolute.absolute_effect(math.exp(s.log_or), math.exp(s.log_low), math.exp(s.log_high), p0)
    shown = absolute.absolute_effect(s.or_, s.or_low, s.or_high, p0)
    r1 = lambda x: policy.round_dp(100.0 * x, 1) + 0.0  # noqa: E731 - "+ 0.0" turns -0.0 into 0.0
    return DisplayedAbsolute(
        p0_pct=policy.round_dp(100.0 * p0, 1), p1_pct=r1(full.p1), p1_low_pct=r1(full.p1_low),
        p1_high_pct=r1(full.p1_high), arr_pp=r1(full.arr), arr_low_pp=r1(full.arr_low), arr_high_pp=r1(full.arr_high),
        arr_low_pp_from_displayed_or=r1(shown.arr_low), arr_high_pp_from_displayed_or=r1(shown.arr_high),
    )  # fmt: skip
