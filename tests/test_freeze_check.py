"""scripts/freeze_check.py on small made-up trees: what it has to find, what it must leave alone, and when it fails.

No test here computes the held-out plan or contacts a model. The last test reads records of the rehearsal on
development topics, to show that the keys computed offline and the stored forms of a prompt line are the ones in the
real files; it is skipped where those files are absent (the cache is not committed).
"""

import gzip
import importlib.util
import json
import subprocess
from pathlib import Path
from types import SimpleNamespace

import pytest
import requests

from clinrevise.llm import KNOWN_MODELS, LlamaServer, ModelIdentity

ROOT = Path(__file__).resolve().parents[1]
_spec = importlib.util.spec_from_file_location("freeze_check", ROOT / "scripts" / "freeze_check.py")
fc = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(fc)

MAIN_FILE = "medgemma-2-E4B-it-Q4_K_M.gguf"
MAIN_SHA, MAIN_TAG = KNOWN_MODELS[MAIN_FILE]
OTHER_TAG = "gemma4-e4b-udq4kxl"
BUILD = "b1-test"
CF = SimpleNamespace(SERVER_BUILD=BUILD, MAIN_MODEL=MAIN_FILE, N_CTX=4096)  # what request_keys reads of experiments/confirm.py
LINE = "Drug A and death in patients aged ≥ 65 with \"mild\" disease"  # a line of a reserved prompt: not ASCII, quoted
TARGET = fc.Target(lines={LINE: "description of held-out topic 12"}, topic_ids=frozenset({12, 2}), kinds=("add_new", "withdraw_hi"))
HELD_OUT = [{"role": "system", "content": "Apply the rule."}, {"role": "user", "content": f"CLINICAL QUESTION\n{LINE}. Comparator: placebo."}]
DEVELOPMENT = [{"role": "system", "content": "Apply the rule."}, {"role": "user", "content": "CLINICAL QUESTION\nDrug B and pain. Comparator: placebo."}]
CHAT = {"enable_thinking": False, "max_tokens": 160, "extra": {"grammar": "root ::= \"x\""}}


def harness(tag: str = MAIN_TAG, sha: str = MAIN_SHA, build: str = BUILD) -> LlamaServer:
    """The harness's own client, as a run would build it (nothing is sent in these tests)."""
    return LlamaServer("http://127.0.0.1:9", ModelIdentity(tag=tag, sha256=sha, path=f"/models/{tag}.gguf", server_build=build, n_ctx=4096))


def record(key: str, result: dict) -> str:
    """One line of a cache file, written as ``llm.Cache.put`` writes it."""
    return json.dumps({"key": key, "result": result}, ensure_ascii=False) + "\n"


def write(path: Path, text: str) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return path


def reserved_keys(*requests_: fc.Request, builds=(BUILD,)) -> list[fc.RequestKey]:
    return list(fc.request_keys(CF, requests_, fc.identities(CF, builds)))


def development_tree(root: Path) -> None:
    """Files as development runs leave them: a cache, result rows, a prompt file and an index of the activation tool."""
    srv = harness()
    chat = {"choices": [{"message": {"content": "{\"decision\": \"insufficient\"}"}}], "system_fingerprint": BUILD}
    write(root / "runs" / "cache" / f"{MAIN_TAG}.jsonl",
          record(srv.chat_key(DEVELOPMENT, **CHAT), chat) + record(srv.request_key("/apply-template", {"messages": DEVELOPMENT, "chat_template_kwargs": {"enable_thinking": False}}), {"prompt": "<|turn>user\nCLINICAL QUESTION\nDrug B and pain. Comparator: placebo.<turn|>"}))  # fmt: skip
    rows = [{"call_id": "T20-add_new|P1|fresh|v0|L1|named|struct", "topic_id": 20, "split": "dev", "key": srv.chat_key(DEVELOPMENT, **CHAT)},
            {"call_id": "sweep|T120|s0|T1.5|clinical_full|ord3|a", "topic_id": 120, "split": "dev", "required": 1.5},
            {"call_id": "ctl|full|L1.0|P3.0|U13.0|T2.5|o0|a", "design": "d1", "content": "a T2-weighted scan; T12 alone; XT12-add_new"}]  # fmt: skip
    write(root / "runs" / "r1_dev.jsonl", "".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows))
    write(root / "runs" / "acts" / "sweep_a.prompts", "### T20_s0_T1.5 60\nCLINICAL QUESTION\nDrug B and pain. Comparator: placebo.\n")
    write(root / "runs" / "acts" / "sweep_a.index.csv", "id,topic_id,cluster\nT20_s0_T1.5,20,C20\n")
    write(root / "results" / "summary.json", json.dumps({"topics": [20, 120], "n": 12}))


