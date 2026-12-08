"""Cross-validation of clinrevise.meta against the R package metafor.

Every synthesis specification is computed independently in R (r/crosscheck_metafor.R) on

* the BCG vaccine trials, the worked example of the metafor documentation (published values asserted below);
* every topic of the source dataset with at least two studies, pooled over all studies and over randomised
  trials only;
* 300 simulated datasets with 2 to 15 studies, including homogeneous ones (tau^2 at the boundary).

and compared number by number. The largest discrepancy per quantity is written to
verification/meta_vs_metafor.json so that the check leaves a committed record.
"""

from __future__ import annotations

import json
import shutil
import subprocess
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from clinrevise import meta
from clinrevise.sources import load_studies

ROOT = Path(__file__).resolve().parents[1]
RSCRIPT = shutil.which("Rscript")
pytestmark = pytest.mark.rscript

SPECS = {
    "FE/wald": meta.SynthesisSpec(model="FE"),
    "RE/DL/wald": meta.SynthesisSpec(tau2_method="DL", ci_method="wald"),
    "RE/DL/HKSJ": meta.SynthesisSpec(tau2_method="DL", ci_method="HKSJ", hksj_adhoc=False),
    "RE/REML/wald": meta.SynthesisSpec(tau2_method="REML", ci_method="wald"),
    "RE/REML/HKSJ": meta.SynthesisSpec(tau2_method="REML", ci_method="HKSJ", hksj_adhoc=False),
    "RE/REML/HKSJ-adhoc": meta.SynthesisSpec(tau2_method="REML", ci_method="HKSJ", hksj_adhoc=True),
    "RE/PM/wald": meta.SynthesisSpec(tau2_method="PM", ci_method="wald"),
}
QUANTITIES = ["mu", "se", "ci_low", "ci_high", "tau2", "q", "i2", "h2", "pi_low", "pi_high"]


def _simulated(rng: np.random.Generator, n_sets: int) -> pd.DataFrame:
    rows = []
    for s in range(n_sets):
        k = int(rng.integers(2, 16))
        tau = [0.0, 0.0, 0.1, 0.3, 0.8][s % 5]
        se = rng.uniform(0.08, 1.2, size=k)
        y = rng.normal(-0.3, 1.0) + rng.normal(0, tau, size=k) + rng.normal(0, se)
        rows += [{"set_id": f"sim{s:03d}", "y": float(a), "v": float(b**2)} for a, b in zip(y, se, strict=True)]
    return pd.DataFrame(rows)


@pytest.fixture(scope="module")
def crosscheck(tmp_path_factory) -> tuple[pd.DataFrame, pd.DataFrame]:
    if RSCRIPT is None:
        pytest.skip("Rscript not available")
    tmp = tmp_path_factory.mktemp("rcheck")
    bcg_csv = tmp / "bcg.csv"
    r = subprocess.run([RSCRIPT, str(ROOT / "r" / "bcg_reference.R"), str(bcg_csv)], capture_output=True, text=True)
    if r.returncode != 0:
        pytest.skip(f"metafor not available: {r.stderr[-300:]}")
    studies = load_studies()
    parts = [pd.read_csv(bcg_csv)]
    for tid, g in studies.groupby("topic_id"):
        if len(g) >= 2:
            parts.append(pd.DataFrame({"set_id": f"topic{tid}_all", "y": g["log_or"].to_numpy(), "v": g["var"].to_numpy()}))
        gr = g[g["design"] == "RCT"]
        if len(gr) >= 2 and len(gr) < len(g):
            parts.append(pd.DataFrame({"set_id": f"topic{tid}_rct", "y": gr["log_or"].to_numpy(), "v": gr["var"].to_numpy()}))
    parts.append(_simulated(np.random.default_rng(20261208), 300))
    inp = pd.concat(parts, ignore_index=True)
    inp_csv, out_csv = tmp / "in.csv", tmp / "out.csv"
    inp.to_csv(inp_csv, index=False, float_format="%.17g")
    r = subprocess.run([RSCRIPT, str(ROOT / "r" / "crosscheck_metafor.R"), str(inp_csv), str(out_csv)],
                       capture_output=True, text=True)  # fmt: skip
    assert r.returncode == 0, r.stderr[-2000:]
    return inp, pd.read_csv(out_csv)


def _python_rows(inp: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for sid, g in inp.groupby("set_id", sort=False):
        y, v = g["y"].to_numpy(), g["v"].to_numpy()
        for label, spec in SPECS.items():
            if spec.model == "RE" and spec.ci_method == "HKSJ" and len(y) < 2:
                continue
            s = meta.synthesise(y, v, spec)
            assert s.spec == label
            rows.append({"set_id": sid, "spec": label, **{q: getattr(s, q) for q in QUANTITIES}})
    return pd.DataFrame(rows)


def test_python_matches_metafor(crosscheck):
    inp, r_out = crosscheck
    assert (r_out["status"] == "ok").all(), r_out[r_out["status"] != "ok"].head()
    py = _python_rows(inp)
    m = py.merge(r_out, on=["set_id", "spec"], suffixes=("_py", "_r"), validate="one_to_one")
    assert len(m) == len(py) == len(r_out)
    report: dict[str, dict] = {}
    worst_overall = 0.0
    for qn in QUANTITIES:
        a, b = m[f"{qn}_py"].to_numpy(float), m[f"{qn}_r"].to_numpy(float)
        both = ~(np.isnan(a) | np.isnan(b))
        assert (np.isnan(a) == np.isnan(b)).all(), f"{qn}: missing-value pattern differs"
        scale = 1.0 + np.maximum(np.abs(a[both]), np.abs(b[both]))
        rel = np.abs(a[both] - b[both]) / scale
        i = int(np.argmax(rel)) if rel.size else 0
        report[qn] = {
            "n_compared": int(both.sum()),
            "max_scaled_abs_diff": float(rel.max()) if rel.size else 0.0,
            "at": f"{m.loc[both].iloc[i]['set_id']} / {m.loc[both].iloc[i]['spec']}" if rel.size else "",
        }
        worst_overall = max(worst_overall, report[qn]["max_scaled_abs_diff"])
    out = {
        "n_sets": int(inp["set_id"].nunique()),
        "n_rows": int(len(m)),
        "specifications": list(SPECS),
        "tolerance_scaled_abs": 1e-6,
        "quantities": report,
    }
    (ROOT / "verification").mkdir(exist_ok=True)
    (ROOT / "verification" / "meta_vs_metafor.json").write_text(json.dumps(out, indent=2) + "\n")
    assert worst_overall < 1e-6, json.dumps(report, indent=2)


def test_bcg_published_values(crosscheck):
    """Metafor documentation, BCG example, random-effects model with REML: these numbers are in print."""
    inp, _ = crosscheck
    g = inp[inp["set_id"] == "bcg"]
    assert len(g) == 13
    s = meta.random_effects(g["y"], g["v"], tau2_method="REML", ci_method="wald")
    assert round(s.mu, 4) == -0.7145
    assert round(s.se, 4) == 0.1798
    assert round(s.ci_low, 4) == -1.0669
    assert round(s.ci_high, 4) == -0.3622
    assert round(s.tau2, 4) == 0.3132
    assert round(s.i2, 2) == 92.22
    assert round(s.q, 4) == 152.2330
