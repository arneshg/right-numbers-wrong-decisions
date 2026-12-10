"""The extension's analysis (extension/analyse.py): it has to reproduce the frozen study's stored numbers when it is
given the frozen study's own rows, and its sequences, pooling, stopping rules, lock and outputs are tested on stand-in
rows made from those rows. The whole analysis runs once at the registered levels; the cases of the two sequences run
with fewer resamples (``analyse.TEST`` lowered), which changes no decision in them.
"""

from __future__ import annotations

import hashlib
import json
import random
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "extension"))

import analyse  # noqa: E402
import common  # noqa: E402

import clinrevise.stats as stats  # noqa: E402
from clinrevise.stats import bsra_diff_ci, fmt_ci  # noqa: E402

MAIN = "medgemma2-e4b-q4km"
A, A0 = "medgemma2-e4b-bf16-t4", "medgemma2-e4b-q4km-t4"
ALTERED = "biomistral-7b-q4km"  # a stand-in model of family B whose default-format answers are all made correct; its gate failed
PLAN = "ab" * 32
FEW = {"level": 0.975, "n_boot": 2000}  # the sequence cases: fewer resamples, the same level
UNITS = ("cluster", "review")


def b_tags() -> list[str]:
    return [m["tag"] for m in common.registry()["models"] if m["family"] == "B"]


def sha(body: dict) -> str:
    """A plan's hash, as common.extension_plan computes it from the plan's body."""
    return hashlib.sha256(json.dumps(body, sort_keys=True).encode()).hexdigest()


@pytest.fixture(scope="module")
def stored() -> dict:
    return json.loads((ROOT / "results" / f"confirm_heldout_summary_{MAIN}.json").read_text())


@pytest.fixture(scope="module")
def frozen_lines() -> dict[str, dict[str, str]]:
    """The frozen study's stored rows of its main model, by the extension's stage: {stage: {id: line}}."""
    out = {}
    for stage, ids in analyse.planned_ids("heldout", "A").items():
        rows: dict[str, str] = {}
        for line in analyse.frozen_path("heldout", stage).read_text(encoding="utf-8").splitlines():
            cid = json.loads(line)["call_id"]
            if cid in ids and cid not in rows:
                rows[cid] = line
        out[stage] = rows
    return out


@pytest.fixture(scope="module")
def frozen_table() -> object:
    return analyse.an.item_table(analyse.an.read(analyse.frozen_path("heldout", "gen")), "v3m", "v3mn", analyse.an.topic_table())


@pytest.fixture(scope="module")
def frozen_sweep() -> object:
    topics = analyse.an.topic_table()
    return analyse.an.read(analyse.frozen_path("heldout", "sweep")).merge(topics[["topic_id", "review"]], on="topic_id", how="left")


def perfect_v1(line: str) -> str:
    r = json.loads(line)
    if r["fmt"] == "v1":
        r.update(decision=r["truth"]["decision"], decision_ok=True, correct=True)
    return json.dumps(r, ensure_ascii=False)


def write_model(runs: Path, tag: str, stages: list[str], lines: dict, shuffle: bool = False, perfect: bool = False) -> None:
    for s in stages:
        rows = [perfect_v1(x) if perfect and s == "gen" else x for x in lines[s].values()]
        if shuffle:
            random.Random(f"{tag}|{s}").shuffle(rows)
        (runs / f"heldout_{s}_{tag}.jsonl").write_text("\n".join(rows) + "\n", encoding="utf-8")


def folders(root: Path) -> Path:
    for d in ("runs", "results", "sessions"):
        (root / d).mkdir(exist_ok=True)
    return root


def fetched_session(root: Path, name: str) -> None:
    """A held-out session whose outputs are in: its folder holds the summary that the fetch brings with its rows."""
    (root / "sessions" / name).mkdir(parents=True, exist_ok=True)
    (root / "sessions" / name / "session_summary.json").write_text("{}")


def analyse_in(monkeypatch, root: Path, argv: list[str], registered: str | None = PLAN, current: str = PLAN, code: dict | None = None, body: dict | None = None) -> dict:
    """Analyse.main on the stand-in folders under ``root``, with the extension's plan and the protocol's hash given."""
    monkeypatch.setattr(analyse, "RUNS", root / "runs")
    monkeypatch.setattr(analyse, "RESULTS", root / "results")
    monkeypatch.setattr(analyse, "SESSIONS", root / "sessions")
    monkeypatch.setattr(analyse, "PLAN_JSON", root / "plan.json")
    plan_body = body if body is not None else {"code_sha256": code or {"extension/analyse.py": "1" * 64}}
    monkeypatch.setattr(common, "extension_plan", lambda: {"sha256": current, "body": plan_body})
    monkeypatch.setattr(common, "registered_extension_hash", lambda: registered)
    return analyse.main(argv)


# ------------------------------------------------------------------------------------------------ the frozen study's own rows


def test_holm():
    assert analyse.holm({"a": 0.0001, "b": 0.004, "c": 0.5}) == {"a": True, "b": True, "c": False}
    assert analyse.holm({"a": 0.005, "b": 0.006}) == {"a": True, "b": True}  # 0.005 <= 0.0125/2 and 0.006 <= 0.0125
    assert analyse.holm({"a": 0.007, "b": 0.0001}) == {"b": True, "a": True}
    assert analyse.holm({"a": 0.02, "b": 0.03, "c": float("nan")}) == {"a": False, "b": False, "c": False}
    # the step-down stop: 0.007 is above 0.0125/2, so the procedure stops there and 0.0125 is never compared with 0.0125
    # (without the stop b would be rejected; Hochberg's step-up procedure would reject both)
    assert analyse.holm({"a": 0.007, "b": 0.0125}) == {"a": False, "b": False}
    # the larger of a model's two p-values is not a number if one is not (max would pass over it)
    assert max(0.001, float("nan")) == 0.001 and np.isnan(analyse.larger({"cluster": 0.001, "review": float("nan")}))
    assert analyse.larger({"cluster": 0.001, "review": 0.002}) == 0.002


def test_the_read_out_check_is_the_frozen_gate_s_criterion():
    text = (ROOT / "scripts" / "control_gate.py").read_text(encoding="utf-8")
    assert "MIN_MASS = 0.90" in text and "MIN_SHARE_PERCENT = 99" in text and "MIN_PROBES = 100" in text
    assert (analyse.MIN_MASS, analyse.MIN_SHARE_PERCENT, analyse.MIN_PROBES) == (0.90, 99, 100)
    rows = pd.DataFrame({"p_candidates": [0.95] * 99 + [0.5]})
    assert analyse.readout(rows) == {"rows": 100, "at_or_above_0.90": 99, "share": 0.99, "smallest": 0.5, "meets_the_gate_criterion": True}
    rows = pd.DataFrame({"p_candidates": [0.95] * 98 + [0.5, None]})  # a probe without a number does not meet it
    assert not analyse.readout(rows)["meets_the_gate_criterion"]
    assert not analyse.readout(pd.DataFrame({"p_candidates": [0.99] * 99}))["meets_the_gate_criterion"]  # fewer than 100 probes


@pytest.fixture(scope="module")
def frozen_as_a_model(tmp_path_factory):
    """The frozen study's stored rows of the main model, laid out as the extension lays out a model of family A."""
    tmp = tmp_path_factory.mktemp("ext")
    runs, results = tmp / "runs", tmp / "results"
    runs.mkdir()
    results.mkdir()
    tag = "medgemma2-e4b-q4km-t4"
    plan = analyse.planned_ids("heldout", "A")
    sources = {"gen": "confirm_heldout_items", "gen0": "confirm_heldout_items", "probes": "confirm_heldout_probes", "controlled": "confirm_controlled", "sweep": "confirm_heldout_sweep", "free": "confirm_heldout_think"}
    for stage, name in sources.items():
        keep = [line for line in (ROOT / "runs" / f"{name}_{MAIN}.jsonl").read_text(encoding="utf-8").splitlines() if json.loads(line)["call_id"] in plan[stage]]
        (runs / f"heldout_{stage}_{tag}.jsonl").write_text("\n".join(keep) + "\n", encoding="utf-8")
    (results / f"gate_{tag}.json").write_text(json.dumps({"verdict": "PASS"}))
    return tag, plan, runs, results


