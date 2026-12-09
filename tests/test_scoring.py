"""The evaluator: field-by-field scoring of structured derivations, tracing of stale readings, cache behaviour."""

from __future__ import annotations

import json

from clinrevise import render
from clinrevise.llm import Cache
from clinrevise.runner import Call, implied_decision, load_results, score_free, score_struct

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
        assert {f.name for f in FORMATS.values() if not f.points} == {"v1r"}  # the only format without a reference text
        for fmt in FORMATS.values():
            if not fmt.points:  # v1r holds free text and is used in free generation only
                continue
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


def test_no_coercion_of_malformed_answers():
    """A predicate that is not a boolean, a number written as text or a decision outside the three states is an
    invalid output, never a scored answer."""
    for bad in ({"lower_meets_required": "false"}, {"upper_below_required": None}, {"lower_meets_required": 0},
                {"lower": "1.7"}, {"required": True}, {"decision": "unsure"}, {"decision": "Insufficient"}):  # fmt: skip
        r = score_struct(_resp(**bad), TRUTH_V1, 1, 1, TABLES)
        assert not r["valid"] and not r["correct"], bad


class _StubServer:
    """Answers from a fixed table and computes request keys like the real client, with no network."""

    def __init__(self, answer: str):
        from clinrevise.llm import LlamaServer, ModelIdentity

        self.identity = ModelIdentity("stub", "0" * 64, "stub.gguf", "build", 4096)
        self._real = LlamaServer("http://127.0.0.1:1", self.identity)
        self.answer, self.n = answer, 0

    def chat_key(self, messages, **kw):
        return self._real.chat_key(messages, **kw)

    def chat(self, messages, **kw):
        self.n += 1
        return {"content": self.answer, "reasoning": "", "finish_reason": "stop", "usage": {"prompt_tokens": 10, "completion_tokens": 5},
                "timings": {}, "wall_s": 0.0, "cached": False, "key": self.chat_key(messages, **kw)}  # fmt: skip


def test_resume_reuses_only_the_identical_request(tmp_path):
    import pytest

    from clinrevise.runner import run_calls

    meta = {"v": 1, "stratum": 1, "tables": TABLES}
    msgs = [{"role": "user", "content": "question"}]
    out = tmp_path / "run.jsonl"
    srv = _StubServer(_resp())
    first = run_calls(srv, [Call("id1", msgs, TRUTH_V1, dict(meta))], out, progress=None)
    assert srv.n == 1 and first["id1"]["correct"]
    run_calls(srv, [Call("id1", msgs, TRUTH_V1, dict(meta))], out, progress=None)  # identical request: reused
    assert srv.n == 1
    with pytest.raises(RuntimeError, match="different request"):  # same id, larger token limit
        run_calls(srv, [Call("id1", msgs, TRUTH_V1, dict(meta), max_tokens=999)], out, progress=None)
    with pytest.raises(RuntimeError, match="different request"):  # same id, another prompt
        run_calls(srv, [Call("id1", [{"role": "user", "content": "another question"}], TRUTH_V1, dict(meta))], out, progress=None)
    assert srv.n == 1


def test_append_after_a_torn_line_starts_a_new_line(tmp_path):
    from clinrevise.llm import open_append

    path = tmp_path / "c.jsonl"
    c = Cache(path)
    c.put("k1", {"x": 1})
    with open(path, "a") as fh:
        fh.write('{"key": "k2", "result": {"x"')  # interrupted
    c2 = Cache(path)
    c2.put("k3", {"x": 3})
    c2.put("k4", {"x": 4})
    c3 = Cache(path)
    assert c3.get("k1") == {"x": 1} and c3.get("k3") == {"x": 3} and c3.get("k4") == {"x": 4} and c3.get("k2") is None
    with open_append(path) as fh:
        fh.write("{}\n")
    assert path.read_text().endswith("}\n{}\n")


