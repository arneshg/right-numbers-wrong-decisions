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


def _items(n_units: int = 40, per: int = 4, p_v1: float = 0.5, p_f: float = 0.97, p_k: float = 0.6, p_r: float = 0.7) -> pd.DataFrame:
    rows = []
    for u in range(n_units):
        for j in range(per):
            ref = ("insufficient", "comparator", "intervention", "insufficient")[j % 4]
            prev = ref if j % 2 else ("comparator" if ref != "comparator" else "insufficient")
            rows.append({
                "item": f"S{u}|P{j}", "scenario_id": f"S{u}", "pid": f"P{j}", "cluster": f"C{u}", "review": f"R{u // 2 if u < 10 else u}", "kind": "withdraw_hi",
                "ref_decision": ref, "prev_ref_decision": prev, "role": "affected" if ref != prev else "unaffected",
                "ok_v1": RNG.random() < p_v1, "ok_F": RNG.random() < p_f, "ok_K": RNG.random() < p_k, "ok_R": RNG.random() < p_r, "valid_v1": True,
                "valid0_F": True,
            })  # fmt: skip
    w = pd.DataFrame(rows)
    w["dec_v1"] = np.where(w.ok_v1, w.ref_decision, "intervention")
    return w


def test_h1_three_outcomes():
    strong = an.h1(_items(n_units=60))  # 55 review units: enough for the exact bound if a component is at exactly 100%
    assert strong["met"] and strong["tested"] and strong["levels_met"] and all(strong["levels"].values())
    modest = an.h1(_items(p_f=0.75))
    assert modest["met"] and not modest["levels_met"]
    w = _items()
    w["ok_F"] = w["ok_v1"]
    none = an.h1(w)
    assert not none["met"] and none["tested"] and none["difference"]["cluster"][0] == 0.0
    few = an.h1(_items(n_units=10))
    assert not few["met"]  # fewer than 20 units under one of the two definitions


def test_h1_levels_at_exactly_100_percent_are_decided_by_the_exact_bound():
    # a perfect format has no bootstrap interval: 0.9 to the power of the number of units must be at most 2.5% (36 units)
    many = an.h1(_items(n_units=60, p_f=1.0))
    assert many["met"] and many["levels_met"] and all(many["levels"].values())
    some = an.h1(_items(n_units=30, p_f=1.0))
    assert some["met"] and not some["levels_met"] and not some["levels"]["revision"]
    assert an.exact_all(36, 0.9, 0.025) and not an.exact_all(35, 0.9, 0.025)
    assert an.exact_all(8, 0.5, 0.00625) and not an.exact_all(7, 0.5, 0.00625)
    assert an.exact_none(99, 0.05, 0.00625) and not an.exact_none(98, 0.05, 0.00625)


def test_generic_contrast_and_the_fixed_sequence():
    assert an.generic_contrast(_items())["met"]
    w = _items()
    w["ok_R"] = w["ok_F"]
    g = an.generic_contrast(w)
    assert not g["met"] and "not distinguished" in g["verdict"]
    w["ok_R"] = True
    assert "less accurate" in an.generic_contrast(w)["verdict"]
    # a sentence is licensed only if every sentence before it was
    seq = an.fixed_sequence([("one", True), ("two", False), ("three", True), ("four", True)])
    assert [x["licensed"] for x in seq] == [True, False, False, False]
    assert seq[2]["criterion_met"] and not seq[2]["reached"]
    assert all(x["licensed"] for x in an.fixed_sequence([("one", True), ("two", True)]))


def test_control_contrast():
    assert an.control_contrast(_items())["met"]
    w = _items()
    w["ok_K"] = w["ok_F"]
    assert not an.control_contrast(w)["met"]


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
    # rates of exactly 100% and 0% are decided by the exact bound, not by an interval without width
    a, b = an.sweep_frames(_sweep(1.0, 0.0, 0.0, 0.0, n_units=60))
    r = an.h2(a)
    assert r["tested"] and r["met"]
    r3 = an.h3(b)
    assert r3["met"] and "exact_p" in r3


