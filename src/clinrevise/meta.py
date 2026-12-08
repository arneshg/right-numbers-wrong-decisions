"""Deterministic meta-analysis of study-level effects on an additive scale (here: log odds ratios).

Inputs are effect estimates ``y`` and their sampling variances ``v``. Nothing here is specific to odds ratios;
back-transformation is the caller's business.

Implemented, each cross-checked against the R package metafor (see ``r/`` and ``tests/``):

* fixed-effect (common-effect) inverse-variance pooling;
* between-study variance tau^2 by DerSimonian-Laird (DL), restricted maximum likelihood (REML, Fisher scoring as
  in metafor) and Paule-Mandel (PM);
* random-effects pooling with a Wald (normal) interval or the Hartung-Knapp-Sidik-Jonkman (HKSJ) interval, with or
  without the "ad hoc" truncation of the HKSJ variance factor at 1;
* Cochran's Q, I^2 and H^2 (the model-based definitions used by metafor for random-effects models);
* the Higgins-Thompson-Spiegelhalter prediction interval;
* leave-one-out influence of each study.

The reference synthesis used for ground truth is fixed in ``REFERENCE_SPEC`` and must not be changed after the
protocol is frozen.
"""

from __future__ import annotations

import math
from collections.abc import Sequence
from dataclasses import asdict, dataclass

import numpy as np
from scipy import optimize, stats

__all__ = [
    "REFERENCE_SPEC",
    "Synthesis",
    "SynthesisSpec",
    "fixed_effect",
    "leave_one_out",
    "random_effects",
    "synthesise",
    "tau2_dl",
    "tau2_pm",
    "tau2_reml",
]


@dataclass(frozen=True)
class SynthesisSpec:
    """How a synthesis is computed. ``model`` is 'FE' or 'RE'."""

    model: str = "RE"
    tau2_method: str = "REML"  # DL | REML | PM (ignored for FE)
    ci_method: str = "HKSJ"  # wald | HKSJ (ignored for FE, which is always wald)
    hksj_adhoc: bool = True  # truncate the HKSJ variance factor at 1 (never narrower than the Wald interval)
    level: float = 0.95

    def label(self) -> str:
        if self.model == "FE":
            return "FE/wald"
        tail = "HKSJ-adhoc" if (self.ci_method == "HKSJ" and self.hksj_adhoc) else self.ci_method
        return f"RE/{self.tau2_method}/{tail}"


# The reference synthesis for ground truth: random effects, REML between-study variance, Hartung-Knapp interval
# with the ad hoc truncation. Chosen before any model output was seen (see docs/PROTOCOL.md).
REFERENCE_SPEC = SynthesisSpec(model="RE", tau2_method="REML", ci_method="HKSJ", hksj_adhoc=True, level=0.95)


@dataclass(frozen=True)
class Synthesis:
    """Result of pooling k studies. All effect quantities are on the input (log) scale."""

    spec: str
    k: int
    mu: float
    se: float
    ci_low: float
    ci_high: float
    crit: float  # critical value used for the interval (z or t)
    df: float | None  # degrees of freedom of the t reference distribution, None for z
    tau2: float
    q: float
    q_df: int
    q_p: float
    i2: float  # percent
    h2: float
    hksj_factor: float | None  # the (possibly truncated) variance inflation factor, None unless HKSJ
    pi_low: float | None  # prediction interval (HTS, t with k-2 df); None when k < 3 or FE
    pi_high: float | None

    def as_dict(self) -> dict:
        return asdict(self)


def _arrays(y: Sequence[float], v: Sequence[float]) -> tuple[np.ndarray, np.ndarray]:
    ya = np.asarray(y, dtype=float)
    va = np.asarray(v, dtype=float)
    if ya.ndim != 1 or va.ndim != 1 or ya.shape != va.shape:
        raise ValueError("y and v must be one-dimensional and of equal length")
    if ya.size < 1:
        raise ValueError("at least one study is required")
    if not (np.all(np.isfinite(ya)) and np.all(np.isfinite(va))):
        raise ValueError("y and v must be finite")
    if np.any(va <= 0):
        raise ValueError("sampling variances must be positive")
    return ya, va