def test_the_analysis_reproduces_the_frozen_study_from_its_own_rows(frozen_as_a_model, stored, monkeypatch):
    tag, plan, runs, results = frozen_as_a_model
    monkeypatch.setattr(analyse, "RUNS", runs)
    monkeypatch.setattr(analyse, "RESULTS", results)
    s, w = analyse.model_summary(common.model(tag), "heldout", analyse.an.topic_table(), plan)
    assert s["status"] == "complete" and all(s["complete"].values()) and s["unplanned_rows"] == {}
    assert s["items"] == {"n": 632, "affected": 202, "units": {"cluster": 101, "review": 156}, "units_ok": True}
    assert {n: s["formats"][n]["correct"] for n in ("v1", "R", "K", "F")} == {"v1": 387, "R": 402, "K": 493, "F": 630}
    for unit in ("cluster", "review"):
        assert np.allclose(s["formats"]["v1"]["bsra"][unit], stored["v1"]["bsra"][unit])
        assert np.allclose(s["formats"]["F"]["bsra"][unit], stored["F"]["bsra"][unit])
        assert np.allclose(s["contrasts"]["F_minus_v1"]["interval_95"][unit], stored["H1"]["difference"][unit])
    # the control's v3m minus v1 is a description, not a test (A1, last bullet)
    assert s["description_not_a_test"]["F_minus_v1"]["lower_end_above_zero_97.5"] and s["contrasts"]["F_minus_v1"]["p_one_sided"] == {"cluster": 0.0, "review": 0.0}
    assert s["formats"]["v1"]["code_on_model_numbers"]["correct"] == 631 and s["formats"]["F"]["code_on_model_numbers"]["correct"] == 630
    assert (s["free_form"]["answers"], s["free_form"]["correct"]) == (60, 56)  # the frozen study's free-form arm
    assert s["free_form"] == {"answers": 60, "planned": 60, "correct": 56, "wrong_decision": 4, "no_decision_line": 0, "cut_at_the_token_limit": 0, "tokens_mean": s["free_form"]["tokens_mean"]}
    assert s["probes_v1_by_position"] == stored["probes_v1_by_position"]
    assert s["pattern"] == stored["pattern"] and s["pattern"]["verdict"] == "no conclusion"
    assert all(r["meets_the_gate_criterion"] for r in s["readout"].values()) and set(s["readout"]) == {"probes", "controlled", "sweep"}
    # "fails in the same way" (A9) reproduces the frozen table by position and the counts of H4
    assert s["same_way"]["v1_correct_by_position"] == {p: [v["v1"], v["n"]] for p, v in stored["by_position"].items()}
    assert s["same_way"]["errors_where_the_reference_is_insufficient"] == {k: stored["H4"][k] for k in ("errors", "to_intervention", "to_comparator")}
    assert s["earlier_version"]["v1"]["correct"] == 363 and s["earlier_version"]["v3m"]["correct"] == 629  # the frozen report's earlier answers correct
    # a run compared with itself: inside the margin by the exact rule at the level of a test, the same decisions throughout
    q3 = analyse.margin_rule(analyse.paired(w, w), "v1")
    assert q3["inside"] and q3["how"].startswith("no item differs") and q3["units_needed"] == 86
    eq = analyse.describe_pair(w, w)
    assert eq["v3m"]["same_decision"] == 1.0 and eq["v1"]["difference_95"]["cluster"] == (0.0, 0.0, 0.0)
    one = analyse.pooled({tag: w}, "ok_F", "ok_v1")
    assert np.allclose(one["cluster"], bsra_diff_ci(w, "ok_F", "ok_v1", cluster="cluster", **analyse.TEST))


def test_the_share_of_resamples_at_or_below_zero_is_counted_on_the_frozen_bootstrap_s_own_resamples(frozen_as_a_model, monkeypatch):
    tag, plan, runs, results = frozen_as_a_model
    monkeypatch.setattr(analyse, "RUNS", runs)
    monkeypatch.setattr(analyse, "RESULTS", results)
    _, w = analyse.model_summary(common.model(tag), "heldout", analyse.an.topic_table(), plan)
    # every value of the statistic that clinrevise.stats.boot computes inside the frozen bsra_diff_ci, kept as it is computed
    seen: list[np.ndarray] = []
    real = stats.boot

    def keep(totals, stat, **kw):
        def recorded(s):
            v = stat(s)
            seen.append(np.asarray(v, dtype=float))
            return v

        return real(totals, recorded, **kw)

    monkeypatch.setattr(stats, "boot", keep)
    for a, b in (("ok_R", "ok_v1"), ("ok_K", "ok_R"), ("ok_F", "ok_K")):
        for unit in UNITS:
            seen.clear()
            low = stats.bsra_diff_ci(w, a, b, cluster=unit, **analyse.TEST)[1]
            assert seen[-1].size == analyse.TEST["n_boot"]  # the first call is the estimate, the last the resamples
            draws = seen[-1][np.isfinite(seen[-1])]
            p = analyse.share_at_or_below_zero(w, a, b, unit)
            assert p == float((draws <= 0).mean()), (a, b, unit)
            assert (p < analyse.ALPHA) == (low > 0), (a, b, unit, p, low)
    # v1r minus v1 lies between the extremes (about a fifth of the resamples at or below zero): a share counted on
    # other draws would not equal the count above
    assert 0.05 < analyse.share_at_or_below_zero(w, "ok_R", "ok_v1", "cluster") < 0.5


def test_an_incomplete_model_enters_nothing(frozen_as_a_model, monkeypatch, tmp_path):
    tag, plan, runs, results = frozen_as_a_model
    short = tmp_path / "runs"
    short.mkdir()
    for f in runs.iterdir():
        lines = f.read_text(encoding="utf-8").splitlines()
        (short / f.name).write_text("\n".join(lines[:-5] if "_gen_" in f.name else lines) + "\n", encoding="utf-8")
    monkeypatch.setattr(analyse, "RUNS", short)
    monkeypatch.setattr(analyse, "RESULTS", results)
    s, w = analyse.model_summary(common.model(tag), "heldout", analyse.an.topic_table(), plan)
    assert s["status"] == "incomplete" and w is None and "formats" not in s
    monkeypatch.setattr(analyse, "RUNS", tmp_path / "nothing")
    s, w = analyse.model_summary(common.model(tag), "heldout", analyse.an.topic_table(), plan)
    assert s["status"] == "not run" and w is None


def test_probes_that_miss_the_gate_s_criterion_give_no_conclusion(frozen_as_a_model, monkeypatch, tmp_path):
    tag, plan, runs, results = frozen_as_a_model
    low = tmp_path / "runs"
    low.mkdir()
    for f in runs.iterdir():
        lines = f.read_text(encoding="utf-8").splitlines()
        if "_probes_" in f.name:  # 38 of the 1,896 default-format probes (2%) with little mass on their candidates
            lines = [json.dumps({**json.loads(x), "p_candidates": 0.5}) if i < 38 else x for i, x in enumerate(lines)]
        (low / f.name).write_text("\n".join(lines) + "\n", encoding="utf-8")
    monkeypatch.setattr(analyse, "RUNS", low)
    monkeypatch.setattr(analyse, "RESULTS", results)
    s, _ = analyse.model_summary(common.model(tag), "heldout", analyse.an.topic_table(), plan)
    assert s["readout"]["probes"]["at_or_above_0.90"] == 1896 - 38 and not s["readout"]["probes"]["meets_the_gate_criterion"]
    assert s["readout"]["controlled"]["meets_the_gate_criterion"] and s["readout"]["probes"]["smallest"] == 0.5
    assert (s["pattern"]["verdict"], s["pattern"]["verdict_by_the_frozen_definitions"], s["pattern"]["read_out_missed_in"]) == ("no conclusion (read-out)", "no conclusion", ["probes"])


