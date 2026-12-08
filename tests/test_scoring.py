"""The evaluator: collapsing first-token distributions, parsing free-text answers, cache behaviour."""

from __future__ import annotations

import json

from clinrevise.llm import Cache
from clinrevise.runner import Call, letter_of_token, load_results, parse_letter, score_first_token


def test_letter_of_token_variants():
    for tok in ("A", " A", "A.", "**A", "(A)", "A:", "\nA", " A)"):
        assert letter_of_token(tok) == "A", tok
    for tok in ("AB", "Answer", "a", "D", "", "The", "1", "Option"):
        assert letter_of_token(tok) is None, tok


def test_score_first_token_collapses_variants_and_flags_invalid():
    s = score_first_token({"token": "B", "probs": {"B": 0.6, " B": 0.1, "A": 0.2, "C": 0.05, "The": 0.05}})
    assert s["letter"] == "B" and s["valid"] and s["argmax_letter"] == "B"
    assert abs(s["p"]["B"] - 0.7) < 1e-9 and abs(s["p_letters"] - 0.95) < 1e-9
    bad = score_first_token({"token": "The", "probs": {"The": 0.6, "A": 0.3, "B": 0.1}})
    assert bad["letter"] is None and not bad["valid"] and bad["argmax_letter"] == "A"
    empty = score_first_token({"token": "x", "probs": {}})
    assert not empty["valid"] and empty["argmax_letter"] is None


def test_parse_letter():
    assert parse_letter("B") == "B"
    assert parse_letter("**C**") == "C"
    assert parse_letter("A.") == "A"
    assert parse_letter("The answer is B.") == "B"
    assert parse_letter("Answer: C") == "C"
    assert parse_letter("The lower limit 1.2 is below 3.0 and the upper limit is above it, so option C applies.\n\nAnswer: C") == "C"
    assert parse_letter("Option A") == "A"
    assert parse_letter("A patient with a baseline risk of 20% ...") is None or parse_letter("A patient with ...") == "A"
    assert parse_letter("I cannot determine this.") is None
    assert parse_letter("") is None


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
    c = Call(call_id="z", messages=[{"role": "user", "content": "hello"}], ref_letter="A")
    assert c.sort_key() == "hello"