def test_known_model_cannot_take_another_identity(monkeypatch):
    import pytest

    from clinrevise import llm

    name = "gemma-4-E4B-it-UD-Q4_K_XL.gguf"

    class _Resp:
        def json(self):
            return {"model_path": "/somewhere/" + name, "build_info": "b1", "default_generation_settings": {"n_ctx": 4096}}

    monkeypatch.setattr(llm.requests, "get", lambda *a, **k: _Resp())
    medgemma_sha, medgemma_tag = llm.KNOWN_MODELS["medgemma-2-E4B-it-Q4_K_M.gguf"]
    with pytest.raises(RuntimeError, match="registered"):  # the default arguments of every experiment script
        llm.LlamaServer.connect("http://x", "/m/" + name, medgemma_tag, sha256=medgemma_sha)
    with pytest.raises(RuntimeError, match="registered tag"):
        llm.LlamaServer.connect("http://x", "/m/" + name, medgemma_tag, sha256=llm.KNOWN_MODELS[name][0])
    ok = llm.LlamaServer.connect("http://x", "/m/" + name, llm.KNOWN_MODELS[name][1], sha256=llm.KNOWN_MODELS[name][0])
    assert ok.identity.sha256 == llm.KNOWN_MODELS[name][0]


def test_role_at_each_step_of_a_chain():
    """In a chain the scenario-level role says the decision changes at SOME update; the item of each version must
    carry whether it changes at THAT update."""
    from clinrevise import plans
    from clinrevise.topics import eligible_topics

    topics = eligible_topics()
    chains = plans.all_scenarios(topics, split="dev", kinds=["chain", "reversal"])
    seen = set()
    for _t, sc in chains[:12]:
        for p in sc.patients:
            for v in range(len(sc.versions)):
                m = plans.item_meta(sc, p, v)
                want = None if v == 0 else ("affected" if p.decisions[v] != p.decisions[v - 1] else "unaffected")
                assert m["role_step"] == want
                seen.add((m["role"], m["role_step"]))
    assert ("affected", "unaffected") in seen  # the two labels really do differ somewhere


def test_reserved_material_is_locked_until_the_protocol_is_frozen(tmp_path, monkeypatch):
    import pytest

    from clinrevise import lock
    from clinrevise.runner import Probe, run_calls, run_probes

    proto = tmp_path / "PROTOCOL.md"
    proto.write_text("Status: **DRAFT, not frozen.**\n")
    monkeypatch.setattr(lock, "PROTOCOL", proto)
    srv = _StubServer(_resp())
    held = Call("h1", [{"role": "user", "content": "q"}], TRUTH_V1, {"v": 1, "stratum": 1, "tables": TABLES, "split": "heldout"})
    with pytest.raises(SystemExit, match="locked"):
        run_calls(srv, [held], tmp_path / "a.jsonl", progress=None)
    with pytest.raises(SystemExit, match="locked"):
        run_probes(srv, [Probe("p1", [{"role": "user", "content": "q"}], "", {"true": " true"}, {"design": "d2"})], tmp_path / "b.jsonl", progress=None)
    assert srv.n == 0 and not lock.is_frozen() and lock.frozen_plan_hash() is None
    dev = Call("d1", [{"role": "user", "content": "q"}], TRUTH_V1, {"v": 1, "stratum": 1, "tables": TABLES, "split": "dev"})
    run_calls(srv, [dev], tmp_path / "c.jsonl", progress=None)  # development material is never locked
    assert srv.n == 1
    h = "ab" * 32
    # the words of a frozen status line quoted elsewhere in the document, or a mark without a hash, open nothing
    proto.write_text(f"# Protocol\n\nStatus: **DRAFT.** When frozen the line will read: Status: **FROZEN** on a date; plan sha256 `{h}`.\n\n"
                     f"Section 9 quotes it again:\n\nStatus: **FROZEN** on 2026-12-10; plan sha256 `{h}`.\n")  # fmt: skip
    assert not lock.is_frozen() and lock.frozen_plan_hash() is None
    proto.write_text("Status: **FROZEN** on 2026-12-10.\n")
    assert not lock.is_frozen()
    with pytest.raises(SystemExit, match="locked"):
        run_calls(srv, [held], tmp_path / "a.jsonl", progress=None, plan_hash=h)
    assert srv.n == 1
    # frozen: the status paragraph begins with the mark and names the hash, wherever the paragraph is wrapped
    proto.write_text(f"# Protocol\n\nStatus: **FROZEN** on 2026-12-10; plan sha256\n`{h}`. More words of the same paragraph.\n\nText.\n")
    assert lock.is_frozen() and lock.frozen_plan_hash() == h
    lock.require_frozen("x", h)
    with pytest.raises(SystemExit, match="not the plan named"):
        lock.require_frozen("x", "cd" * 32)
    # reserved material needs the plan hash even after the freeze: no other script may send it
    with pytest.raises(SystemExit, match="experiments/confirm.py only"):
        run_calls(srv, [held], tmp_path / "a.jsonl", progress=None)
    with pytest.raises(SystemExit, match="experiments/confirm.py only"):
        run_probes(srv, [Probe("p1", [{"role": "user", "content": "q"}], "", {"true": " true"}, {"design": "d2"})], tmp_path / "b.jsonl", progress=None)
    with pytest.raises(SystemExit, match="not the plan named"):
        run_calls(srv, [held], tmp_path / "a.jsonl", progress=None, plan_hash="cd" * 32)
    assert srv.n == 1
    run_calls(srv, [held], tmp_path / "a.jsonl", progress=None, plan_hash=h)
    assert srv.n == 2
    # work outside the plan on reserved material waits for the analysis of a complete run
    summary = tmp_path / "summary.json"
    monkeypatch.setattr(lock, "SUMMARY", summary)
    monkeypatch.setattr(lock, "ROOT", tmp_path)
    with pytest.raises(SystemExit, match="waits until"):
        lock.require_reported("a replication")
    summary.write_text('{"complete": false}')
    with pytest.raises(SystemExit, match="waits until"):
        lock.require_reported("a replication")
    summary.write_text('{"complete": true}')
    lock.require_reported("a replication")