def test_a_row_whose_id_is_not_planned_is_counted_and_left_out(frozen_as_a_model, monkeypatch, tmp_path):
    tag, plan, runs, results = frozen_as_a_model
    stray = tmp_path / "runs"
    stray.mkdir()
    dev = next(x for x in (ROOT / "runs" / f"confirm_dev_items_{MAIN}.jsonl").read_text(encoding="utf-8").splitlines() if json.loads(x)["v"] == 1 and json.loads(x)["fmt"] == "v1")
    wrong = lambda x: json.dumps({**json.loads(x), "decision_ok": False, "correct": False}) if json.loads(x)["fmt"] == "v1" else x  # noqa: E731
    for f in runs.iterdir():
        lines = f.read_text(encoding="utf-8").splitlines()
        if "_gen_" in f.name:  # a development answer under an id that is not planned; and no default-format answer correct
            lines = [*(wrong(x) for x in lines), dev]
        (stray / f.name).write_text("\n".join(lines) + "\n", encoding="utf-8")
    monkeypatch.setattr(analyse, "RUNS", stray)
    monkeypatch.setattr(analyse, "RESULTS", results)
    s, w = analyse.model_summary(common.model(tag), "heldout", analyse.an.topic_table(), plan)
    assert s["complete"]["gen"] and s["unplanned_rows"] == {"gen": 1} and s["items"]["n"] == 632 and len(w) == 632
    # tokens per correct decision is not a number when no answer is correct, as in the frozen cost_row
    assert s["formats"]["v1"]["correct"] == 0 and np.isnan(s["formats"]["v1"]["tokens_per_correct_decision"]) and np.isfinite(s["formats"]["F"]["tokens_per_correct_decision"])
    p = analyse.progress(common.model(tag), "heldout", plan, [], {})
    assert p["complete"]["gen"] and p["rows"]["gen"] == [2528, 2528] and p["unplanned_rows"] == {"gen": 1} and p["closed"] == "its registered stages are complete"


# ------------------------------------------------------------------------------------------------ the two sequences


def test_family_a_in_its_fixed_order(frozen_table, frozen_sweep, monkeypatch):
    monkeypatch.setattr(analyse, "TEST", FEW)
    wf = frozen_table
    # the frozen study's answers as arm A and as the control: every step confirmed, Q3 by the exact rule
    fa = analyse.family_a(wf, wf, wf, True, frozen_sweep, "C12")
    assert fa["sequence"] == ["Q1", "Q2", "Q3_v1", "Q3_v3m"] and [fa[k]["status"] for k in fa["sequence"]] == ["confirmed"] * 4
    assert all({"criterion_met", "reached", "licensed"} <= set(fa[k]) for k in fa["sequence"])
    assert fa["Q3_v1"]["A_minus_A0"]["how"].startswith("no item differs") and fa["Q3_v1"]["A_minus_A0"]["units_needed"] == 86
    assert fa["description"]["Q1_without_the_largest_cluster"]["items"] == 632 - 172
    # Q1 fails: Q2 and Q3 are not reached; their numbers are reported, marked "not tested"
    flat = wf.assign(ok_F=wf.ok_v1)
    fa = analyse.family_a(flat, wf, wf, True, frozen_sweep, "C12")
    assert fa["Q1"]["status"] == "not confirmed" and not fa["Q1"]["criterion_met"]
    assert [(fa[k]["reached"], fa[k]["licensed"], fa[k]["status"]) for k in ("Q2", "Q3_v1", "Q3_v3m")] == [(False, False, "not tested")] * 3
    assert fa["Q2"]["criterion_met"] and "H2" in fa["Q2"] and "A_minus_frozen" in fa["Q3_v3m"]
    # Q2 is confirmed only if both H2 and H3 are: H3 fails when "true" is affirmed where the requirement is above the upper limit
    up = (frozen_sweep.field == "b") & (frozen_sweep.required > frozen_sweep.upper)
    swept = frozen_sweep.assign(p=[{**q, "true": 0.9} if u else q for q, u in zip(frozen_sweep.p, up, strict=True)])
    fa = analyse.family_a(wf, wf, wf, True, swept, "C12")
    assert fa["Q2"]["H2"]["met"] and fa["Q2"]["H3"]["tested"] and not fa["Q2"]["H3"]["met"] and not fa["Q2"]["criterion_met"]
    assert (fa["Q1"]["status"], fa["Q2"]["status"]) == ("confirmed", "not confirmed") and [fa[k]["status"] for k in ("Q3_v1", "Q3_v3m")] == ["not tested"] * 2
    # Q3 decided by the interval: the control with its default-format answers turned over in the largest cluster lies
    # outside the margin (the run against the frozen rows is still inside by the exact rule) ...
    c12 = wf.assign(ok_v1=np.where(wf.cluster == "C12", ~wf.ok_v1, wf.ok_v1))
    fa = analyse.family_a(wf, c12, wf, True, frozen_sweep, "C12")
    r = fa["Q3_v1"]["A_minus_A0"]
    assert not r["inside"] and r["how"].startswith("interval of the difference") and fa["Q3_v1"]["A_minus_frozen"]["how"].startswith("no item differs")
    assert fa["Q3_v1"]["status"] == "not confirmed" and (fa["Q3_v3m"]["reached"], fa["Q3_v3m"]["status"]) == (False, "not tested")
    # ... and with three items turned over it lies inside, by the interval and not by the exact rule
    three = wf.copy()
    turned = three.drop_duplicates("cluster").index[:3]
    three.loc[turned, "ok_v1"] = ~three.loc[turned, "ok_v1"]
    fa = analyse.family_a(wf, three, wf, True, frozen_sweep, "C12")
    r = fa["Q3_v1"]["A_minus_A0"]
    assert r["inside"] and r["how"].startswith("interval of the difference") and [fa[k]["status"] for k in fa["sequence"]] == ["confirmed"] * 4
    # fewer units than a margin of 5 points needs at this level (86): not decided, so not inside, and Q3 not confirmed
    sixty = wf[wf.cluster.isin(sorted(wf.cluster.unique())[:60])].reset_index(drop=True)
    fa = analyse.family_a(sixty, sixty, wf, True, frozen_sweep, "C12")
    r = fa["Q3_v1"]["A_minus_frozen"]
    assert fa["Q1"]["status"] == "confirmed" and r["units"]["cluster"] == 60 and r["units_needed"] == 86
    assert not r["inside"] and r["how"].endswith("not decided") and fa["Q3_v1"]["status"] == "not confirmed"
    # the control's requests were not the frozen ones: Q3 is not tested, and the sequence stops there
    fa = analyse.family_a(wf, wf, wf, False, frozen_sweep, "C12")
    assert fa["Q2"]["status"] == "confirmed" and fa["Q3_v1"]["status"] == "not tested: A0's requests were not the frozen ones"
    assert not fa["Q3_v3m"]["reached"] and fa["Q3_v3m"]["status"] == "not tested: A0's requests were not the frozen ones"
    # without gate PASS or a complete sweep Q2 is not tested, and Q3 is not reached
    fa = analyse.family_a(wf, wf, wf, True, "the gate's verdict for x is FAIL", "C12")
    assert fa["Q1"]["status"] == "confirmed" and fa["Q2"]["status"] == "not tested: the gate's verdict for x is FAIL"
    assert [(fa[k]["reached"], fa[k]["status"]) for k in ("Q3_v1", "Q3_v3m")] == [(False, "not tested")] * 2
    # the control incomplete (closed): Q3 is not tested; Q1 and Q2 stand
    fa = analyse.family_a(wf, None, wf, False, frozen_sweep, "C12")
    assert fa["Q2"]["status"] == "confirmed" and fa["Q3_v1"]["status"].startswith("not tested: the answers at the revised version of arm A and of the control")
    assert fa["description"]["pairs"]["A_minus_A0"] == {"not_computed": "the answers of both runs at the revised version are needed"}


