"""The extension's code (extension/): the solver, the three rules for other tokenizers and templates, the lock, and
the analysis, which has to reproduce the frozen study's stored numbers when it is given the frozen study's own rows."""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "extension"))

import analyse  # noqa: E402
import common  # noqa: E402
import run  # noqa: E402
import solver  # noqa: E402

from clinrevise.runner import Probe  # noqa: E402
from clinrevise.stats import bsra_diff_ci  # noqa: E402

MAIN = "medgemma2-e4b-q4km"
FROZEN = {"gen": "items", "gen0": "items", "probes": "probes", "controlled": None, "sweep": "sweep"}


# ------------------------------------------------------------------------------------------------ the solver


def test_the_rule_as_code():
    assert solver.solve(2.0, 6.3, 1.5)["decision"] == "intervention"
    assert solver.solve(2.0, 6.3, 2.0)["decision"] == "intervention"  # at the requirement counts
    assert solver.solve(2.0, 6.3, 6.3)["decision"] == "insufficient"  # the upper limit has to be below it
    assert solver.solve(2.0, 6.3, 6.4)["decision"] == "comparator"
    assert solver.solve(-3.0, 1.0, 0.5)["decision"] == "insufficient"
    assert solver.solve(5.0, 1.0, 3.0)["decision"] is None  # no interval has its lower limit above its upper


def test_the_solver_reads_the_prompt_and_agrees_with_the_reference_on_every_development_prompt():
    r = solver.check_prompts("dev")
    assert r["prompts"] == 864 and r["agree_with_reference"] == 864


def test_a_prompt_without_exactly_one_patient_and_one_row_is_refused():
    text = "- baseline risk 15%: risk with intervention 6.3% (2.9% to 13.4%); absolute risk reduction 8.7 points (95% CI 1.6 to 12.1)\nPATIENT P1: baseline risk 30%; minimum required benefit 3.5 percentage points."
    with pytest.raises(ValueError):
        solver.parse_prompt(text)  # no row at the patient's baseline risk
    assert solver.parse_prompt(text.replace("risk 30%;", "risk 15%;")) == (1.6, 12.1, 3.5)


def test_code_on_a_models_numbers():
    truth = {"decision": "comparator"}
    row = {"valid": True, "resp": {"lower": -1.3, "upper": 11.9, "required": 12.8, "decision": "insufficient"}, "truth": truth}
    assert solver.on_answer(row) == "comparator"  # the model read the numbers and decided wrongly; code decides rightly
    assert solver.on_answer({"valid": False, "resp": None, "truth": truth}) is None
    assert solver.on_answer({"valid": True, "resp": {"lower": 9.0, "upper": 1.0, "required": 5.0}, "truth": truth}) is None


# ------------------------------------------------------------------------------------------------ the three rules


def fake_tokenizer(vocabulary: list[str]):
    """Greedy longest match over a vocabulary, single characters otherwise: enough to give labels different splits."""
    vocab = sorted(vocabulary, key=len, reverse=True)

    def pieces(_url: str, text: str) -> list[str]:
        out, i = [], 0
        while i < len(text):
            hit = next((v for v in vocab if text.startswith(v, i)), text[i])
            out.append(hit)
            i += len(hit)
        return out

    return pieces


def probes() -> list[Probe]:
    msgs = [{"role": "system", "content": "s"}, {"role": "user", "content": "u"}]
    return [
        Probe("p|a", msgs, '{"lower": 2.0, "upper": 6.3, "required": 3.5, "lower_meets_required":', {"true": " true", "false": " false"}),
        Probe("p|decision", msgs, '{"lower": 2.0, "upper_below_required": false, "decision": "', {"intervention": "intervention", "comparator": "comparator", "insufficient": "ins"}),
    ]


def test_candidates_stay_as_frozen_for_a_tokenizer_that_splits_like_medgemma(monkeypatch):
    monkeypatch.setattr(common, "pieces", fake_tokenizer([" true", " false", "intervention", "comparator", "ins", "ufficient"]))
    ps = probes()
    report = common.apply_candidates("http://x", ps)
    assert ps[0].candidates == {"true": " true", "false": " false"}
    assert ps[1].candidates == {"intervention": "intervention", "comparator": "comparator", "insufficient": "ins"}
    assert report["unusable"] == 0


def test_candidates_follow_another_tokenizer_and_keep_their_labels(monkeypatch):
    monkeypatch.setattr(common, "pieces", fake_tokenizer([" true", " false", "inter", "vention", "compar", "ator", "insuff", "icient"]))
    ps = probes()
    report = common.apply_candidates("http://x", ps)
    assert ps[1].candidates == {"intervention": "inter", "comparator": "compar", "insufficient": "insuff"}
    assert report["unusable"] == 0 and len(report["maps"]) == 2


