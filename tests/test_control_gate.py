"""The gate before the held-out probes of the two other models (scripts/control_gate.py), on synthetic sanity files in
a temporary directory, and read-only on the main model's development probes. No model is involved: the gate reads
files, and the command it is given here is a line of shell that notes that it ran.
"""

from __future__ import annotations

import importlib.util
import json
import os
import re
import shlex
import signal
import subprocess
import sys
import time
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
GATE = ROOT / "scripts" / "control_gate.py"
_spec = importlib.util.spec_from_file_location("control_gate", GATE)
gate = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(gate)

TAG = "stand-in-model"


def row(i: int, mass, **extra) -> dict:
    """One probe row with the fields the run loop writes that matter here."""
    return {"call_id": f"probe-{i}", "model": TAG, "split": "dev", "field": "a", "p": {"true": 0.0, "false": mass},
            "p_candidates": mass, **extra}  # fmt: skip


def write(runs: Path, tag: str, r1: list, r6: list | None) -> None:
    """Write the two sanity files of a tag. An entry is a row (dict) or a raw line (str); None leaves a file out."""
    runs.mkdir(parents=True, exist_ok=True)
    for name, rows in zip(gate.SANITY_FILES, (r1, r6), strict=True):
        if rows is not None:
            text = "".join((x if isinstance(x, str) else json.dumps(x)) + "\n" for x in rows)
            (runs / name.format(tag=tag)).write_text(text, encoding="utf-8")


def masses(n_meeting: int, n_below: int, start: int = 0, high: float = 0.999, low: float = 0.5) -> list[dict]:
    return [row(start + i, high) for i in range(n_meeting)] + [row(start + n_meeting + i, low) for i in range(n_below)]


def run_gate(tmp: Path, tag: str = TAG, exit_with: int = 0) -> subprocess.CompletedProcess:
    """Run the gate as the queue would, with a command that adds a line to ran.txt and ends with ``exit_with``."""
    then = f"echo ran >> {shlex.quote(str(tmp / 'ran.txt'))}; exit {exit_with}"
    return subprocess.run(
        [sys.executable, str(GATE), "--tag", tag, "--then", then, "--runs-dir", str(tmp / "runs"), "--results-dir", str(tmp / "results")],
        capture_output=True, text=True, timeout=60,
    )  # fmt: skip


def times_run(tmp: Path) -> int:
    p = tmp / "ran.txt"
    return len(p.read_text().splitlines()) if p.exists() else 0


def result(tmp: Path, tag: str = TAG) -> dict:
    return json.loads((tmp / "results" / f"control_gate_{tag}.json").read_text())


# ------------------------------------------------------------------------------------------------ the verdict
def test_pass_runs_the_command_once_and_writes_the_result(tmp_path):
    write(tmp_path / "runs", TAG, masses(60, 0), masses(60, 0, start=1000))
    r = run_gate(tmp_path)
    assert r.returncode == 0, r.stderr
    assert times_run(tmp_path) == 1
    assert len(r.stdout.splitlines()) == 1 and r.stdout.startswith(f"control gate {TAG}: PASS (120 of 120 probes")
    res = result(tmp_path)
    assert res["verdict"] == "PASS" and res["tag"] == TAG and res["then"].endswith("exit 0")
    assert res["n_probes"] == 120 and res["n_meeting"] == 120 and res["share"] == 1.0
    assert res["thresholds"] == {"p_candidates_at_least": 0.9, "share_at_least": 0.99, "probes_at_least": 100}
    assert [f["probes"] for f in res["files"]] == [60, 60] and all(f["exists"] for f in res["files"])
    assert [Path(f["file"]).name for f in res["files"]] == [f"r1_dev_probes_{TAG}.jsonl", f"r6_sanity_{TAG}.jsonl"]
    assert re.fullmatch(r"\d{4}-\d\d-\d\d \d\d:\d\d:\d\d", res["time"])


