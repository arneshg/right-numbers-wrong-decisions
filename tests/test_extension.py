"""The extension's code (extension/): the solver, the rules for other tokenizers and templates, the requests, the plan,
the lock, the registry and the run command. The analysis has its own file (tests/test_extension_analysis.py)."""

from __future__ import annotations

import copy
import hashlib
import importlib.util
import json
import math
import re
import signal
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest
import requests

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "extension"))

import common  # noqa: E402
import run  # noqa: E402
import solver  # noqa: E402

from clinrevise import lock  # noqa: E402
from clinrevise.llm import LlamaServer, ModelIdentity  # noqa: E402
from clinrevise.render import SYSTEM_PROMPT  # noqa: E402
from clinrevise.runner import Probe  # noqa: E402

B_TAGS = ["huatuogpt-o1-7b-q4km", "llama3-med42-8b-q4km", "meditron3-gemma2-9b-q4km", "biomistral-7b-q4km", "ii-medical-8b-q4km"]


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


# ------------------------------------------------------------------------------------------------ rule C1 and the tokenizer


def fake_tokenizer(vocabulary: list[str]):
    """Greedy longest match over a vocabulary, single characters otherwise: enough to give labels different splits.
    Tokenized as /completion tokenizes a prompt (``special``), a text begins with the beginning-of-sequence token.
    """
    vocab = sorted(vocabulary, key=len, reverse=True)

    def pieces(_url: str, text: str, special: bool = False) -> list[str]:
        out, i = (["<bos>"] if special else []), 0
        while i < len(text):
            hit = next((v for v in vocab if text.startswith(v, i)), text[i])
            out.append(hit)
            i += len(hit)
        return out

    return pieces


AS_MEDGEMMA = [" true", " false", "intervention", "comparator", "ins", "ufficient", "<bos>"]


def probes() -> list[Probe]:
    msgs = [{"role": "system", "content": "s"}, {"role": "user", "content": "u"}]
    return [
        Probe("p|a", msgs, '{"lower": 2.0, "upper": 6.3, "required": 3.5, "lower_meets_required":', {"true": " true", "false": " false"}),
        Probe("p|decision", msgs, '{"lower": 2.0, "upper_below_required": false, "decision": "', {"intervention": "intervention", "comparator": "comparator", "insufficient": "ins"}),
    ]


def test_candidates_stay_as_frozen_for_a_tokenizer_that_splits_like_medgemma(monkeypatch):
    monkeypatch.setattr(common, "pieces", fake_tokenizer(AS_MEDGEMMA))
    ps = probes()
    report = common.apply_candidates("http://x", ps)
    assert ps[0].candidates == {"true": " true", "false": " false"}
    assert ps[1].candidates == {"intervention": "intervention", "comparator": "comparator", "insufficient": "ins"}
    assert report["unusable"] == 0 and report["changed"] == 0


def test_candidates_follow_another_tokenizer_and_keep_their_labels(monkeypatch):
    monkeypatch.setattr(common, "pieces", fake_tokenizer([" true", " false", "inter", "vention", "compar", "ator", "insuff", "icient"]))
    ps = probes()
    report = common.apply_candidates("http://x", ps)
    assert ps[1].candidates == {"intervention": "inter", "comparator": "compar", "insufficient": "insuff"}
    assert report["unusable"] == 0 and len(report["maps"]) == 2 and report["changed"] == 1


def test_a_probe_whose_labels_share_a_first_token_keeps_the_frozen_names_and_is_listed(monkeypatch):
    monkeypatch.setattr(common, "pieces", fake_tokenizer([" true", " false", "in", "tervention", "sufficient", "comparator"]))
    ps = probes()
    report = common.apply_candidates("http://x", ps)
    assert ps[1].candidates["insufficient"] == "ins"  # unchanged: the gate will count what this probe then reads
    assert report["unusable"] == 1 and report["unusable_ids"] == ["p|decision"]


def test_a_boundary_that_moves_is_not_a_candidate(monkeypatch):
    # the quote at the end of the prefill merges with the label's first letters: there is no token boundary there
    monkeypatch.setattr(common, "pieces", fake_tokenizer([" true", " false", '"in', '"comp', "intervention", "comparator"]))
    ps = probes()
    assert common.apply_candidates("http://x", ps)["unusable"] == 1


def test_pieces_come_from_the_servers_tokenize_and_byte_pieces_are_decoded(monkeypatch):
    sent = []

    class Answer:
        def raise_for_status(self):
            pass

        def json(self):
            return {"tokens": [{"id": 9, "piece": " true"}, {"id": 7, "piece": list("é".encode())}, {"id": 8, "piece": [0xE2, 0x80]}]}

    def post(url, json, timeout):
        sent.append((url, json))
        return Answer()

    monkeypatch.setattr(common.requests, "post", post)
    assert common.pieces("http://127.0.0.1:8089/", '"a":') == [" true", "é", "�"]  # an incomplete character stays visible
    common.pieces("http://127.0.0.1:8089", "<bos>x", special=True)
    assert sent == [("http://127.0.0.1:8089/tokenize", {"content": '"a":', "add_special": False, "parse_special": False, "with_pieces": True}),
                    ("http://127.0.0.1:8089/tokenize", {"content": "<bos>x", "add_special": True, "parse_special": True, "with_pieces": True})]  # fmt: skip


def test_the_tokenizer_checks_count_beginning_of_sequence_tokens_and_show_the_prefill_boundary(monkeypatch):
    monkeypatch.setattr(common, "pieces", fake_tokenizer(["<bos>", "[/INST]", '{"lower"', ':', "]{"]))
    one = common.token_checks("http://x", "[INST] hello [/INST]", '{"lower":', "<bos>")
    assert one["bos_count"] == 1 and one["boundary_kept"] and one["around_the_boundary"][-3:-1] == ["[/INST]", '{"lower"']
    assert one["prefill_alone"] == ['{"lower"', ":"]
    assert common.token_checks("http://x", "<bos>[INST] hello [/INST]", '{"lower":', "<bos>")["bos_count"] == 2  # the template wrote one too
    assert common.token_checks("http://x", "[INST] hello [/INST]", '{"lower":', None)["bos_count"] is None  # the server names none
    # a generation prompt whose last character joins the prefill's first one: the end of the prompt is not a token boundary
    assert not common.token_checks("http://x", "[INST] hello ]", "{", "<bos>")["boundary_kept"]


# ------------------------------------------------------------------------------------------------ rule S1

SYSTEM = "S" * 40 + "the system text of the study, long enough to look for" + "S" * 40
USER = "U" * 40 + "the user turn with a rule, the evidence and a patient" + "U" * 40
MESSAGES = [{"role": "system", "content": SYSTEM}, {"role": "user", "content": USER}]