# ------------------------------------------------------------------------------------------------ the search of files
def test_a_clean_tree_passes(tmp_path, capsys):
    development_tree(tmp_path)
    scan = fc.scan_tree(tmp_path, fc.ROOTS, TARGET)
    hits, counts = fc.key_hits(scan.where, reserved_keys(fc.Request("items", "T12-add_new|P1", HELD_OUT, CHAT)))
    assert scan.files == 5 and scan.evidence == {} and hits == [] and sum(counts.values()) == 6  # chat and rendering, three models
    assert scan.cache_records == {f"runs/cache/{MAIN_TAG}.jsonl": 2} and scan.row_keys == {"runs/r1_dev.jsonl": 1}
    assert scan.builds == {BUILD}
    assert fc.misplaced(scan, hits, frozen=False) == {}
    assert fc.verdict([]) == 0 and capsys.readouterr().out.strip() == "FREEZE CHECK: PASS"


def test_a_cache_record_with_a_reserved_key_is_found_although_it_holds_no_prompt(tmp_path):
    development_tree(tmp_path)
    cache = tmp_path / "runs" / "cache" / f"{MAIN_TAG}.jsonl"
    key = harness().chat_key(HELD_OUT, **CHAT)  # the key the run loop would file the answer under
    answer = {"choices": [{"message": {"content": "{\"lower\": 2.0, \"decision\": \"comparator\"}"}}]}
    with open(cache, "a", encoding="utf-8") as fh:
        fh.write(record(key, answer))
    assert all(mark not in cache.read_bytes() for mark in fc.RESERVED)  # the first version of the script saw nothing here
    scan = fc.scan_tree(tmp_path, fc.ROOTS, TARGET)
    hits, _ = fc.key_hits(scan.where, reserved_keys(fc.Request("items", "T12-add_new|P1", HELD_OUT, CHAT)))
    assert scan.evidence == {}  # no text, no id, no mark: only the key shows it
    assert [(k.key, k.kind, k.tag, k.planned, rel, n) for k, rel, n in hits] == [(key, "chat", MAIN_TAG, True, f"runs/cache/{MAIN_TAG}.jsonl", 3)]
    wrong = fc.misplaced(scan, hits, frozen=False)
    assert list(wrong) == [f"runs/cache/{MAIN_TAG}.jsonl"] and wrong[f"runs/cache/{MAIN_TAG}.jsonl"][0] == "1 reserved request keys"
    assert wrong[f"runs/cache/{MAIN_TAG}.jsonl"][1].startswith(f"line 3: request key {key}: chat request of stage items, T12-add_new|P1, model {MAIN_TAG}")