def test_results_file_keeps_the_first_row_of_an_id_and_skips_a_torn_line(tmp_path):
    from clinrevise.runner import load_results

    f = tmp_path / "r.jsonl"
    f.write_bytes(b'{"call_id": "a", "x": 1}\n{"call_id": "a", "x": 2}\n{"call_id": "b", "x": {"y": 1}\n{"call_id": "c", "x": "\xe2\x89')
    got = load_results(f)
    assert set(got) == {"a"} and got["a"]["x"] == 1


def test_modes_and_sampler_change_the_request_but_not_the_default():
    from clinrevise.runner import _chat_kwargs

    msgs = [{"role": "user", "content": "q"}]
    base = Call("x", msgs, TRUTH_V1, {})
    assert set(_chat_kwargs(base)) == {"enable_thinking", "max_tokens", "extra"}  # greedy default: no sampler fields
    think = Call("x", msgs, TRUTH_V1, {}, mode="think", max_tokens=2500)
    sampled = Call("x", msgs, TRUTH_V1, {}, mode="think", max_tokens=2500, sampler={"temperature": 1.0, "top_p": 0.95, "top_k": 64, "seed": 1})
    plain = Call("x", msgs, TRUTH_V1, {}, mode="plain", max_tokens=400)
    srv = _StubServer(_resp())
    keys = {srv.chat_key(msgs, **_chat_kwargs(c)) for c in (base, think, sampled, plain)}
    assert len(keys) == 4 and _chat_kwargs(plain) == {"enable_thinking": False, "max_tokens": 400}


def test_free_form_answer_is_scored_on_its_last_decision_line():
    truth = {"decision": "insufficient"}
    ok = score_free("The lower limit 2.0 is below 3.7 and the upper limit 34.7 is not below it.\nDECISION: insufficient", truth)
    assert ok["valid"] and ok["decision"] == "insufficient" and ok["decision_ok"]
    # an earlier mention does not count, the last line does; markdown emphasis and case are tolerated
    late = score_free("DECISION: insufficient\nOn reflection:\n**Decision: **intervention**", truth)
    assert late["valid"] and late["decision"] == "intervention" and not late["decision_ok"]
    # no decision line: invalid, and so wrong
    none = score_free("The evidence favours the intervention.", truth)
    assert not none["valid"] and none["decision"] is None and not none["decision_ok"]
    assert not score_free("", truth)["valid"]
    # a decision named in running text is not a decision line; an echo of the three options is not one either
    assert not score_free("I think DECISION: insufficient is right.", truth)["valid"]
    echo = score_free('End with "DECISION: intervention", "DECISION: comparator" or "DECISION: insufficient".\nDECISION: comparator', truth)
    assert echo["decision"] == "comparator"
    assert not score_free('DECISION: intervention, DECISION: comparator or DECISION: insufficient', truth)["valid"]
    # words after the decision are ignored
    assert score_free("DECISION: insufficient evidence (the interval includes the requirement).", truth)["decision_ok"]