class Templated:
    """A server whose template is a function: it renders a conversation or raises the server's error."""

    def __init__(self, template):
        self.template = template

    def render(self, messages, enable_thinking=False):
        return self.template(messages)


def tagged(messages: list[dict]) -> str:
    return "".join(f"<{m['role']}>{m['content']}</{m['role']}>" for m in messages) + "<model>"


def http_error(status: int, body: str) -> requests.HTTPError:
    r = requests.Response()
    r.status_code, r._content, r.encoding = status, body.encode(), "utf-8"
    return requests.HTTPError(f"{status} Server Error", response=r)


def refusing(body: str):
    """A template that raises the given error for a conversation with a system turn, and renders one without it."""

    def template(messages):
        if any(m["role"] == "system" for m in messages):
            raise http_error(500, body)
        return tagged(messages)

    return template


def test_the_system_text_goes_in_front_of_the_user_turn():
    msgs = [{"role": "system", "content": "SYSTEM"}, {"role": "user", "content": "USER"}]
    assert common.merge_system(msgs) == [{"role": "user", "content": "SYSTEM\n\nUSER"}]
    assert msgs[1]["content"] == "USER"  # the frozen request is not changed in place


def test_rule_s1_sends_the_messages_as_they_are_when_both_texts_are_rendered_once():
    s1 = common.system_rule(Templated(tagged), MESSAGES)
    assert s1["outcome"] == "as_is" and s1["rendered"] == tagged(MESSAGES) and s1["counts"] == {"system": 1, "user": 1}


def test_rule_s1_merges_when_the_template_drops_the_system_text_or_the_servers_error_names_the_template_or_the_role():
    dropped = common.system_rule(Templated(lambda ms: tagged([m for m in ms if m["role"] != "system"])), MESSAGES)
    assert dropped["outcome"] == "merged" and dropped["reason"] == "the system text is not rendered"
    assert dropped["rendered"] == tagged(common.merge_system(MESSAGES))  # rendered again after merging, both texts once
    for body in ('{"error": {"code": 500, "message": "Only user and assistant roles are supported!"}}',
                 '{"error": {"code": 500, "message": "System role not supported"}}',
                 '{"error": {"code": 500, "message": "Failed to apply the chat template"}}'):  # fmt: skip
        s1 = common.system_rule(Templated(refusing(body)), MESSAGES)
        assert s1["outcome"] == "merged" and body[:40] in s1["reason"] and s1["rendered"] == tagged(common.merge_system(MESSAGES))


def test_rule_s1_stops_on_any_other_error_and_on_any_other_count():
    with pytest.raises(SystemExit, match="names neither the template nor the role"):  # an error that is not about the template
        common.system_rule(Templated(refusing('{"error": {"code": 503, "message": "Loading model"}}')), MESSAGES)
    with pytest.raises(SystemExit, match="system text 2 times"):  # a template that renders the system text twice
        common.system_rule(Templated(lambda ms: tagged(ms) + tagged(ms[:1])), MESSAGES)
    with pytest.raises(SystemExit, match="user text 2 times"):
        common.system_rule(Templated(lambda ms: tagged(ms) + tagged(ms[1:])), MESSAGES)

    def always_refusing(messages):
        raise http_error(500, '{"error": {"message": "chat template error"}}')

    with pytest.raises(requests.HTTPError):  # merged, and the merged prompt is refused as well
        common.system_rule(Templated(always_refusing), MESSAGES)
    with pytest.raises(SystemExit, match="after merging"):  # merged, and the merged prompt still lacks the system text
        common.system_rule(Templated(lambda ms: f"<user>{USER}</user>"), MESSAGES)


# ------------------------------------------------------------------------------------------------ rules T1 and N1


@pytest.fixture(scope="module")
def dev_a():
    """The requests of arm A on the development split (a rehearsal)."""
    return common.request_sets("dev", "A")


def test_the_token_limit_factor_and_the_limit_of_the_free_form_stage(dev_a):
    calls = copy.deepcopy(dev_a["gen"][:4])
    before = [c.max_tokens for c in calls]
    common.apply_token_limit(calls, 2)
    assert [c.max_tokens for c in calls] == [2 * x for x in before]
    free = copy.deepcopy(dev_a["free"][:3])
    assert {c.max_tokens for c in free} == {500}  # the frozen limit of a free-form answer
    common.apply_token_limit(free, 2, 2400)
    assert {c.max_tokens for c in free} == {2400}  # a registered limit replaces it, and is not multiplied
    assert [m.get("free_token_limit") for m in common.registry()["models"] if m["family"] == "B"] == [2400] * 5


def test_rule_n1_refuses_sampler_defaults_that_could_move_a_greedy_choice():
    neutral = dict(common.NEUTRAL_SAMPLER)
    common.require_neutral_sampler({"default_sampler": {**neutral, "temperature": 1.0, "top_k": 64, "min_p": 0.05}})  # values the rule leaves alone
    frozen_run = json.loads((ROOT / "runs" / "confirm_heldout_runinfo_medgemma2-e4b-q4km.jsonl").read_text(encoding="utf-8").splitlines()[0])
    common.require_neutral_sampler(frozen_run["server"])  # what the frozen study's server reported
    for k in neutral:
        with pytest.raises(SystemExit, match=k):
            common.require_neutral_sampler({"default_sampler": {**neutral, k: neutral[k] + 0.05}})
    with pytest.raises(SystemExit, match="repeat_penalty"):
        common.require_neutral_sampler({"error": "the server did not answer /props"})  # not reported is not neutral


# ------------------------------------------------------------------------------------------------ requests


@pytest.fixture(scope="module")
def heldout():
    """The extension's held-out requests of arm A, and the frozen study's own lists, rebuilt by its own functions, of
    which the extension's probes, controlled set and free-form answers are parts.
    """
    cf = common.cf
    items = cf.sample_items(common.eligible_topics(), "heldout")
    frozen = {"probes": cf.all_probes(items, common.FMT), "controlled": cf.controlled_probes(), "free": cf.think_calls(items)}
    return common.request_sets("heldout", "A"), frozen


def ident(x) -> str:
    return x.probe_id if isinstance(x, Probe) else x.call_id


