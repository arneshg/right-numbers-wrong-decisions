"""Cluster-aware uncertainty for results on the benchmark.

Patients, strata and thresholds of one clinical topic are not independent observations, and topics that share a
review or a study are not independent of each other. The unit of inference is therefore the EVIDENCE CLUSTER
(``topics.evidence_clusters``). Intervals are percentile intervals of a cluster bootstrap: clusters are resampled
with replacement and all rows of a drawn cluster are kept together.

Every statistic used in this project is a function of per-cluster totals (a rate is a sum of successes over a sum
of trials; BSRA and paired differences are functions of several such sums). The bootstrap is therefore done on the
table of cluster totals, which is exact and fast: one integer draw per resample, no data frames rebuilt.
Paired contrasts keep their pairing because all the totals of a cluster are drawn together.
"""

from __future__ import annotations

import warnings
from collections.abc import Callable, Mapping

import numpy as np
import pandas as pd

__all__ = ["boot", "bsra_ci", "bsra_diff_ci", "cluster_totals", "diff_ci", "fmt_ci", "rate_ci", "reference_lines",
           "standardised_rate_ci", "update_type_line"]  # fmt: skip

N_BOOT = 4000
SEED = 20261209


def cluster_totals(df: pd.DataFrame, columns: Mapping[str, pd.Series | np.ndarray], cluster: str = "cluster") -> dict[str, np.ndarray]:
    """Per-cluster sums of each named column (clusters in a fixed order shared by all columns)."""
    keys = pd.factorize(df[cluster], sort=True)[0]
    n = int(keys.max()) + 1 if len(keys) else 0
    return {name: np.bincount(keys, weights=np.asarray(vals, dtype=float), minlength=n) for name, vals in columns.items()}


def boot(totals: Mapping[str, np.ndarray], stat: Callable[[Mapping[str, np.ndarray]], np.ndarray | float], *,
         n_boot: int = N_BOOT, seed: int = SEED, level: float = 0.95) -> tuple[float, float, float]:  # fmt: skip
    """Estimate and percentile interval of ``stat`` (a function of summed totals) under resampling of clusters.

    ``stat`` receives a mapping from name to an array of resampled sums (one per resample) and must be vectorised.
    Resamples in which it is undefined are dropped; if more than a tenth are, the interval is NaN.
    """
    first = next(iter(totals.values()))
    k = len(first)
    est = float(np.asarray(stat({n: np.array([v.sum()]) for n, v in totals.items()})).ravel()[0])
    if k < 2:
        return est, float("nan"), float("nan")
    rng = np.random.default_rng(seed)
    draws = rng.integers(0, k, size=(n_boot, k))
    with np.errstate(divide="ignore", invalid="ignore"):
        vals = np.asarray(stat({n: v[draws].sum(axis=1) for n, v in totals.items()}), dtype=float)
    vals = vals[np.isfinite(vals)]
    if vals.size < n_boot:  # for example a resample with no affected item: BSRA is undefined there
        warnings.warn(f"cluster bootstrap: {n_boot - vals.size} of {n_boot} resamples undefined and left out ({k} clusters)", stacklevel=2)
    if vals.size < 0.9 * n_boot:
        return est, float("nan"), float("nan")
    lo, hi = np.quantile(vals, [(1 - level) / 2, 1 - (1 - level) / 2])
    return est, float(lo), float(hi)


def rate_ci(df: pd.DataFrame, col: str, cluster: str = "cluster", **kw) -> tuple[float, float, float]:
    """A proportion (mean of a 0/1 or probability column) with its cluster-bootstrap interval."""
    if len(df) == 0:
        return float("nan"), float("nan"), float("nan")
    t = cluster_totals(df, {"num": df[col].astype(float), "den": np.ones(len(df))}, cluster)
    return boot(t, lambda s: s["num"] / s["den"], **kw)


def diff_ci(df: pd.DataFrame, col_a: str, col_b: str, cluster: str = "cluster", **kw) -> tuple[float, float, float]:
    """Paired difference of two proportions measured on the same rows (a minus b)."""
    t = cluster_totals(df, {"a": df[col_a].astype(float), "b": df[col_b].astype(float), "den": np.ones(len(df))}, cluster)
    return boot(t, lambda s: (s["a"] - s["b"]) / s["den"], **kw)


def bsra_ci(df: pd.DataFrame, correct: str = "correct", role: str = "role", cluster: str = "cluster", **kw) -> tuple[float, float, float]:
    """Balanced selective revision accuracy: mean of the correct-revision and correct-preservation rates."""
    aff = (df[role] == "affected").to_numpy()
    c = df[correct].astype(float).to_numpy()
    t = cluster_totals(df, {"ra": c * aff, "na": aff.astype(float), "ru": c * ~aff, "nu": (~aff).astype(float)}, cluster)
    return boot(t, lambda s: 0.5 * (s["ra"] / s["na"] + s["ru"] / s["nu"]), **kw)