def test_a_compressed_cache_in_a_sub_directory_is_read(tmp_path):
    srv = harness(OTHER_TAG, KNOWN_MODELS["gemma-4-E4B-it-UD-Q4_K_XL.gguf"][0])
    key = srv.request_key("/apply-template", {"messages": HELD_OUT, "chat_template_kwargs": {"enable_thinking": False}})
    path = tmp_path / "runs" / "cache" / "old" / "snapshot.jsonl.gz"
    path.parent.mkdir(parents=True)
    with gzip.open(path, "wt", encoding="utf-8") as fh:
        fh.write(record("0" * 64, {"prompt": "nothing reserved"}) + record(key, {"prompt": f"<|turn>user\nCLINICAL QUESTION\n{LINE}. Comparator: placebo.<turn|>"}))
    scan = fc.scan_tree(tmp_path, fc.ROOTS, TARGET)
    rel = "runs/cache/old/snapshot.jsonl.gz"
    assert scan.cache_records == {rel: 2}
    probe = fc.Request("probes", "T12-add_new|P1|probe:a", HELD_OUT, None, others=True)
    hits, _ = fc.key_hits(scan.where, reserved_keys(probe))
    assert [(k.kind, k.tag, k.planned, r, n) for k, r, n in hits] == [("rendering", OTHER_TAG, True, rel, 2)]
    assert scan.evidence[rel] == {"text": {2}}  # and the rendered prompt is found by its text, in the form JSON gives it
    assert "description of held-out topic 12" in scan.examples[rel][0] and "line 2" in scan.examples[rel][0]


def test_a_prompt_file_with_a_line_of_a_reserved_prompt_is_found(tmp_path):
    development_tree(tmp_path)
    write(tmp_path / "runs" / "acts" / "sweep_b.prompts", f"### x 99\nDECISION RULE\n\nCLINICAL QUESTION\n{LINE}. Comparator: placebo.\n")
    write(tmp_path / "results" / "deep" / "er" / "report.txt", f"topic: {LINE}\n")
    scan = fc.scan_tree(tmp_path, fc.ROOTS, TARGET)
    assert scan.evidence == {"runs/acts/sweep_b.prompts": {"text": {5}}, "results/deep/er/report.txt": {"text": {1}}}
    assert sorted(fc.misplaced(scan, [], frozen=False)) == ["results/deep/er/report.txt", "runs/acts/sweep_b.prompts"]


@pytest.mark.parametrize("ensure_ascii", [False, True])
def test_a_line_is_found_however_json_wrote_it(tmp_path, ensure_ascii):
    inner = json.dumps({"messages": HELD_OUT}, ensure_ascii=ensure_ascii)  # a request kept as text inside a record
    write(tmp_path / "runs" / "a.jsonl", json.dumps({"prompt": HELD_OUT[1]["content"]}, ensure_ascii=ensure_ascii) + "\n")
    write(tmp_path / "runs" / "b.log", json.dumps({"body": inner}, ensure_ascii=ensure_ascii) + "\n")
    write(tmp_path / "runs" / "c.csv", f'id,text\n1,"{LINE.replace(chr(34), chr(34) * 2)}"\n')
    scan = fc.scan_tree(tmp_path, ["runs"], TARGET)
    assert scan.evidence == {"runs/a.jsonl": {"text": {1}}, "runs/b.log": {"text": {1}}, "runs/c.csv": {"text": {2}}}


def test_rows_of_a_held_out_topic_are_found_without_a_split_field(tmp_path):
    development_tree(tmp_path)
    rows = [{"call_id": "T12-add_new|recognition|ids", "scenario_id": "T12-add_new", "kind": "add_new"},  # no split, no topic_id
            {"call_id": "x", "topic_id": 2, "cluster": "C2"},
            {"call_id": "sweep|T12|s1|T3.5|clinical_full|ord0|b"},
            {"call_id": "y", "topic_id": 20}]  # fmt: skip
    write(tmp_path / "runs" / "r5.jsonl", "".join(json.dumps(r) + "\n" for r in rows))
    write(tmp_path / "runs" / "acts" / "new.index.csv", "id,topic_id,cluster\nT20_s0_T1.5,20,C20\nrow7,12,C12\nT2_s0_T1.5,2,C2\n")
    write(tmp_path / "runs" / "acts" / "new.tsv", "id\tn_tokens\nT12_s2_T0.8\t936\n")
    scan = fc.scan_tree(tmp_path, fc.ROOTS, TARGET)
    assert scan.evidence == {"runs/r5.jsonl": {"id": {1, 2, 3}}, "runs/acts/new.index.csv": {"id": {3, 4}}, "runs/acts/new.tsv": {"id": {2}}}
    assert all(mark not in (tmp_path / "runs" / "r5.jsonl").read_bytes() for mark in fc.RESERVED)