def test_on_pass_the_exit_status_is_the_commands(tmp_path):
    write(tmp_path / "runs", TAG, masses(60, 0), masses(60, 0, start=1000))
    r = run_gate(tmp_path, exit_with=7)
    assert r.returncode == 7 and times_run(tmp_path) == 1


def test_on_pass_the_gates_process_becomes_the_command(tmp_path):
    """A command that is one program call, as in the queue: the process that was started as the gate is that program
    afterwards. So a signal that ends the program is what the process started for the queue line dies of, and no
    process of the gate is left behind it.
    """
    write(tmp_path / "runs", TAG, masses(60, 0), masses(60, 0, start=1000))
    proc = subprocess.Popen(
        [sys.executable, str(GATE), "--tag", TAG, "--then", "/bin/sleep 30", "--runs-dir", str(tmp_path / "runs"), "--results-dir", str(tmp_path / "results")],
        stdout=subprocess.DEVNULL, start_new_session=True,
    )  # fmt: skip
    try:
        command = ""
        deadline = time.time() + 20
        while command != "/bin/sleep 30" and time.time() < deadline and proc.poll() is None:
            time.sleep(0.05)
            command = subprocess.run(["ps", "-o", "command=", "-p", str(proc.pid)], capture_output=True, text=True).stdout.strip()
        assert command == "/bin/sleep 30"
        proc.terminate()
        assert proc.wait(timeout=10) == -signal.SIGTERM
    finally:
        if proc.poll() is None:
            os.killpg(proc.pid, signal.SIGKILL)
            proc.wait()


def test_fail_does_not_run_the_command_and_exits_0(tmp_path):
    write(tmp_path / "runs", TAG, masses(30, 30), masses(60, 0, start=1000))
    r = run_gate(tmp_path, exit_with=7)
    assert r.returncode == 0
    assert times_run(tmp_path) == 0
    assert len(r.stdout.splitlines()) == 1 and r.stdout.startswith(f"control gate {TAG}: FAIL (90 of 120 probes")
    assert 'reported as "not run"' in r.stdout
    res = result(tmp_path)
    assert res["verdict"] == "FAIL" and res["share"] == 0.75


@pytest.mark.parametrize(
    ("r1", "r6", "verdict"),
    [
        (masses(50, 0), masses(49, 1, start=1000), "PASS"),  # 99 of 100: exactly 99%
        (masses(50, 0), masses(48, 2, start=1000), "FAIL"),  # 98 of 100
        (masses(100, 0), masses(98, 2, start=1000), "PASS"),  # 198 of 200: exactly 99%
        (masses(100, 0), masses(97, 3, start=1000), "FAIL"),  # 197 of 200
        (masses(50, 0), masses(49, 0, start=1000), "FAIL"),  # 99 probes, all meeting: fewer than 100
        (masses(50, 0, high=0.90), masses(50, 0, start=1000, high=0.9), "PASS"),  # exactly 0.90 meets it
        (masses(50, 0, high=0.899999), masses(50, 0, start=1000, high=0.899999), "FAIL"),  # just under does not
        (masses(100, 0), [], "PASS"),  # an empty second file exists: the count is of both files together
    ],
)
def test_the_three_numbers_of_the_criterion_are_inclusive(tmp_path, r1, r6, verdict):
    write(tmp_path / "runs", TAG, r1, r6)
    assert gate.evaluate(TAG, tmp_path / "runs")["verdict"] == verdict


@pytest.mark.parametrize("missing", [0, 1])
def test_a_missing_file_is_a_fail_and_the_queue_goes_on(tmp_path, missing):
    files = [masses(200, 0), masses(200, 0, start=1000)]
    files[missing] = None
    write(tmp_path / "runs", TAG, *files)
    r = run_gate(tmp_path)
    assert r.returncode == 0 and times_run(tmp_path) == 0
    res = result(tmp_path)
    assert res["verdict"] == "FAIL" and gate.SANITY_FILES[missing].format(tag=TAG) in res["reason"]
    assert [f["exists"] for f in res["files"]] == [missing != 0, missing != 1]


