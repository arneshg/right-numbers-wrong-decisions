"""The evaluator: field-by-field scoring of structured derivations, tracing of stale readings, cache behaviour."""

from __future__ import annotations

import json

from clinrevise import render
from clinrevise.llm import Cache
from clinrevise.runner import Call, implied_decision, load_results, score_struct

# tables[version][stratum] = [arr_low, arr_high, arr_point]; the patient is in stratum 1
TABLES = [[[0.2, 4.2, 2.4], [4.3, 21.3, 14.7], [5.4, 31.8, 20.3]], [[1.0, 11.9, 8.3], [1.7, 22.8, 15.1], [2.0, 34.7, 21.0]]]
TRUTH_V1 = {"lower": 1.7, "upper": 22.8, "required": 3.7, "lower_meets_required": False, "upper_below_required": False, "decision": "insufficient"}


def _resp(**over) -> str:
    return json.dumps({**TRUTH_V1, **over})


def test_implied_decision():
    assert implied_decision(True, False) == "intervention"
    assert implied_decision(False, True) == "comparator"
    assert implied_decision(False, False) == "insufficient"
    assert implied_decision(True, True) is None


def test_fully_correct_response():
    s = score_struct(_resp(), TRUTH_V1, 1, 1, TABLES)
    assert s["valid"] and s["correct"] and s["knowledge_ok"] and s["read_ok"]
    assert s["a_consistent"] and s["b_consistent"] and s["rule_consistent"] and s["read_source"] == "current"


def test_right_numbers_wrong_comparison_is_located_at_the_comparison():
    """The pattern of ledger run R0d: numbers read correctly, a false comparison, rule applied to it faithfully."""
    s = score_struct(_resp(lower_meets_required=True, decision="intervention"), TRUTH_V1, 1, 1, TABLES)
    assert s["read_ok"] and not s["a_ok"] and s["b_ok"] and not s["decision_ok"]
    assert not s["a_consistent"] and s["b_consistent"] and s["rule_consistent"]
    assert not s["knowledge_ok"] and not s["correct"]


def test_right_knowledge_wrong_decision_is_a_knowledge_to_action_failure():
    s = score_struct(_resp(decision="intervention"), TRUTH_V1, 1, 1, TABLES)
    assert s["knowledge_ok"] and not s["decision_ok"] and not s["rule_consistent"]


def test_stale_and_wrong_row_readings_are_traced():
    stale = score_struct(_resp(lower=4.3, upper=21.3, lower_meets_required=True, decision="intervention"), TRUTH_V1, 1, 1, TABLES)
    assert stale["read_source"] == "stale_v0" and not stale["lower_ok"] and stale["a_consistent"] and stale["rule_consistent"]
    other = score_struct(_resp(lower=2.0, upper=34.7), TRUTH_V1, 1, 1, TABLES)
    assert other["read_source"] == "other_row" and not other["read_ok"]
    old_other = score_struct(_resp(lower=0.2, upper=4.2), TRUTH_V1, 1, 1, TABLES)
    assert old_other["read_source"] == "other_row_v0"
    none = score_struct(_resp(lower=9.9, upper=10.1), TRUTH_V1, 1, 1, TABLES)
    assert none["read_source"] == "none"
    # at version 0 nothing can be stale
    v0 = score_struct(_resp(lower=4.3, upper=21.3), {**TRUTH_V1, "lower": 4.3, "upper": 21.3}, 0, 1, TABLES)
    assert v0["read_source"] == "current"


def test_impossible_predicate_pair_and_invalid_output():
    s = score_struct(_resp(lower_meets_required=True, upper_below_required=True, decision="comparator"), TRUTH_V1, 1, 1, TABLES)
    assert not s["rule_consistent"]
    for bad in ("", "not json", '{"decision": "intervention"}', "[1, 2]"):
        r = score_struct(bad, TRUTH_V1, 1, 1, TABLES)
        assert not r["valid"] and not r["correct"]


def test_schema_and_reference_agree():
    assert list(render.RESPONSE_SCHEMA["properties"]) == list(TRUTH_V1)
    assert set(render.RESPONSE_SCHEMA["properties"]["decision"]["enum"]) == set(render.NAME_DECISION)
    assert json.loads(render.response_text(TRUTH_V1)) == TRUTH_V1