def test_what_is_not_an_id():
    find = fc.id_finder({12, 2}, ("add_new",))
    assert find(b'"T2-weighted", T12, T12.5, T1.5|x, XT12-add_new, AT12_s0_T, "topic_id": 120, topic_id=20, T12-chain, T20-add_new') == []
    found = find(b"""{"topic_id": 12} {"topic_id":"2"} T12-add_new|P1 sweep|T2|s0|T1.5 "T12_s0_T1.5" Topic(topic_id=12) {'topic_id': 2}""")
    assert found == ['topic_id": 12', 'topic_id":"2', "topic_id=12", "topic_id': 2", "T12-add_new", "T2|s0|", "T12_s0_T"]


def test_the_marks_of_the_first_version_still_count(tmp_path):
    write(tmp_path / "runs" / "x.jsonl", '{"call_id": "a", "split": "heldout"}\n{"call_id": "b", "design": "d2"}\n{"call_id": "ctl-d2|full|L2.0"}\n{"split": "dev"}\n')
    write(tmp_path / "runs" / "t.csv", "id,split,design\n1,dev,d1\n2,heldout,d1\n3,dev,d2\n")
    scan = fc.scan_tree(tmp_path, fc.ROOTS, fc.Target())
    assert scan.evidence == {"runs/x.jsonl": {"mark": {1, 2, 3}}, "runs/t.csv": {"mark": {3, 4}}}


def test_files_that_are_not_searched_are_listed(tmp_path, monkeypatch):
    write(tmp_path / "runs" / "acts" / "a.f32", LINE)
    write(tmp_path / "runs" / "big.log", LINE + "\n" + "x" * 200)
    write(tmp_path / "runs" / "small.log", LINE)
    (tmp_path / "runs" / "torn.jsonl.gz").write_bytes(gzip.compress((LINE + "\n").encode() * 50)[:-12])
    monkeypatch.setattr(fc, "MAX_BYTES", 100)
    scan = fc.scan_tree(tmp_path, fc.ROOTS, TARGET)
    assert scan.files == 2 and sorted(scan.evidence) == ["runs/small.log", "runs/torn.jsonl.gz"]
    assert {rel: why.split(" (")[0] for rel, why in scan.skipped} == {
        "runs/acts/a.f32": "binary by its name", "runs/big.log": "larger than 0 GiB", "runs/torn.jsonl.gz": "could not be read to its end",
    }  # fmt: skip


def test_development_twins_are_reported_and_never_evidence(tmp_path):
    development_tree(tmp_path)
    scan = fc.scan_tree(tmp_path, fc.ROOTS, TARGET, twins={"Drug B and pain": "description of development topic 20", "Drug C": "never sent"})
    assert scan.twins == {"description of development topic 20"} and scan.evidence == {}