def test_a_probe_whose_labels_share_a_first_token_keeps_the_frozen_names_and_is_listed(monkeypatch):
    monkeypatch.setattr(common, "pieces", fake_tokenizer([" true", " false", "in", "tervention", "sufficient", "comparator"]))
    ps = probes()
    report = common.apply_candidates("http://x", ps)
    assert ps[1].candidates["insufficient"] == "ins"  # unchanged: the gate will count what this probe then reads
    assert report["unusable"] == 1 and report["unusable_first"] == ["p|decision"]


def test_a_boundary_that_moves_is_not_a_candidate(monkeypatch):
    # the quote at the end of the prefill merges with the label's first letters: there is no token boundary there
    monkeypatch.setattr(common, "pieces", fake_tokenizer([" true", " false", '"in', '"comp', "intervention", "comparator"]))
    ps = probes()
    assert common.apply_candidates("http://x", ps)["unusable"] == 1


def test_the_system_text_goes_in_front_of_the_user_turn():
    msgs = [{"role": "system", "content": "SYSTEM"}, {"role": "user", "content": "USER"}]
    assert common.merge_system(msgs) == [{"role": "user", "content": "SYSTEM\n\nUSER"}]
    assert msgs[1]["content"] == "USER"  # the frozen request is not changed in place


def test_the_system_rule_reads_what_the_server_renders():
    class Server:
        def __init__(self, text):
            self.text = text

        def render(self, _messages):
            return self.text

    system, user = "S" * 40 + "the system text of the study, long enough to look for" + "S" * 40, "U" * 40 + "the user turn with a rule, the evidence and a patient" + "U" * 40
    msgs = [{"role": "system", "content": system}, {"role": "user", "content": user}]
    assert common.system_rule(Server(f"<s>{system}</s><u>{user}</u>"), msgs) == "as_is"
    assert common.system_rule(Server(f"<u>{user}</u>"), msgs) == "merged"  # a template that drops the system turn


def test_the_token_limit_factor():
    calls = [c for c in common.request_sets("dev", "B")["gen"][:4]]
    before = [c.max_tokens for c in calls]
    common.apply_token_limit(calls, 2)
    assert [c.max_tokens for c in calls] == [2 * x for x in before]


# ------------------------------------------------------------------------------------------------ requests and lock


def test_the_requests_are_the_frozen_studys_own():
    sets = common.request_sets("heldout", "A")
    assert {k: len(v) for k, v in sets.items()} == {"probes": 1896, "gen": 2528, "free": 60, "controlled": 4275, "gen0": 1264, "sweep": 9834}
    assert set(common.request_sets("heldout", "B")) == {"probes", "gen", "free", "controlled"}
    assert {c.mode for c in sets["free"]} == {"free"}
    assert {c.fmt for c in sets["gen"]} == {"v1", "v1r", "v3mn", "v3m"} and {c.meta["v"] for c in sets["gen"]} == {1}
    assert len(common.gate_probes()) == 1001


def test_the_gate_is_the_frozen_criterion():
    rows = [{"p_candidates": 0.999}] * 99 + [{"p_candidates": 0.5}]
    assert run.gate_verdict(rows)["verdict"] == "PASS"  # 99 of 100
    assert run.gate_verdict(rows[:98] + [{"p_candidates": 0.5}] * 2)["verdict"] == "FAIL"  # 98 of 100
    assert run.gate_verdict(rows[:50])["verdict"] == "FAIL"  # fewer than 100 probes are not a check
    assert run.gate_verdict([{"p_candidates": None}] * 200)["verdict"] == "FAIL"


def test_the_lock_reads_the_status_line_and_refuses_a_draft(tmp_path, monkeypatch):
    h = "ab" * 32
    draft, frozen = tmp_path / "draft.md", tmp_path / "frozen.md"
    draft.write_text(f"# Extension protocol\n\nStatus: **DRAFT of 2026-12-10.** extension plan sha256 `{h}`\n\nText.\n")
    frozen.write_text(f"# Extension protocol\n\nStatus: **FROZEN** on 2026-12-11; extension plan sha256\n`{h}`. Binding.\n\nText.\n")
    monkeypatch.setattr(common, "PROTOCOL", draft)
    assert common.registered_extension_hash() is None
    with pytest.raises(SystemExit):
        common.require_extension_frozen("a test", h)
    monkeypatch.setattr(common, "PROTOCOL", frozen)
    assert common.registered_extension_hash() == h
    common.require_extension_frozen("a test", h)  # the frozen study is reported, the hash is the one named
    with pytest.raises(SystemExit):
        common.require_extension_frozen("a test", "cd" * 32)  # code, models or requests changed after the freeze