def _q_stat(y: np.ndarray, v: np.ndarray) -> tuple[float, float]:
    """Cochran's Q and the fixed-effect estimate."""
    w = 1.0 / v
    mu = float(np.sum(w * y) / np.sum(w))
    return float(np.sum(w * (y - mu) ** 2)), mu


def tau2_dl(y: Sequence[float], v: Sequence[float]) -> float:
    """DerSimonian-Laird moment estimator, truncated at zero."""
    ya, va = _arrays(y, v)
    k = ya.size
    if k < 2:
        return 0.0
    w = 1.0 / va
    q, _ = _q_stat(ya, va)
    c = float(np.sum(w) - np.sum(w**2) / np.sum(w))
    return max(0.0, (q - (k - 1)) / c)


def _reml_negloglik(tau2: float, y: np.ndarray, v: np.ndarray) -> float:
    """Minus the restricted log-likelihood (up to a constant) of the intercept-only random-effects model."""
    w = 1.0 / (v + tau2)
    mu = np.sum(w * y) / np.sum(w)
    return 0.5 * float(np.sum(np.log(v + tau2)) + np.log(np.sum(w)) + np.sum(w * (y - mu) ** 2))


def _reml_fisher_scoring(ya: np.ndarray, va: np.ndarray, tol: float, max_iter: int) -> tuple[float, bool]:
    """Fisher scoring for tau^2 with step halving at the boundary (the algorithm metafor uses)."""
    tau2 = max(tau2_dl(ya, va), 0.0)
    for _ in range(max_iter):
        w = 1.0 / (va + tau2)
        sw = float(np.sum(w))
        mu = float(np.sum(w * ya) / sw)
        # P = W - W 1 (1'W1)^-1 1' W ; for the intercept-only model the traces have closed forms
        r = ya - mu
        ypp_y = float(np.sum((w * r) ** 2))  # y' P P y
        tr_p = sw - float(np.sum(w**2)) / sw
        tr_pp = float(np.sum(w**2)) - 2.0 * float(np.sum(w**3)) / sw + (float(np.sum(w**2)) / sw) ** 2
        step = (ypp_y - tr_p) / tr_pp
        new = tau2 + step
        halvings = 0
        while new < 0.0 and halvings < 60:  # step halving keeps the iterate inside the parameter space
            step /= 2.0
            new = tau2 + step
            halvings += 1
        new = max(new, 0.0)
        if abs(new - tau2) <= tol * (1.0 + tau2):
            return new, True
        tau2 = new
    return tau2, False


def tau2_reml(y: Sequence[float], v: Sequence[float], *, tol: float = 1e-12, max_iter: int = 2000) -> float:
    """REML estimate of tau^2: the GLOBAL maximiser of the restricted likelihood on [0, infinity).

    The restricted likelihood of the random-effects model can have more than one local maximum, typically one at
    the boundary tau^2 = 0 and one in the interior. Fisher scoring finds one of them, not necessarily the best.
    The value returned is the best of three candidates: the Fisher scoring solution, the boundary value 0, and the
    refined minimum of a coarse grid. metafor makes the same boundary comparison ("Fisher scoring algorithm may
    have gotten stuck at a local maximum. Setting tau^2 = 0"); the grid additionally covers the case in which
    scoring does not converge. An earlier version of this function returned the scoring solution alone and was
    wrong on one simulated dataset of the cross-check (two local maxima); see verification/README.md.
    """
    ya, va = _arrays(y, v)
    k = ya.size
    if k < 2:
        return 0.0
    candidates = [0.0]
    scored, converged = _reml_fisher_scoring(ya, va, tol, max_iter)
    if converged:
        candidates.append(scored)
    upper = 4.0 * float(np.var(ya)) + 4.0 * float(np.max(va)) + 1.0
    grid = np.concatenate([[0.0], np.geomspace(1e-8, upper, 160)])
    vals = np.array([_reml_negloglik(float(t), ya, va) for t in grid])
    i = int(np.argmin(vals))
    if i > 0:
        lo, hi = float(grid[i - 1]), float(grid[min(i + 1, grid.size - 1)])
        res = optimize.minimize_scalar(
            _reml_negloglik, bounds=(lo, hi), args=(ya, va), method="bounded", options={"xatol": 1e-15}
        )
        candidates.append(float(res.x))
    scores = [_reml_negloglik(c, ya, va) for c in candidates]
    best = min(scores)
    # among candidates within numerical noise of the best, prefer the converged scoring solution (most precise),
    # otherwise the smallest value
    near = [c for c, sc in zip(candidates, scores, strict=True) if sc <= best + 1e-12]
    tau2 = scored if (converged and scored in near) else min(near)
    return 0.0 if tau2 < 1e-14 else float(tau2)