def test_family_b_in_its_fixed_order(frozen_table, monkeypatch):
    monkeypatch.setattr(analyse, "TEST", FEW)
    ws = {f"m{i}": frozen_table.copy() for i in range(5)}
    every = list(ws)
    # fewer than three models with their answers: nothing is tested, family B is descriptive
    fb = analyse.family_b(ws, every[:2], every[:2], "C12")
    assert [fb[k]["status"] for k in fb["sequence"]] == ["not tested: fewer than 3 models of family B have their answers at the revised version (2)"] * 4
    assert fb["X2"]["licensed_models"] == [] and not any(fb[k]["licensed"] for k in fb["sequence"])
    # Holm rejects in some models only: X2 is not confirmed, X3 is not reached but its intervals are reported
    some = {**ws, "m3": ws["m3"].assign(ok_F=ws["m3"].ok_v1), "m4": ws["m4"].assign(ok_F=ws["m4"].ok_v1)}
    fb = analyse.family_b(some, every, every, "C12")
    assert fb["X1"]["status"] == "confirmed" and fb["X2"]["m"] == 5 and fb["X2"]["status"] == "not confirmed"
    assert fb["X2"]["holm_rejects"] == {"m0": True, "m1": True, "m2": True, "m3": False, "m4": False} and fb["X2"]["licensed_models"] == ["m0", "m1", "m2"]
    assert [(fb[k]["reached"], fb[k]["status"]) for k in ("X3a", "X3b")] == [(False, "not tested")] * 2
    assert all(analyse.finite(fb[k]["difference"]) for k in ("X3a", "X3b")) and "fallback_wording" not in fb["X3a"]
    # every model rejects: X2 confirmed, X3 reached
    fb = analyse.family_b(ws, every, every, "C12")
    assert [fb[k]["status"] for k in fb["sequence"]] == ["confirmed"] * 4 and fb["X2"]["licensed_models"] == every
    # the pre-results set (gate PASS) has fewer than three models: X1's criterion holds on the test set, its sentence is not licensed
    fb = analyse.family_b(ws, every, every[:2], "C12")
    assert fb["X1"]["criterion_met_on_the_test_set"] and fb["X1"]["status"] == "not confirmed" and not fb["X2"]["reached"]
    # X1 is confirmed only if it holds on both sets: the test set fails (two models with every v3m answer wrong and every
    # default answer right) while the pre-results set of three holds ...
    bad = frozen_table.assign(ok_F=False, ok_v1=True)
    fb = analyse.family_b({**ws, "m3": bad, "m4": bad}, every, every[:3], "C12")
    assert (fb["X1"]["criterion_met_on_the_test_set"], fb["X1"]["criterion_met_on_the_pre_results_set"]) == (False, True)
    assert fb["X1"]["status"] == "not confirmed" and (fb["X2"]["reached"], fb["X2"]["status"]) == (False, "not tested") and fb["X2"]["licensed_models"] == []
    # ... and the reverse: a pre-results set of three flat models (v3m answered as the default) inside a test set that holds
    flat = frozen_table.assign(ok_F=frozen_table.ok_v1)
    fb = analyse.family_b({**ws, "m2": flat, "m3": flat, "m4": flat}, every, every[2:], "C12")
    assert (fb["X1"]["criterion_met_on_the_test_set"], fb["X1"]["criterion_met_on_the_pre_results_set"]) == (True, False)
    assert fb["X1"]["status"] == "not confirmed" and not fb["X2"]["reached"] and fb["X2"]["licensed_models"] == []
    # X3a reached and not confirmed: the frozen study's wording, from the upper end of the same interval
    same = frozen_table.assign(ok_R=frozen_table.ok_F)
    fb = analyse.family_b(dict.fromkeys(every, same), every, every, "C12")
    assert [fb[k]["status"] for k in fb["sequence"]] == ["confirmed", "confirmed", "not confirmed", "not tested"]
    assert fb["X3a"]["fallback_wording"] == "not distinguished from a generic reasoning field"
    lower = frozen_table.assign(ok_R=True, ok_F=frozen_table.ok_F & (np.arange(len(frozen_table)) % 8 != 0))
    fb = analyse.family_b(dict.fromkeys(every, lower), every, every, "C12")
    assert [fb[k]["status"] for k in fb["sequence"]] == ["confirmed", "confirmed", "not confirmed", "not tested"]
    assert fb["X3a"]["fallback_wording"] == "less accurate than a generic reasoning field" and analyse.an.end_below(fb["X3a"]["difference"], 0.0)
    # a p-value that is not a number is never passed over: X2 is not tested and the sequence stops
    real = analyse.share_at_or_below_zero
    monkeypatch.setattr(analyse, "share_at_or_below_zero", lambda w, a, b, u: float("nan") if w is ws["m2"] and u == "review" else real(w, a, b, u))
    fb = analyse.family_b(ws, every, every, "C12")
    assert fb["X1"]["status"] == "confirmed" and fb["X2"]["status"] == "not tested: not computable: the p-value of m2 is not a number"
    assert np.isnan(fb["X2"]["p"]["m2"]) and not fb["X2"]["holm_rejects"]["m2"] and fb["X2"]["licensed_models"] == []
    assert not fb["X3a"]["reached"] and not fb["X3b"]["reached"]


def test_too_few_units_or_an_interval_end_that_is_not_a_number_is_not_tested(frozen_table, frozen_sweep, monkeypatch):
    monkeypatch.setattr(analyse, "TEST", FEW)
    wf = frozen_table
    # 15 clusters: fewer than 20 units hold an item of each role, so no test rests on them (the frozen unit minimum)
    few = wf[wf.cluster.isin(sorted(wf.cluster.unique())[:15])].reset_index(drop=True)
    assert not analyse.an.bsra_units_ok(few)
    why = "not tested: fewer than 20 units hold an item of each role"
    fa = analyse.family_a(few, few, wf, True, frozen_sweep, "C12")
    assert fa["Q1"]["status"] == why and not fa["Q1"]["licensed"] and (fa["Q2"]["reached"], fa["Q2"]["status"]) == (False, "not tested")
    assert fa["Q3_v1"]["status"] == why
    trio = ["m0", "m1", "m2"]
    fb = analyse.family_b(dict.fromkeys(trio, few), trio, trio, "C12")
    assert [fb[k]["status"] for k in fb["sequence"]] == [why] * 4 and fb["X2"]["licensed_models"] == []
    # an end of an interval that is not a number: Q1 is not tested, and the sequence stops there
    nan = "not tested: not computable: an end of an interval is not a number"
    real = analyse.bsra_diff_ci
    monkeypatch.setattr(analyse, "bsra_diff_ci", lambda w, a, b, **kw: (real(w, a, b, **kw)[0], float("nan"), float("nan")) if (a, b) == ("ok_F", "ok_v1") else real(w, a, b, **kw))
    fa = analyse.family_a(wf, wf, wf, True, frozen_sweep, "C12")
    assert fa["Q1"]["status"] == nan and [(fa[k]["reached"], fa[k]["status"]) for k in ("Q2", "Q3_v1", "Q3_v3m")] == [(False, "not tested")] * 3
    monkeypatch.setattr(analyse, "bsra_diff_ci", real)
    # X3a's interval with an end that is not a number: X3a is not tested, and X3b is not reached
    pooled = analyse.pooled
    monkeypatch.setattr(analyse, "pooled", lambda ws, a, b: {u: (0.1, float("nan"), float("nan")) for u in UNITS} if b == "ok_R" else pooled(ws, a, b))
    five = [f"m{i}" for i in range(5)]
    fb = analyse.family_b(dict.fromkeys(five, wf), five, five, "C12")
    assert [fb[k]["status"] for k in fb["sequence"]] == ["confirmed", "confirmed", nan, "not tested"]