def test_h5_revision_in_context():
    w = _items(n_units=120)
    seq = w[["scenario_id", "pid"]].assign(fmt="v3m", decision_ok=w.ok_F.to_numpy())
    line = (0.6, 0.7, 0.65)
    same = an.h5(w, seq, "v3m", line)
    assert same["evaluable"] and same["met"] and same["discordant_items"] == 0  # identical answers: the exact bound on 120 units
    few = _items(n_units=60)
    r = an.h5(few, few[["scenario_id", "pid"]].assign(fmt="v3m", decision_ok=few.ok_F.to_numpy()), "v3m", line)
    assert r["evaluable"] and not r["not_disturbed"]  # identical answers on 60 units do not license a 5-point bound
    one = seq.copy()
    one.loc[one.index[0], "decision_ok"] = not bool(one.decision_ok.iloc[0])
    assert an.h5(w, one, "v3m", line)["met"]  # one item differs: the bootstrap interval decides
    worse = seq.assign(decision_ok=np.where(RNG.random(len(seq)) < 0.3, False, seq.decision_ok))
    r = an.h5(w, worse, "v3m", line)
    assert not r["met"] and not r["not_disturbed"]
    # history that damages only the decisions that should change is caught, though it is a small share of all items
    aff = (w.role == "affected").to_numpy()
    hurt = seq.assign(decision_ok=np.where(aff & (RNG.random(len(seq)) < 0.25), False, seq.decision_ok))
    r = an.h5(w, hurt, "v3m", line)
    assert not r["not_disturbed"] and r["minus_fresh_revision"]["cluster"][0] < -0.15 and r["minus_fresh_preservation"]["cluster"][0] == 0.0
    r = an.h5(w, seq, "v3m", (0.99, 0.99, 0.99))
    assert not r["met"] and not r["above_line"]
    # an unfinished sequential stage is not a failed hypothesis
    r = an.h5(w, seq.iloc[: len(seq) // 2], "v3m", line)
    assert not r["evaluable"] and not r["met"] and "incomplete" in r["why"]
    # an item whose earlier answer was invalid has no call and counts as wrong
    w2 = w.copy()
    w2.loc[w2.index[:8], "valid0_F"] = False
    r = an.h5(w2, seq.iloc[8:], "v3m", line)
    assert r["evaluable"] and r["items_without_a_valid_earlier_answer"] == 8 and r["expected_calls"] == len(w) - 8


def test_pattern_of_another_model_is_defined_in_advance():
    found = {"met": True, "conditions": {an.FOLLOWS_POINT: True}, "mean_distance_from_lower_limit": 6.0}
    rule = {"met": False, "conditions": {an.FOLLOWS_POINT: False}, "mean_distance_from_lower_limit": 0.0}
    same = an.pattern(found, {"a|A": [5, 60], "a|B": [38, 38], "a|D": [240, 242], "a|E": [63, 63], "b|C": [10, 229]})
    assert same["verdict"] == "same pattern"
    right = {"a|A": [58, 60], "a|B": [38, 38], "a|D": [242, 242], "a|E": [62, 63], "b|C": [225, 229], "b|A": [60, 60], "b|B": [38, 38], "b|D": [240, 242], "b|E": [63, 63]}
    assert an.pattern(rule, right)["verdict"] == "applies the rule"
    # a model that never affirms the first comparison and always affirms the second is right at A and at C and applies nothing
    constant = {**right, "a|E": [0, 63], "b|A": [0, 60], "b|B": [0, 38], "b|D": [0, 242], "b|E": [0, 63]}
    assert an.pattern(rule, constant)["verdict"] == "no conclusion"
    # nor does one whose curves on the controlled set never fall (the change point is then far from the lower limit)
    assert an.pattern({**rule, "mean_distance_from_lower_limit": 20.0}, right)["verdict"] == "no conclusion"
    assert an.pattern({"met": False, "conditions": {an.FOLLOWS_POINT: False}}, right)["verdict"] == "no conclusion"  # the distance is unknown
    mixed = an.pattern(found, {"a|A": [40, 60], "a|B": [38, 38], "a|D": [242, 242], "b|C": [10, 229]})
    assert mixed["verdict"] == "no conclusion"
    assert an.pattern(None, None)["verdict"] == "no conclusion"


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
    # without the series in which the lower limit varies there is no gate to hold
    d = _controlled(lambda low, p, u, t: low > 0 and t < p)
    gate_keys = set(SERIES["gate"])
    no_rows = d[[(lo, p, u) not in gate_keys for lo, p, u in zip(d.lower, d.point, d.upper, strict=True)]]
    assert not an.controlled(no_rows, SERIES)["met"]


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
    # the two things reported beside the replication: the display without the point estimate, and the decision step
    assert set(r["interval_display"]["slope_on_upper_by_order"]) == {0, 1, 2} and len(r["interval_display"]["affirmed_inside_the_interval_by_lower_limit"]) == 9
    comparator = sorted(v[0] for k, v in r["decision_step"].items() if "COMPARATOR" in k.upper() and v[1] == 170)
    assert comparator == [8, 135, 146]  # ledger R6: by order of the rule's lines
    # a wording arm without the decision step and with only part of its probes must not break the report
    arm = root / "runs" / "r6_wording_neutral_smoke_medgemma2-e4b-q4km.jsonl"
    if arm.exists():
        d = an.read(arm)
        out2: dict = {}
        an.report_controlled(d[d.field != "decision"], r6.DESIGNS["d1"]["series"], out2, "FIRST SET, ONE ARM, EVERY 25TH PROBE")
        assert "controlled_neutral" in out2 and "comparison_b" in out2["controlled_neutral"]


def test_the_analysis_recognises_whether_it_is_the_frozen_one(tmp_path, monkeypatch):
    import hashlib
    import json

    (tmp_path / "analysis").mkdir()
    (tmp_path / "benchmark").mkdir()
    (tmp_path / "analysis" / "confirm.py").write_text("x = 1\n")
    (tmp_path / "benchmark" / "topics.jsonl").write_text("{}\n")
    sha = lambda f: hashlib.sha256((tmp_path / f).read_bytes()).hexdigest()  # noqa: E731
    body = {"format": "v3m", "control_format": "v3mn", "code_sha256": {"analysis/confirm.py": sha("analysis/confirm.py")},
            "inputs_sha256": {"benchmark/topics.jsonl": sha("benchmark/topics.jsonl")}}  # fmt: skip
    plan = {"sha256": hashlib.sha256(json.dumps(body, sort_keys=True).encode()).hexdigest(), "body": body}
    proto = tmp_path / "PROTOCOL.md"
    proto.write_text(f"Status: **FROZEN** on 2026-12-10; plan sha256 `{plan['sha256']}`.\n")
    monkeypatch.setattr(an, "ROOT", tmp_path)
    monkeypatch.setattr(an.lock, "PROTOCOL", proto)
    assert an.frozen_problems(plan, "v3m", "v3mn") == []
    assert any("formats" in x for x in an.frozen_problems(plan, "v3", "v3mn"))  # a mistyped format is not a negative result
    (tmp_path / "analysis" / "confirm.py").write_text("x = 2\n")  # the analysis file edited after the freeze
    assert any("analysis/confirm.py" in x for x in an.frozen_problems(plan, "v3m", "v3mn"))
    (tmp_path / "analysis" / "confirm.py").write_text("x = 1\n")
    (tmp_path / "benchmark" / "topics.jsonl").write_text('{"cluster": "other"}\n')  # the units of inference changed
    assert any("topics.jsonl" in x for x in an.frozen_problems(plan, "v3m", "v3mn"))
    (tmp_path / "benchmark" / "topics.jsonl").write_text("{}\n")
    proto.write_text(f"Status: **FROZEN** on 2026-12-10; plan sha256 `{'0' * 64}`.\n")  # the protocol names another plan
    assert any("named in the frozen protocol" in x for x in an.frozen_problems(plan, "v3m", "v3mn"))
    proto.write_text("Status: **DRAFT**\n")
    assert any("named in the frozen protocol" in x for x in an.frozen_problems(plan, "v3m", "v3mn"))
    tampered = {**plan, "body": {**body, "format": "v3"}}  # a plan file edited by hand no longer has the hash of its body
    assert any("hash of its body" in x for x in an.frozen_problems(tampered, "v3", "v3mn"))


def test_reading_a_run_file_keeps_the_first_row_and_skips_a_torn_line(tmp_path):
    f = tmp_path / "rows.jsonl"
    f.write_bytes(b'{"call_id": "a", "x": 1}\n\n{"call_id": "a", "x": 2}\n{"call_id": "b", "x": {"y": 1}\n{"call_id": "c", "x": "\xe2\x89')
    d = an.read(f)
    assert list(d.call_id) == ["a"] and int(d.x.iloc[0]) == 1
    assert len(an.read(tmp_path / "absent.jsonl")) == 0


def test_first_failing_step_and_cost_of_an_answer():
    w = pd.DataFrame({
        "valid_F": [True, True, True, True, False, True], "read_ok_F": [True, False, True, True, False, True], "a_ok_F": [True, True, False, True, False, True],
        "b_ok_F": [True, True, False, False, False, True], "ok_F": [True, False, False, False, False, False],
    })  # fmt: skip
    assert an.first_failing(w, "F") == {"numbers": 1, "comparison a": 1, "comparison b": 1, "no valid answer": 1, "decision": 1}
    c = an.cost_row("x", [True, False, True], [100, 100, 100], [10, 20, 30], [3.0, 5.0, 4.0], [1.0, 2.0, 3.0])
    assert c["seconds_median"] == 4.0 and c["generation_seconds_median"] == 2.0 and c["generated_tokens_per_correct_decision"] == 30.0
    assert np.isnan(an.cost_row("x", [True], [1], [1], [1.0])["generation_seconds_median"])


def test_h5_says_how_each_part_was_decided():
    w = _items(n_units=120, p_f=1.0)
    seq = w.assign(fmt="v3m", decision_ok=True)[["scenario_id", "pid", "fmt", "decision_ok"]]
    r = an.h5(w, seq, "v3m", (0.3, 0.9, 0.6))
    assert r["evaluable"] and r["met"] and "exact bound" in r["how"]["above_line"] and "no item differs" in r["how"]["not_disturbed"]
    few = _items(n_units=60, p_f=1.0)
    r = an.h5(few, few.assign(fmt="v3m", decision_ok=True)[["scenario_id", "pid", "fmt", "decision_ok"]], "v3m", (0.3, 0.9, 0.6))
    assert r["above_line"] and not r["not_disturbed"] and not r["met"]  # 55 units cannot bound a 5% share at 0.625%


# ------------------------------------------------------------------ edge cases, written to break the decision functions
def test_both_units_must_have_enough_members():
    # 60 clusters but one source review: no criterion may be met, whatever the answers
    w = _items(n_units=60, p_f=1.0)
    w["review"] = "R0"
    r = an.h1(w)
    assert not r["met"] and not r["levels_met"] and not any(r["levels"].values())
    seq = w[["scenario_id", "pid"]].assign(fmt="v3m", decision_ok=True)
    assert not an.h5(w, seq, "v3m", (0.3, 0.9, 0.6))["met"]
    # 60 clusters and 19 reviews: still not enough under the second unit
    w["review"] = [f"R{int(c[1:]) % 19}" for c in w.cluster]
    assert not an.h1(w)["met"]


def test_h1_is_not_met_when_the_chosen_format_is_worse_or_a_role_is_absent():
    worse = an.h1(_items(n_units=60, p_v1=0.95, p_f=0.5))
    assert not worse["met"] and worse["tested"]
    w = _items(n_units=60, p_f=1.0)
    only_unaffected = w[w.role == "unaffected"]
    r = an.h1(only_unaffected)  # no item whose decision should change: BSRA is undefined, nothing is licensed
    assert not r["levels_met"] and not r["levels"]["revision"] and not r["met"] and not r["tested"]


def test_a_probability_of_exactly_one_half_is_not_affirmed():
    d = pd.DataFrame({"field": ["a", "a", "b"], "p": [{"true": 0.5, "false": 0.5}, {"true": 0.5001, "false": 0.4999}, {"true": 0.5, "false": 0.5}]})
    a, b = an.sweep_frames(d)
    assert list(a.says) == [False, True] and list(b.says) == [False]


def test_h5_at_the_boundaries_of_its_exact_rule():
    line = (0.3, 0.9, 0.6)
    for n_units, expect in ((104, True), (103, False)):  # 99 and 98 source reviews in this layout
        w = _items(n_units=n_units, p_f=1.0)
        assert an.units_in(w)["review"] == n_units - 5
        seq = w[["scenario_id", "pid"]].assign(fmt="v3m", decision_ok=True)
        r = an.h5(w, seq, "v3m", line)
        assert r["above_line"] and r["not_disturbed"] is expect and r["met"] is expect
    w = _items(n_units=120, p_f=0.97)
    seq = w[["scenario_id", "pid"]].assign(fmt="v3m", decision_ok=False)  # every sequential answer wrong
    r = an.h5(w, seq, "v3m", line)
    assert r["evaluable"] and not r["above_line"] and not r["not_disturbed"] and not r["met"]
    better = w[["scenario_id", "pid"]].assign(fmt="v3m", decision_ok=True)  # the history helps: not a disturbance
    r = an.h5(w, better, "v3m", line)
    assert r["evaluable"] and r["not_disturbed"] and r["met"]
    other = w[["scenario_id", "pid"]].assign(fmt="v1", decision_ok=True)  # rows of another format only
    r = an.h5(w, other, "v3m", line)
    assert not r["evaluable"] and not r["met"]
    extra = pd.concat([better, pd.DataFrame({"scenario_id": ["S999"], "pid": ["P0"], "fmt": ["v3m"], "decision_ok": [False]})])
    assert an.h5(w, extra, "v3m", line)["met"]  # a sequential row for an item that is not in the sample changes nothing


def test_pattern_never_concludes_from_missing_or_empty_positions():
    found = {"met": True, "conditions": {an.FOLLOWS_POINT: True}, "mean_distance_from_lower_limit": 6.0}
    rule = {"met": False, "conditions": {an.FOLLOWS_POINT: False}, "mean_distance_from_lower_limit": 0.0}
    assert an.pattern(found, {"a|A": [0, 0], "a|B": [38, 38], "a|D": [242, 242], "b|C": [10, 229]})["verdict"] == "no conclusion"
    assert an.pattern(found, {"a|A": [5, 60], "b|C": [10, 229]})["verdict"] == "no conclusion"  # positions B and D absent
    assert an.pattern(found, {"a|A": [5, 60], "a|D": [240, 242], "b|C": [10, 229]})["verdict"] == "no conclusion"  # position B absent: D alone is not "B and D"
    assert an.pattern(found, {"a|A": [5, 60], "a|B": [38, 38], "a|D": [242, 242]})["verdict"] == "no conclusion"  # position C absent
    assert an.pattern(rule, {"a|A": [0, 0], "a|B": [38, 38], "a|D": [242, 242], "b|C": [0, 0]})["verdict"] == "no conclusion"
    assert an.pattern(rule, {"a|A": [60, 60], "a|B": [38, 38], "a|D": [242, 242], "b|C": [229, 229]})["verdict"] == "no conclusion"  # nothing on where each is true or false
    # the replication's conditions hold but the probes show the rule applied: neither verdict
    assert an.pattern(found, {"a|A": [60, 60], "a|B": [38, 38], "a|D": [242, 242], "b|C": [229, 229]})["verdict"] == "no conclusion"
    # the first condition must be the one about the point estimate: controlled() writes it first
    c = an.controlled(_controlled(lambda low, p, u, t: low > 0 and t < p), SERIES)
    assert c["conditions"][an.FOLLOWS_POINT] and c["mean_distance_from_lower_limit"] > 1.5  # read by its name, wherever it stands
    by_rule = an.controlled(_controlled(lambda low, p, u, t: t <= low), SERIES)
    assert not by_rule["conditions"][an.FOLLOWS_POINT] and by_rule["mean_distance_from_lower_limit"] <= 1.5


def test_degenerate_controlled_sets_never_replicate():
    for answer in (lambda low, p, u, t: True, lambda low, p, u, t: False, lambda low, p, u, t: t > p, lambda low, p, u, t: low > 0 and (t < p or t > u - 1)):
        assert not an.controlled(_controlled(answer), SERIES)["met"]
    d = _controlled(lambda low, p, u, t: low > 0 and t < p)
    assert not an.controlled(d[d.order_index != 2], SERIES)["met"]  # one order of the rule's lines missing
    point_keys = set(SERIES["point"])
    no_point = d[[(lo, p, u) not in point_keys for lo, p, u in zip(d.lower, d.point, d.upper, strict=True)]]
    r = an.controlled(no_point, SERIES)  # the series in which the point estimate varies is missing
    assert not r["met"]
    assert not an.controlled(d[d.lower <= 0.3], SERIES)["met"]  # only intervals without a lower limit well above zero


def test_a_perfect_result_is_never_judged_more_strictly_than_a_nearly_perfect_one():
    # the 90% levels of H1: below 36 units of a role nothing is decided, at 36 both a perfect and a nearly perfect result pass
    for n_units, expect in ((20, False), (40, False), (60, True)):  # 15, 35 and 55 source reviews in this layout
        w = _items(n_units=n_units, p_f=1.0)
        near = w.copy()
        near.loc[near.index[near.role == "affected"][0], "ok_F"] = False
        near.loc[near.index[near.role == "unaffected"][0], "ok_F"] = False
        assert an.h1(w)["levels_met"] is expect and an.h1(near)["levels_met"] is expect, n_units
    assert an.LEVEL_UNITS == 36 and an.MARGIN_UNITS == 99
    # the margin of H5: below 99 units nothing is decided, whether or not an item differs
    line = (0.3, 0.9, 0.6)
    for n_units, expect in ((103, False), (104, True)):  # 98 and 99 source reviews
        w = _items(n_units=n_units, p_f=1.0)
        seq = w[["scenario_id", "pid"]].assign(fmt="v3m", decision_ok=True)
        one = seq.copy()
        one.loc[one.index[0], "decision_ok"] = False
        assert an.h5(w, seq, "v3m", line)["not_disturbed"] is expect and an.h5(w, one, "v3m", line)["not_disturbed"] is expect, n_units


def test_a_criterion_on_bsra_needs_twenty_units_of_each_role():
    w = _items(n_units=60, p_f=1.0)
    keep = w.cluster.isin([f"C{u}" for u in range(3)])
    w.loc[~keep & (w.role == "affected"), ["prev_ref_decision", "role"]] = [None, "unaffected"]
    w.loc[w.role == "unaffected", "prev_ref_decision"] = w.loc[w.role == "unaffected", "ref_decision"]
    r = an.h1(w)  # affected items in 3 of 60 units
    assert not r["met"] and not r["tested"] and r["units_holding_both_roles_at_least"]["cluster"] == 3
    assert not an.control_contrast(w)["met"] and not an.generic_contrast(w)["met"]
    seq = w[["scenario_id", "pid"]].assign(fmt="v3m", decision_ok=True)
    assert not an.h5(w, seq, "v3m", (0.3, 0.9, 0.6))["met"]


def test_exact_bounds_are_reported_only_in_the_direction_of_the_criterion():
    w = _items(n_units=60)
    w["ok_v1"] = True
    w["dec_v1"] = w.ref_decision
    idx = w.index[w.ref_decision == "insufficient"][:60]
    w.loc[idx, "ok_v1"] = False
    w.loc[idx, "dec_v1"] = "comparator"  # every error points away from the intervention
    r = an.h4(w)
    assert r["tested"] and not r["met"] and "exact_p" not in r and "other side" in r["how"]
    b = pd.DataFrame([{"cluster": f"C{u}", "review": f"R{u}", "required": 20.0, "upper": 10.0, "says": True} for u in range(30)])
    r3 = an.h3(b)  # comparison b affirmed at every requirement above the upper limit
    assert r3["tested"] and not r3["met"] and "exact_p" not in r3
    a, _ = an.sweep_frames(_sweep(1.0, 0.0, 0.0, 0.0, n_units=60))
    r2 = an.h2(a)
    assert r2["met"] and "exact bound" in r2["how"]["p_in above one half"] and "exact bound" in r2["how"]["p_out below one half"]


def test_a_stray_sequential_row_does_not_rescue_an_item_without_a_valid_earlier_answer():
    w = _items(n_units=120, p_f=1.0)
    w.loc[w.index[:12], "valid0_F"] = False
    seq = w[["scenario_id", "pid"]].assign(fmt="v3m", decision_ok=True)
    with_rows, without = an.h5(w, seq, "v3m", (0.3, 0.9, 0.6)), an.h5(w, seq.iloc[12:], "v3m", (0.3, 0.9, 0.6))
    assert with_rows["discordant_items"] == without["discordant_items"] == 12 and with_rows["met"] == without["met"]


def test_the_frozen_check_covers_the_benchmark_file_and_reads_counts_from_the_hashed_body(tmp_path, monkeypatch):
    import hashlib
    import json

    (tmp_path / "benchmark").mkdir()
    (tmp_path / "benchmark" / "scenarios_heldout.jsonl").write_text('{"scenario_id": "T1-add_new"}\n')
    sha = hashlib.sha256((tmp_path / "benchmark" / "scenarios_heldout.jsonl").read_bytes()).hexdigest()
    body = {"split": "heldout", "format": "v3m", "control_format": "v3mn", "code_sha256": {}, "inputs_sha256": {}, "benchmark_sha256": sha}
    plan = {"sha256": hashlib.sha256(json.dumps(body, sort_keys=True).encode()).hexdigest(), "body": body}
    proto = tmp_path / "PROTOCOL.md"
    proto.write_text(f"Status: **FROZEN** on 2026-12-10; plan sha256 `{plan['sha256']}`.\n")
    monkeypatch.setattr(an, "ROOT", tmp_path)
    monkeypatch.setattr(an.lock, "PROTOCOL", proto)
    assert an.frozen_problems(plan, "v3m", "v3mn") == []
    (tmp_path / "benchmark" / "scenarios_heldout.jsonl").write_text('{"scenario_id": "T2-add_new"}\n')
    assert any("scenarios_heldout.jsonl" in x for x in an.frozen_problems(plan, "v3m", "v3mn"))


def test_a_wording_without_probes_of_the_first_comparison_does_not_break_the_controlled_report():
    d = _controlled(lambda low, p, u, t: low > 0 and t < p)
    only_b = d.assign(field="b")
    r = an.controlled(only_b, SERIES)
    assert not r["met"] and r["point_series"]["slope_by_order"] == {}