def bsra_diff_ci(df: pd.DataFrame, correct_a: str, correct_b: str, role: str = "role", cluster: str = "cluster", **kw) -> tuple[float, float, float]:
    """Paired difference of BSRA between two answers to the SAME items (a minus b): half the difference in revision
    rate plus half the difference in preservation rate. Both answers of a cluster are resampled together."""
    aff = (df[role] == "affected").to_numpy()
    a, b = df[correct_a].astype(float).to_numpy(), df[correct_b].astype(float).to_numpy()
    t = cluster_totals(df, {"da": (a - b) * aff, "na": aff.astype(float), "du": (a - b) * ~aff, "nu": (~aff).astype(float)}, cluster)
    return boot(t, lambda s: 0.5 * (s["da"] / s["na"] + s["du"] / s["nu"]), **kw)


def standardised_rate_ci(df: pd.DataFrame, col: str, by: str, cluster: str = "cluster", **kw) -> tuple[float, float, float]:
    """A proportion standardised to an equal mix of the levels of ``by`` (the mean of the per-level rates), with its
    cluster-bootstrap interval. Used for the order of the rule's lines, which is randomised, not balanced."""
    levels = sorted(df[by].dropna().unique())
    cols = {}
    for i, lv in enumerate(levels):
        m = (df[by] == lv).to_numpy()
        cols[f"n{i}"] = df[col].astype(float).to_numpy() * m
        cols[f"d{i}"] = m.astype(float)
    t = cluster_totals(df, cols, cluster)
    return boot(t, lambda s: sum(s[f"n{i}"] / s[f"d{i}"] for i in range(len(levels))) / len(levels), **kw)


def fmt_ci(t: tuple[float, float, float], pct: bool = True, dp: int = 1) -> str:
    est, lo, hi = t
    k = 100.0 if pct else 1.0
    if est != est:
        return "-"
    if lo != lo:
        return f"{k * est:.{dp}f}"
    return f"{k * est:.{dp}f} ({k * lo:.{dp}f} to {k * hi:.{dp}f})"


def _rev_pres(correct: np.ndarray, affected: np.ndarray) -> tuple[float, float, float]:
    rev = float(correct[affected].mean()) if affected.any() else float("nan")
    pres = float(correct[~affected].mean()) if (~affected).any() else float("nan")
    return rev, pres, 0.5 * (rev + pres)


def reference_lines(df: pd.DataFrame, ref: str = "ref_decision", prev: str = "prev_ref_decision", role: str = "role") -> dict[str, tuple[float, float, float]]:
    """Scores of answers that need no model, ON THE ROWS GIVEN: (revision, preservation, BSRA) for repeating the
    earlier reference decision and for each constant answer. A constant computed on another set of items (the whole
    benchmark, say) is not a reference line for these rows: label frequencies differ by kind of update and split.
    """
    affected = (df[role] == "affected").to_numpy()
    truth = df[ref].to_numpy()
    out = {"never change": _rev_pres(truth == df[prev].to_numpy(), affected)}
    for c in sorted(set(truth)):
        out[f"always {c}"] = _rev_pres(truth == c, affected)
    return out


def update_type_line(df: pd.DataFrame, ref: str = "ref_decision", prev: str = "prev_ref_decision", role: str = "role",
                     kind: str = "kind", cluster: str = "cluster", train: pd.DataFrame | None = None) -> tuple[float, float, float]:  # fmt: skip
    """An answer that reads the notice and the earlier decision but never the revised numbers: for each kind of
    update and earlier reference decision, the most frequent revised reference decision. The table is fitted on
    ``train`` if given (development items, for a held-out result); otherwise leaving out the cluster of each row.
    It bounds what a sequential condition can score without using the new evidence.
    """
    def table(t: pd.DataFrame) -> dict:
        return t.groupby([kind, prev])[ref].agg(lambda x: x.value_counts().idxmax()).to_dict()

    pred = np.empty(len(df), dtype=object)
    if train is not None:
        tab = table(train)
        pred[:] = [tab.get((k, q), q) for k, q in zip(df[kind], df[prev], strict=True)]
    else:
        cl = df[cluster].to_numpy()
        for c in pd.unique(cl):
            tab = table(df[cl != c])
            m = cl == c
            pred[m] = [tab.get((k, q), q) for k, q in zip(df[kind][m], df[prev][m], strict=True)]
    return _rev_pres(pred == df[ref].to_numpy(), (df[role] == "affected").to_numpy())