def test_the_requests_are_the_frozen_studys_own(heldout):
    sets, frozen = heldout
    cf = common.cf
    stored = json.loads((ROOT / "benchmark" / "confirm_plan_heldout.json").read_text(encoding="utf-8"))["body"]["stages"]
    assert {k: len(v) for k, v in sets.items()} == {"probes": 1896, "gen": 2528, "free": 60, "controlled": 4275, "gen0": 1264, "sweep": 9834}
    # free generation at both versions is the frozen items stage, and the sweep is the frozen sweep: the stored digests
    assert cf.digest((c.call_id, cf.call_body(c)) for c in sets["gen"] + sets["gen0"]) == stored["items"]["requests"]
    assert cf.digest((p.probe_id, cf.probe_body(p)) for p in sets["sweep"]) == stored["sweep"]["requests"]
    # the other three are parts of frozen lists that give the stored digests: their ids, with the same requests
    for stage, frozen_stage, body in (("probes", "probes", cf.probe_body), ("controlled", "controlled", cf.probe_body), ("free", "think", cf.call_body)):
        assert cf.digest((ident(x), body(x)) for x in frozen[stage]) == stored[frozen_stage]["requests"], stage
        bodies = {ident(x): body(x) for x in frozen[stage]}
        assert all(bodies.get(ident(x)) == body(x) for x in sets[stage]), stage
    assert {c.fmt for c in sets["gen"]} == {"v1", "v1r", "v3mn", "v3m"} and {c.meta["v"] for c in sets["gen"]} == {1}
    assert {c.mode for c in sets["free"]} == {"free"}
    # the probes are the default format's (v3m and v3mn have the same three points, so the frozen list alone does not
    # tell them apart); the controlled set is the second set in the benchmark's wording and the full display, which is
    # what experiments/confirm.py gives the frozen study's other models (controlled_probes(True))
    assert {p.meta["fmt"] for p in sets["probes"]} == {"v1"}
    second = cf.r6.build(["full"], "d2")
    assert {p.probe_id for p in sets["controlled"]} == {p.probe_id for p in second} and len(second) == 4275
    assert {(p.meta["design"], p.meta["display"]) for p in sets["controlled"]} == {("d2", "full")}
    assert len(common.gate_probes()) == 1001


def test_a_rehearsal_reaches_every_stage_of_arms_a_and_a0(dev_a):
    assert {k: len(v) for k, v in dev_a.items()} == {"gen": 576, "gen0": 288, "free": 56, "probes": 432, "controlled": 713, "sweep": 2370}
    assert {c.meta["v"] for c in dev_a["gen0"]} == {0}
    assert not any(lock.reserved(x.meta) for xs in dev_a.values() for x in xs)  # development material only


def test_a_model_has_the_requests_of_the_stages_registered_for_its_family(monkeypatch):
    monkeypatch.setattr(common, "stage_sets", lambda split, stages: list(stages))
    for family, stages in common.registry()["stages"].items():
        assert common.request_sets("dev", family) == stages


# ------------------------------------------------------------------------------------------------ the gate, the registry


def test_the_gate_is_the_frozen_criterion():
    spec = importlib.util.spec_from_file_location("control_gate_for_test", ROOT / "scripts" / "control_gate.py")
    gate = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(gate)
    assert (run.MIN_MASS, run.MIN_SHARE_PERCENT, run.MIN_PROBES) == (gate.MIN_MASS, gate.MIN_SHARE_PERCENT, gate.MIN_PROBES) == (0.90, 99, 100)
    rows = [{"p_candidates": 0.999}] * 99 + [{"p_candidates": 0.5}]
    assert run.gate_verdict(rows)["verdict"] == "PASS"  # 99 of 100
    assert run.gate_verdict(rows[:98] + [{"p_candidates": 0.5}] * 2)["verdict"] == "FAIL"  # 98 of 100
    assert run.gate_verdict(rows[:50])["verdict"] == "FAIL"  # fewer than 100 probes are not a check
    assert run.gate_verdict([{"p_candidates": None}] * 200)["verdict"] == "FAIL"


def test_the_registry():
    reg = common.registry()
    for m in reg["models"]:
        assert re.fullmatch(r"[0-9a-f]{40}", m["revision"]) and re.fullmatch(r"[0-9a-f]{64}", m["sha256"] or ""), m["tag"]
    assert [m["tag"] for m in reg["models"] if m["family"] == "B"] == B_TAGS
    assert sorted(m["family"] for m in reg["models"] if m["family"] != "B") == ["A", "A0", "A0R", "G", "S"]
    assert reg["stages"] == {"B": ["check", "gen", "free", "gate", "probes", "controlled"], "A": list(run.ORDER), "A0": list(run.ORDER),
                             "A0R": ["check", "gen"], "S": ["check", "gen", "free"], "G": ["check", "gen", "free"]}  # fmt: skip


# ------------------------------------------------------------------------------------------------ the plan and the lock


def protocol(path: Path, status: str) -> Path:
    path.write_text(f"# Extension protocol\n\n{status}\n\nThe text of the protocol.\n", encoding="utf-8")
    return path


def test_the_lock_reads_the_status_line_and_refuses_a_draft(tmp_path, monkeypatch):
    h = "ab" * 32
    draft = protocol(tmp_path / "draft.md", f"Status: **DRAFT of 2026-12-10.** extension plan sha256 `{h}`")
    frozen = protocol(tmp_path / "frozen.md", f"Status: **FROZEN** on 2026-12-11; extension plan sha256\n`{h}`. Binding.")
    monkeypatch.setattr(common, "PROTOCOL", draft)
    assert common.registered_extension_hash() is None
    with pytest.raises(SystemExit):
        common.require_extension_frozen("a test", h)
    monkeypatch.setattr(common, "PROTOCOL", frozen)
    assert common.registered_extension_hash() == h
    common.require_extension_frozen("a test", h)  # the frozen study is reported, the hash is the one named
    with pytest.raises(SystemExit):
        common.require_extension_frozen("a test", "cd" * 32)  # code, models or requests changed after the freeze


def plan_parts_stood_in_for(monkeypatch) -> None:
    """The slow parts of the plan, stood in for; the protocol, the registry, the code and the frozen outputs are read as
    they are. The plan must ask for the held-out requests of every stage registered for any family.
    """

    def stage_sets(split, stages):
        assert split == "heldout", "the plan hashes the held-out requests"
        assert set(stages) == {s for ss in common.registry()["stages"].values() for s in ss}
        return {}

    monkeypatch.setattr(common, "frozen_plan_hash", lambda: "f" * 64)
    monkeypatch.setattr(common, "stage_sets", stage_sets)
    monkeypatch.setattr(common, "gate_probes", lambda: [])