def test_what_family_a_s_outcomes_mean_and_the_sentence_for_arm_g():
    def arm(verdict: str, frozen: str | None = None) -> dict:
        return {"pattern": {"verdict": verdict, **({"verdict_by_the_frozen_definitions": frozen} if frozen else {})}}

    def control(verdict: str, lower: dict | float, units_ok: bool = True, frozen: str | None = None) -> dict:
        ends = lower if isinstance(lower, dict) else dict.fromkeys(UNITS, lower)
        return {**arm(verdict, frozen), "items": {"units_ok": units_ok}, "contrasts": {"F_minus_v1": {"interval_97.5": {u: (0.2, ends[u], 0.3) for u in UNITS}}}}

    reading = analyse.family_a_reading
    machine = "the frozen study's findings did not reproduce on this machine; precision is not what differs"
    assert reading("confirmed", arm("same pattern"), control("no conclusion", 0.1))["reading"] == "not an artefact of 4-bit conversion"
    # "applies the rule" with Q1 not confirmed: an artefact of 4-bit conversion only if the control does not show the same thing
    r = reading("not confirmed", arm("applies the rule"), control("no conclusion", 0.1))
    assert (r["reading"], r["inputs"]["A0_conditions_hold"]) == ("an artefact of 4-bit conversion", True)
    assert reading("not confirmed", arm("applies the rule"), control("applies the rule", 0.1))["reading"] == machine
    assert reading("not confirmed", arm("applies the rule"), control("same pattern", 0.0))["reading"] == machine  # the lower end at 97.5% is not above zero
    assert reading("not confirmed", arm("applies the rule"), control("same pattern", {"cluster": 0.01, "review": -0.01}))["reading"] == machine  # under both units
    # the field "verdict" after the read-out check decides, for arm A and for the control alike
    assert reading("not confirmed", arm("applies the rule"), control("no conclusion (read-out)", 0.1, frozen="applies the rule"))["reading"] == "an artefact of 4-bit conversion"
    assert reading("not confirmed", arm("no conclusion (read-out)", frozen="applies the rule"), control("no conclusion", 0.1))["reading"] == "no reading"
    # anything else: no reading; a faithful replication (Q1 confirmed, "no conclusion") carries its sentence
    r = reading("confirmed", arm("no conclusion"), control("no conclusion", 0.1))
    assert (r["reading"], r["sentence"]) == ("no reading", "a faithful replication licenses the sentences of Q1, Q2 and Q3 as they come out, and nothing more")
    for q1, va in (("confirmed", "applies the rule"), ("not confirmed", "same pattern"), ("not confirmed", "no conclusion"), ("confirmed", "no conclusion (read-out)"), ("confirmed", "not run (gate)")):
        r = reading(q1, arm(va), control("no conclusion", 0.1))
        assert (r["reading"], r["sentence"]) == ("no reading", None), (q1, va)
    # read strictly: a Q1 that was not tested is not "not confirmed", and a control whose own difference cannot be
    # computed (no answers, an end that is not a number, too few units) shows nothing
    assert reading("not tested: the answers of arm A at the revised version are not all present", arm("applies the rule"), control("no conclusion", 0.1))["reading"] == "no reading"
    for a0 in ({"pattern": {"verdict": "incomplete"}}, control("no conclusion", float("nan")), control("no conclusion", 0.1, units_ok=False)):
        r = reading("not confirmed", arm("applies the rule"), a0)
        assert r["reading"] == "no reading" and r["inputs"]["A0_conditions_hold"] is None and "cannot be computed" in r["why"]
    # arm G: the 95% interval of the base model's own v3m minus v1, its lower end above zero under both units
    def base(ends: dict | float, units_ok: bool = True) -> dict:
        e = ends if isinstance(ends, dict) else dict.fromkeys(UNITS, ends)
        return {"items": {"units_ok": units_ok}, "contrasts": {"F_minus_v1": {"interval_95": {u: (0.2, e[u], 0.3) for u in UNITS}}}}

    assert analyse.arm_g_sentence(base(0.01))["sentence"] == "the default format's failure and its repair are also present in the base model; nothing found here is specific to medical tuning"
    for g in (base(0.0), base({"cluster": 0.01, "review": -0.01}), base(0.01, units_ok=False), None, {"pattern": {"verdict": "not part of this arm"}}):
        assert analyse.arm_g_sentence(g)["sentence"] == "no claim about tuning"


def test_the_control_s_requests_are_compared_with_the_frozen_keys(frozen_lines, tmp_path, monkeypatch):
    runs = folders(tmp_path) / "runs"
    monkeypatch.setattr(analyse, "RUNS", runs)
    plan = {"gen": set(frozen_lines["gen"])}
    write_model(runs, A0, ["gen"], frozen_lines, shuffle=True)
    assert analyse.keys_against_frozen(A0, "heldout", plan) == {"gen": {"rows": 2528, "unplanned_rows": 0, "with_a_frozen_row": 2528, "key_equal": 2528}}
    lines = (runs / f"heldout_gen_{A0}.jsonl").read_text(encoding="utf-8").splitlines()
    row = json.loads(lines[7])
    row["key"] = "0" * 64  # another request under the same id
    lines[7] = json.dumps(row)
    (runs / f"heldout_gen_{A0}.jsonl").write_text("\n".join(lines) + "\n", encoding="utf-8")
    assert analyse.keys_against_frozen(A0, "heldout", plan) == {"gen": {"rows": 2528, "unplanned_rows": 0, "with_a_frozen_row": 2528, "key_equal": 2527}}
    # a row whose id is not planned counts too (every row of A0 has to carry the frozen key), and is counted apart
    dev = (ROOT / "runs" / f"confirm_dev_items_{MAIN}.jsonl").read_text(encoding="utf-8").splitlines()[0]
    (runs / f"heldout_gen_{A0}.jsonl").write_text("\n".join([*lines, dev]) + "\n", encoding="utf-8")
    assert analyse.keys_against_frozen(A0, "heldout", plan) == {"gen": {"rows": 2529, "unplanned_rows": 1, "with_a_frozen_row": 2528, "key_equal": 2527}}


# ------------------------------------------------------------------------------------------------ the whole analysis