# ----------------------------------------------------------------------------------------- before and after the freeze
def test_after_the_freeze_reserved_material_may_be_in_the_runs_own_files_only(tmp_path):
    main, other = harness(), harness(OTHER_TAG, KNOWN_MODELS["gemma-4-E4B-it-UD-Q4_K_XL.gguf"][0])
    template = {"messages": HELD_OUT, "chat_template_kwargs": {"enable_thinking": False}}
    row = json.dumps({"call_id": "T12-add_new|P1", "split": "heldout", "key": main.chat_key(HELD_OUT, **CHAT)}) + "\n"
    own = [write(tmp_path / "runs" / "cache" / f"{MAIN_TAG}_confirm_heldout.jsonl", record(main.chat_key(HELD_OUT, **CHAT), {"choices": []})),
           write(tmp_path / "runs" / f"confirm_heldout_items_{MAIN_TAG}.jsonl", row),
           write(tmp_path / "runs" / f"confirm_controlled_{MAIN_TAG}.jsonl", '{"call_id": "ctl-d2|full", "design": "d2"}\n'),
           write(tmp_path / "runs" / "cache" / f"{OTHER_TAG}_confirm_heldout.jsonl", record(other.request_key("/apply-template", template), {"prompt": LINE})),
           write(tmp_path / "results" / f"confirm_heldout_report_{MAIN_TAG}.txt", "T12-add_new: wrong\n")]  # fmt: skip
    request = fc.Request("probes", "T12-add_new|P1|probe:a", HELD_OUT, None, others=True)
    chat = fc.Request("items", "T12-add_new|P1", HELD_OUT, CHAT)
    scan = fc.scan_tree(tmp_path, fc.ROOTS, TARGET)
    hits, _ = fc.key_hits(scan.where, reserved_keys(request, chat))
    assert len(hits) == 3
    assert sorted(fc.misplaced(scan, hits, frozen=False)) == sorted(p.relative_to(tmp_path).as_posix() for p in own)
    assert fc.misplaced(scan, hits, frozen=True) == {}

    # the same material anywhere else is misplaced after the freeze as well
    write(tmp_path / "runs" / "cache" / f"{MAIN_TAG}.jsonl", record(main.chat_key(HELD_OUT, **CHAT), {"choices": []}))  # the development cache
    write(tmp_path / "runs" / f"confirm_dev_items_{MAIN_TAG}.jsonl", row)
    # a request the plan does not make for the other model (a chat request), and the main model's key in the other model's cache
    write(tmp_path / "runs" / "cache" / f"{OTHER_TAG}_confirm_heldout.jsonl", record(other.chat_key(HELD_OUT, **CHAT), {"choices": []}) + record(main.chat_key(HELD_OUT, **CHAT), {"choices": []}))
    scan = fc.scan_tree(tmp_path, fc.ROOTS, TARGET)
    hits, _ = fc.key_hits(scan.where, reserved_keys(request, chat))
    wrong = fc.misplaced(scan, hits, frozen=True)
    assert sorted(wrong) == [f"runs/cache/{OTHER_TAG}_confirm_heldout.jsonl", f"runs/cache/{MAIN_TAG}.jsonl", f"runs/confirm_dev_items_{MAIN_TAG}.jsonl"]
    assert wrong[f"runs/cache/{OTHER_TAG}_confirm_heldout.jsonl"][0] == "2 reserved request keys"
    assert wrong[f"runs/confirm_dev_items_{MAIN_TAG}.jsonl"][0] == "1 reserved request keys, 1 lines with id, 1 lines with mark"


def test_a_key_under_another_server_build_is_reserved_and_never_planned():
    keys = reserved_keys(fc.Request("items", "T12-add_new|P1", HELD_OUT, CHAT), builds=(BUILD, "b2-other"))
    assert len({k.key for k in keys}) == 12  # chat and rendering, three model files, two builds
    assert harness(build="b2-other").chat_key(HELD_OUT, **CHAT) in {k.key for k in keys if not k.planned}
    assert {(k.tag, k.build, k.kind) for k in keys if k.planned} == {(MAIN_TAG, BUILD, "chat")}


def test_own_files():
    assert fc.own_file(f"runs/cache/{MAIN_TAG}_confirm_heldout.jsonl") and fc.own_file(f"runs/cache/{MAIN_TAG}_confirm_heldout.jsonl", MAIN_TAG)
    assert fc.own_file(f"runs/confirm_heldout_runinfo_{MAIN_TAG}.jsonl", MAIN_TAG) and fc.own_file(f"results/confirm_heldout_summary_{MAIN_TAG}.json")
    assert not fc.own_file(f"runs/cache/{MAIN_TAG}_confirm_heldout.jsonl", OTHER_TAG)
    assert not fc.own_file(f"runs/cache/{MAIN_TAG}_confirm_dev.jsonl") and not fc.own_file(f"runs/cache/{MAIN_TAG}.jsonl")
    assert not fc.own_file(f"runs/cache/old/{MAIN_TAG}_confirm_heldout.jsonl.gz") and not fc.own_file("runs/queue.log")