def test_the_plan_covers_the_protocol_text_after_its_status_paragraph(tmp_path, monkeypatch):
    plan_parts_stood_in_for(monkeypatch)
    text = (ROOT / "docs" / "EXTENSION_PROTOCOL.md").read_text(encoding="utf-8")
    status = next(p for p in text.split("\n\n") if p.startswith("Status:"))
    head, rest = text.split(status, 1)
    path = tmp_path / "protocol.md"
    monkeypatch.setattr(common, "PROTOCOL", path)

    def plan_of(t: str) -> dict:
        path.write_text(t, encoding="utf-8")
        return common.extension_plan()

    plan = plan_of(text)
    assert plan["body"]["protocol_sha256"] == hashlib.sha256(rest.removeprefix("\n\n").encode()).hexdigest()
    frozen = head + f"Status: **FROZEN** on 2026-12-12; extension plan sha256 `{plan['sha256']}`." + rest
    assert plan_of(frozen)["sha256"] == plan["sha256"]  # writing the hash into the status paragraph changes nothing
    assert common.registered_extension_hash() == plan["sha256"]
    assert plan_of(head + status + rest.replace(" the ", " a ", 1))["sha256"] != plan["sha256"]  # one word after it does
    body = plan["body"]
    assert body["registry"] == common.registry() and set(body["requests"]) == set(common.registry()["stages"])
    assert set(body["code_sha256"]) == set(common.CODE_FILES) >= {"extension/dev_facts.py", "extension/kaggle/run_models.py"}
    assert set(body["frozen_outputs_sha256"]) == {"runs/confirm_heldout_items_medgemma2-e4b-q4km.jsonl", "results/confirm_heldout_summary_medgemma2-e4b-q4km.json"}
    assert body["gate"]["n"] == 0 and body["gate"]["min_mass"] == 0.90  # the gate's requests are in it (stood in for here)


def test_a_line_of_spaces_or_tabs_ends_the_status_paragraph(tmp_path, monkeypatch):
    # otherwise the paragraph after it would be read as part of the status paragraph, which the plan does not hash, and
    # could be edited after the freeze while the lock still holds
    plan_parts_stood_in_for(monkeypatch)
    path = tmp_path / "protocol.md"
    monkeypatch.setattr(common, "PROTOCOL", path)
    h = "ab" * 32
    status = f"Status: **FROZEN** on 2026-12-12; extension plan sha256 `{h}`."
    for blank in (" ", "\t", "  \t "):
        text = f"# Extension protocol\n\n{status}\n{blank}\nThis is a second study, and this paragraph binds.\n"
        path.write_text(text, encoding="utf-8")
        assert common.protocol_parts() == (status, "This is a second study, and this paragraph binds.\n"), repr(blank)
        assert common.registered_extension_hash() == h
        plan = common.extension_plan()
        path.write_text(text.replace("binds", "was edited"), encoding="utf-8")
        assert common.extension_plan()["sha256"] != plan["sha256"], repr(blank)  # an edit after that line changes the plan
        assert common.registered_extension_hash() == h


def test_a_plan_with_a_missing_file_has_no_hash(monkeypatch):
    monkeypatch.setattr(common, "CODE_FILES", (*common.CODE_FILES, "extension/no_such_file.py"))
    with pytest.raises(SystemExit, match="no_such_file"):
        common.extension_plan()


# ------------------------------------------------------------------------------------------------ the run command


def argv(monkeypatch, *args: str) -> None:
    monkeypatch.setattr(sys, "argv", ["extension/run.py", *args])


FAKE_TEMPLATE = "{{ messages }}"  # the chat template the stand-in server reports; the harness registers its hash for every file
ANSWER = '{"lower": 1.6, "upper": 12.1, "required": 3.5, "lower_meets_required": false, "upper_below_required": false, "decision": "insufficient"}'


class FakeServer(LlamaServer):
    """The frozen client (clinrevise.llm.LlamaServer) with a stand-in for the llama-server behind it: every request the
    client sends is recorded in ``sent`` as (endpoint, body) and answered here, so the bodies are those a server
    would receive. The chat template is ``template``, a function of the messages that may raise the server's error.
    A probe's next token has ``mass`` on " true" and on ``first``, the first token of "intervention" in the
    tokenizer in use, so a probe holds ``mass`` on its candidate tokens when they are named as that tokenizer splits
    the labels and nothing on a decision when they are not. An answer is a valid object under a grammar, and an
    explanation that ends in a decision line without one; ``usage`` gives its token counts. ``calls`` counts the
    requests for a token or an answer. Keyword arguments are sampler defaults the server reports.
    """

    def __init__(self, path: str, mass: float = 0.95, *, template=tagged, first: str = "intervention", usage=None, **sampler):
        super().__init__("http://fake", ModelIdentity("fake", "0" * 64, path, "b12774-171527522", 4096))
        self.mass, self.template, self.first = mass, template, first
        self.usage = usage or (lambda body: {"prompt_tokens": 900, "completion_tokens": 60})
        self.sent: list[tuple[str, dict]] = []
        self.props = {"model_path": path, "build_info": "b12774-171527522", "total_slots": 1, "chat_template": FAKE_TEMPLATE, "bos_token": "<bos>",
                      "default_generation_settings": {"n_ctx": 4096, "params": {**common.NEUTRAL_SAMPLER, "temperature": 1.0, "top_k": 64, **sampler}}}  # fmt: skip
        self.session = SimpleNamespace(get=lambda url, timeout: SimpleNamespace(json=lambda: self.props))

    def _post(self, endpoint: str, body: dict, use_cache: bool = True) -> dict:
        self.sent.append((endpoint, body))
        if endpoint == "/apply-template":
            out = {"prompt": self.template(body["messages"])}
        elif endpoint == "/completion":
            self.calls += 1
            alternatives = [{"token": t, "logprob": math.log(self.mass)} for t in (" true", self.first)]
            out = {"content": " true", "tokens_evaluated": 900, "completion_probabilities": [{"top_logprobs": alternatives}]}
        else:
            assert endpoint == "/v1/chat/completions", endpoint
            self.calls += 1
            text = ANSWER if "grammar" in body else "The interval is read against the requirement.\nDECISION: insufficient"
            out = {"choices": [{"message": {"content": text}, "finish_reason": "stop"}], "usage": self.usage(body)}
        return {**out, "_wall_s": 0.0, "_cached": False, "_key": self.request_key(endpoint, body)}

    def bodies(self, endpoint: str) -> list[dict]:
        return [b for e, b in self.sent if e == endpoint]


def serve(monkeypatch, server: FakeServer | None) -> None:
    """Run.main's connection to a server; with None, contacting one fails the test."""

    class Llama:
        @staticmethod
        def connect(*_args, **_kwargs):
            assert server is not None, "a server was contacted"
            return server

    monkeypatch.setattr(run, "LlamaServer", Llama)


@pytest.fixture(scope="module")
def built(dev_a):
    """The development requests of every stage (arm A has them all) and the gate's probes, built once by the real
    functions.
    """
    return dev_a, common.gate_probes()


@pytest.fixture
def reg(monkeypatch):
    """The registry as it is, with the template hash of the stand-in server for every file. A test may change it before
    it calls run.main.
    """
    r = common.registry()
    for m in r["models"]:
        m["chat_template_sha256"] = hashlib.sha256(FAKE_TEMPLATE.encode()).hexdigest()
    monkeypatch.setattr(common, "registry", lambda: copy.deepcopy(r))
    return r


