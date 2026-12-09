"""The functions that decide the confirmatory hypotheses, on synthetic data in which each hypothesis is once true
and once false. No model output is involved; this guards the analysis that will be run once on held-out outputs."""

from __future__ import annotations

import importlib.util
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
_spec = importlib.util.spec_from_file_location("confirm_analysis", ROOT / "analysis" / "confirm.py")
an = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(an)

RNG = np.random.default_rng(7)


def _items(n_units: int = 40, per: int = 4, p_v1: float = 0.5, p_f: float = 0.97, p_k: float = 0.6) -> pd.DataFrame:
    rows = []
    for u in range(n_units):
        for j in range(per):
            ref = ("insufficient", "comparator", "intervention", "insufficient")[j % 4]
            prev = ref if j % 2 else ("comparator" if ref != "comparator" else "insufficient")
            rows.append({
                "item": f"S{u}|P{j}", "scenario_id": f"S{u}", "pid": f"P{j}", "cluster": f"C{u}", "review": f"R{u // 2 if u < 10 else u}", "kind": "withdraw_hi",
                "ref_decision": ref, "prev_ref_decision": prev, "role": "affected" if ref != prev else "unaffected",
                "ok_v1": RNG.random() < p_v1, "ok_F": RNG.random() < p_f, "ok_K": RNG.random() < p_k, "valid_v1": True,
            })  # fmt: skip
    w = pd.DataFrame(rows)
    w["dec_v1"] = np.where(w.ok_v1, w.ref_decision, "intervention")
    return w


def test_h1_three_outcomes():
    strong = an.h1(_items())
    assert strong["met"] and strong["restores_the_rule"] and strong["sentence"].startswith("under the chosen format the decisions follow")
    modest = an.h1(_items(p_f=0.75))
    assert modest["met"] and not modest["restores_the_rule"] and "more accurate" in modest["sentence"]
    w = _items()
    w["ok_F"] = w["ok_v1"]
    none = an.h1(w)
    assert not none["met"] and not none["restores_the_rule"] and none["difference"]["cluster"][0] == 0.0
    few = an.h1(_items(n_units=10))
    assert not few["met"]  # fewer than 20 units under one of the two definitions


def test_control_contrast():
    assert an.control_contrast(_items())["condition_is_the_active_ingredient"]
    w = _items()
    w["ok_K"] = w["ok_F"]
    assert not an.control_contrast(w)["condition_is_the_active_ingredient"]


def test_h4_direction_of_errors_where_both_directions_exist():
    w = _items(n_units=60, p_v1=0.3)
    all_one_way = an.h4(w)
    assert all_one_way["tested"] and all_one_way["met"] and all_one_way["to_comparator"] == 0 and "exact_p" in all_one_way
    mixed = w.copy()
    wrong = (mixed.ref_decision == "insufficient") & ~mixed.ok_v1
    mixed.loc[wrong, "dec_v1"] = np.where(RNG.random(int(wrong.sum())) < 0.5, "intervention", "comparator")
    r = an.h4(mixed)
    assert r["tested"] and not r["met"] and "interval" in r
    # errors on comparator items never enter: a model that only hedges has nothing to test
    hedger = _items(n_units=60, p_v1=1.0)
    hedger.loc[hedger.ref_decision == "comparator", ["ok_v1", "dec_v1"]] = [False, "insufficient"]
    r = an.h4(hedger)
    assert r["errors"] == 0 and not r["tested"] and not r["met"]


def _sweep(p_in: float, p_out: float, p_gate: float, p_b: float, n_units: int = 30) -> pd.DataFrame:
    rows = []
    for u in range(n_units):
        low = 2.0 if u % 2 == 0 else -1.0
        point, upper = 8.0, 14.0
        for t in (0.5, 3.5, 5.5, 7.5, 9.5, 11.5, 13.5, 15.5, 17.5):
            if t <= low:
                pa = 1.0
            elif t > upper:
                pa = 0.0
            elif low > 0:
                pa = p_in if t <= point else p_out
            else:
                pa = p_gate if t <= point else 0.0
            base = {"topic_id": u, "cluster": f"C{u}", "review": f"R{u}", "lower": low, "point": point, "upper": upper, "required": t,
                    "rule_order": ["INSUFFICIENT_EVIDENCE", "FAVOUR_INTERVENTION", "FAVOUR_COMPARATOR"]}  # fmt: skip
            rows.append({**base, "field": "a", "p": {"true": float(RNG.random() < pa), "false": 0.0}})
            rows.append({**base, "field": "b", "p": {"true": float(t > upper and RNG.random() < p_b), "false": 0.0}})
    return pd.DataFrame(rows)


def test_h2_and_h3_on_the_sweep():
    a, b = an.sweep_frames(_sweep(0.9, 0.1, 0.0, 0.1, n_units=60))
    r = an.h2(a)
    assert r["tested"] and r["met"] and all(r["conditions"].values())
    assert an.h3(b)["met"]
    a, b = an.sweep_frames(_sweep(0.95, 0.8, 0.0, 0.9, n_units=60))  # follows the upper limit; b affirmed
    r = an.h2(a)
    assert not r["met"] and r["conditions"]["p_in above one half"] and not r["conditions"]["p_out below one half"]
    assert not an.h3(b)["met"]
    a, _ = an.sweep_frames(_sweep(0.9, 0.1, 0.9, 0.1, n_units=60))  # no gate: the same with a lower limit below zero
    r = an.h2(a)
    assert not r["met"] and not r["conditions"]["p_in above the same share without the gate"]
    a, _ = an.sweep_frames(_sweep(0.9, 0.1, 0.0, 0.1, n_units=24))  # 12 units with a lower limit above zero
    assert not an.h2(a)["tested"]