# -------------------------------------------------------------------------------------------- plan, protocol and git
def test_a_differing_stored_plan_fails(tmp_path, capsys):
    plan = {"sha256": "a" * 64, "body": {"split": "heldout", "think": (12, 2400), "code_sha256": {"x.py": "1", "y.py": "2"}}}
    path = tmp_path / "confirm_plan_heldout.json"
    assert fc.stored_plan_state(path, plan) == ("none yet", None)
    path.write_text(json.dumps(plan, indent=1, sort_keys=True))
    assert fc.stored_plan_state(path, plan) == (f"{'a' * 64} (the same)", None)

    stored = {"sha256": "b" * 64, "body": {**plan["body"], "code_sha256": {"x.py": "1", "y.py": "CHANGED"}}}
    path.write_text(json.dumps(stored))
    text, why = fc.stored_plan_state(path, plan)
    assert why == "the stored plan differs from the plan computed now" and "DIFFERENT" in text and "code_sha256.y.py" in text
    assert fc.verdict([why]) == 1
    assert capsys.readouterr().out.strip() == "FREEZE CHECK: FAIL (the stored plan differs from the plan computed now)"

    path.write_text(json.dumps({**stored, "sha256": "a" * 64}))  # the hash of the plan computed now on another body
    assert fc.stored_plan_state(path, plan)[1] == "the stored plan file does not agree with its own hash"
    path.write_text("{not json")
    assert fc.stored_plan_state(path, plan)[1] == "the stored plan file cannot be read"


def test_differences_name_the_fields():
    a = {"stages": {"items": {"n": 1, "requests": "x"}, "sweep": {"n": 2}}, "format": "v3m"}
    b = {"stages": {"items": {"n": 1, "requests": "y"}}, "format": "v3m", "new": 1}
    assert fc.differences(a, b) == ["new", "stages.items.requests", "stages.sweep"]
    assert fc.differences(a, fc.as_stored(a)) == []


def test_a_frozen_protocol_that_names_another_plan_fails():
    sha = "a" * 64
    assert fc.freeze_reason(False, None, False, sha) is None  # a draft
    assert fc.freeze_reason(True, sha, True, sha) is None  # frozen under the plan computed now
    assert fc.freeze_reason(True, "b" * 64, True, sha) == "the frozen protocol names another plan hash than the one computed now"
    assert fc.freeze_reason(False, None, True, sha) == "the protocol carries the frozen mark without a plan hash that the lock reads"


def test_hashed_files_that_are_not_committed_are_named(tmp_path):
    def git(*args):
        return subprocess.run(["git", "-C", str(tmp_path), "-c", "user.name=t", "-c", "user.email=t@example.invalid", "-c", "commit.gpgsign=false",
                               "-c", "core.hooksPath=/dev/null", *args], capture_output=True, text=True)  # fmt: skip

    if git("init", "-q").returncode != 0:
        pytest.skip("git is not available")
    files = ["src/a.py", "src/b.py", "docs/PROTOCOL.md", "benchmark/plan.json", "ignored.json"]
    assert fc.uncommitted(tmp_path, files[:1]) == ("", {"src/a.py": "missing"})  # no commit yet
    for f in files[:3]:
        write(tmp_path / f, "1\n")
    write(tmp_path / ".gitignore", "ignored.json\n")
    git("add", ".")
    assert git("commit", "-q", "-m", "first").returncode == 0
    head, state = fc.uncommitted(tmp_path, files[:3])
    assert len(head) == 40 and state == {}
    write(tmp_path / "src" / "b.py", "2\n")  # changed
    write(tmp_path / "docs" / "PROTOCOL.md", "frozen\n")
    git("add", "docs/PROTOCOL.md")  # changed and staged
    write(tmp_path / "ignored.json", "{}\n")  # exists, and git ignores it
    assert fc.uncommitted(tmp_path, files)[1] == {
        "src/b.py": "changed since the last commit", "docs/PROTOCOL.md": "changed since the last commit", "benchmark/plan.json": "missing",
        "ignored.json": "not tracked by git",
    }  # fmt: skip