def tau2_pm(y: Sequence[float], v: Sequence[float]) -> float:
    """Paule-Mandel estimator: the tau^2 at which the generalised Q statistic equals its expectation k-1."""
    ya, va = _arrays(y, v)
    k = ya.size
    if k < 2:
        return 0.0

    def gen_q(t2: float) -> float:
        w = 1.0 / (va + t2)
        mu = np.sum(w * ya) / np.sum(w)
        return float(np.sum(w * (ya - mu) ** 2)) - (k - 1)

    if gen_q(0.0) <= 0.0:
        return 0.0
    hi = max(float(np.var(ya, ddof=1)), 1e-8)
    while gen_q(hi) > 0.0:
        hi *= 2.0
        if hi > 1e12:  # pragma: no cover - cannot happen for finite input
            raise RuntimeError("Paule-Mandel bracket failed")
    return float(optimize.brentq(gen_q, 0.0, hi, xtol=1e-14, rtol=1e-14, maxiter=500))


_TAU2 = {"DL": tau2_dl, "REML": tau2_reml, "PM": tau2_pm}


def _heterogeneity(y: np.ndarray, v: np.ndarray, tau2: float, model: str) -> tuple[float, int, float, float, float]:
    """Q, df, p, I^2 (percent) and H^2.

    For a random-effects model I^2 = 100 tau^2 / (tau^2 + s^2) and H^2 = (tau^2 + s^2) / s^2 with the "typical"
    within-study variance s^2 of Higgins and Thompson (2002); this is metafor's definition. For the fixed-effect model
    the Q-based definitions are used. With the DL estimator the two coincide.
    """
    k = y.size
    q, _ = _q_stat(y, v)
    df = k - 1
    q_p = float(stats.chi2.sf(q, df)) if df > 0 else float("nan")
    if k < 2:
        return q, df, q_p, 0.0, 1.0
    if model == "FE":
        i2 = max(0.0, 100.0 * (q - df) / q) if q > 0 else 0.0
        h2 = q / df
        return q, df, q_p, i2, h2
    w = 1.0 / v
    s2 = (k - 1) * float(np.sum(w)) / (float(np.sum(w)) ** 2 - float(np.sum(w**2)))
    return q, df, q_p, 100.0 * tau2 / (tau2 + s2), (tau2 + s2) / s2


def fixed_effect(y: Sequence[float], v: Sequence[float], level: float = 0.95) -> Synthesis:
    """Inverse-variance fixed-effect pooling with a normal-theory interval."""
    ya, va = _arrays(y, v)
    w = 1.0 / va
    mu = float(np.sum(w * ya) / np.sum(w))
    se = float(math.sqrt(1.0 / np.sum(w)))
    crit = float(stats.norm.ppf(0.5 + level / 2.0))
    q, df, q_p, i2, h2 = _heterogeneity(ya, va, 0.0, "FE")
    return Synthesis(
        spec="FE/wald", k=int(ya.size), mu=mu, se=se, ci_low=mu - crit * se, ci_high=mu + crit * se, crit=crit,
        df=None, tau2=0.0, q=q, q_df=df, q_p=q_p, i2=i2, h2=h2, hksj_factor=None, pi_low=None, pi_high=None,
    )  # fmt: skip