# ------------------------------------------------------------------------------------------------ the analysis


def test_holm():
    assert analyse.holm({"a": 0.0001, "b": 0.004, "c": 0.5}) == {"a": True, "b": True, "c": False}
    assert analyse.holm({"a": 0.005, "b": 0.006}) == {"a": True, "b": True}  # 0.005 <= 0.0125/2 and 0.006 <= 0.0125
    assert analyse.holm({"a": 0.007, "b": 0.0001}) == {"b": True, "a": True}
    assert analyse.holm({"a": 0.02, "b": 0.03, "c": float("nan")}) == {"a": False, "b": False, "c": False}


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


def test_the_analysis_reproduces_the_frozen_study_from_its_own_rows(frozen_as_a_model, monkeypatch):
    tag, plan, runs, results = frozen_as_a_model
    monkeypatch.setattr(analyse, "RUNS", runs)
    monkeypatch.setattr(analyse, "RESULTS", results)
    s, w = analyse.model_summary(common.model(tag), "heldout", analyse.an.topic_table(), plan)
    stored = json.loads((ROOT / "results" / f"confirm_heldout_summary_{MAIN}.json").read_text())
    assert s["status"] == "complete" and all(s["complete"].values())
    assert s["items"] == {"n": 632, "affected": 202, "units": {"cluster": 101, "review": 156}, "units_ok": True}
    assert {n: s["formats"][n]["correct"] for n in ("v1", "R", "K", "F")} == {"v1": 387, "R": 402, "K": 493, "F": 630}
    for unit in ("cluster", "review"):
        assert np.allclose(s["formats"]["v1"]["bsra"][unit], stored["v1"]["bsra"][unit])
        assert np.allclose(s["formats"]["F"]["bsra"][unit], stored["F"]["bsra"][unit])
        assert np.allclose(s["contrasts"]["F_minus_v1"]["interval_95"][unit], stored["H1"]["difference"][unit])
    assert s["contrasts"]["F_minus_v1"]["lower_end_above_zero"] and s["contrasts"]["F_minus_v1"]["p_one_sided"] == {"cluster": 0.0, "review": 0.0}
    assert s["formats"]["v1"]["code_on_model_numbers"]["correct"] == 631 and s["formats"]["F"]["code_on_model_numbers"]["correct"] == 630
    assert (s["free_form"]["answers"], s["free_form"]["correct"]) == (60, 56)  # the frozen study's free-form arm
    assert s["probes_v1_by_position"] == stored["probes_v1_by_position"]
    assert s["pattern"] == stored["pattern"] and s["pattern"]["verdict"] == "no conclusion"
    # a run compared with itself, and the pooled estimate of one model
    eq = analyse.equivalence(w, w)
    assert eq["v1"]["inside_margin"] and eq["F"]["same_decision"] == 1.0 and eq["v1"]["difference"]["cluster"] == (0.0, 0.0, 0.0)
    one = analyse.pooled({tag: w}, "ok_F", "ok_v1")
    assert np.allclose(one["cluster"], bsra_diff_ci(w, "ok_F", "ok_v1", cluster="cluster", **analyse.TEST))


def test_the_share_of_resamples_at_or_below_zero_agrees_with_the_frozen_interval(frozen_as_a_model, monkeypatch):
    tag, plan, runs, results = frozen_as_a_model
    monkeypatch.setattr(analyse, "RUNS", runs)
    monkeypatch.setattr(analyse, "RESULTS", results)
    _, w = analyse.model_summary(common.model(tag), "heldout", analyse.an.topic_table(), plan)
    for a, b in (("ok_R", "ok_v1"), ("ok_K", "ok_R"), ("ok_F", "ok_K")):
        for unit in ("cluster", "review"):
            p = analyse.share_at_or_below_zero(w, a, b, unit)
            low = bsra_diff_ci(w, a, b, cluster=unit, **analyse.TEST)[1]
            assert (p < analyse.ALPHA) == (low > 0), (a, b, unit, p, low)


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


def test_the_registered_files_are_pinned():
    for m in common.registry()["models"]:
        assert re.fullmatch(r"[0-9a-f]{40}", m["revision"]) and (m["sha256"] is None or re.fullmatch(r"[0-9a-f]{64}", m["sha256"])), m["tag"]
    assert [m["tag"] for m in common.registry()["models"] if m["family"] == "B"] == [
        "huatuogpt-o1-7b-q4km", "llama3-med42-8b-q4km", "meditron3-gemma2-9b-q4km", "biomistral-7b-q4km", "ii-medical-8b-q4km"]  # fmt: skip