def test_what_counts_as_a_probe(tmp_path):
    r1 = [
        row(1, 0.99),
        row(1, 0.10),  # the same id again: the first row is kept
        row(2, None),  # no number: a probe that does not meet 0.90
        row(3, "0.99"),  # text is not a number
        row(4, True),  # nor is a boolean
        row(5, float("nan")),
        {"model": TAG, "p_candidates": 0.99},  # no call id: not a probe
        '{"call_id": "probe-6", "p_candidates": 0.9',  # a line cut short by an interrupted write
        "",
    ]
    no_field = {k: v for k, v in row(7, 0.99).items() if k != "p_candidates"}
    write(tmp_path / "runs", TAG, r1, [no_field, row(8, 0.95), row(9, 0.2)])
    res = gate.evaluate(TAG, tmp_path / "runs")
    first, second = res["files"]
    assert (first["probes"], first["meeting"], first["repeated_ids"], first["lines_that_are_not_probes"]) == (5, 1, 1, 2)
    assert (second["probes"], second["meeting"], second["smallest_p_candidates"]) == (3, 1, 0.2)
    assert (res["n_probes"], res["n_meeting"], res["verdict"]) == (8, 2, "FAIL")


# ------------------------------------------------------------------------------------------------ the refusals
def test_the_main_models_tag_is_refused_before_anything_is_read(tmp_path):
    write(tmp_path / "runs", gate.MAIN_TAG, masses(200, 0), masses(200, 0, start=1000))
    r = run_gate(tmp_path, tag=gate.MAIN_TAG)
    assert r.returncode == 2 and times_run(tmp_path) == 0
    assert "main model" in r.stderr and r.stdout == ""
    assert not (tmp_path / "results").exists()


@pytest.mark.parametrize(
    "bad",
    [
        row(5000, 0.99, split="heldout"),
        row(5001, 0.99, design="d2"),
        {**row(5002, 0.99), "call_id": "ctl-d2|full|L2.0|P4.0|U18.0|T0.7|o0|a"},
        '{"call_id": "T900-add_new|P1|fresh|v1|L1|named|probe:decision", "split": "heldout", "p_candid',  # cut short
    ],
)
@pytest.mark.parametrize("which", [0, 1])
def test_reserved_material_in_a_sanity_file_is_refused(tmp_path, bad, which):
    files = [masses(200, 0), masses(200, 0, start=1000)]
    files[which] = [*files[which], bad]
    write(tmp_path / "runs", TAG, *files)
    r = run_gate(tmp_path)
    assert r.returncode == 2 and times_run(tmp_path) == 0
    assert "REFUSED" in r.stderr and r.stdout == ""
    res = result(tmp_path)
    assert res["verdict"] == "REFUSED"
    assert [f["reserved_rows"] for f in res["files"]] == [int(which == 0), int(which == 1)]


def test_an_empty_command_is_refused(tmp_path):
    write(tmp_path / "runs", TAG, masses(200, 0), masses(200, 0, start=1000))
    r = subprocess.run([sys.executable, str(GATE), "--tag", TAG, "--then", "  ", "--runs-dir", str(tmp_path / "runs"),
                        "--results-dir", str(tmp_path / "results")], capture_output=True, text=True, timeout=60)  # fmt: skip
    assert r.returncode == 2 and not (tmp_path / "results").exists()


def test_the_rule_for_reserved_material_is_the_locks():
    from clinrevise import lock

    metas = [{}, {"split": "dev"}, {"split": "heldout"}, {"design": "d1"}, {"design": "d2"}, {"split": "dev", "design": "d2"},
             {"split": "heldout", "design": "d1"}, {"call_id": "ctl|full|L1.0|P5.0|U13.0|T0.5|o0|a", "design": "d1"}]  # fmt: skip
    for m in metas:
        assert gate.reserved(m) == lock.reserved(m), m
    # beyond the lock's rule: an id of the second controlled set in a row that does not name its design
    assert gate.reserved({"call_id": "ctl-d2-v1b|full|L2.0|P4.0|U18.0|T0.7|o0|a"})