def random_effects(
    y: Sequence[float],
    v: Sequence[float],
    *,
    tau2_method: str = "REML",
    ci_method: str = "HKSJ",
    hksj_adhoc: bool = True,
    level: float = 0.95,
) -> Synthesis:
    """Random-effects pooling.

    ``ci_method='wald'`` gives mu +/- z * sqrt(1 / sum w*). ``ci_method='HKSJ'`` multiplies that variance by q = sum
    w*_i (y_i - mu)^2 / (k - 1) and uses a t distribution with k-1 degrees of freedom; with ``hksj_adhoc`` the factor is
    max(1, q), so the interval is never narrower than a t interval built on the unadjusted standard error. HKSJ needs at
    least two studies.
    """
    ya, va = _arrays(y, v)
    k = int(ya.size)
    if tau2_method not in _TAU2:
        raise ValueError(f"unknown tau2 method {tau2_method!r}")
    if ci_method not in ("wald", "HKSJ"):
        raise ValueError(f"unknown interval method {ci_method!r}")
    tau2 = _TAU2[tau2_method](ya, va)
    w = 1.0 / (va + tau2)
    sw = float(np.sum(w))
    mu = float(np.sum(w * ya) / sw)
    var_mu = 1.0 / sw
    factor: float | None = None
    df: float | None = None
    if ci_method == "HKSJ":
        if k < 2:
            raise ValueError("the Hartung-Knapp interval needs at least two studies")
        factor = float(np.sum(w * (ya - mu) ** 2) / (k - 1))
        if hksj_adhoc:
            factor = max(1.0, factor)
        var_mu = var_mu * factor
        df = float(k - 1)
        crit = float(stats.t.ppf(0.5 + level / 2.0, df))
    else:
        crit = float(stats.norm.ppf(0.5 + level / 2.0))
    se = float(math.sqrt(var_mu))
    q, q_df, q_p, i2, h2 = _heterogeneity(ya, va, tau2, "RE")
    pi_low = pi_high = None
    if k >= 3:
        tcrit = float(stats.t.ppf(0.5 + level / 2.0, k - 2))
        half = tcrit * math.sqrt(tau2 + se**2)
        pi_low, pi_high = mu - half, mu + half
    tail = "HKSJ-adhoc" if (ci_method == "HKSJ" and hksj_adhoc) else ci_method
    return Synthesis(
        spec=f"RE/{tau2_method}/{tail}", k=k, mu=mu, se=se, ci_low=mu - crit * se, ci_high=mu + crit * se,
        crit=crit, df=df, tau2=float(tau2), q=q, q_df=q_df, q_p=q_p, i2=i2, h2=h2, hksj_factor=factor,
        pi_low=pi_low, pi_high=pi_high,
    )  # fmt: skip


def synthesise(y: Sequence[float], v: Sequence[float], spec: SynthesisSpec = REFERENCE_SPEC) -> Synthesis:
    """Pool studies according to ``spec`` (default: the frozen reference specification)."""
    if spec.model == "FE":
        return fixed_effect(y, v, level=spec.level)
    if spec.model != "RE":
        raise ValueError(f"unknown model {spec.model!r}")
    return random_effects(
        y, v, tau2_method=spec.tau2_method, ci_method=spec.ci_method, hksj_adhoc=spec.hksj_adhoc, level=spec.level
    )


def leave_one_out(y: Sequence[float], v: Sequence[float], spec: SynthesisSpec = REFERENCE_SPEC) -> list[Synthesis]:
    """The synthesis obtained after removing each study in turn (element i omits study i)."""
    ya, va = _arrays(y, v)
    out = []
    for i in range(ya.size):
        keep = np.arange(ya.size) != i
        out.append(synthesise(ya[keep], va[keep], spec))
    return out