def test_cache_roundtrip_and_torn_line(tmp_path):
    path = tmp_path / "c.jsonl"
    c = Cache(path)
    c.put("k1", {"x": 1})
    c.put("k2", {"x": 2})
    with open(path, "a") as fh:
        fh.write('{"key": "k3", "result": {"x"')  # an interrupted write
    c2 = Cache(path)
    assert len(c2) == 2 and c2.get("k1") == {"x": 1} and c2.get("k3") is None


def test_results_file_resume(tmp_path):
    path = tmp_path / "r.jsonl"
    path.write_text(json.dumps({"call_id": "a", "correct": True}) + "\n" + json.dumps({"call_id": "b", "correct": False}) + "\n{bad")
    r = load_results(path)
    assert set(r) == {"a", "b"}
    c = Call(call_id="z", messages=[{"role": "user", "content": "hello"}], truth=TRUTH_V1)
    assert c.sort_key() == "hello"


def test_formats_roundtrip_and_prefixes():
    """Every format's complete text parses to the reference, and each prefix is a prefix of that text."""
    from clinrevise.formats import CANDIDATES, FORMATS

    for ref in (TRUTH_V1, {**TRUTH_V1, "lower": 4.1, "lower_meets_required": True, "decision": "intervention"},
                {**TRUTH_V1, "lower": -4.8, "upper": 2.5, "upper_below_required": True, "decision": "comparator"}):  # fmt: skip
        for fmt in FORMATS.values():
            text = fmt.text(ref)
            obj = json.loads(text)
            obj.setdefault("lower_meets_required", obj.get("lower_at_or_above_required"))  # v1b names it literally
            assert all(obj[k] == ref[k] for k in ref), (fmt.name, text)
            for point in fmt.points:
                pre = fmt.prefix(ref, point)
                assert text.startswith(pre) and point in CANDIDATES
                nxt = text[len(pre) :]
                assert any(nxt.startswith(tok) for tok in CANDIDATES[point].values()), (fmt.name, point, nxt[:12])
    v2 = json.loads(FORMATS["v2"].text(TRUTH_V1))
    assert v2["lower_vs_required"] == "1.7 < 3.7" and v2["upper_vs_required"] == "22.8 >= 3.7"
    assert FORMATS["v1"].text(TRUTH_V1) == render.response_text(TRUTH_V1)


def test_written_comparisons_are_scored():
    from clinrevise.formats import FORMATS

    good = score_struct(FORMATS["v2"].text(TRUTH_V1), TRUTH_V1, 1, 1, TABLES)
    assert good["correct"] and good["cmp_lower_op_ok"] and good["cmp_upper_op_ok"] and good["cmp_lower_numbers_ok"]
    bad = json.loads(FORMATS["v2"].text(TRUTH_V1))
    bad["lower_vs_required"] = "1.7 >= 3.7"
    s = score_struct(json.dumps(bad), TRUTH_V1, 1, 1, TABLES)
    assert not s["cmp_lower_op_ok"] and s["cmp_lower_numbers_ok"] and s["cmp_upper_op_ok"]
    bad["lower_vs_required"] = "4.3 < 3.7"
    assert not score_struct(json.dumps(bad), TRUTH_V1, 1, 1, TABLES)["cmp_lower_numbers_ok"]


def test_condition_format_is_scored():
    """Format v3: the rule's condition with the numbers filled in, operator fixed, then its boolean."""
    from clinrevise.formats import FORMATS

    for name in ("v3", "v3m"):
        text = FORMATS[name].text(TRUTH_V1)
        obj = json.loads(text)
        assert obj["lower_condition"] == "1.7 >= 3.7" and obj["upper_condition"] == "22.8 < 3.7"
        good = score_struct(text, TRUTH_V1, 1, 1, TABLES)
        assert good["correct"] and good["cond_lower_ok"] and good["cond_upper_ok"] and good["knowledge_ok"]
    obj["upper_condition"] = "34.7 < 3.7"  # the number of another row copied into the condition
    assert not score_struct(json.dumps(obj), TRUTH_V1, 1, 1, TABLES)["cond_upper_ok"]
    assert FORMATS["v3"].grammar == FORMATS["v3m"].grammar and FORMATS["v3"].block != FORMATS["v3m"].block
    assert FORMATS["v3"].block.count("\n") == FORMATS["v3m"].block.count("\n") == 8