# ------------------------------------------------------------------------------------------------------- the keys
def test_offline_keys_are_the_harness_keys_and_nothing_is_sent(monkeypatch):
    def refuse(*args, **kwargs):
        raise AssertionError("a request was sent")

    monkeypatch.setattr(requests.Session, "request", refuse)
    monkeypatch.setattr(requests, "get", refuse)
    ident = ModelIdentity(tag=MAIN_TAG, sha256=MAIN_SHA, path="/a/b.gguf", server_build=BUILD, n_ctx=4096)
    off, srv = fc.Offline(ident), harness()
    assert off.chat_key(HELD_OUT, **CHAT) == srv.chat_key(HELD_OUT, **CHAT)
    assert off.render_key(HELD_OUT) == srv.request_key("/apply-template", {"messages": HELD_OUT, "chat_template_kwargs": {"enable_thinking": False}})
    assert off.render(HELD_OUT) == "" and off.sent[0] == "/apply-template"
    # the key of the completion request of a probe goes through the same replaced method
    assert off.first_token_key(HELD_OUT, 30, "{") == off.request_key("/completion", off._first_token_body(HELD_OUT, 30, "{"))


def test_only_the_hash_of_the_weights_and_the_build_enter_a_key():
    base = {"tag": "a", "sha256": "f" * 64, "path": "/x/a.gguf", "server_build": "b1", "n_ctx": 4096}
    key = fc.Offline(ModelIdentity(**base)).chat_key(HELD_OUT)
    for field, value in (("tag", "b"), ("path", "/y/b.gguf"), ("n_ctx", 8192)):
        assert fc.Offline(ModelIdentity(**{**base, field: value})).chat_key(HELD_OUT) == key
    for field, value in (("sha256", "e" * 64), ("server_build", "b2")):
        assert fc.Offline(ModelIdentity(**{**base, field: value})).chat_key(HELD_OUT) != key
    idents = fc.identities(CF, ["b1", "b2"])
    assert [i.tag for i in idents[:2]] == [MAIN_TAG, MAIN_TAG] and len(idents) == 2 * len(KNOWN_MODELS)
    assert {(i.sha256, i.tag) for i in idents} == set(KNOWN_MODELS.values()) and idents[0].path.endswith(f"/models/{MAIN_FILE}")


def test_which_keys_the_plan_makes():
    probe = fc.Request("probes", "p", HELD_OUT, None, others=True)
    main_only = fc.Request("sweep", "s", DEVELOPMENT, None)
    chat = fc.Request("items", "c", HELD_OUT, CHAT)  # the same conversation as the probe
    keys = reserved_keys(probe, main_only, chat)
    hits, counts = fc.key_hits({}, keys)
    assert hits == [] and sum(counts.values()) == 3 + 3 + 3  # the rendering of the chat conversation is the probe's, counted once
    planned = {(k.tag, k.kind, k.stage) for k in keys if k.planned}
    assert planned == {(MAIN_TAG, "rendering", "probes"), (MAIN_TAG, "rendering", "sweep"), (MAIN_TAG, "chat", "items"),
                       (OTHER_TAG, "rendering", "probes"), ("medgemma2-e4b-udq4kxl", "rendering", "probes")}  # fmt: skip
    assert counts[(MAIN_TAG, BUILD, True, "rendering", "probes")] == 1 and counts[(MAIN_TAG, BUILD, False, "rendering", "items")] == 0


def test_other_earlier_answers_are_the_eleven_that_differ_from_the_reference():
    from clinrevise import render
    from clinrevise.formats import FORMATS

    ref = {"lower": 2.0, "upper": 9.5, "required": 3.6, "lower_meets_required": False, "upper_below_required": False, "decision": "insufficient"}
    original, render.reference_response = render.reference_response, lambda sc, p, v: dict(ref)
    try:
        texts = [t for earlier in fc.other_earlier_answers() for t in (earlier("v3m", None, None) or [])]
    finally:
        render.reference_response = original
    assert len(texts) == len(set(texts)) == 11 and FORMATS["v3m"].text(ref) not in texts
    assert all(t.startswith('{"lower": 2.0, "upper": 9.5, "required": 3.6, "lower_condition": "2.0 >= 3.6"') for t in texts)