@pytest.fixture(scope="module")
def stand_in(tmp_path_factory, frozen_lines):
    """Stand-in rows for every registered model, made from the frozen study's stored rows: the five models of family B
    with their rows shuffled, one of them with every default-format answer made correct (so that the models differ)
    and a failed gate; arm A, the control A0 and the descriptive arms with the frozen rows as they are; one held-out
    session that listed every model, with its outputs in.
    """
    root = folders(tmp_path_factory.mktemp("stand_in"))
    reg = common.registry()
    for m in reg["models"]:
        t, stages = m["tag"], reg["stages"][m["family"]]
        gate = "FAIL" if t == ALTERED else "PASS"
        rows = [s for s in stages if s in analyse.STAGES and not (gate == "FAIL" and s in analyse.PROBE_STAGES)]
        write_model(root / "runs", t, rows, frozen_lines, shuffle=m["family"] == "B", perfect=t == ALTERED)
        if "gate" in stages:
            (root / "results" / f"gate_{t}.json").write_text(json.dumps({"verdict": gate}))
    session = {"name": "h1", "time": "2026-12-12 00:00:00", "kind": "models", "split": "heldout", "models": [m["tag"] for m in reg["models"]]}
    (root / "sessions" / "log.jsonl").write_text(json.dumps(session) + "\n")
    fetched_session(root, "h1")
    return root


def test_the_whole_analysis_on_stand_in_rows_at_the_registered_levels(stand_in, stored, monkeypatch):
    assert analyse.TEST == {"level": 0.975, "n_boot": 20000} and (analyse.ALPHA, analyse.MARGIN, analyse.MIN_MODELS, analyse.MAX_SESSIONS) == (0.0125, 0.05, 3, 6)
    doc = analyse_in(monkeypatch, stand_in, ["--split", "heldout"])
    b, reg = b_tags(), common.registry()
    fb, fa = doc["families"]["B"], doc["families"]["A"]
    assert all(p["closed"] == "its registered stages are complete" and p["sessions"] == 1 for p in doc["progress"].values())
    assert doc["sessions_whose_outputs_are_not_in"] == [] and doc["progress"][ALTERED]["gate"] == "FAIL"  # every family is computed: the verdicts are shown
    # X1 is the mean of the five models' paired differences: by hand, the frozen interval of the answers averaged over models
    topics = analyse.an.topic_table()
    tabs = {t: analyse.an.item_table(analyse.an.read(stand_in / "runs" / f"heldout_gen_{t}.jsonl"), "v3m", "v3mn", topics).set_index("item") for t in b}
    base = tabs[b[0]]
    aligned = base.assign(mF=np.mean([tabs[t].loc[base.index, "ok_F"].astype(float) for t in b], axis=0),
                          mv1=np.mean([tabs[t].loc[base.index, "ok_v1"].astype(float) for t in b], axis=0)).reset_index()  # fmt: skip
    for u in ("cluster", "review"):
        assert np.allclose(fb["X1"]["difference"][u], bsra_diff_ci(aligned, "mF", "mv1", cluster=u, **analyse.TEST))
    # its estimate is the mean of the five models' own: four are the frozen study's, one has every v1 answer right
    assert fb["X1"]["difference"]["cluster"][0] == pytest.approx((4 * stored["H1"]["difference"]["cluster"][0] + aligned_diff(tabs[ALTERED])) / 5)
    # the sequence of family B: X1 licensed on both sets; Holm rejects in four models of five, so X3 is not tested
    assert fb["X1"]["models"] == b and fb["X1"]["pre_results_set"] == [t for t in b if t != ALTERED] and fb["X1"]["status"] == "confirmed"
    assert fb["X2"]["m"] == 5 and fb["X2"]["holm_rejects"] == {t: t != ALTERED for t in b} and fb["X2"]["status"] == "not confirmed"
    assert fb["X2"]["licensed_models"] == [t for t in b if t != ALTERED]
    assert [(fb[k]["reached"], fb[k]["status"]) for k in ("X3a", "X3b")] == [(False, "not tested")] * 2 and analyse.finite(fb["X3a"]["difference"])
    d = fb["description"]
    assert len(d["X1_leaving_one_model_out"]) == 5 and d["X1_without_the_largest_cluster"]["cluster"] == "C12"
    assert d["X1_without_the_two_models_trained_to_reason"]["left_out"] == ["huatuogpt-o1-7b-q4km", "ii-medical-8b-q4km"]
    # family A: the frozen rows as arm A and as the control: every step confirmed, and Q2 reproduces the frozen H2 and H3
    assert [fa[k]["status"] for k in fa["sequence"]] == ["confirmed"] * 4
    for h, key in (("H2", "p_in"), ("H2", "gate_difference"), ("H3", "p_b")):
        assert fa["Q2"][h]["met"] == stored[h]["met"] and np.allclose(fa["Q2"][h][key]["cluster"], stored[h][key]["cluster"])
    # what the outcomes mean: Q1 confirmed and arm A's verdict "no conclusion", the frozen study's own: no reading, and
    # the sentence on a faithful replication; the control's conditions are computed all the same
    r = fa["reading"]
    assert (r["reading"], r["sentence"]) == ("no reading", analyse.FAITHFUL) and r["inputs"]["A_verdict"] == r["inputs"]["A0_verdict"] == "no conclusion"
    assert r["inputs"]["Q1"] == "confirmed" and r["inputs"]["A0_conditions_hold"] is True
    summary = {t: json.loads((stand_in / "results" / f"summary_heldout_{t}.json").read_text()) for t in (m["tag"] for m in reg["models"])}
    assert all(r["rows"] == r["with_a_frozen_row"] == r["key_equal"] for r in summary[A0]["outcome"]["keys_equal_to_the_frozen_rows"].values())
    assert summary[A0]["outcome"]["keys_equal_to_the_frozen_rows"]["gen"]["key_equal"] == 2528
    # H2 and H3 on the control's sweep, a description beside Q2, in the control's summary (arm A's sweep is Q2 itself)
    assert summary[A0]["outcome"]["sweep_h2_h3"]["H2"]["met"] == stored["H2"]["met"] and "sweep_h2_h3" not in summary[A]["outcome"]
    # the descriptive arms and arm G's sentence (the frozen rows standing in for the base model), per model tables, the read-out and "fails in the same way"
    g = doc["descriptive"]["G"]
    assert doc["descriptive"]["A0R"]["A0R_minus_A0"]["v1"]["same_decision"] == 1.0 and g["G_minus_A"]["v3m"]["difference_95"]["cluster"] == (0.0, 0.0, 0.0)
    assert g["lower_end_above_zero_95"] and g["sentence"] == analyse.IN_THE_BASE_MODEL
    assert doc["same_way_reference"]["v1_correct_by_position"] == {p: [v["v1"], v["n"]] for p, v in stored["by_position"].items()}
    assert summary[A]["outcome"]["same_way"]["the_same_way"] and not summary[ALTERED]["outcome"]["same_way"]["the_same_way"]
    assert summary[ALTERED]["outcome"]["pattern"]["verdict"] == "not run (gate)" and summary[b[0]]["outcome"]["pattern"]["verdict"] == stored["pattern"]["verdict"]
    assert summary[b[0]]["outcome"]["readout"]["controlled"]["meets_the_gate_criterion"] and "F_minus_v1" not in summary[A]["outcome"]["description_not_a_test"]
    assert summary["gemma4-e4b-bf16-t4"]["outcome"]["pattern"]["verdict"] == "not part of this arm"
    # every output is written, and the report holds the numbers of the tests, the readings, the count of each verdict and Q2's level
    names = {p.name for p in (stand_in / "results").iterdir()}
    assert {f"summary_heldout_{m['tag']}.json" for m in reg["models"]} | {"pooled_heldout.json", "report_heldout.md"} <= names
    report = (stand_in / "results" / "report_heldout.md").read_text(encoding="utf-8")
    assert fmt_ci(tuple(fb["X1"]["difference"]["cluster"])) in report and "| X2 | in this 4-bit file of model M" in report and "| Q3_v3m |" in report
    assert "one-sided 0.625% each" in report and analyse.FAITHFUL in report and analyse.IN_THE_BASE_MODEL in report
    assert f"| no conclusion | 4 | {', '.join(t for t in b if t != ALTERED)} |" in report and f"| not run (gate) | 1 | {ALTERED} |" in report