@pytest.fixture
def harness(tmp_path, monkeypatch, built, reg):
    """run.main with its files in a temporary folder; a stand-in for the plan (on both splits it is computed by
    common.extension_plan, which the plan tests cover); the development requests and the gate's probes built once,
    each invocation getting copies of its own to change as a run does; a tokenizer that splits like MedGemma's;
    no server.
    """
    monkeypatch.setattr(run, "RUNS", tmp_path / "runs")
    monkeypatch.setattr(run, "RESULTS", tmp_path / "results")
    (tmp_path / "results").mkdir()
    plan = {"sha256": "ab" * 32, "body": {"frozen_plan_sha256": lock.frozen_plan_hash()}}
    monkeypatch.setattr(common, "extension_plan", lambda: plan)
    sets, gate = built

    def stage_sets(split, stages):
        assert split == "dev", "a test of run.main builds development requests only"
        return {s: [copy.copy(x) for x in sets[s]] for s in stages if s in sets}

    monkeypatch.setattr(common, "stage_sets", stage_sets)
    monkeypatch.setattr(common, "gate_probes", lambda: [copy.copy(p) for p in gate])
    monkeypatch.setattr(run, "sha256_file", lambda path: next(m["sha256"] for m in reg["models"] if (m.get("save_as") or m["file"]) == Path(path).name))
    monkeypatch.setattr(common, "pieces", fake_tokenizer(AS_MEDGEMMA))
    serve(monkeypatch, None)
    return tmp_path


def model_path(tmp_path: Path, tag: str) -> str:
    m = common.model(tag)
    return str(tmp_path / (m.get("save_as") or m["file"]))


def lines(path: Path) -> list[dict]:
    return [json.loads(x) for x in path.read_text(encoding="utf-8").splitlines()]


def runinfo(harness: Path, tag: str) -> list[dict]:
    return lines(harness / "runs" / f"runinfo_{tag}.jsonl")


def frozen_protocol(harness: Path, monkeypatch) -> None:
    """docs/EXTENSION_PROTOCOL.md frozen under the plan the harness stands in for, so that the extension's lock holds.
    """
    monkeypatch.setattr(common, "PROTOCOL", protocol(harness / "frozen.md", f"Status: **FROZEN** on 2026-12-12; extension plan sha256 `{'ab' * 32}`."))


def decision_probes(probes: list[Probe]) -> list[str]:
    """The ids of the probes that read a decision (the label texts of rule C1 that are not " true" and " false")."""
    return sorted(p.probe_id for p in probes if "intervention" in p.candidates.values())


C1_OTHER = [" true", " false", "inter", "vention", "compar", "ator", "insuff", "icient"]  # a tokenizer that splits the decisions otherwise


def test_the_plan_stage(harness, monkeypatch, capsys):
    monkeypatch.setattr(common, "EXT", harness)
    stored = harness / "plan.json"
    monkeypatch.setattr(common, "PROTOCOL", protocol(harness / "draft.md", "Status: **DRAFT of 2026-12-11.** Not binding."))
    argv(monkeypatch, "--stage", "plan", "gate")
    with pytest.raises(SystemExit, match="given alone"):  # another stage beside it is an error, not ignored
        run.main()
    argv(monkeypatch, "--stage", "plan", "--write")
    run.main()  # no --tag, no --model
    out = capsys.readouterr().out
    assert f"frozen plan sha256 {lock.frozen_plan_hash()}\n" in out and f"extension plan sha256 {'ab' * 32}; the protocol names None\n" in out
    assert json.loads(stored.read_text(encoding="utf-8"))["sha256"] == "ab" * 32
    argv(monkeypatch, "--stage", "plan", "--split", "heldout")
    with pytest.raises(SystemExit, match="draft"):  # the lock would refuse: the exit code is not 0
        run.main()
    frozen_protocol(harness, monkeypatch)
    run.main()  # the lock holds
    # once the protocol names a plan, --write stores that plan, also over a stale one, and never another
    stored.write_text(json.dumps({"sha256": "ef" * 32}), encoding="utf-8")
    argv(monkeypatch, "--stage", "plan", "--write")
    run.main()
    assert json.loads(stored.read_text(encoding="utf-8"))["sha256"] == "ab" * 32
    monkeypatch.setattr(common, "extension_plan", lambda: {"sha256": "cd" * 32, "body": {"frozen_plan_sha256": lock.frozen_plan_hash()}})
    with pytest.raises(SystemExit, match="not written"):
        run.main()
    assert json.loads(stored.read_text(encoding="utf-8"))["sha256"] == "ab" * 32
    stored.unlink()
    with pytest.raises(SystemExit, match="not written"):  # nor is a missing one filled with a plan the protocol does not name
        run.main()
    assert not stored.exists()


def test_a_held_out_invocation_on_a_draft_protocol_stops_before_any_server_is_contacted(harness, monkeypatch):
    monkeypatch.setattr(common, "PROTOCOL", protocol(harness / "draft.md", "Status: **DRAFT of 2026-12-11.** Not binding."))
    argv(monkeypatch, "--tag", B_TAGS[0], "--model", model_path(harness, B_TAGS[0]), "--split", "heldout", "--stage", "check", "gen", "gate", "probes")
    with pytest.raises(SystemExit, match="draft"):
        run.main()
    assert not (harness / "runs").exists()


def test_a_held_out_invocation_under_another_frozen_plan_stops_before_any_server_is_contacted(harness, monkeypatch):
    # the extension's protocol is frozen under the extension's plan: only the frozen study's half of the lock refuses
    frozen_protocol(harness, monkeypatch)
    monkeypatch.setattr(common, "extension_plan", lambda: {"sha256": "ab" * 32, "body": {"frozen_plan_sha256": "0" * 64}})
    argv(monkeypatch, "--tag", B_TAGS[0], "--model", model_path(harness, B_TAGS[0]), "--split", "heldout", "--stage", "check", "gen")
    with pytest.raises(SystemExit, match="not the plan named in the frozen protocol"):
        run.main()
    assert not (harness / "runs").exists()


def test_after_the_locks_a_first_line_is_written_and_the_last_line_says_why_the_run_stopped(harness, monkeypatch):
    tag, path = B_TAGS[0], model_path(harness, B_TAGS[0])
    frozen_protocol(harness, monkeypatch)
    monkeypatch.setattr(run, "sha256_file", lambda _path: "0" * 64)  # not the registered file
    monkeypatch.setenv("CLINREVISE_SESSION", "k9-test")
    monkeypatch.setenv("CLINREVISE_CODE", "c0de")
    argv(monkeypatch, "--tag", tag, "--model", path, "--split", "heldout", "--stage", "check", "gen")
    with pytest.raises(SystemExit, match="is not the registered"):
        run.main()  # and no server was contacted
    start, end = runinfo(harness, tag)
    assert start["event"] == "start" and (start["session"], start["code"], start["argv"][1:3], start["split"]) == ("k9-test", "c0de", ["--tag", tag], "heldout")
    assert (start["extension_plan_sha256"], start["frozen_plan_sha256"], start["model_file"]) == ("ab" * 32, lock.frozen_plan_hash(), Path(path).name)
    assert "model_file_sha256" not in start  # written before the file is hashed
    assert end["event"] == "end" and end["model_file_sha256"] == "0" * 64 and end["stages_run"] == []
    assert end["stopped"].startswith("SystemExit: ") and "is not the registered" in end["stopped"]


