"""The pieces written for readers (summary, abstract, talk, email, section 7) may say only what the analysis licenses.

Each test builds a stand-in analysis summary for one outcome (starting from the rehearsal's real summary, relabelled
as a held-out one and filled in by hand) and checks what the generators write for it. The numbers are invented; the
branches are what is tested. These are the outcomes two reviewers found wrong in the first version of the
generators (ledger, 2026-12-10).
"""

from __future__ import annotations

import copy
import importlib.util
import json
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]


def _load(name: str):
    spec = importlib.util.spec_from_file_location(name, ROOT / "paper" / f"{name}.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


fx = _load("findings")
outreach = _load("outreach")
summary = _load("summary")
section7 = _load("section7")

CONV, BASE = "medgemma2-e4b-udq4kxl", "gemma4-e4b-udq4kxl"


def r(e: float, lo: float, hi: float, lo2: float | None = None, hi2: float | None = None) -> dict:
    return {"cluster": [e, lo, hi], "review": [e, lo - 0.004 if lo2 is None else lo2, hi + 0.004 if hi2 is None else hi2]}


def all_met() -> tuple[dict, dict]:
    """A held-out summary in which every hypothesis holds, and the two other models show the same pattern."""
    S = copy.deepcopy(json.loads((ROOT / "results" / "confirm_dev_summary_medgemma2-e4b-q4km.json").read_text()))
    S["split"] = "heldout"
    S["frozen_analysis"] = {"as_frozen": True, "amended": None, "problems": []}
    S["items"]["n"] = 632
    S["units"] = {"clusters": 101, "reviews": 157}
    S["v1"]["bsra"] = r(0.60, 0.565, 0.635)
    S["F"].update(bsra=r(0.982, 0.968, 0.993), revision=r(0.975, 0.95, 0.995), preservation=r(0.988, 0.975, 0.997))
    S["H1"].update(difference=r(0.382, 0.345, 0.42), met=True, tested=True)
    for step in S["H1_sequence"]:
        step.update(licensed=True, criterion_met=True, reached=True)
    S["generic_contrast"].update(verdict="the chosen format is more accurate than the generic reasoning field", met=True, licensed=True)
    S["control_contrast"].update(met=True, licensed=True)
    S["H2"] = {"tested": True, "met": True, "p_in": r(0.856, 0.80, 0.90), "p_out": r(0.30, 0.21, 0.40), "p_in_lower_limit_not_above_zero": r(0.02, 0.0, 0.05),
               "gate_difference": r(0.836, 0.78, 0.89), "conditions": {"p_in above one half": True, "p_out below one half": True, "p_in minus p_gate above zero": True},
               "how": {"p_in above one half": "lower end 80.00"}, "n": {"in": 500, "out": 400, "gate": 450}, "affirmed": {"in": 428, "out": 120, "gate": 9}}  # fmt: skip
    S["H3"].update(tested=True, met=True)
    S["H4"] = {"tested": True, "met": True, "errors": 45, "to_intervention": 41, "to_comparator": 4, "how": "lower end 78.00 by cluster"}
    S["H5"].update(evaluable=True, tested=True, met=True, above_line=True, not_disturbed=True, bsra_sequential=r(0.975, 0.958, 0.988), minus_fresh=r(-0.007, -0.028, 0.012),
                   line=[0.327, 0.886, 0.606], how={"above_line": "lower end 95.80", "not_disturbed": "lower end -2.80"})  # fmt: skip
    S["controlled_v1"] = {"met": True, "point_series": {"slope_by_order": {"INC": 0.95, "NIC": 0.96, "ICN": 0.95}}, "upper_series": {"slope_by_order": {"INC": 0.0, "NIC": 0.01, "ICN": 0.0}},
                          "mean_distance_from_point_estimate": 0.52, "mean_distance_from_lower_limit": 4.1, "conditions": {"slope on P": True, "slope on U": True, "distance": True, "gate": True}}  # fmt: skip
    S["pattern"] = {"verdict": "same pattern"}
    others = {CONV: {"pattern": {"verdict": "same pattern"}}, BASE: {"pattern": {"verdict": "same pattern"}}}
    return S, others


def pieces(S: dict, others: dict) -> dict[str, str]:
    fd = fx.Findings(S, others, "v3m")
    return {"abstract": outreach.abstract(fd), "talk": outreach.talk(fd, None), "email": outreach.email(fd),
            "summary": summary.lead(fd) + summary.results_block(fd) + summary.failure_block(fd)}  # fmt: skip


def fail_h1(S: dict) -> None:
    S["H1"].update(met=False, difference=r(0.03, -0.012, 0.071))
    S["F"]["bsra"] = r(0.63, 0.59, 0.67)
    for step in S["H1_sequence"]:
        step.update(licensed=False, reached=False)
    S["generic_contrast"].update(verdict="the chosen format is less accurate than the generic reasoning field", met=False, licensed=False)


def test_everything_confirmed_is_stated_once_and_with_both_units():
    S, others = all_met()
    out = pieces(S, others)
    for name in ("abstract", "talk", "email"):
        assert "raised BSRA from 60.0 to 98.2" in out[name], name
        assert "so writing the condition is what helps" in out[name], name
        assert "by evidence cluster" in out[name] and "by source review" in out[name], name
    assert "a significance reflex" in out["abstract"].splitlines()[0]
    assert "Not confirmed" not in out["email"]
    assert "H2 (lower-limit check on real evidence) confirmed" in out["abstract"]
    assert "not specific to the medical tuning" in out["abstract"]


def test_h1_not_met_claims_no_remedy_anywhere():
    S, others = all_met()
    fail_h1(S)
    out = pieces(S, others)
    for name, text in out.items():
        assert "raised BSRA" not in text, name
        assert "one sufficient remedy" not in text, name
    for name in ("abstract", "talk", "email"):
        assert "did not raise BSRA detectably" in out[name], name
        # the ingredient sentence may appear only as an item that was not licensed, never as a claim
        assert "what helps" not in out[name].replace("that writing the condition is what helps: criterion met, not licensed", ""), name
        # the contrast with the generic reasoning field is reported in every piece, not only in the summary
        assert "less accurate than a generic reasoning field" in out[name], name
    assert "criterion met, not licensed (an earlier sentence failed)" in out["summary"]
    assert "less accurate than a generic reasoning field" in out["summary"]
    assert "one change of format that helped it" not in out["talk"]
    assert "criterion met, not licensed (H1 was not confirmed)" in out["email"]


def test_h1_not_met_and_the_generic_field_not_distinguished():
    S, others = all_met()
    fail_h1(S)
    S["generic_contrast"].update(verdict="the chosen format is not distinguished from the generic reasoning field")
    out = pieces(S, others)
    for name in ("abstract", "talk", "email", "summary"):
        assert "not distinguished from a generic reasoning field" in out[name], name
        assert "one sufficient remedy" not in out[name], name


def test_a_failed_wording_arm_restricts_the_finding_to_the_benchmarks_wording():
    S, others = all_met()
    S["controlled_v1b"] = {**S["controlled_v1"]}
    S["controlled_neutral"] = {**S["controlled_v1"], "met": False}
    out = pieces(S, others)
    for name in ("abstract", "talk", "email", "summary"):
        assert "benchmark's wording only" in out[name], name
        assert "manufacturing problem" in out[name], name
    S["controlled_neutral"]["met"] = True
    out = pieces(S, others)
    for name, text in out.items():
        assert "benchmark's wording only" not in text, name
    assert "also held under every other wording tried" in out["summary"]


def test_the_summary_shows_why_h5_failed_and_the_number_it_failed_against():
    S, others = all_met()
    S["H5"].update(met=False, above_line=False, bsra_sequential=r(0.598, 0.55, 0.64), how={"above_line": "lower end 55.00", "not_disturbed": "x"})
    fd = fx.Findings(S, others, "v3m")
    text = summary.results_block(fd)
    assert "because it was not shown to do better than an answer built only from the kind of update and the earlier decision, which scores 60.6" in text
    assert "59.8 (98.75% interval 55.0 to 64.0 by evidence cluster" in text


def test_a_held_out_summary_that_does_not_say_it_is_the_frozen_analysis_is_flagged(tmp_path):
    S, others = all_met()
    del S["frozen_analysis"]
    fd = fx.Findings(S, others, "v3m")
    note = "The summary does not record that the analysis was the frozen one."
    for text in (outreach.abstract(fd), outreach.talk(fd, None), outreach.email(fd), section7.section(S, others, "v3m", "heldout", "synthmain", tmp_path)):
        assert note in text
    assert "frozen-protocol results" not in outreach.email(fd)


def test_an_amended_summary_beside_the_frozen_one_is_never_passed_over(tmp_path):
    S, _ = all_met()
    (tmp_path / "confirm_heldout_summary_x.json").write_text(json.dumps(S))
    A = copy.deepcopy(S)
    A["frozen_analysis"] = {"as_frozen": False, "amended": "2026-12-11", "problems": ["a file changed"]}
    (tmp_path / "confirm_heldout_summary_x_amended.json").write_text(json.dumps(A))
    with pytest.raises(SystemExit, match="an amended analysis exists"):
        fx.load(tmp_path, "heldout", "x", [])
    loaded, _ = fx.load(tmp_path, "heldout", "x", [], amended=True)
    assert loaded["frozen_analysis"]["as_frozen"] is False
    with pytest.raises(SystemExit, match="stale summary"):
        fx.check({"H1": {"met": True}}, "v3m")
    with pytest.raises(SystemExit, match="not for v3m"):
        fx.check({**S, "format": "v2"}, "v3m")


def test_generic_field_not_distinguished_is_reported_and_no_ingredient_is_claimed():
    S, others = all_met()
    S["generic_contrast"].update(verdict="the chosen format is not distinguished from the generic reasoning field", met=False, licensed=False)
    seq = S["H1_sequence"]
    seq[1].update(licensed=False, criterion_met=False)
    seq[2].update(licensed=False, criterion_met=True)
    seq[3].update(licensed=False, criterion_met=True)
    out = pieces(S, others)
    for name in ("abstract", "talk", "email"):
        assert "not distinguished from a reasoning field" in out[name], name
        assert "one sufficient remedy among those tried" in out[name], name
        assert "so writing the condition is what helps" not in out[name], name
        assert "a format that writes each condition" in out[name], name
    assert "criterion met, not licensed" in out["summary"]
    assert "not distinguished from a generic reasoning field" in out["summary"]


def test_less_accurate_than_the_generic_field_is_said():
    S, others = all_met()
    S["generic_contrast"].update(verdict="the chosen format is less accurate than the generic reasoning field", met=False, licensed=False)
    for step in S["H1_sequence"][1:]:
        step.update(licensed=False, criterion_met=False)
    out = pieces(S, others)
    for name in ("abstract", "talk", "email"):
        assert "less accurate than a reasoning field" in out[name], name


def test_h2_failed_while_the_replication_held():
    S, others = all_met()
    S["H2"].update(met=False, conditions={"p_in above one half": True, "p_out below one half": False, "p_in minus p_gate above zero": True})
    out = pieces(S, others)
    assert "a significance reflex" not in out["abstract"].splitlines()[0]
    assert "H2 (lower-limit check on real evidence) not confirmed" in out["abstract"]
    assert "replication on new controlled numbers held" in out["abstract"]
    assert "H2 (the lower-limit check on real evidence): not confirmed" in out["email"]
    assert "the replication" not in out["email"].split("Not confirmed, or not tested:")[1]
    for name, text in out.items():
        assert "conventional reading of a trial" not in text, name
    assert "p_out below one half not met" in out["summary"]


def test_nothing_about_the_failure_confirmed():
    S, others = all_met()
    S["H2"].update(met=False)
    S["H3"].update(met=False)
    S["H4"].update(tested=False, met=False, why="fewer than 30 such errors")
    S["controlled_v1"]["met"] = False
    out = pieces(S, others)
    for name in ("abstract", "email"):
        assert "None of the pre-specified descriptions of how the default format fails was confirmed." in out[name], name
    assert "Where the default format goes wrong" in out["talk"] and "What the model does instead of the rule" not in out["talk"]
    assert "H4 (errors on items with insufficient evidence leaning to the intervention): not tested (fewer than 30 such errors)" in out["email"]


def test_h5_failing_under_source_reviews_alone_shows_the_interval_that_failed():
    S, others = all_met()
    S["H5"].update(met=False, not_disturbed=False, minus_fresh=r(-0.012, -0.042, 0.015, -0.053, 0.017), how={"above_line": "x", "not_disturbed": "lower end -5.30 by review"})
    fd = fx.Findings(S, others, "v3m")
    text = fd.h5()
    assert "98.75% interval -4.2 to 1.5 by evidence cluster, -5.3 to 1.7 by source review" in text
    assert "a loss of 5 points of BSRA could not be excluded" in text and "95%" not in text
    assert "H5 (revision with the history in context): not confirmed" in outreach.email(fd)


def test_h5_not_evaluable():
    S, others = all_met()
    S["H5"] = {"evaluable": False, "met": False, "why": "the sequential stage is incomplete: 41 of 631 calls are missing"}
    out = pieces(S, others)
    assert "H5 (history in context) not evaluable" in out["abstract"]
    assert "not evaluable (the sequential stage is incomplete: 41 of 631 calls are missing)" in out["email"]


@pytest.mark.parametrize("main,conv,base,expected", [
    ("same pattern", "same pattern", "applies the rule", "attributed to the medical tuning"),
    ("no conclusion", "same pattern", "applies the rule", None),
    ("same pattern", "no conclusion", "applies the rule", None),
    ("same pattern", "same pattern", "same pattern", "not specific to the medical tuning"),
    ("same pattern", "not run", "not run", None),
])  # fmt: skip
def test_readings_of_the_other_models_need_the_pattern_in_the_main_model(main, conv, base, expected):
    S, others = all_met()
    S["pattern"] = {"verdict": main}
    others = {CONV: {"pattern": {"verdict": conv}}, BASE: {"pattern": {"verdict": base}}}
    fd = fx.Findings(S, others, "v3m")
    text = fd.others_text() + outreach.abstract(fd)
    if expected:
        assert expected in text
    else:
        assert "attributed to the medical tuning" not in text
    if main != "same pattern":
        assert "not a property of one conversion file" not in text and "not specific to the medical tuning" not in text
        assert "No conclusion is drawn from the other models." in fd.others_text()


def test_a_missing_other_model_is_said_to_be_missing():
    S, others = all_met()
    others[CONV] = None
    others[BASE] = {"complete": True}
    fd = fx.Findings(S, others, "v3m")
    assert fd.other_verdicts() == {CONV: "result missing", BASE: "result missing"}
    assert "result missing" in outreach.abstract(fd) and "result missing" in outreach.talk(fd, None)
    assert fd.other_readings() == []
    text = section7.section(S, others, "v3m", "heldout", "synthmain", ROOT / "tests")
    assert text.count("**result missing**") == 2


def test_an_incomplete_run_is_reported_as_incomplete_and_nothing_else(tmp_path):
    S = {"split": "heldout", "complete": False, "units": {"clusters": 101, "reviews": 157}}
    text = section7.section(S, {CONV: None, BASE: None}, "v3m", "heldout", "synthmain", tmp_path)
    assert "INCOMPLETE" in text and "no hypothesis was evaluated" in text
    assert "H1" not in text


def test_forecast_misses_are_attributed_to_the_right_format(tmp_path):
    S, others = all_met()
    S["by_position"]["B"].update(n=38, v1=38, F=35)  # the format under test below its own forecast; the default inside
    S["by_position"]["A"].update(n=60, v1=10, F=58)
    S["by_position"]["C"].update(n=229, v1=20, F=225)
    text = section7.section(S, others, "v3m", "heldout", "synthmain", tmp_path)
    assert "Below the forecast for format v3m: position B." in text
    assert "there the development account of the default format was wrong" not in text
    S["v1"]["bsra"] = r(0.70, 0.66, 0.74)
    text = section7.section(S, others, "v3m", "heldout", "synthmain", tmp_path)
    assert "OUTSIDE the range of 54 to 68" in text and "in that respect the development account of the default format was wrong" in text
    S["v1"]["bsra"] = r(0.678, 0.64, 0.71)  # above what the table implies (67.5), inside what the protocol decides on (68)
    text = section7.section(S, others, "v3m", "heldout", "synthmain", tmp_path)
    assert "67.8, inside the range of 54 to 68" in text


def test_an_amended_analysis_is_flagged_in_every_piece(tmp_path):
    S, others = all_met()
    S["frozen_analysis"] = {"as_frozen": False, "amended": "2026-12-11", "problems": ["analysis/confirm.py changed"]}
    fd = fx.Findings(S, others, "v3m")
    note = "Amended analysis, not the frozen one (2026-12-11): analysis/confirm.py changed."
    for text in (outreach.abstract(fd), outreach.talk(fd, None), outreach.email(fd), section7.section(S, others, "v3m", "heldout", "synthmain", tmp_path)):
        assert note in text
    assert "The analysis checks that hash before it reads any output." not in outreach.talk(fd, None)


def test_the_summary_describes_h2_by_what_it_licenses():
    S, others = all_met()
    fd = fx.Findings(S, others, "v3m")
    text = summary.results_block(fd) + summary.failure_block(fd)
    assert "not above it" not in text and "only when the interval excludes zero" not in text
    assert "for fewer than half of those above the point estimate (30.0%)" in text
    assert "less often when the interval included zero (2.0%)" in text and "rarely" not in text
    assert "evidence-blind" not in text and "undecidable" not in text


def test_the_rehearsal_is_never_presented_as_a_confirmatory_result():
    S = json.loads((ROOT / "results" / "confirm_dev_summary_medgemma2-e4b-q4km.json").read_text())
    fd = fx.Findings(S, {CONV: None, BASE: None}, "v3m")
    for text in (outreach.abstract(fd), outreach.talk(fd, None), outreach.email(fd)):
        assert "Trial on development topics" in text
        assert "confirmed;" not in text and "a significance reflex" not in text
    assert "held-out patient decisions" not in outreach.email(fd)
    assert "The two other models were not part of the rehearsal." in fd.others_text()


def test_no_piece_claims_affiliation_or_promises_anything():
    S, others = all_met()
    out = pieces(S, others)
    for name in ("abstract", "talk", "email"):
        assert fx.NOT_AFFILIATED in out[name], name
    for name, text in out.items():
        low = text.lower()
        for word in ("in collaboration with google", "endorsed by google deepmind.", "guarantee", "we are affiliated"):
            assert word not in low.replace(fx.NOT_AFFILIATED.lower(), ""), (name, word)


def test_the_real_held_out_analysis_is_written_with_everything_that_did_not_hold():
    """The stored analysis of the confirmatory run: H1 to H5 met, the replication not, no verdict for any model."""
    S = json.loads((ROOT / "results" / "confirm_heldout_summary_medgemma2-e4b-q4km.json").read_text())
    others = {t: json.loads((ROOT / "results" / f"confirm_heldout_summary_{t}.json").read_text()) for t in (CONV, BASE)}
    out = pieces(S, others)
    assert "a significance reflex" not in out["abstract"].splitlines()[0]
    for name in ("abstract", "summary", "talk", "email"):
        assert "no conclusion" in out[name], name
    assert "Probe pattern by verdicts fixed in advance: this model, no conclusion" in out["email"]
    assert "not replicated" in out["email"]
    assert "the mean of two shares of correct decisions" in fx.BSRA and "should stay and do" not in fx.BSRA
    fd = fx.Findings(S, others, "v3m")
    section = section7.section(S, others, "v3m", "heldout", "medgemma2-e4b-q4km", ROOT / "runs")
    assert "632 patients in 101 evidence clusters and 156 source reviews (the split from which they were sampled has 101 and 157)" in section
    assert "Here they fail under every wording, the benchmark's included, so the functional form is stated for none." in section
    assert fd.pattern_line() and fd.pattern_line() in fd.scoreboard()


# ---------------------------------------------------------------------------------------------- Part II
# Every Part II statement is checked against the registered analysis's pooled output; a claim appears only for a
# step whose stored status is "confirmed" (a modified copy of the file in a temporary folder tests the other branch).

POOLED = ROOT / "extension" / "results" / "pooled_heldout.json"
needs_pooled = pytest.mark.skipif(not POOLED.exists(), reason="Part II's pooled output is not there")
# the claim each confirmed step licenses, in the words the pieces use
CLAIM = {"Q1": "Q1 was confirmed (format v3m more accurate than the default by", "Q2": "Q2 and Q3 were confirmed (the frozen study's H2 and H3 hold",
         "X1": "X1 was confirmed (format v3m more accurate than the default by", "X2": "X2 was confirmed", "G": "nothing found here is specific to medical tuning"}  # fmt: skip


def part1() -> fx.Findings:
    S = json.loads((ROOT / "results" / "confirm_heldout_summary_medgemma2-e4b-q4km.json").read_text())
    others = {t: json.loads((ROOT / "results" / f"confirm_heldout_summary_{t}.json").read_text()) for t in (CONV, BASE)}
    return fx.Findings(S, others, "v3m")


def part2_pieces(P: dict) -> dict[str, str]:
    t, fd = fx.Part2(P), part1()
    talk, email = outreach.talk(fd, None, t), outreach.email(fd, t)
    part = next(line for line in email.split("\n") if line.startswith("Part II,"))  # the email's Part II paragraph; the rest is Part I's
    return {"talk": talk[talk.index("## Slide 8. Part II"):talk.index("## Slide 9.")], "email": part, "summary": summary.part2_block(t)}


def numbers(r: dict, level: str) -> list[str]:
    """The estimate and the four interval ends, as the pieces print them."""
    (e, lo, hi), (_, lo2, hi2) = r["cluster"], r["review"]
    return [f"{fx.p(e)} points", f"{level} interval {fx.p(lo)} to {fx.p(hi)} by evidence cluster, {fx.p(lo2)} to {fx.p(hi2)} by source review"]


@needs_pooled
def test_part2_is_read_from_the_pooled_analysis_and_states_what_did_not_hold():
    P = json.loads(POOLED.read_text())
    A, B, G = P["families"]["A"], P["families"]["B"], P["descriptive"]["G"]
    out = part2_pieces(P)
    for name in ("email", "summary"):
        text = out[name]
        for r, level in ((A["Q1"]["difference"], "97.5%"), (B["X1"]["difference"], "97.5%"), (G["v3m_minus_v1_95"], "95%")):
            for x in numbers(r, level):
                assert x in text, (name, x)
        rejected = sum(map(bool, B["X2"]["holm_rejects"].values()))
        assert f"Holm's procedure rejected in {rejected} of the {len(B['X1']['models'])} models" in text, name
        assert f"X2 was {B['X2']['status']}" in text, name
        assert ("X3 was not tested (not reached)" in text) == all(B[k]["status"] == "not tested" and B[k]["reached"] is False for k in ("X3a", "X3b")), name
        # a claim only for a confirmed step, and every step that was not confirmed named as such
        assert (CLAIM["Q1"] in text) == (A["Q1"]["status"] == "confirmed"), name
        assert (CLAIM["Q2"] in text) == all(A[k]["status"] == "confirmed" for k in ("Q2", "Q3_v1", "Q3_v3m")), name
        assert (CLAIM["X1"] in text) == (B["X1"]["status"] == "confirmed"), name
        assert (CLAIM["X2"] in text) == (B["X2"]["status"] == "confirmed"), name
        assert (CLAIM["G"] in text) == (G["lower_end_above_zero_95"] is True), name
        assert "writing the condition is what helps" not in text and "generic reasoning field" not in text, name
        assert "medical models in general" not in text.replace("not medical models in general", ""), name
    for k in A["sequence"] + B["sequence"]:
        fam = A if k in A else B
        word = fam[k]["status"] + (" (not reached)" if fam[k]["status"] == "not tested" and fam[k].get("reached") is False else "")
        assert f"{k.replace('_', ' for ')} {word}" in out["talk"], k  # the table of the talk's Part II slide
        if fam[k]["status"] != "confirmed":
            label = k.replace("_", " for ")
            assert "Not confirmed, or not tested: " in out["talk"] and f"{label} {word}" in out["talk"].split("Not confirmed, or not tested: ")[1], k
            assert f"{label} {word}" in out["summary"] or (k in ("X3a", "X3b") and f"X3a and X3b {word}" in out["summary"]), k
    assert f"rejects in {sum(map(bool, B['X2']['holm_rejects'].values()))} of {len(B['X1']['models'])}" in out["talk"]
    for r, level in ((A["Q1"]["difference"], "97.5%"), (B["X1"]["difference"], "97.5%"), (G["v3m_minus_v1_95"], "95%")):
        (e, lo, hi), (_, lo2, hi2) = r["cluster"], r["review"]
        assert f"{fx.p(e)} points ({level}: {fx.p(lo)} to {fx.p(hi)} by cluster, {fx.p(lo2)} to {fx.p(hi2)} by review)" in out["talk"]
    # the two other descriptive arms are in the talk's notes, as descriptions
    S0 = P["descriptive"]["S"]["S_minus_A0"]["v1"]["difference_95"]
    assert " ".join(numbers(S0, "95%")).replace(" points 95%", " points (95%") in out["talk"]
    assert f"{fx.p(P['descriptive']['A0R']['A0R_minus_A0']['v1']['same_decision'])}% of items in format v1" in out["talk"]
    # Part I and Part II stay apart; the email asks for nothing beyond a line of feedback and claims no affiliation
    email = outreach.email(part1(), fx.Part2(P))
    assert out["summary"].startswith("## Part II") and "Part II" not in outreach.email(part1())
    assert email.index("Part II,") > email.index("In prompts showing one version")  # after Part I's results, in its own paragraph
    assert fx.NOT_AFFILIATED in email and "would help me most" in email
    for word in ("in collaboration with google", "we are affiliated", "funding", "position", "internship"):
        assert word not in email.lower(), word


@needs_pooled
def test_part2_not_confirmed_licenses_no_claim(tmp_path):
    P = json.loads(POOLED.read_text())
    A, B = P["families"]["A"], P["families"]["B"]
    A["Q1"].update(status="not confirmed", licensed=False, criterion_met=False)
    for k in ("Q2", "Q3_v1", "Q3_v3m"):
        A[k].update(status="not tested", reached=False, licensed=False)
    B["X1"].update(status="not confirmed", licensed=False, criterion_met=False)
    B["X2"] = {"sentence": B["X2"]["sentence"], "status": "not tested", "reached": False, "licensed": False}
    P["descriptive"]["G"]["lower_end_above_zero_95"] = False
    path = tmp_path / "pooled_heldout.json"
    path.write_text(json.dumps(P))
    loaded = fx.load_part2("heldout", path)
    out = part2_pieces(loaded)
    for name, text in out.items():
        for claim in CLAIM.values():
            assert claim not in text, (name, claim)
        assert "Q1 not confirmed" in text or "Q1 was not confirmed" in text, name
        assert "X1 not confirmed" in text or "X1 was not confirmed" in text, name
        assert "no claim" in text and "about tuning" in text, name
    assert "Q1 was not confirmed (v3m minus v1 " + numbers(A["Q1"]["difference"], "97.5%")[0] in out["email"]
    assert "Q2 was not tested (not reached)" in out["email"] and "Q3 for v1 was not tested (not reached)" in out["email"]
    assert "X2 was not tested (not reached)" in out["email"]
    # a stored sentence that is not the protocol's is never turned into a claim
    P2 = json.loads(POOLED.read_text())
    P2["families"]["A"]["Q1"]["sentence"] = "at full precision format v3m is better"
    with pytest.raises(SystemExit, match="not the protocol's"):
        fx.Part2(P2).paragraph()
    # a family left open gets no outcome
    P3 = json.loads(POOLED.read_text())
    P3["families"]["A"] = {"status": "open", "waiting": ["arm A"]}
    text = fx.Part2(P3).paragraph()
    assert "Family A (the official weights at full precision) is still open" in text and CLAIM["Q1"] not in text


def test_without_the_pooled_output_every_piece_is_part_one_only(tmp_path):
    assert fx.load_part2("heldout", tmp_path / "absent.json") is None
    assert fx.load_part2("dev") is None
    assert summary.part2_block(None) == ""
    for fd in (part1(), fx.Findings(*all_met(), "v3m")):
        assert outreach.talk(fd, None) == outreach.talk(fd, None, None)
        assert outreach.email(fd) == outreach.email(fd, None)
        assert "Part II" not in outreach.talk(fd, None) + outreach.email(fd)
        assert "## Slide 8. Limits, and what I would ask" in outreach.talk(fd, None)


@needs_pooled
def test_the_summary_holds_both_parts_within_about_900_words(tmp_path):
    import subprocess
    import sys

    run = lambda *a: subprocess.run([sys.executable, str(ROOT / "paper" / "summary.py"), "--split", "heldout", "--fmt", "v3m", "--case", "T138-withdraw_hi", *a],  # noqa: E731
                                    check=True, capture_output=True, text=True)  # fmt: skip
    run("--out", str(tmp_path / "with.md"))
    run("--out", str(tmp_path / "without.md"), "--part2", str(tmp_path / "absent.json"))
    with_, without = (tmp_path / "with.md").read_text(), (tmp_path / "without.md").read_text()
    assert len(with_.split()) <= 920
    assert "## Part II" in with_ and "**Part I.**" in with_
    assert "Part II" not in without and "<!--" not in without and "<!--" not in with_
    assert with_.index("## How the default format fails") < with_.index("## Part II") < with_.index("## What this does not show")
