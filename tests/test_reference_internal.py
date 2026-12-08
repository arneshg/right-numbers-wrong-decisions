"""Checks of the deterministic reference that need no R: independent routes, identities and exhaustive cases."""

from __future__ import annotations

import itertools
import math

import numpy as np
import pytest
from scipy import optimize, stats

from clinrevise import absolute, meta, policy
from clinrevise.policy import Decision


def _sets(n=120, seed=7):
    rng = np.random.default_rng(seed)
    for s in range(n):
        k = int(rng.integers(2, 14))
        tau = [0.0, 0.05, 0.4, 1.0][s % 4]
        se = rng.uniform(0.1, 1.0, size=k)
        y = rng.normal(0, tau, size=k) + rng.normal(0, se) - 0.2
        yield y, se**2


def test_reml_scoring_equals_direct_maximisation():
    """Fisher scoring and a bounded maximisation of the restricted likelihood are two routes to one number."""
    for y, v in _sets():
        t_score = meta.tau2_reml(y, v)
        res = optimize.minimize_scalar(meta._reml_negloglik, bounds=(0.0, 50.0), args=(y, v), method="bounded",
                                       options={"xatol": 1e-13})  # fmt: skip
        # the optimiser cannot sit exactly on the boundary, so compare likelihood values as well
        assert meta._reml_negloglik(t_score, y, v) <= meta._reml_negloglik(float(res.x), y, v) + 1e-10
        assert abs(t_score - float(res.x)) < 5e-5


def test_dl_explicit_formula():
    for y, v in _sets(40, seed=3):
        w = 1 / v
        mu = np.sum(w * y) / np.sum(w)
        q = np.sum(w * (y - mu) ** 2)
        c = np.sum(w) - np.sum(w**2) / np.sum(w)
        assert meta.tau2_dl(y, v) == pytest.approx(max(0.0, (q - (len(y) - 1)) / c), rel=1e-12, abs=1e-15)


def test_paule_mandel_solves_its_equation():
    for y, v in _sets(60, seed=11):
        t = meta.tau2_pm(y, v)
        w = 1 / (v + t)
        mu = np.sum(w * y) / np.sum(w)
        gq = np.sum(w * (y - mu) ** 2)
        if t > 0:
            assert gq == pytest.approx(len(y) - 1, rel=1e-8)
        else:
            assert gq <= len(y) - 1 + 1e-9


def test_translation_and_scaling():
    for y, v in _sets(30, seed=5):
        for spec in (meta.REFERENCE_SPEC, meta.SynthesisSpec(model="FE"), meta.SynthesisSpec(tau2_method="DL", ci_method="wald")):
            a = meta.synthesise(y, v, spec)
            b = meta.synthesise(y + 1.7, v, spec)
            c = meta.synthesise(3.0 * y, 9.0 * v, spec)
            assert b.mu == pytest.approx(a.mu + 1.7, abs=1e-9) and b.se == pytest.approx(a.se, rel=1e-8)
            assert b.tau2 == pytest.approx(a.tau2, abs=1e-9)
            assert c.mu == pytest.approx(3 * a.mu, abs=1e-8) and c.se == pytest.approx(3 * a.se, rel=1e-7)
            assert c.tau2 == pytest.approx(9 * a.tau2, abs=1e-7)
            assert c.i2 == pytest.approx(a.i2, abs=1e-6)


def test_order_invariance():
    rng = np.random.default_rng(1)
    for y, v in _sets(30, seed=9):
        p = rng.permutation(len(y))
        a, b = meta.synthesise(y, v), meta.synthesise(y[p], v[p])
        assert b.mu == pytest.approx(a.mu, abs=1e-10) and b.ci_low == pytest.approx(a.ci_low, abs=1e-10)