def test_sigterm_while_the_plan_is_computed_stops_the_run_and_is_not_taken_for_a_plan_without_a_hash(harness, monkeypatch):
    def stopped_plan():
        assert signal.getsignal(signal.SIGTERM) is run.stop_at_sigterm  # the handler is in place before the plan is computed
        run.stop_at_sigterm(signal.SIGTERM, None)  # as the signal would call it

    monkeypatch.setattr(common, "extension_plan", stopped_plan)
    tag, path = B_TAGS[0], model_path(harness, B_TAGS[0])
    argv(monkeypatch, "--tag", tag, "--model", path, "--stage", "gen", "--limit", "2")
    with pytest.raises(run.Stopped, match="SIGTERM"):
        run.main()  # the stand-in for the server is None: going on would fail the test
    assert not (harness / "runs").exists() and signal.getsignal(signal.SIGTERM) is not run.stop_at_sigterm

    def missing_plan():
        raise SystemExit("the extension's plan has no hash while files it covers are missing: ['extension/x.py']")

    monkeypatch.setattr(common, "extension_plan", missing_plan)
    serve(monkeypatch, FakeServer(path))
    run.main()  # a rehearsal records a plan without a hash and goes on
    start, end = runinfo(harness, tag)
    assert start["extension_plan_sha256"] is None and "missing" in start["plan_error"] and end["stopped"] is None


def test_what_is_refused_before_anything_runs(harness, monkeypatch):
    path = model_path(harness, B_TAGS[0])
    argv(monkeypatch, "--tag", B_TAGS[0], "--model", path, "--split", "heldout", "--stage", "gen", "--limit", "5")
    with pytest.raises(SystemExit, match="--limit"):
        run.main()
    argv(monkeypatch, "--tag", "medgemma2-e4b-q4km-t4r", "--model", model_path(harness, "medgemma2-e4b-q4km-t4r"), "--stage", "gen", "probes")
    with pytest.raises(SystemExit, match="not registered for family A0R"):
        run.main()
    argv(monkeypatch, "--tag", B_TAGS[0], "--model", path, "--stage", "sweep")
    with pytest.raises(SystemExit, match="not registered for family B"):
        run.main()


def test_a_gate_verdict_that_cannot_be_read_is_an_error(harness, monkeypatch):
    (harness / "results" / f"gate_{B_TAGS[0]}.json").write_text('{"verdict": "PA', encoding="utf-8")
    argv(monkeypatch, "--tag", B_TAGS[0], "--model", model_path(harness, B_TAGS[0]), "--stage", "probes")
    with pytest.raises(SystemExit, match="cannot be read"):
        run.main()
    (harness / "results" / f"gate_{B_TAGS[0]}.json").write_text('{"verdict": "maybe"}', encoding="utf-8")
    with pytest.raises(SystemExit, match="neither PASS nor FAIL"):
        run.main()


def test_without_a_verdict_the_gate_runs_first_and_a_fail_skips_the_probe_stages(harness, monkeypatch, capsys):
    tag, path = B_TAGS[0], model_path(harness, B_TAGS[0])
    serve(monkeypatch, FakeServer(path, mass=0.5))
    monkeypatch.setenv("CLINREVISE_SESSION", "k9-test")
    monkeypatch.setenv("CLINREVISE_CODE", "c0de")
    argv(monkeypatch, "--tag", tag, "--model", path, "--stage", "probes", "controlled")
    run.main()  # ends normally: exit code 0
    gate = json.loads((harness / "results" / f"gate_{tag}.json").read_text(encoding="utf-8"))
    assert gate["verdict"] == "FAIL" and gate["n_probes"] == 1001
    assert not (harness / "runs" / f"dev_probes_{tag}.jsonl").exists() and not (harness / "runs" / f"dev_controlled_{tag}.jsonl").exists()
    assert "stage probes not run: the gate's verdict for huatuogpt-o1-7b-q4km is FAIL" in capsys.readouterr().out
    start, end = runinfo(harness, tag)
    assert start["event"] == "start" and end["event"] == "end" and start["stages"] == ["gate", "probes", "controlled"]
    assert (start["session"], start["code"], start["argv"][1:3]) == ("k9-test", "c0de", ["--tag", tag]) and set(start["packages"]) == set(run.PACKAGES)
    assert (start["extension_plan_sha256"], start["frozen_plan_sha256"]) == ("ab" * 32, lock.frozen_plan_hash())  # on the development split too
    assert not {"model_file_sha256", "server", "system_role", "candidates"} & set(start)  # the first line comes before the checks
    assert end["system_role"] == "as_is" and end["candidates"]["gate"]["unusable_ids"] == end["candidates"]["gate"]["changed_ids"] == []
    assert end["server"]["chat_template_sha256"] == hashlib.sha256(FAKE_TEMPLATE.encode()).hexdigest()
    assert end["stages_run"][0]["stage"] == "gate" and (end["stages_run"][0]["rows_before"], end["stages_run"][0]["rows_after"], end["stages_run"][0]["server_requests"]) == (0, 1001, 1001)
    assert end["stages_run"][1:] == [{"stage": "probes", "skipped": "the gate's verdict is FAIL"}, {"stage": "controlled", "skipped": "the gate's verdict is FAIL"}]
    assert end["stopped"] is None and end["model_file"] == start["model_file"]