def test_reasoning_field_first_format_is_the_default_object_with_one_field_in_front():
    from clinrevise.formats import FORMATS

    f = FORMATS["v1r"]
    assert f.block.count("reasoning:") == 1 and f.block.index("reasoning:") < f.block.index("lower:")
    assert f.block.replace("reasoning: one or two sentences that apply the rule to this patient's numbers\n", "") == render.FORMAT_BLOCK
    assert '\\"reasoning\\": \\""' in f.grammar and "{1,400}" in f.grammar and f.points == ()
    answer = json.dumps({"reasoning": "The lower limit 2.0 is below 3.7.", **json.loads(_resp())})
    scored = score_struct(answer, TRUTH_V1, 1, 1, TABLES)
    assert scored["valid"] and scored["decision_ok"] == score_struct(_resp(), TRUTH_V1, 1, 1, TABLES)["decision_ok"]


def test_the_status_paragraph_is_read_strictly(tmp_path, monkeypatch):
    from clinrevise import lock

    proto = tmp_path / "PROTOCOL.md"
    monkeypatch.setattr(lock, "PROTOCOL", proto)
    h = "0123456789abcdef" * 4
    closed = [
        f"Status: **FROZEN** on 2026-12-10; plan sha256 `{h[:-1]}`.\n",  # 63 digits
        f"Status: **FROZEN** on 2026-12-10; plan sha256 `{h}0`.\n",  # 65 digits
        f"Status: **FROZEN** on 2026-12-10; plan sha256 `{h.upper()}`.\n",  # not the form the plan prints
        f"Status: **FROZEN** on 2026-12-10; plan sha256 {h}.\n",  # no backticks
        f"Status: **DRAFT.** Not yet **FROZEN**; plan sha256 `{h}`.\n",  # the mark is not at the start
        f"Status: **DRAFT.**\n\nStatus: **FROZEN** on 2026-12-10; plan sha256 `{h}`.\n",  # only the first status paragraph counts
        f"Status: **FROZEN** on 2026-12-10.\n\nThe plan sha256 `{h}` is named in another paragraph.\n",
        f" Status: **FROZEN** on 2026-12-10; plan sha256 `{h}`.\n",  # not at the start of a line
        f"﻿Status: **FROZEN** on 2026-12-10; plan sha256 `{h}`.\n",  # a byte-order mark in front
        "",
    ]
    for text in closed:
        proto.write_text(text, encoding="utf-8")
        assert not lock.is_frozen() and lock.frozen_plan_hash() is None, text
    opened = [
        f"# Title\n\nStatus: **FROZEN** on 2026-12-10; plan sha256 `{h}`.\n",
        f"Status: **FROZEN** on 2026-12-10; plan\nsha256\n`{h}`. More text\nof the paragraph.\n\nNext.\n",
        f"Status: **FROZEN** on 2026-12-10; plan sha256 `{h}`.\r\n\r\nNext paragraph.\r\n",  # other line endings
    ]
    for text in opened:
        proto.write_bytes(text.encode("utf-8"))
        assert lock.is_frozen() and lock.frozen_plan_hash() == h, text
    # two hashes in the paragraph: the first is the one read, so a second cannot be slipped in behind it
    proto.write_text(f"Status: **FROZEN** on 2026-12-10; plan sha256 `{h}`; formerly plan sha256 `{'f' * 64}`.\n")
    assert lock.frozen_plan_hash() == h