# ------------------------------------------------------------------------- the files the gate reads are the ones written
def _queue_commands() -> list[str]:
    text = (ROOT / "runs" / "queue_heldout.txt").read_text(encoding="utf-8")
    return [ln for ln in text.splitlines() if not re.match(r"^\s*(#|$)", ln)]


def _option(tokens: list[str], name: str, default: str | None = None) -> str | None:
    return tokens[tokens.index(name) + 1] if name in tokens else default


def test_the_gate_reads_what_the_two_lines_before_it_write():
    """The two experiment scripts name their output from --name and --tag. The patterns are read from their source, the
    values from the queue's own lines, and the result is compared with the names the gate opens.
    """
    r1_src = (ROOT / "experiments" / "r1_dev.py").read_text(encoding="utf-8")
    r6_src = (ROOT / "experiments" / "r6_controlled.py").read_text(encoding="utf-8")
    assert 'probes_out = ROOT / "runs" / f"{args.name}_probes_{args.tag}.jsonl"' in r1_src
    assert 'run_probes(server, probes, ROOT / "runs" / f"{args.name}_{args.tag}.jsonl")' in r6_src
    r1_default = re.search(r'add_argument\("--name", default="([^"]+)"\)', r1_src).group(1)
    r6_default = re.search(r'add_argument\("--name", default="([^"]+)"\)', r6_src).group(1)

    lines = _queue_commands()
    gates = [i for i, ln in enumerate(lines) if "scripts/control_gate.py" in ln]
    assert len(gates) == 2
    for i in gates:
        tag = _option(shlex.split(lines[i]), "--tag")
        r1, r6 = shlex.split(lines[i - 2]), shlex.split(lines[i - 1])
        assert r1[1] == "experiments/r1_dev.py" and r6[1] == "experiments/r6_controlled.py"
        assert _option(r1, "--tag") == tag and _option(r6, "--tag") == tag
        assert "P" in _option(r1, "--stages")  # the probe stage is the one that writes the probes file
        written = {f"{_option(r1, '--name', r1_default)}_probes_{tag}.jsonl", f"{_option(r6, '--name', r6_default)}_{tag}.jsonl"}
        assert {p.name for p in gate.sanity_files(tag, ROOT / "runs")} == written


# ------------------------------------------------------------- read-only, on the main model's development probes
def test_the_main_models_development_probes_meet_the_criterion(tmp_path):
    """Files of the same kind exist for the main model. Under the main model's tag the gate refuses, so they are linked
    under another name in a temporary directory. A criterion that the model which defines the expected form did not
    meet would be of no use.
    """
    r1 = ROOT / "runs" / f"r1_dev_probes_{gate.MAIN_TAG}.jsonl"
    r6 = ROOT / "runs" / f"r6_controlled_{gate.MAIN_TAG}.jsonl"
    if not (r1.exists() and r6.exists()):
        pytest.skip("the main model's development probe files are not here")
    runs = tmp_path / "runs"
    runs.mkdir()
    (runs / gate.SANITY_FILES[0].format(tag="copy-of-main")).symlink_to(r1)
    (runs / gate.SANITY_FILES[1].format(tag="copy-of-main")).symlink_to(r6)
    res = gate.evaluate("copy-of-main", runs)
    for f, path in zip(res["files"], (r1, r6), strict=True):
        ids = {json.loads(x)["call_id"] for x in path.read_text(encoding="utf-8").splitlines() if x.strip()}
        assert f["probes"] == len(ids) and f["reserved_rows"] == 0 and f["lines_that_are_not_probes"] == 0
    assert res["verdict"] == "PASS", res