def test_after_a_pass_the_probes_run_and_the_check_records_what_the_server_renders(harness, monkeypatch):
    tag, path = B_TAGS[1], model_path(harness, B_TAGS[1])
    serve(monkeypatch, FakeServer(path, mass=0.95))
    argv(monkeypatch, "--tag", tag, "--model", path, "--stage", "probes", "check")
    run.main()
    assert json.loads((harness / "results" / f"gate_{tag}.json").read_text(encoding="utf-8"))["verdict"] == "PASS"
    assert len((harness / "runs" / f"dev_probes_{tag}.jsonl").read_text(encoding="utf-8").splitlines()) == 432
    check = json.loads((harness / "results" / f"check_dev_{tag}.json").read_text(encoding="utf-8"))
    assert check["rendered_prompt"].startswith("<system>") and check["rendered_prompt"].count("<user>") == 1 and check["system_rule"]["outcome"] == "as_is"
    assert check["chat_template"] == FAKE_TEMPLATE and check["chat_template_sha256"] == hashlib.sha256(FAKE_TEMPLATE.encode()).hexdigest()
    assert check["tokens"]["bos_count"] == 1 and check["tokens"]["boundary_kept"] and check["prefill_example"].endswith('"lower_meets_required":')
    assert check["candidates"]["check"]["unusable"] == check["candidates"]["check"]["changed"] == 0  # rule C1 on the development prompts
    end = runinfo(harness, tag)[-1]
    assert [r["stage"] for r in end["stages_run"]] == ["check", "gate", "probes"] and end["stages_run"][2]["rows_after"] == 432
    assert end["stages_run"][0]["tokens"]["bos_count"] == 1  # the number of beginning-of-sequence tokens is in the run-info as well
    assert set(end["candidates"]) == {"check", "gate", "probes"}  # rule C1 for each stage with probes, applied when it starts


def test_the_check_records_the_beginning_of_sequence_tokens_and_two_of_them_stop_the_run(harness, monkeypatch):
    tag, path = B_TAGS[2], model_path(harness, B_TAGS[2])
    server = FakeServer(path, template=lambda ms: "<bos>" + tagged(ms))  # a template that writes the token the server adds as well
    serve(monkeypatch, server)
    argv(monkeypatch, "--tag", tag, "--model", path, "--stage", "check", "gen")
    with pytest.raises(SystemExit, match="holds 2 beginning-of-sequence tokens"):
        run.main()
    check = json.loads((harness / "results" / f"check_dev_{tag}.json").read_text(encoding="utf-8"))
    end = runinfo(harness, tag)[-1]
    assert check["tokens"]["bos_count"] == end["stages_run"][0]["tokens"]["bos_count"] == 2 and "2 beginning-of-sequence tokens" in end["stopped"]
    assert [r["stage"] for r in end["stages_run"]] == ["check"] and server.bodies("/v1/chat/completions") == []  # nothing more was asked


def test_an_error_in_the_free_form_stage_is_recorded_and_the_gate_still_runs(harness, monkeypatch):
    tag, path = B_TAGS[3], model_path(harness, B_TAGS[3])

    def usage(body):  # a free-form prompt with its 2,400-token answer reaches the context of 4,096 tokens
        return {"prompt_tokens": 1700, "completion_tokens": 2400} if "grammar" not in body else {"prompt_tokens": 900, "completion_tokens": 60}

    serve(monkeypatch, FakeServer(path, usage=usage))
    argv(monkeypatch, "--tag", tag, "--model", path, "--stage", "free", "gate")
    with pytest.raises(SystemExit, match="error in a stage"):
        run.main()  # the run ends with the error, after the gate
    assert json.loads((harness / "results" / f"gate_{tag}.json").read_text(encoding="utf-8"))["verdict"] == "PASS"
    end = runinfo(harness, tag)[-1]
    free, gate = end["stages_run"]
    assert free["stage"] == "free" and free["error"].startswith("RuntimeError: context window reached") and free["rows_after"] == 0
    assert gate["stage"] == "gate" and gate["rows_after"] == 1001 and "error" not in gate and end["stopped"] is None
    # SIGTERM (as the lock) is not an error of the stage: it stops the run, and the gate is not run
    tag, path = B_TAGS[4], model_path(harness, B_TAGS[4])
    server = FakeServer(path)
    server.chat = lambda *_args, **_kwargs: run.stop_at_sigterm(signal.SIGTERM, None)
    serve(monkeypatch, server)
    argv(monkeypatch, "--tag", tag, "--model", path, "--stage", "free", "gate")
    with pytest.raises(run.Stopped):
        run.main()
    end = runinfo(harness, tag)[-1]
    assert end["stopped"].startswith("Stopped: stopped by SIGTERM") and [r["stage"] for r in end["stages_run"]] == ["free"] and "error" not in end["stages_run"][0]
    assert not (harness / "runs" / f"gate_{tag}.jsonl").exists()


def test_a_b_models_requests_carry_twice_the_frozen_limits_and_2400_tokens_for_a_free_form_answer(harness, monkeypatch, built):
    tag, path = B_TAGS[0], model_path(harness, B_TAGS[0])
    server = FakeServer(path)
    serve(monkeypatch, server)
    argv(monkeypatch, "--tag", tag, "--model", path, "--stage", "gen", "free")
    run.main()
    gen, free = built[0]["gen"], built[0]["free"]
    assert {c.max_tokens for c in gen} == {160, 220, 280} and {c.max_tokens for c in free} == {500}  # the frozen limits
    bodies = server.bodies("/v1/chat/completions")
    structured = [b for b in bodies if "grammar" in b]
    assert sorted(b["max_tokens"] for b in structured) == sorted(2 * c.max_tokens for c in gen)
    assert len(bodies) - len(structured) == len(free) and {b["max_tokens"] for b in bodies if "grammar" not in b} == {2400}
    rows = lines(harness / "runs" / f"dev_gen_{tag}.jsonl") + lines(harness / "runs" / f"dev_free_{tag}.jsonl")
    assert len(rows) == len(gen) + len(free) and all(r["valid"] for r in rows)  # the stand-in's answers are read as valid


def test_a_template_that_drops_the_system_turn_gets_the_system_text_in_front_of_the_user_turn_in_every_request(harness, monkeypatch, reg):
    tag, path = B_TAGS[1], model_path(harness, B_TAGS[1])
    next(m for m in reg["models"] if m["tag"] == tag)["system_role"] = "merged"  # as a rehearsal would have registered it
    server = FakeServer(path, template=lambda ms: tagged([m for m in ms if m["role"] != "system"]))
    serve(monkeypatch, server)
    argv(monkeypatch, "--tag", tag, "--model", path, "--stage", "gen", "gate", "--limit", "8")
    run.main()
    end = runinfo(harness, tag)[-1]
    assert end["system_role"] == "merged" and end["system_rule"]["reason"] == "the system text is not rendered"
    chats, probes = server.bodies("/v1/chat/completions"), server.bodies("/completion")
    assert len(chats) == 8 and len(probes) == 1001
    for b in chats:
        assert [m["role"] for m in b["messages"]] == ["user"] and b["messages"][0]["content"].startswith(SYSTEM_PROMPT + "\n\n")
    assert all(b["prompt"].count(SYSTEM_PROMPT) == 1 for b in probes)  # rendered from the merged turn, by a template that drops a system turn