# --------------------------------------------------------------------------------- records of the rehearsal, if present
def test_on_records_of_the_rehearsal():
    """A development item of the rehearsal, rebuilt from the benchmark: its chat key is the key in the result row, the
    rendering key of its probe is a record of the cache, and that record holds the topic's description in one of the
    stored forms although the description has a character outside ASCII.
    """
    from clinrevise import plans
    from clinrevise.runner import _chat_kwargs
    from clinrevise.scenarios import build_scenarios
    from clinrevise.topics import eligible_topics

    rows_path = ROOT / "runs" / f"confirm_dev_items_{MAIN_TAG}.jsonl"
    cache_path = ROOT / "runs" / "cache" / f"{MAIN_TAG}_confirm_dev.jsonl"
    if not rows_path.exists() or not cache_path.exists():
        pytest.skip("the rehearsal's files are not here")
    rows = {r["call_id"]: r for r in map(json.loads, open(rows_path, encoding="utf-8"))}
    topic = next(t for t in eligible_topics() if t.topic_id == 82)  # its description holds a no-break space
    assert topic.split == "dev" and any(ord(ch) > 126 for ch in topic.description)
    kind = next(cid.split("|")[0].split("-", 1)[1] for cid in rows if cid.startswith("T82-"))
    (scenario,) = build_scenarios(topic, None, (kind,))
    call = next(c for c in plans.calls_fresh([(topic, scenario)], (1,)) if c.call_id in rows)

    cache = {}
    with open(cache_path, "rb") as fh:
        for line in fh:
            if (m := fc.KEY.search(line)) and m.start() == 1:
                cache[m.group(1).decode()] = line
    row = rows[call.call_id]
    build = json.loads(cache[row["key"]])["result"]["system_fingerprint"]  # the build the rehearsal ran under, as its record names it
    off = fc.Offline(ModelIdentity(tag=MAIN_TAG, sha256=MAIN_SHA, path="unused", server_build=build, n_ctx=4096))
    assert off.chat_key(call.messages, **_chat_kwargs(call)) == row["key"]

    rendering = cache[off.render_key(call.messages)]  # the probes of this item rendered the same conversation
    assert any(form in rendering for form in fc.stored_forms(topic.description))
    assert topic.description in json.loads(rendering)["result"]["prompt"]

    # and the search itself finds the description in the cache, in a prompt file of the activation tool, and no held-out id
    scan = fc.Scan()
    target = fc.Target(lines={topic.description: "description of development topic 82"}, topic_ids=frozenset({82}), kinds=(kind,))
    needles = {form: what for text, what in target.lines.items() for form in fc.stored_forms(text)}
    fc.scan_file(cache_path, "cache.jsonl", scan, needles, {}, fc.id_finder(target.topic_ids, target.kinds))
    fc.scan_file(rows_path, "rows.jsonl", scan, needles, {}, fc.id_finder(target.topic_ids, target.kinds))
    assert len(scan.evidence["cache.jsonl"]["text"]) >= 12 and set(scan.evidence["cache.jsonl"]) == {"text"}  # a cache names no topic
    assert len(scan.evidence["rows.jsonl"]["id"]) == sum(1 for cid in rows if cid.startswith("T82-"))
    assert [f for f, _ in scan.where[row["key"]]] == ["cache.jsonl", "rows.jsonl"] and scan.cache_records["cache.jsonl"] == len(cache)
    n_cache, n_row = (n for _, n in scan.where[row["key"]])  # the lines the search names are the record and the row
    assert cache_path.read_bytes().split(b"\n")[n_cache - 1] + b"\n" == cache[row["key"]]
    assert json.loads(rows_path.read_bytes().split(b"\n")[n_row - 1])["call_id"] == call.call_id