def test_hksj_adhoc_never_narrower_and_interval_form():
    for y, v in _sets(80, seed=13):
        plain = meta.random_effects(y, v, ci_method="HKSJ", hksj_adhoc=False)
        adhoc = meta.random_effects(y, v, ci_method="HKSJ", hksj_adhoc=True)
        wald = meta.random_effects(y, v, ci_method="wald")
        assert adhoc.se >= plain.se - 1e-12 and adhoc.se >= wald.se - 1e-12
        assert adhoc.hksj_factor >= 1.0
        k = len(y)
        assert adhoc.crit == pytest.approx(stats.t.ppf(0.975, k - 1))
        assert adhoc.ci_high - adhoc.mu == pytest.approx(adhoc.crit * adhoc.se)
        assert adhoc.mu == pytest.approx(wald.mu)  # the adjustment changes the interval, not the estimate


def test_single_study_and_identical_studies():
    s = meta.fixed_effect([0.3], [0.04])
    assert s.mu == 0.3 and s.se == pytest.approx(0.2) and s.k == 1
    r = meta.random_effects([0.1, 0.1, 0.1], [0.04, 0.09, 0.01], ci_method="wald")
    assert r.tau2 == 0.0 and r.mu == pytest.approx(0.1) and r.i2 == 0.0
    f = meta.fixed_effect([0.1, 0.1, 0.1], [0.04, 0.09, 0.01])
    assert r.se == pytest.approx(f.se)


def test_input_validation():
    with pytest.raises(ValueError):
        meta.fixed_effect([0.1, 0.2], [0.1])
    with pytest.raises(ValueError):
        meta.fixed_effect([0.1, 0.2], [0.1, 0.0])
    with pytest.raises(ValueError):
        meta.fixed_effect([0.1, math.nan], [0.1, 0.1])
    with pytest.raises(ValueError):
        meta.random_effects([0.1], [0.1], ci_method="HKSJ")


def test_leave_one_out_matches_direct():
    y = np.array([-0.5, -0.2, 0.1, -0.9, -0.4])
    v = np.array([0.04, 0.09, 0.05, 0.2, 0.02])
    loo = meta.leave_one_out(y, v)
    for i, s in enumerate(loo):
        keep = [j for j in range(5) if j != i]
        d = meta.synthesise(y[keep], v[keep])
        assert s.mu == d.mu and s.ci_low == d.ci_low and s.k == 4


# ---------------------------------------------------------------------------------------------- absolute effects
def test_odds_ratio_identity_and_monotonicity():
    for or_, p0 in itertools.product([0.05, 0.3, 0.74, 1.0, 1.6, 9.0], [0.01, 0.1, 0.25, 0.5, 0.9]):
        p1 = absolute.risk_from_or(or_, p0)
        assert (p1 / (1 - p1)) / (p0 / (1 - p0)) == pytest.approx(or_, rel=1e-12)
        assert 0 < p1 < 1
        assert absolute.risk_from_or(or_ * 1.1, p0) > p1
    assert absolute.risk_from_or(1.0, 0.37) == pytest.approx(0.37)
    assert absolute.arr_from_or(0.5, 0.2) == pytest.approx(0.2 - 0.1 / 0.9)  # 0.5*0.2/(0.8+0.1) = 1/9


def test_absolute_interval_orientation():
    e = absolute.absolute_effect(0.70, 0.55, 0.90, 0.20)
    assert e.arr_low < e.arr < e.arr_high
    assert e.arr_low == pytest.approx(0.20 - absolute.risk_from_or(0.90, 0.20))
    assert e.arr_high == pytest.approx(0.20 - absolute.risk_from_or(0.55, 0.20))
    harm = absolute.absolute_effect(1.3, 0.9, 1.9, 0.2)
    assert harm.arr < 0 < harm.arr_high and harm.arr_low < 0
    with pytest.raises(ValueError):
        absolute.absolute_effect(0.7, 0.8, 0.9, 0.2)
    with pytest.raises(ValueError):
        absolute.risk_from_or(0.7, 1.0)


def test_nnt():
    assert absolute.nnt(0.05) == pytest.approx(20)
    assert absolute.nnt(0.0) == math.inf