def test_another_tokenizers_candidate_tokens_are_the_ones_read_in_the_probe_rows(harness, monkeypatch):
    tag, path = B_TAGS[3], model_path(harness, B_TAGS[3])
    monkeypatch.setattr(common, "pieces", fake_tokenizer(C1_OTHER))
    serve(monkeypatch, FakeServer(path, first="inter"))  # the model's next token is the first token of "intervention" in its tokenizer
    argv(monkeypatch, "--tag", tag, "--model", path, "--stage", "probes")
    run.main()
    assert json.loads((harness / "results" / f"gate_{tag}.json").read_text(encoding="utf-8"))["verdict"] == "PASS"  # read with the same rule
    rows = lines(harness / "runs" / f"dev_probes_{tag}.jsonl")
    assert len(rows) == 432
    for r in rows:
        assert r["p"] == ({"intervention": 0.95, "comparator": 0.0, "insufficient": 0.0} if r["field"] == "decision" else {"true": 0.95, "false": 0.0}), r["call_id"]
    c1 = runinfo(harness, tag)[-1]["candidates"]["probes"]
    assert sorted(c1["changed_ids"]) == sorted(r["call_id"] for r in rows if r["field"] == "decision") and c1["unusable_ids"] == []
    assert set(c1["maps"]) == {'{"false": " false", "true": " true"}', '{"comparator": "compar", "insufficient": "insuff", "intervention": "inter"}'}


def test_the_server_must_report_neutral_sampler_defaults_and_the_registered_template_before_any_request(harness, monkeypatch):
    tag, path = B_TAGS[4], model_path(harness, B_TAGS[4])
    server = FakeServer(path, repeat_penalty=1.1)
    serve(monkeypatch, server)
    argv(monkeypatch, "--tag", tag, "--model", path, "--stage", "check", "gen", "free", "gate")
    with pytest.raises(SystemExit, match="rule N1"):
        run.main()
    assert server.sent == []  # no request at all, not even a template rendered
    end = runinfo(harness, tag)[-1]
    assert end["server"]["default_sampler"]["repeat_penalty"] == 1.1 and end["stopped"].startswith("SystemExit: rule N1") and end["stages_run"] == []
    server = FakeServer(path)
    server.props["chat_template"] = "{{ another template }}"
    serve(monkeypatch, server)
    with pytest.raises(SystemExit, match="chat template has SHA-256"):
        run.main()
    assert server.sent == []


def test_a_template_that_refuses_the_system_role_stops_a_model_registered_as_is(harness, monkeypatch):
    tag, path = B_TAGS[2], model_path(harness, B_TAGS[2])
    assert common.model(tag)["system_role"] == "as_is"
    server = FakeServer(path, template=refusing('{"error": {"code": 500, "message": "System role not supported"}}'))
    serve(monkeypatch, server)
    argv(monkeypatch, "--tag", tag, "--model", path, "--stage", "check", "gen")
    with pytest.raises(SystemExit, match="rule S1 gives 'merged'.*the registry names 'as_is'"):
        run.main()
    assert {e for e, _ in server.sent} == {"/apply-template"}  # rule S1 rendered the development prompt; nothing was asked of the model
    end = runinfo(harness, tag)[-1]
    assert end["system_role"] == "merged" and "the registry names 'as_is'" in end["stopped"]


def test_a_run_stopped_at_the_sessions_time_budget_records_how_far_it_came(harness, monkeypatch):
    tag, path = B_TAGS[2], model_path(harness, B_TAGS[2])
    server = FakeServer(path, mass=0.95)
    answer = server.first_token

    def first_token(*args, **kwargs):
        if server.calls == 300:  # the session's budget ends here and run.py is sent SIGTERM: its handler is called as the signal would call it
            assert signal.getsignal(signal.SIGTERM) is run.stop_at_sigterm
            run.stop_at_sigterm(signal.SIGTERM, None)
        return answer(*args, **kwargs)

    server.first_token = first_token
    serve(monkeypatch, server)
    argv(monkeypatch, "--tag", tag, "--model", path, "--stage", "gate")
    with pytest.raises(SystemExit, match="SIGTERM"):
        run.main()
    end = runinfo(harness, tag)[-1]
    assert end["event"] == "end" and end["stopped"].startswith("Stopped: stopped by SIGTERM")
    gate = end["stages_run"][0]
    assert (gate["stage"], gate["rows_before"], gate["rows_after"], gate["server_requests"]) == ("gate", 0, 300, 300) and gate["ended"]
    assert not (harness / "results" / f"gate_{tag}.json").exists()  # an unfinished gate has no verdict
    assert signal.getsignal(signal.SIGTERM) is not run.stop_at_sigterm  # the handler is put back


def test_for_a_file_of_the_medgemma_tokenizer_rule_c1_stops_a_stage_with_probes_when_it_starts_and_not_before(harness, monkeypatch, built):
    tag = "medgemma2-e4b-q4km-t4"
    path = model_path(harness, tag)
    serve(monkeypatch, FakeServer(path))
    monkeypatch.setattr(common, "pieces", fake_tokenizer(C1_OTHER))
    argv(monkeypatch, "--tag", tag, "--model", path, "--stage", "check", "gen", "gate")
    with pytest.raises(SystemExit, match="rule C1 does not give back the frozen candidate tokens on every probe of stage gate"):
        run.main()
    assert len(lines(harness / "runs" / f"dev_gen_{tag}.jsonl")) == len(built[0]["gen"])  # the free generation before it ran in full
    assert not (harness / "runs" / f"gate_{tag}.jsonl").exists() and not (harness / "results" / f"gate_{tag}.json").exists()
    end = runinfo(harness, tag)[-1]
    changed = decision_probes(built[1])
    assert sorted(end["candidates"]["check"]["changed_ids"]) == changed  # the check records the rule on the development prompts and goes on
    assert sorted(end["candidates"]["gate"]["changed_ids"]) == changed and end["candidates"]["gate"]["unusable_ids"] == []  # the whole lists
    assert end["stopped"].startswith("SystemExit: rule C1") and [r["stage"] for r in end["stages_run"]] == ["check", "gen", "gate"]


def test_for_a_file_of_the_medgemma_tokenizer_an_unusable_probe_stops_the_stage_too(harness, monkeypatch, built):
    tag = "medgemma2-e4b-q4km-t4"
    path = model_path(harness, tag)
    serve(monkeypatch, FakeServer(path))
    # "intervention" and "insufficient" begin with the same token: no candidate token changes, and the decision probes cannot be read
    monkeypatch.setattr(common, "pieces", fake_tokenizer([" true", " false", "in", "tervention", "sufficient", "comparator"]))
    argv(monkeypatch, "--tag", tag, "--model", path, "--stage", "gate")
    with pytest.raises(SystemExit, match=r"rule C1 .* 0 changed, [1-9]\d* unusable"):
        run.main()
    c1 = runinfo(harness, tag)[-1]["candidates"]["gate"]
    assert c1["changed"] == 0 and sorted(c1["unusable_ids"]) == decision_probes(built[1])
