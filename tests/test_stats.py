"""The cluster bootstrap: agreement with a slow, obviously-correct resampling of rows, and the paired contrast."""

from __future__ import annotations

import numpy as np
import pandas as pd

from clinrevise import stats


def _frame(seed=0, n_clusters=25):
    rng = np.random.default_rng(seed)
    rows = []
    for c in range(n_clusters):
        base = rng.uniform(0.2, 0.9)
        for _ in range(int(rng.integers(2, 12))):
            role = "affected" if rng.random() < 0.4 else "unaffected"
            x = rng.random() < base
            rows.append({"cluster": f"C{c}", "role": role, "x": x, "y": bool(x) or (rng.random() < 0.15)})
    return pd.DataFrame(rows)


def test_rate_matches_slow_reference_bootstrap():
    df = _frame()
    est, lo, hi = stats.rate_ci(df, "x", n_boot=3000, seed=1)
    assert abs(est - df.x.mean()) < 1e-12
    rng = np.random.default_rng(2)
    groups = [g for _, g in df.groupby("cluster")]
    ref = [pd.concat([groups[i] for i in rng.integers(0, len(groups), len(groups))]).x.mean() for _ in range(1500)]
    rlo, rhi = np.quantile(ref, [0.025, 0.975])
    assert abs(lo - rlo) < 0.03 and abs(hi - rhi) < 0.03 and lo < est < hi


def test_interval_is_wider_than_one_that_ignores_clustering():
    df = _frame(seed=3)
    _, lo, hi = stats.rate_ci(df, "x")
    p, n = df.x.mean(), len(df)
    naive = 2 * 1.96 * np.sqrt(p * (1 - p) / n)
    assert hi - lo > naive  # rows of a cluster share a rate, so the honest interval is wider


def test_paired_difference_and_bsra():
    df = _frame(seed=5)
    d, lo, hi = stats.diff_ci(df, "y", "x")
    assert d > 0 and lo > 0  # y >= x on every row, so the paired interval excludes zero
    b = stats.bsra_ci(df, "x")
    manual = 0.5 * (df[df.role == "affected"].x.mean() + df[df.role == "unaffected"].x.mean())
    assert abs(b[0] - manual) < 1e-12 and b[1] <= b[0] <= b[2]
    one = df[df.cluster == "C0"]
    assert np.isnan(stats.rate_ci(one, "x")[1])  # a single cluster gives no interval
    assert stats.fmt_ci((0.5, 0.4, 0.6)) == "50.0 (40.0 to 60.0)" and stats.fmt_ci((float("nan"),) * 3) == "-"