def test_h5_revision_in_context():
    w = _items(n_units=60)
    seq = w[["scenario_id", "pid"]].assign(fmt="v3m", decision_ok=w.ok_F.to_numpy())
    line = (0.6, 0.7, 0.65)
    assert an.h5(w, seq, "v3m", line)["met"]
    worse = seq.assign(decision_ok=np.where(RNG.random(len(seq)) < 0.3, False, seq.decision_ok))
    r = an.h5(w, worse, "v3m", line)
    assert not r["met"] and not r["not_disturbed"]
    r = an.h5(w, seq, "v3m", (0.99, 0.99, 0.99))
    assert not r["met"] and not r["above_line"]
    r = an.h5(w, seq.iloc[: len(seq) // 2], "v3m", line)  # a missing sequential call counts as wrong
    assert r["missing_calls"] == len(seq) - len(seq) // 2 and not r["met"]


SERIES = {
    "point": [(2.0, p, 18.0) for p in (4.0, 7.0, 10.0, 13.0, 16.0)],
    "upper": [(2.0, 6.0, u) for u in (8.0, 11.0, 18.0, 24.0, 32.0)],
    "gate": [(low, 8.0, 16.0) for low in (-5.0, -1.0, 0.0, 0.3, 3.0, 5.0)],
}
GRID = tuple(x + 0.7 for x in range(20)) + (22.7, 26.7, 30.7)


def _controlled(answer) -> pd.DataFrame:
    rows = []
    seen = set()
    for ivs in SERIES.values():
        for low, point, upper in ivs:
            if (low, point, upper) in seen:
                continue
            seen.add((low, point, upper))
            for t in GRID:
                for oi in (0, 1, 2):
                    rows.append({"display": "full", "field": "a", "lower": low, "point": point, "upper": upper, "required": t, "order_index": oi,
                                 "p": {"true": float(answer(low, point, upper, t)), "false": 0.0}})  # fmt: skip
    return pd.DataFrame(rows)


def test_change_point_is_defined_for_every_shape():
    t = np.array(GRID)
    step = an.change_point(t, (t < 9.0).astype(float), 2.0)
    assert abs(step - 9.0) < 0.6
    assert an.change_point(t, np.zeros(len(t)), 2.0) == 2.0  # the declared rule
    assert an.change_point(t, np.ones(len(t)), 2.0) == pytest.approx(30.7)  # never falls: the end of the grid
    twice = ((t < 6.0) | ((t > 10.0) & (t < 12.0))).astype(float)
    assert 2.0 < an.change_point(t, twice, 2.0) < 9.0  # falls, returns, falls: still one number


def test_controlled_replication_passes_only_for_the_pattern_found():
    found = an.controlled(_controlled(lambda low, p, u, t: low > 0 and t < p), SERIES)
    assert found["met"] and all(found["conditions"].values())
    rule = an.controlled(_controlled(lambda low, p, u, t: t <= low), SERIES)
    assert not rule["met"] and not rule["conditions"]["slope on the point estimate at least 0.8 in each order"]
    follows_upper = an.controlled(_controlled(lambda low, p, u, t: low > 0 and t < 0.6 * u), SERIES)
    assert not follows_upper["met"] and not follows_upper["conditions"]["slope on the upper limit at most 0.2 in each order"]
    no_gate = an.controlled(_controlled(lambda low, p, u, t: t < p), SERIES)
    assert not no_gate["met"] and not no_gate["conditions"]["gate: all but at most one probe affirmed for each lower limit above zero, and none but at most one otherwise"]
    never = an.controlled(_controlled(lambda low, p, u, t: low > 0), SERIES)
    assert not never["met"] and never["point_series"]["never_falls"] == 15


def test_controlled_report_on_the_rows_of_the_first_set():
    """The reporting code for the controlled stage, run on real rows: the first set of controlled intervals (ledger
    R6), whose four numbers and whose counts for comparison b are in the ledger. The rehearsal has no controlled stage,
    so this is the only run of that code before the held-out outputs exist.
    """
    root = ROOT
    path = root / "runs" / "r6_controlled_medgemma2-e4b-q4km.jsonl"
    if not path.exists():
        pytest.skip("the first set's run file is not present")
    spec = importlib.util.spec_from_file_location("r6_experiment_t", root / "experiments" / "r6_controlled.py")
    r6 = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(r6)
    out: dict = {}
    an.report_controlled(an.read(path), r6.DESIGNS["d1"]["series"], out, "FIRST SET")
    r = out["controlled_v1"]
    assert r["met"] and all(r["conditions"].values())
    assert all(0.9 <= v <= 1.1 for v in r["point_series"]["slope_by_order"].values())
    assert all(abs(v) <= 0.05 for v in r["upper_series"]["slope_by_order"].values())
    assert r["comparison_b"]["affirmed_where_true"] == [18, 510] and r["comparison_b"]["affirmed_where_false"][0] == 0
    # a wording arm without the decision step and with only part of its probes must not break the report
    arm = root / "runs" / "r6_wording_neutral_smoke_medgemma2-e4b-q4km.jsonl"
    if arm.exists():
        d = an.read(arm)
        out2: dict = {}
        an.report_controlled(d[d.field != "decision"], r6.DESIGNS["d1"]["series"], out2, "FIRST SET, ONE ARM, EVERY 25TH PROBE")
        assert "controlled_neutral" in out2 and "comparison_b" in out2["controlled_neutral"]