# ------------------------------------------------------------------------------------------------- decision rule
def test_rule_exhaustive_grid():
    """Every combination on a grid is checked against a restatement of the rule in interval language."""
    grid = [x / 10 for x in range(-30, 121, 5)]
    n = 0
    for lo, hi, t in itertools.product(grid, grid, [0.5, 1.0, 2.5, 4.0, 7.5]):
        if lo > hi:
            continue
        d = policy.decide(lo, hi, t)
        whole_interval_at_or_above = lo >= t
        whole_interval_below = hi < t
        assert not (whole_interval_at_or_above and whole_interval_below)
        expected = (Decision.INTERVENTION if whole_interval_at_or_above
                    else Decision.COMPARATOR if whole_interval_below else Decision.INSUFFICIENT)  # fmt: skip
        assert d is expected
        n += 1
    assert n > 2000


def test_rule_boundaries():
    assert policy.decide(2.0, 5.0, 2.0) is Decision.INTERVENTION  # lower limit equal to the threshold is enough
    assert policy.decide(1.0, 2.0, 2.0) is Decision.INSUFFICIENT  # upper limit equal to the threshold is not "below"
    assert policy.decide(1.0, 1.9, 2.0) is Decision.COMPARATOR
    assert policy.decide(-1.0, 3.0, 2.0) is Decision.INSUFFICIENT
    with pytest.raises(ValueError):
        policy.decide(3.0, 1.0, 2.0)


def test_rule_monotone_in_threshold():
    """Raising the required benefit can only move a decision away from the intervention."""
    order = {Decision.INTERVENTION: 0, Decision.INSUFFICIENT: 1, Decision.COMPARATOR: 2}
    for lo, hi in [(0.5, 4.0), (-2.0, 1.0), (3.0, 3.0), (1.2, 9.9)]:
        seq = [order[policy.decide(lo, hi, t / 10)] for t in range(1, 120)]
        assert seq == sorted(seq)


def test_round_dp_and_displayed_decision():
    assert policy.round_dp(2.25, 1) == 2.2 and policy.round_dp(2.35, 1) == 2.4  # ties to even, on the decimal repr
    assert policy.round_dp(0.1 + 0.2, 1) == 0.3
    assert policy.round_dp(-1.05, 1) == -1.0
    d = policy.decide_displayed(0.0204, 0.0911, threshold_pp=2.0)
    assert d.arr_low_pp == 2.0 and d.arr_high_pp == 9.1 and d.decision is Decision.INTERVENTION
    d = policy.decide_displayed(0.01949, 0.0911, threshold_pp=2.0)
    assert d.arr_low_pp == 1.9 and d.decision is Decision.INSUFFICIENT and d.margin_pp == pytest.approx(0.1)
    assert policy.margin(1.0, 6.0, 5.5) == pytest.approx(0.5)


def _source_and_simulated_sets():
    from clinrevise.sources import load_studies

    for _, g in load_studies().groupby("topic_id"):
        if len(g) >= 2:
            yield g["log_or"].to_numpy(), g["var"].to_numpy()
    yield from _sets(600, seed=20261208)
    rng = np.random.default_rng(99)  # heterogeneous precisions, where a second local maximum is most likely
    for _ in range(600):
        k = int(rng.integers(3, 16))
        se = np.exp(rng.uniform(np.log(0.08), np.log(1.3), size=k))
        yield rng.normal(0.2, 1.0) + rng.normal(0, se), se**2


def test_reml_is_the_global_maximum():
    """Guards against a local optimum: a dense grid over tau^2 must not find a better restricted likelihood.

    The restricted likelihood can have two local maxima (boundary and interior). The first version of tau2_reml
    returned the Fisher scoring solution alone and failed this on a simulated dataset.
    """
    n = 0
    for y, v in _source_and_simulated_sets():
        t = meta.tau2_reml(y, v)
        best = meta._reml_negloglik(t, y, v)
        upper = 4.0 * float(np.var(y)) + 4.0 * float(np.max(v)) + 1.0
        grid = np.concatenate([[0.0], np.geomspace(1e-8, upper, 600)])
        vals = np.array([meta._reml_negloglik(float(x), y, v) for x in grid])
        assert best <= vals.min() + 1e-7, (n, t, float(grid[vals.argmin()]))
        n += 1
    assert n > 1500