def aligned_diff(tab) -> float:
    """The point estimate of one model's v3m minus v1 (BSRA), from its item table."""
    aff = tab.role == "affected"
    return 0.5 * ((tab.ok_F[aff].astype(float) - tab.ok_v1[aff]).mean() + (tab.ok_F[~aff].astype(float) - tab.ok_v1[~aff]).mean())


def test_a_closed_incomplete_model_leaves_x1_to_the_others_and_no_outcome_is_overwritten(frozen_lines, tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(analyse, "TEST", FEW)
    root, b = folders(tmp_path), b_tags()
    for t in b[:4]:
        write_model(root / "runs", t, ["gen"], frozen_lines, shuffle=True)
        (root / "results" / f"gate_{t}.json").write_text(json.dumps({"verdict": "PASS"}))
    (root / "runs" / f"heldout_gen_{b[4]}.jsonl").write_text("\n".join(list(frozen_lines["gen"].values())[:100]) + "\n", encoding="utf-8")
    log = [{"name": f"h{i}", "kind": "models", "split": "heldout", "models": [b[4]]} for i in range(6)]  # six held-out sessions close it, once their outputs are in
    (root / "sessions" / "log.jsonl").write_text("".join(json.dumps(e) + "\n" for e in log))
    for i in range(5):
        fetched_session(root, f"h{i}")
    # the outputs of the sixth session are not in: it does not count yet, and nothing about any family's outcomes is computed
    doc = analyse_in(monkeypatch, root, ["--split", "heldout"])
    late = "the outputs of session h5"
    assert doc["progress"][b[4]]["sessions"] == 5 and doc["progress"][b[4]]["closed"] is None and doc["sessions_whose_outputs_are_not_in"] == ["h5"]
    assert doc["families"]["B"] == {"status": "open", "waiting": [late, b[4]]} and doc["families"]["A"]["waiting"][0] == late
    assert all(v["waiting"][0] == late for v in doc["descriptive"].values())
    assert "Open, waiting for the outputs of session h5" in (root / "results" / "report_heldout.md").read_text(encoding="utf-8")
    capsys.readouterr()
    analyse_in(monkeypatch, root, ["--split", "heldout", "--status"])
    assert "Held-out sessions logged whose outputs are not in yet: h5." in capsys.readouterr().out
    fetched_session(root, "h5")
    doc = analyse_in(monkeypatch, root, ["--split", "heldout"])
    fb = doc["families"]["B"]
    assert doc["progress"][b[4]]["closed"] == "listed in 6 heldout sessions" and doc["progress"][b[4]]["rows"]["gen"] == [100, 2528]
    assert fb["X1"]["models"] == b[:4] and fb["X2"]["m"] == 4 and [fb[k]["status"] for k in fb["sequence"]] == ["confirmed"] * 4
    s4 = json.loads((root / "results" / f"summary_heldout_{b[4]}.json").read_text())
    assert s4["outcome"]["status"] == "incomplete" and "formats" not in s4["outcome"]
    for t in b[:4]:  # family B is ready, but a model's own outcome is written once, when the model is closed (its probes are owed)
        assert json.loads((root / "results" / f"summary_heldout_{t}.json").read_text())["outcome"] == {"status": "open", "waiting": [t]}
    assert doc["families"]["A"] == {"status": "open", "waiting": [A, A0]}  # nothing of arm A or the control exists
    # the same rows again: the same outcomes, so nothing is refused
    pooled = (root / "results" / "pooled_heldout.json").read_text()
    analyse_in(monkeypatch, root, ["--split", "heldout"])
    assert (root / "results" / "pooled_heldout.json").read_text() == pooled
    # one answer of a model in X1 changed: an outcome already written would change, so nothing is written
    path = root / "runs" / f"heldout_gen_{b[0]}.jsonl"
    lines = path.read_text(encoding="utf-8").splitlines()
    row = json.loads(lines[0])
    row.update(decision_ok=not row["decision_ok"], correct=not row["decision_ok"])
    path.write_text("\n".join([json.dumps(row), *lines[1:]]) + "\n", encoding="utf-8")
    with pytest.raises(SystemExit, match=r"pooled_heldout.json: families/B/"):  # the entries that would change are named, key by key
        analyse_in(monkeypatch, root, ["--split", "heldout"])
    assert (root / "results" / "pooled_heldout.json").read_text() == pooled


def test_an_open_family_writes_no_outcome_and_status_prints_rows_only(frozen_lines, tmp_path, monkeypatch, capsys):
    root, b = folders(tmp_path), b_tags()
    for t in b[:3]:
        write_model(root / "runs", t, ["gen"], frozen_lines)
    for t in b[:2]:
        (root / "results" / f"gate_{t}.json").write_text(json.dumps({"verdict": "PASS"}))
    (root / "sessions" / "closed.json").write_text(json.dumps({b[3]: "not run: the file was not fetched with its hash in two sessions"}))
    doc = analyse_in(monkeypatch, root, ["--split", "heldout"])
    # b[2] has its answers but no gate verdict yet (X1's pre-results set needs it); b[4] has nothing and is not closed
    assert doc["families"]["B"] == {"status": "open", "waiting": [b[2], b[4]]} and doc["progress"][b[3]]["closed"].startswith("named in closed.json")
    assert doc["families"]["A"]["status"] == "open" and all(v["status"] == "open" for v in doc["descriptive"].values())
    # while family B is open not even a gate's verdict is shown, only whether one exists
    assert [doc["progress"][t]["gate"] for t in b] == ["a verdict exists"] * 2 + ["no verdict yet"] * 3
    for t in b:
        assert json.loads((root / "results" / f"summary_heldout_{t}.json").read_text())["outcome"] == {"status": "open", "waiting": [b[2], b[4]]}
    pooled = (root / "results" / "pooled_heldout.json").read_text()
    report = (root / "results" / "report_heldout.md").read_text()
    assert '"X1"' not in pooled and "PASS" not in pooled and "BSRA by cluster" not in report and "PASS" not in report and "Open, waiting for" in report
    capsys.readouterr()
    analyse_in(monkeypatch, root, ["--split", "heldout", "--status"])
    out = capsys.readouterr().out
    assert "| gen | gen0 | free | probes | controlled | sweep | gate | sessions | closed |" in out and "2528 of 2528" in out and "0 of 9834" in out
    assert out.count("a verdict exists") == 2 and out.count("no verdict yet") == 5 and out.count("not part of this arm") == 3
    assert not any(w in out for w in ("PASS", "FAIL", "X1", "BSRA", "pattern", "conclusion", "correct", "confirmed"))


def test_family_a_waits_for_arm_a_s_gate_and_a_changed_request_of_the_control_leaves_q3_untested(frozen_lines, tmp_path, monkeypatch):
    monkeypatch.setattr(analyse, "TEST", FEW)
    root = folders(tmp_path)
    write_model(root / "runs", A, ["gen", "sweep"], frozen_lines)
    write_model(root / "runs", A0, ["gen"], frozen_lines)
    path = root / "runs" / f"heldout_gen_{A0}.jsonl"
    lines = path.read_text(encoding="utf-8").splitlines()
    lines[7] = json.dumps({**json.loads(lines[7]), "key": "0" * 64})  # one request of the control made under another key
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    # a row whose id is not planned in arm A's answers (a development answer): counted apart, never an item
    dev = next(x for x in (ROOT / "runs" / f"confirm_dev_items_{MAIN}.jsonl").read_text(encoding="utf-8").splitlines() if json.loads(x)["v"] == 1 and json.loads(x)["fmt"] == "v1")
    with open(root / "runs" / f"heldout_gen_{A}.jsonl", "a", encoding="utf-8") as fh:
        fh.write(dev + "\n")
    # arm A's answers and sweep are complete but its gate has no verdict yet: family A waits for it
    doc = analyse_in(monkeypatch, root, ["--split", "heldout"])
    p = doc["progress"][A]
    assert doc["families"]["A"] == {"status": "open", "waiting": [A]} and p["gate"] == "no verdict yet"
    assert p["complete"]["gen"] and p["complete"]["sweep"] and p["rows"]["gen"] == [2528, 2528] and p["unplanned_rows"] == {"gen": 1}
    (root / "results" / f"gate_{A}.json").write_text(json.dumps({"verdict": "PASS"}))
    doc = analyse_in(monkeypatch, root, ["--split", "heldout"])
    fa = doc["families"]["A"]
    assert (fa["Q1"]["status"], fa["Q2"]["status"]) == ("confirmed", "confirmed") and doc["progress"][A]["gate"] == "PASS"
    assert fa["Q3_v1"]["status"] == fa["Q3_v3m"]["status"] == "not tested: A0's requests were not the frozen ones"
    assert fa["description"]["Q1_without_the_largest_cluster"]["items"] == 632 - 172  # the development answer is not an item
    # neither arm A nor the control is closed (their probes, free-form and earlier answers are owed): the reading waits
    assert fa["reading"] == {"status": "open", "waiting": [A, A0]}
    report = (root / "results" / "report_heldout.md").read_text(encoding="utf-8")
    assert "2528 of 2528 (+1 not planned)" in report and "open until arm A and the control A0 are closed" in report


def test_an_output_is_written_whole_or_not_at_all(tmp_path, monkeypatch):
    monkeypatch.setattr(analyse, "RESULTS", tmp_path)
    path = tmp_path / "pooled_heldout.json"
    analyse.write({path: analyse.dumps({"families": {"B": {"status": "open", "waiting": ["x"]}}})})
    before = path.read_text(encoding="utf-8")
    # a write that fails half way (a character that cannot be encoded) leaves the earlier file as it was, and no temporary file
    with pytest.raises(UnicodeEncodeError):
        analyse.write({path: '{"families": {"B": {"X1": "\ud800"}}}\n'})
    assert path.read_text(encoding="utf-8") == before and [p.name for p in tmp_path.iterdir()] == ["pooled_heldout.json"]
    # an earlier output that cannot be read is not replaced: the outcomes it holds could not be checked
    path.write_text(before[: len(before) // 2], encoding="utf-8")
    with pytest.raises(SystemExit, match="cannot be read"):
        analyse.write({path: before})
    assert path.read_text(encoding="utf-8") == before[: len(before) // 2]


def test_the_lock_and_the_amendment_that_writes_beside(frozen_lines, tmp_path, monkeypatch):
    root, b = folders(tmp_path), b_tags()
    for t in b[:3]:
        write_model(root / "runs", t, ["gen"], frozen_lines)
    code = {"extension/analyse.py": "1" * 64, "extension/run.py": "2" * 64}
    stored = {"code_sha256": {**code, "extension/analyse.py": "0" * 64}}
    (root / "plan.json").write_text(json.dumps({"sha256": "ab" * 32, "body": stored}))
    # a draft protocol: no analysis on either split (before the freeze no accuracy is computed), no amendment, and no
    # look at the rehearsal's rows through --status
    for argv in (["--split", "dev"], ["--split", "dev", "--status"], ["--split", "heldout"], ["--split", "heldout", "--amended", "fix-1"]):
        with pytest.raises(SystemExit, match="draft"):
            analyse_in(monkeypatch, root, argv, registered=None, code=code)
    # a plan that is not the registered one: refused, unless it is a recorded amendment, which writes beside
    with pytest.raises(SystemExit, match="the protocol names"):
        analyse_in(monkeypatch, root, ["--split", "heldout"], registered="ab" * 32, current="cd" * 32, code=code)
    with pytest.raises(SystemExit, match="letters, digits and hyphens"):
        analyse_in(monkeypatch, root, ["--split", "heldout", "--amended", "../x"], registered="ab" * 32, current="cd" * 32, code=code)
    assert not any((root / "results").iterdir())
    doc = analyse_in(monkeypatch, root, ["--split", "heldout", "--amended", "fix-1"], registered="ab" * 32, current="cd" * 32, code=code)
    written = sorted(p.name for p in (root / "results").iterdir())
    assert written == sorted([f"summary_heldout_{m['tag']}_amended-fix-1.json" for m in common.registry()["models"]] + ["pooled_heldout_amended-fix-1.json", "report_heldout_amended-fix-1.md"])
    a = doc["analysis"]
    assert (a["amended"], a["extension_plan_sha256"], a["registered_extension_plan_sha256"]) == ("fix-1", "cd" * 32, "ab" * 32)
    assert a["differences_from_plan_json"] == [f"code_sha256/extension/analyse.py: {'0' * 64} in extension/plan.json, {'1' * 64} now"]
    # extension/plan.json names the registered hash, but its body does not hash to it: it is not the registered plan
    assert a["plan_json"] == {"sha256": "ab" * 32, "equals_the_registered_hash": True, "sha256_of_its_body": sha(stored), "its_body_hashes_to_its_sha256": False}
    report = (root / "results" / "report_heldout_amended-fix-1.md").read_text()
    assert "AMENDED ANALYSIS, NOT THE REGISTERED ONE (fix-1)" in report and "extension/plan.json is the registered plan: no" in report
    assert f"code_sha256/extension/analyse.py: {'0' * 64} in extension/plan.json" in report
    # a plan.json that is the registered plan, and a plan computed now whose code is the same but whose protocol text and
    # frozen outputs differ: the whole body is compared, not the code files only
    registered = {"code_sha256": code, "protocol_sha256": "p1", "frozen_outputs_sha256": {"runs/x.jsonl": "h1", "results/y.json": "h2"}}
    (root / "plan.json").write_text(json.dumps({"sha256": sha(registered), "body": registered}))
    monkeypatch.setattr(common, "registered_extension_hash", lambda: sha(registered))
    monkeypatch.setattr(common, "extension_plan", lambda: {"sha256": "cd" * 32, "body": {**registered, "protocol_sha256": "p2", "frozen_outputs_sha256": {"runs/x.jsonl": "h3", "results/y.json": "h2"}}})
    rec = analyse.check_lock("heldout", "fix-2")
    assert rec["plan_json"] == {"sha256": sha(registered), "equals_the_registered_hash": True, "sha256_of_its_body": sha(registered), "its_body_hashes_to_its_sha256": True}
    assert rec["differences_from_plan_json"] == ["frozen_outputs_sha256/runs/x.jsonl: h1 in extension/plan.json, h3 now", "protocol_sha256: p1 in extension/plan.json, p2 now"]
    # every entry that differs is listed, key by key, down to each file of the code and of the frozen outputs
    old = {"protocol_sha256": "p1", "frozen_outputs_sha256": {"runs/x.jsonl": "h1", "results/y.json": "h2"}, "code_sha256": code, "registry": {"models": [1]}, "format": "v3m"}
    now = {"protocol_sha256": "p2", "frozen_outputs_sha256": {"runs/x.jsonl": "h1", "results/y.json": "h3"}, "code_sha256": {**code, "extension/solver.py": "4" * 64},
           "registry": {"models": [2]}, "gate": {"n": 1}}  # fmt: skip
    assert analyse.plan_differences(old, now) == ["code_sha256/extension/solver.py: not in extension/plan.json", "format: only in extension/plan.json",
                                                  "frozen_outputs_sha256/results/y.json: h2 in extension/plan.json, h3 now", "gate: not in extension/plan.json",
                                                  "protocol_sha256: p1 in extension/plan.json, p2 now", "registry/models: differs"]  # fmt: skip
