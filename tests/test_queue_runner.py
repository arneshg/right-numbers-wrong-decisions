"""The queue runner (scripts/queue_runner.sh), run for real on temporary queues, and the queue of the held-out run
(runs/queue_heldout.txt), read and checked without running any of its lines.

No test here starts a model server, signals a process outside the test or keeps the machine awake. The runner is
given a search path of two directories only: stand-ins for the commands that would do those things (pkill, curl,
nohup, caffeinate) and for the ones a test has to control (sleep, df, sysctl), and links to the few ordinary tools
the runner uses. A command that is in neither directory is not found. The runner keeps its own files beside the
queue file, which is in a temporary directory, so nothing under runs/ is touched.

Most tests set QUEUE_NO_SERVER=1, the runner's own switch for tests. The tests of what the runner does about the
server and about sleep leave it unset and look at what the stand-ins were asked to do.
"""

from __future__ import annotations

import ast
import importlib.util
import json
import os
import re
import shlex
import shutil
import signal
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
RUNNER = ROOT / "scripts" / "queue_runner.sh"
GATE = ROOT / "scripts" / "control_gate.py"
QUEUE = ROOT / "runs" / "queue_heldout.txt"
MAIN_TAG = "medgemma2-e4b-q4km"
DEFAULT_MODEL = str(ROOT.parent / "models" / "medgemma-2-E4B-it-Q4_K_M.gguf")
PYTHON = "../.venv/bin/python"  # as the queue's lines name it, relative to the directory the runner works in
INTERPRETER = os.path.abspath(sys.executable)  # the interpreter of this test run, without ".." in its path
TOOLS = ("awk", "basename", "bash", "cp", "date", "dirname", "mkdir", "mv", "rm", "seq", "tr", "wc")
STAGES = ("items", "sweep", "controlled", "probes", "seq", "recognition", "think")

_spec = importlib.util.spec_from_file_location("control_gate", GATE)
gate = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(gate)


def lines_of(text: str) -> list[str]:
    """The lines the runner acts on: not blank and not a comment (the pattern of its first_line)."""
    return [ln for ln in text.splitlines() if not re.match(r"^\s*(#|$)", ln)]


def option(tokens: list[str], name: str, default: str | None = None) -> str | None:
    return tokens[tokens.index(name) + 1] if name in tokens else default


def stand_ins(state: Path) -> dict[str, str]:
    """Shell scripts that take the place of the commands a test must not run for real, or has to control."""
    s = shlex.quote(str(state))
    pop = (
        "pop() { # print the first line of the file $1 and remove it if another line follows\n"
        "  local first rest l\n"
        '  { IFS= read -r first; rest=$(while IFS= read -r l; do echo "$l"; done); } < "$1"\n'
        '  echo "$first"\n'
        '  if [ -n "$rest" ]; then echo "$rest" > "$1"; fi\n'
        "}\n"
    )
    return {
        # notes the seconds asked for; really waits only as long as the file nap says, if it exists
        "sleep": f'#!/bin/bash\necho "$*" >> {s}/sleep.log\nif [ -e {s}/nap ]; then /bin/sleep "$(< {s}/nap)"; fi\nexit 0\n',
        # "df -k <volume>": a header and one line whose fourth field is the free space in KB, taken from the file df_mb
        "df": f"#!/bin/bash\n{pop}mb=$(pop {s}/df_mb)\necho 'Filesystem 1024-blocks Used Available Capacity iused ifree %iused Mounted on'\n"
              f'echo "/dev/stand-in 1 1 $((mb * 1024)) 1% 1 1 1% /System/Volumes/Data"\n',
        # "sysctl -n kern.memorystatus_vm_pressure_level": the level, taken from the file pressure
        "sysctl": f"#!/bin/bash\n{pop}pop {s}/pressure\n",
        # the health request: a server answers if the file server_up exists
        "curl": f"#!/bin/bash\necho \"$*\" >> {s}/curl.log\nif [ -e {s}/server_up ]; then echo '{{\"status\":\"ok\"}}'; fi\nexit 0\n",
        # stopping the server removes server_up; every call is noted
        "pkill": f'#!/bin/bash\necho "$*" >> {s}/pkill.log\nif [ "$*" = "-x llama-server" ]; then rm -f {s}/server_up; fi\nexit 0\n',
        # "nohup bash scripts/serve.sh <model> <port> <context>": notes the call and writes the model into server_up
        "nohup": f'#!/bin/bash\necho "$*" >> {s}/nohup.log\necho "$3" > {s}/server_up\n',
        "caffeinate": f'#!/bin/bash\necho "$*" >> {s}/caffeinate.log\n',
    }  # fmt: skip


STEP = """#!/bin/bash
# One step of a test queue: step.sh NAME [HOW]. It notes that it ran, which model the stand-ins report as served and
# whether SERVER_STOPPED exists, keeps a copy of the queue file as it is at that moment, and ends as HOW says.
S={state}
Q={queue}
D=$(dirname "$Q")
name=$1
how=${{2:-ok}}
n=0
if [ -e "$S/count_$name" ]; then read -r n < "$S/count_$name"; fi
n=$((n + 1))
echo "$n" > "$S/count_$name"
up=none
if [ -e "$S/server_up" ]; then read -r up < "$S/server_up"; fi
mark=no
if [ -e "$D/SERVER_STOPPED" ]; then mark=yes; cp "$D/SERVER_STOPPED" "$S/stopped_at_${{name}}_$n"; fi
echo "$name $n $up $mark" >> "$S/trace"
cp "$Q" "$S/queue_at_${{name}}_$n"
case "$how" in
  ok) exit 0 ;;
  fail) exit 3 ;;
  fail-once) if [ "$n" -eq 1 ]; then exit 3; fi; exit 0 ;;
  fail-until-flag) if [ -e "$S/flag" ]; then exit 0; fi; exit 3 ;;
  # what the governor leaves when it stops a step: its file, no server, and a step that died of a signal
  governor-stop) date > "$D/GOVERNOR_ABORTED"; rm -f "$S/server_up"; exit 143 ;;
  governor-stop-once) if [ "$n" -eq 1 ]; then date > "$D/GOVERNOR_ABORTED"; rm -f "$S/server_up"; exit 143; fi; exit 0 ;;
  *) echo "step.sh: unknown ending $how" >&2; exit 99 ;;
esac
"""

INNER = """#!/bin/bash
# Stands in for the program of a gate's --then command: one line for the call, then one line for each argument.
{{ echo CALL; for a in "$@"; do echo "$a"; done; }} >> {state}/inner.log
if [ -e {state}/inner_fails_once ]; then rm -f {state}/inner_fails_once; exit 1; fi
exit 0
"""

INTERPRETER_STAND_IN = """#!/bin/bash
# Stands in for the interpreter of a line of the held-out queue: notes the model the stand-ins report as served and
# the arguments (the script's name first), and prints one line, so that a report written by redirection has content.
up=none
if [ -e {state}/server_up ]; then read -r up < {state}/server_up; fi
echo "$up|$*" >> {state}/lines.log
echo "stand-in for $1"
"""


class Bench:
    """A temporary queue, the stand-ins, and what they recorded."""

    def __init__(self, tmp: Path):
        assert not re.search(r"\s", f"{tmp}{INTERPRETER}"), "the tests write these paths into queue lines unquoted"
        self.tmp = tmp
        self.state = tmp / "state"
        self.queue = tmp / "queue" / "queue.txt"
        self.stopped_mark = self.queue.parent / "SERVER_STOPPED"
        self.bin = tmp / "stand-ins"
        self.tools = tmp / "tools"
        for d in (self.state, self.queue.parent, self.bin, self.tools):
            d.mkdir()
        for name in TOOLS:
            real = shutil.which(name, path="/usr/bin:/bin:/usr/sbin:/sbin")
            assert real, f"{name} not found on this machine"
            (self.tools / name).symlink_to(real)
        for name, text in stand_ins(self.state).items():
            self._script(self.bin / name, text)
        self.step_script = self._script(tmp / "step.sh", STEP.format(state=shlex.quote(str(self.state)), queue=shlex.quote(str(self.queue))))
        self.inner_script = self._script(tmp / "inner.sh", INNER.format(state=shlex.quote(str(self.state))))
        self.interpreter_script = self._script(tmp / "interpreter.sh", INTERPRETER_STAND_IN.format(state=shlex.quote(str(self.state))))
        self.set("df_mb", [8000])
        self.set("pressure", [1])
        self.pid = None

    @staticmethod
    def _script(path: Path, text: str) -> Path:
        path.write_text(text, encoding="utf-8")
        path.chmod(0o755)
        return path

    def set(self, name: str, values: list) -> None:
        """What df (free MB) or sysctl (pressure level) report: one value for each call, the last one from then on."""
        (self.state / name).write_text("".join(f"{v}\n" for v in values), encoding="utf-8")

    def step(self, name: str, how: str = "ok") -> str:
        return f"bash {self.step_script} {name} {how}"

    def write_queue(self, lines: list[str]) -> None:
        self.queue.write_text("".join(ln + "\n" for ln in lines), encoding="utf-8")

    def check_harmless(self) -> None:
        """Every command of a test queue is a script of the temporary directory run by bash, or the gate reading and
        writing in that directory with such a command as its --then; and anything redirected goes there too. The
        runner works in the project's directory, where a relative path would name a real script or a
        real result.
        """
        text = self.queue.read_text(encoding="utf-8")
        assert "../" not in text
        for line in lines_of(text):
            if line.lstrip().startswith("@"):
                continue
            tokens = shlex.split(line)
            if tokens[:2] == [INTERPRETER, str(GATE)]:
                assert option(tokens, "--runs-dir") == str(self.tmp / "runs") and option(tokens, "--results-dir") == str(self.tmp / "results")
                tokens = shlex.split(option(tokens, "--then"))
            assert tokens[0] == "bash" and Path(tokens[1]).parent == self.tmp, line
            assert all(Path(tokens[i + 1]).is_relative_to(self.tmp) for i, t in enumerate(tokens) if t.startswith(">")), line

    def run(self, *, server: bool = False, tries: int | None = 3, timeout: float = 120.0) -> str:
        """Run the real runner on the queue and return what it printed. ``server``: leave QUEUE_NO_SERVER unset, so that
        the runner does what it would do about a server, to the stand-ins.
        """
        self.check_harmless()
        path = f"{self.bin}:{self.tools}"
        for name in ("pkill", "curl", "nohup", "sleep", "df", "sysctl"):
            assert shutil.which(name, path=path) == str(self.bin / name)
        assert shutil.which("llama-server", path=path) is None
        env = {"PATH": path, "HOME": str(self.tmp), "QUEUE_FILE": str(self.queue), "QUEUE_RETRY_WAIT": "1"}
        if tries is not None:
            env["QUEUE_MAX_TRIES"] = str(tries)
        if server:
            (self.state / "nap").write_text("0.02\n")  # the governor's loop must not spin
        else:
            env["QUEUE_NO_SERVER"] = "1"
        proc = subprocess.Popen(["/bin/bash", str(RUNNER)], env=env, cwd=self.tmp, stdout=subprocess.PIPE,
                                stderr=subprocess.STDOUT, text=True, start_new_session=True)  # fmt: skip
        self.pid = proc.pid
        try:
            out, _ = proc.communicate(timeout=timeout)
        except subprocess.TimeoutExpired:
            os.killpg(proc.pid, signal.SIGKILL)
            out, _ = proc.communicate()
            pytest.fail(f"the runner did not end within {timeout:.0f} s; it printed:\n{out}")
        assert proc.returncode == 0, out
        assert "command not found" not in out and "No such file" not in out, out
        return out

    # ---- what was recorded
    def trace(self) -> list[tuple[str, int, str, str]]:
        """(step, how many times it has run, the model served or "none", SERVER_STOPPED exists: yes or no)."""
        p = self.state / "trace"
        rows = [ln.split() for ln in p.read_text().splitlines()] if p.exists() else []
        return [(a, int(n), up, mark) for a, n, up, mark in rows]

    def ran(self) -> list[str]:
        return [name for name, *_ in self.trace()]

    def queue_at(self, name: str, n: int = 1) -> list[str]:
        """The lines of the queue at the moment step ``name`` ran for the n-th time."""
        return lines_of((self.state / f"queue_at_{name}_{n}").read_text(encoding="utf-8"))

    def stopped_at(self, name: str, n: int = 1) -> list[str]:
        """The lines kept in SERVER_STOPPED at the moment step ``name`` ran for the n-th time."""
        return (self.state / f"stopped_at_{name}_{n}").read_text(encoding="utf-8").splitlines()

    def left(self) -> list[str]:
        return lines_of(self.queue.read_text(encoding="utf-8"))

    def log(self, name: str) -> list[str]:
        p = self.state / f"{name}.log"
        return p.read_text().splitlines() if p.exists() else []

    # ---- the gate
    def sanity_files(self, tag: str, mass: float = 0.99, extra: dict | None = None) -> None:
        """The two files the gate reads for ``tag``, 60 synthetic probes each, in a temporary directory."""
        runs = self.tmp / "runs"
        runs.mkdir(exist_ok=True)
        for k, name in enumerate(gate.SANITY_FILES):
            rows = [{"call_id": f"file{k}-probe-{i}", "split": "dev", "p_candidates": mass} for i in range(60)]
            rows += [extra] if extra and k == 0 else []
            (runs / name.format(tag=tag)).write_text("".join(json.dumps(r) + "\n" for r in rows), encoding="utf-8")

    def gate_line(self, line: str, inner_program: str | None = None) -> tuple[str, list[str]]:
        """A gate line of the queue with two programs replaced and everything else kept, its quoting included: the gate
        reads and writes in the temporary directory, and the program of its --then command is a stand-in.
        Returns the line and the arguments the stand-in should receive.
        """
        outer, inner = f"{PYTHON} scripts/control_gate.py", f"{PYTHON} experiments/confirm.py"
        assert line.startswith(outer) and line.count(outer) == 1 and line.count(inner) == 1
        new = line.replace(outer, f"{INTERPRETER} {GATE} --runs-dir {self.tmp / 'runs'} --results-dir {self.tmp / 'results'}")
        new = new.replace(inner, inner_program or f"bash {self.inner_script}")
        then = option(shlex.split(line), "--then")
        return new, shlex.split(then)[2:]

    def inner_calls(self) -> list[list[str]]:
        calls: list[list[str]] = []
        for ln in self.log("inner"):
            if ln == "CALL":
                calls.append([])
            else:
                calls[-1].append(ln)
        return calls

    def gate_result(self, tag: str) -> dict:
        return json.loads((self.tmp / "results" / f"control_gate_{tag}.json").read_text())


@pytest.fixture
def bench(tmp_path) -> Bench:
    return Bench(tmp_path)


# ------------------------------------------------------------------------------- steps: success, failure, retry
def test_a_step_is_removed_only_after_it_has_succeeded(bench):
    a, b, c = bench.step("a"), bench.step("b"), bench.step("c")
    bench.write_queue(["# a comment stays in the file", a, "", b, c])
    out = bench.run()
    assert bench.ran() == ["a", "b", "c"]
    # while a step runs it is still the head of the queue; the steps before it are gone, those after it are there
    assert bench.queue_at("a") == [a, b, c]
    assert bench.queue_at("b") == [b, c]
    assert bench.queue_at("c") == [c]
    assert bench.left() == []
    assert bench.queue.read_text() == "# a comment stays in the file\n\n"
    for line in (a, b, c):
        assert out.count(f"START {line}") == 1 and out.count(f"END rc=0 {line}") == 1
    assert "queue runner finished (remaining lines: 0)" in out and "QUEUE STOPPED" not in out


def test_a_failing_step_is_tried_again_then_stays_at_the_head_and_nothing_after_it_runs(bench):
    a, bad, c = bench.step("a"), bench.step("bad", "fail"), bench.step("c")
    bench.write_queue([a, bad, c])
    out = bench.run(tries=3)
    assert bench.ran() == ["a", "bad", "bad", "bad"]
    assert bench.left() == [bad, c]
    assert bench.queue_at("bad", 3) == [bad, c]
    assert out.count(f"END rc=3 {bad}") == 3
    assert "running the step again (attempt 2 of 3)" in out and "running the step again (attempt 3 of 3)" in out
    assert "QUEUE STOPPED: a step failed 3 times and stays at the head of the queue" in out
    assert "queue runner finished (remaining lines: 2)" in out
    assert bench.log("sleep") == ["1", "1"]  # QUEUE_RETRY_WAIT between two tries, nothing after the last


def test_without_QUEUE_MAX_TRIES_a_step_is_tried_six_times(bench):
    bad = bench.step("bad", "fail")
    bench.write_queue([bad])
    out = bench.run(tries=None)
    assert bench.ran() == ["bad"] * 6
    assert "QUEUE STOPPED: a step failed 6 times and stays at the head of the queue" in out


def test_a_step_that_fails_once_is_run_again_and_the_queue_goes_on(bench):
    flaky, after = bench.step("flaky", "fail-once"), bench.step("after")
    bench.write_queue([flaky, after])
    out = bench.run()
    assert bench.ran() == ["flaky", "flaky", "after"]
    assert bench.queue_at("flaky", 2) == [flaky, after]  # still at the head when it is run again
    assert bench.left() == [] and "QUEUE STOPPED" not in out


def test_a_line_with_a_backslash_is_removed_after_it_succeeds(bench):
    """The runner used to hand the line to awk with -v, which reads a backslash as an escape: such a line never matched
    itself, stayed at the head after it had succeeded, and was run again without end.
    """
    tricky = bench.step("tricky") + r" 'a\tb' c\\d \"e"
    after = bench.step("after")
    bench.write_queue([tricky, after])
    bench.run(timeout=30)
    assert bench.ran() == ["tricky", "after"] and bench.left() == []


# ------------------------------------------------------------------------------------------------- directives
def test_stop_and_server_lines_are_consumed_in_order(bench):
    a, b, c, d = (bench.step(x) for x in "abcd")
    server = "@server /stand-in/models/other.gguf 2048"
    queue = [a, "@stop", b, server, c, "@stop  ", d]  # blanks after @stop are accepted
    bench.write_queue(queue)
    out = bench.run()
    assert bench.ran() == ["a", "b", "c", "d"]
    assert bench.queue_at("a") == queue
    assert bench.queue_at("b") == queue[2:]
    assert bench.queue_at("c") == queue[4:]
    assert bench.queue_at("d") == queue[6:]
    # SERVER_STOPPED exists from an @stop line to the next @server line and holds the lines in between
    assert [(name, mark) for name, _, _, mark in bench.trace()] == [("a", "no"), ("b", "yes"), ("c", "no"), ("d", "yes")]
    assert bench.stopped_at("b") == [b] and bench.stopped_at("d") == [d]
    assert out.count("@stop: the model server is stopped") == 2
    assert bench.left() == [] and not bench.stopped_mark.exists()  # an emptied queue ends the stopped state
    # with QUEUE_NO_SERVER nothing that touches a server or the machine's sleep is called
    assert [bench.log(name) for name in ("pkill", "curl", "nohup", "caffeinate")] == [[], [], [], []]


@pytest.mark.parametrize("bad", ["@Stop", "@stop now", "@server", "@pause 5", "  @stop"])
def test_a_line_that_is_not_a_known_directive_stops_the_queue_and_is_not_run(bench, bad):
    a, b = bench.step("a"), bench.step("b")
    bench.write_queue([a, bad, b])
    out = bench.run()
    assert bench.ran() == ["a"] and bench.left() == [bad, b]
    assert f"QUEUE STOPPED: not a directive the runner knows, and not run: {bad}" in out
    assert "START " + bad not in out


# ---------------------------------------------------------------------- the gate lines of the held-out queue
def gate_lines() -> list[str]:
    return [ln for ln in lines_of(QUEUE.read_text(encoding="utf-8")) if "scripts/control_gate.py" in ln]


@pytest.mark.parametrize("which", [0, 1])
def test_a_gate_line_of_the_heldout_queue_runs_its_inner_command_exactly_once(bench, which):
    """The line is the queue's own, with the gate pointed at a temporary directory and a stand-in for the program of the
    inner command. The runner hands it to ``bash -c``; the gate hands its --then to ``bash -c`` again.
    """
    line = gate_lines()[which]
    tag = option(shlex.split(line), "--tag")
    test_line, inner_args = bench.gate_line(line)
    model = option(inner_args, "--model")
    assert inner_args == ["--split", "heldout", "--fmt", "v3m", "--model", model, "--tag", tag, "--v1-only", "--stage", "probes", "controlled"]
    bench.sanity_files(tag)  # 120 probes at 0.99: the gate passes
    after = bench.step("after")
    bench.write_queue([test_line, after])
    out = bench.run()
    assert bench.inner_calls() == [inner_args]
    assert bench.ran() == ["after"] and bench.left() == []
    assert f"control gate {tag}: PASS" in out and out.count(f"END rc=0 {test_line}") == 1
    assert bench.gate_result(tag)["verdict"] == "PASS"


def test_a_gate_line_whose_inner_command_fails_is_run_again_as_a_whole(bench):
    line = gate_lines()[0]
    tag = option(shlex.split(line), "--tag")
    test_line, inner_args = bench.gate_line(line)
    bench.sanity_files(tag)
    (bench.state / "inner_fails_once").write_text("")
    bench.write_queue([test_line, bench.step("after")])
    out = bench.run()
    assert bench.inner_calls() == [inner_args, inner_args]  # once for each try of the line
    assert out.count(f"END rc=1 {test_line}") == 1 and out.count(f"END rc=0 {test_line}") == 1
    assert bench.ran() == ["after"] and bench.left() == []


def test_a_gate_that_fails_runs_nothing_and_the_queue_goes_on(bench):
    line = gate_lines()[1]
    tag = option(shlex.split(line), "--tag")
    test_line, _ = bench.gate_line(line)
    bench.sanity_files(tag, mass=0.5)
    bench.write_queue([test_line, bench.step("next-model")])
    out = bench.run()
    assert bench.inner_calls() == []
    assert bench.ran() == ["next-model"] and bench.left() == []
    assert f"control gate {tag}: FAIL" in out and out.count(f"END rc=0 {test_line}") == 1
    assert bench.gate_result(tag)["verdict"] == "FAIL"


def test_a_gate_that_refuses_keeps_its_line_at_the_head(bench):
    line = gate_lines()[0]
    tag = option(shlex.split(line), "--tag")
    test_line, _ = bench.gate_line(line)
    bench.sanity_files(tag, extra={"call_id": "reserved-row", "split": "heldout", "p_candidates": 0.99})
    after = bench.step("after")
    bench.write_queue([test_line, after])
    out = bench.run(tries=2)
    assert bench.inner_calls() == [] and bench.ran() == []
    assert bench.left() == [test_line, after]
    assert out.count(f"END rc=2 {test_line}") == 2 and "QUEUE STOPPED: a step failed 2 times" in out
    assert bench.gate_result(tag)["verdict"] == "REFUSED"


# ------------------------------------------------------------------------ after the governor has stopped a step
WAITING = "the governor stopped this step; waiting until memory pressure is below critical and free disk is at least 3000 MB at 8 checks in a row (15 s apart)"
CALM = "memory pressure is below critical and free disk is at least 3000 MB; this has to hold at 8 checks in a row"
LOW_DISK = "free disk (1000 MB, limit 3000 MB)"
PRESSURE = "memory pressure (level 4, critical)"


@pytest.mark.parametrize(
    ("free_mb", "level", "waits_for", "checks", "waited_for"),
    [
        # free disk under the governor's limit at the first five checks, then 8 calm ones
        ([1000] * 5 + [8000], [1], [LOW_DISK, CALM], 13, LOW_DISK),
        # critical memory pressure at the first three checks
        ([8000], [4, 4, 4, 1], [PRESSURE, CALM], 11, PRESSURE),
        # both, then free disk alone: a line whenever what holds the queue changes
        ([1000] * 4 + [8000], [4, 4, 1], [f"{PRESSURE} and {LOW_DISK}", LOW_DISK, CALM], 12, LOW_DISK),
        # exactly at the limit is enough; nothing to wait for but the 8 checks themselves
        ([3000], [1], [CALM], 8, "nothing, both conditions held from the first check"),
        # one megabyte under it is not
        ([2999, 2999, 3000], [1], ["free disk (2999 MB, limit 3000 MB)", CALM], 10, "free disk (2999 MB, limit 3000 MB)"),
    ],
)
def test_after_a_governor_stop_the_runner_waits_for_memory_pressure_and_for_free_disk(bench, free_mb, level, waits_for, checks, waited_for):
    stopped, after = bench.step("stopped", "governor-stop-once"), bench.step("after")
    bench.write_queue([stopped, after])
    bench.set("df_mb", free_mb)
    bench.set("pressure", level)
    out = bench.run()
    assert bench.ran() == ["stopped", "stopped", "after"] and bench.left() == []
    said = [ln.split("] ", 1)[1] for ln in out.splitlines() if ln.startswith("=== [")]
    first, last = said.index(WAITING), said.index("running the step again (attempt 2 of 3); it resumes where it stopped")
    seconds = 15 * (checks - 1)
    expected = [f"waiting for: {w}" if w != CALM else CALM for w in waits_for]
    assert said[first + 1 : last] == [*expected, f"calm at 8 checks in a row after {seconds} s; waited for: {waited_for}"]
    assert bench.log("sleep") == ["15"] * (checks - 1)  # 15 seconds between two checks; no other wait before the retry


def test_the_wait_ends_after_an_hour_of_checks_and_the_log_says_what_did_not_clear(bench):
    stopped, after = bench.step("stopped", "governor-stop"), bench.step("after")
    bench.write_queue([stopped, after])
    bench.set("df_mb", [1000])
    out = bench.run()
    assert bench.ran() == ["stopped"]  # not run again: the disk never had the room
    assert bench.left() == [stopped, after]
    assert bench.log("sleep") == ["15"] * 240  # 240 checks 15 seconds apart: the hour
    assert f"gave up after an hour of checks; last held by: {LOW_DISK}" in out
    assert f"QUEUE STOPPED: after the governor stopped a step, an hour of checks passed without 8 calm ones in a row; last held by: {LOW_DISK}" in out


# ----------------------------------------------- what the runner does about the server and about sleep (stand-ins)
def serve(model: str, context: int = 4096) -> str:
    return f"bash scripts/serve.sh {model} 8089 {context}"


def test_no_server_is_started_between_stop_and_the_next_server_line(bench):
    a, b, c, d, e = (bench.step(x) for x in "abcde")
    bench.write_queue([a, "@server /stand-in/second.gguf", b, "@stop", c, d, "@server /stand-in/third.gguf 8192", e])
    out = bench.run(server=True)
    # the model the stand-ins report as served while each step runs, and whether SERVER_STOPPED exists
    assert [(name, up, mark) for name, _, up, mark in bench.trace()] == [
        ("a", DEFAULT_MODEL, "no"), ("b", "/stand-in/second.gguf", "no"), ("c", "none", "yes"), ("d", "none", "yes"),
        ("e", "/stand-in/third.gguf", "no"),
    ]  # fmt: skip
    assert bench.log("nohup") == [serve(DEFAULT_MODEL), serve("/stand-in/second.gguf"), serve("/stand-in/third.gguf", 8192)]
    # the server is stopped before each of the three starts and once for @stop, and nothing else is signalled
    assert bench.log("pkill") == ["-CONT -x llama-server", "-x llama-server"] * 4
    assert bench.stopped_at("c") == [c, d]  # the block that @stop governs: up to the next @server line
    assert bench.left() == [] and not bench.stopped_mark.exists()
    assert "QUEUE STOPPED" not in out


def test_a_runner_started_again_after_stop_does_not_load_a_model(bench):
    first, second = bench.step("first", "ok"), bench.step("second", "fail-until-flag")
    bench.write_queue(["@stop", first, second])
    out = bench.run(server=True, tries=2)
    assert "QUEUE STOPPED: a step failed 2 times" in out and bench.left() == [second]
    assert bench.stopped_mark.read_text().splitlines() == [first, second]
    assert "the model server is stopped. A runner started again goes on without one" in out

    (bench.state / "flag").write_text("")  # what made the step fail is repaired; the runner is started again
    out = bench.run(server=True, tries=2)
    assert f"the head of the queue is one of the lines that followed @stop ({bench.stopped_mark})" in out
    assert [(name, up) for name, _, up, _ in bench.trace()] == [("first", "none")] + [("second", "none")] * 3
    assert bench.log("nohup") == []  # no server was started in either run
    assert bench.left() == [] and not bench.stopped_mark.exists()

    later = bench.step("later")  # a queue filled again after it was emptied gets the default model as before
    bench.write_queue([later])
    bench.run(server=True)
    assert bench.trace()[-1] == ("later", 1, DEFAULT_MODEL, "no")
    assert bench.log("nohup") == [serve(DEFAULT_MODEL)]


def stop_inside_a_block(bench) -> str:
    """Leave the state of a queue that stopped after @stop: the failed line at the head, SERVER_STOPPED naming it."""
    failed = bench.step("analysis", "fail")
    bench.write_queue(["@stop", failed])
    bench.run(server=True, tries=1)
    assert bench.left() == [failed] and bench.stopped_mark.read_text().splitlines() == [failed]
    return failed


def test_a_queue_installed_again_from_the_top_is_not_run_without_a_server(bench):
    """SERVER_STOPPED is left behind by a queue that stopped after @stop. It must not keep the server down for a queue
    that begins with a step that needs the model.
    """
    failed = stop_inside_a_block(bench)
    stage = bench.step("stage")
    bench.write_queue([stage, "@stop", failed.replace(" fail", " ok")])
    out = bench.run(server=True)
    assert f"{bench.stopped_mark} removed: the head of the queue is not one of its lines; the default model is served" in out
    assert [(name, up) for name, _, up, _ in bench.trace()][1:] == [("stage", DEFAULT_MODEL), ("analysis", "none")]
    assert bench.left() == [] and not bench.stopped_mark.exists()


@pytest.mark.parametrize("stop_put_back", [False, True])
def test_after_a_line_of_the_block_was_changed_the_server_stays_down_only_if_stop_is_put_back(bench, stop_put_back):
    stop_inside_a_block(bench)
    changed = bench.step("changed")
    bench.write_queue(["@stop", changed] if stop_put_back else [changed])
    bench.run(server=True)
    assert bench.trace()[-1][:3] == ("changed", 1, "none" if stop_put_back else DEFAULT_MODEL)
    assert bench.log("nohup") == ([] if stop_put_back else [serve(DEFAULT_MODEL)])
    assert bench.left() == [] and not bench.stopped_mark.exists()


@pytest.mark.parametrize(
    ("directive", "served", "starts"),
    [
        ("@server /stand-in/other.gguf", "/stand-in/other.gguf", [serve("/stand-in/other.gguf")] * 2),  # the block's model, again
        ("@stop", "none", []),  # and after @stop no server, also for the step that is run again
    ],
)
def test_a_step_run_again_after_a_governor_stop_gets_the_server_of_its_block(bench, directive, served, starts):
    stopped, after = bench.step("stopped", "governor-stop-once"), bench.step("after")
    bench.write_queue([directive, stopped, after])
    out = bench.run(server=True)
    assert [(name, up) for name, _, up, _ in bench.trace()] == [("stopped", served)] * 2 + [("after", served)]
    assert bench.log("nohup") == starts
    assert "calm at 8 checks in a row after 105 s" in out and bench.left() == []


def test_caffeinate_is_started_for_the_runners_own_process(bench):
    bench.write_queue([bench.step("a")])
    out = bench.run(server=True)
    assert bench.log("caffeinate") == [f"-i -w {bench.pid}"]
    assert f"caffeinate holds off idle sleep until this runner (process {bench.pid}) exits" in out
    assert bench.ran() == ["a"]


def test_a_machine_without_caffeinate_runs_the_queue_all_the_same(bench):
    (bench.bin / "caffeinate").unlink()
    bench.write_queue([bench.step("a")])
    out = bench.run(server=True)
    assert "caffeinate not found: nothing holds off idle sleep" in out
    assert bench.ran() == ["a"] and bench.left() == []


# ------------------------------------------------------------------------------- the queue of the held-out run
def stages_fixed_in_the_experiment() -> tuple[str, ...]:
    """STAGES as experiments/confirm.py defines it, read from the source without running the file."""
    known: dict[str, tuple] = {}
    for node in ast.parse((ROOT / "experiments" / "confirm.py").read_text(encoding="utf-8")).body:
        if isinstance(node, ast.Assign) and isinstance(node.targets[0], ast.Name) and node.targets[0].id in ("CONFIRMATORY", "STAGES"):
            parts: list = []
            for el in node.value.elts:
                parts += known[el.value.id] if isinstance(el, ast.Starred) else [ast.literal_eval(el)]
            known[node.targets[0].id] = tuple(parts)
    return known["STAGES"]


def declared_options(script: str) -> set[str]:
    return set(re.findall(r'add_argument\(\s*"(--[a-z0-9-]+)"', (ROOT / script).read_text(encoding="utf-8")))


def read_line(line: str) -> dict:
    """What one line of the held-out queue is, in the terms of the checks below."""
    if line.startswith("@"):
        word, *rest = line.split()
        return {"kind": word, "args": rest}
    tokens = shlex.split(line)
    assert tokens[0] == PYTHON, line
    out = {"kind": tokens[1], "tokens": tokens, "tag": option(tokens, "--tag", MAIN_TAG), "model": option(tokens, "--model")}
    if tokens[1] == "scripts/control_gate.py":
        out["then"] = read_line(option(tokens, "--then"))
    return out


def test_the_heldout_queue_is_the_expected_sequence():
    from clinrevise.llm import KNOWN_MODELS

    assert stages_fixed_in_the_experiment() == STAGES
    lines = [read_line(ln) for ln in lines_of(QUEUE.read_text(encoding="utf-8"))]
    kinds = [x["kind"] for x in lines]
    other = ["@server", "experiments/r1_dev.py", "experiments/r6_controlled.py", "scripts/control_gate.py"]
    assert kinds == ["experiments/confirm.py"] * 7 + other + other + ["@stop"] + ["analysis/confirm.py"] * 3

    # the main model: one line for each stage, in the fixed order, with nothing but the three options
    for x, stage in zip(lines[:7], STAGES, strict=True):
        assert x["tokens"][2:] == ["--split", "heldout", "--fmt", "v3m", "--stage", stage]

    # each of the two other models: its server, the two development runs, the gate with the held-out probes inside
    registered = {name: (sha, tag) for name, (sha, tag) in KNOWN_MODELS.items() if tag != MAIN_TAG}
    assert len(registered) == 2
    seen = []
    for start in (7, 11):
        server, r1, r6, g = lines[start : start + 4]
        (model,) = server["args"]  # no context given: the runner's 4096, which the plan names
        sha, tag = registered[Path(model).name]
        seen.append(tag)
        assert r1["tokens"][2:] == ["--stages", "P", "--n-topics", "6", "--kinds", "withdraw_hi", "add_new", "--model", model, "--model-sha256", sha, "--tag", tag]
        assert r6["tokens"][2:] == ["--displays", "full", "--every", "5", "--name", "r6_sanity", "--model", model, "--model-sha256", sha, "--tag", tag]
        assert g["tokens"][2:4] == ["--tag", tag] and g["tokens"][4] == "--then" and len(g["tokens"]) == 6
        assert g["then"]["kind"] == "experiments/confirm.py"
        assert g["then"]["tokens"][2:] == ["--split", "heldout", "--fmt", "v3m", "--model", model, "--tag", tag, "--v1-only", "--stage", "probes", "controlled"]
    assert sorted(seen) == sorted(tag for _, tag in registered.values())

    # the analysis: the main model first, then the two others in the order of their stages, each into its own report
    for x, tag in zip(lines[-3:], [MAIN_TAG, *seen], strict=True):
        extra = [] if tag == MAIN_TAG else ["--control-model", "--tag", tag]
        assert x["tokens"][2:] == ["--split", "heldout", "--fmt", "v3m", *extra, ">", f"results/confirm_heldout_report_{tag}.txt", "2>&1"]


def test_in_the_heldout_queue_every_model_stage_comes_before_any_analysis():
    lines = lines_of(QUEUE.read_text(encoding="utf-8"))
    needs_model = [i for i, ln in enumerate(lines) if "experiments/" in ln or ln.startswith("@server")]
    analysis = [i for i, ln in enumerate(lines) if "analysis/" in ln]
    stop = lines.index("@stop")
    assert needs_model and analysis
    assert max(needs_model) < stop < min(analysis)  # and the server is stopped in between, for good
    assert not any(ln.startswith("@") for ln in lines[stop + 1 :])
    assert analysis == list(range(stop + 1, len(lines)))


def test_the_heldout_queue_names_only_files_and_options_that_exist():
    for line in lines_of(QUEUE.read_text(encoding="utf-8")):
        for path in re.findall(r"(?<![\w./-])(?:scripts|experiments|analysis)/[\w./-]+", line):
            assert (ROOT / path).is_file(), f"{path} does not exist"
        if line.startswith("@"):
            continue
        x = read_line(line)
        for cmd in filter(None, (x, x.get("then"))):
            used = {t for t in cmd["tokens"][2:] if t.startswith("--")}
            assert used <= declared_options(cmd["kind"]), f"{cmd['kind']} does not declare {sorted(used - declared_options(cmd['kind']))}"
        for cmd in filter(None, (x, x.get("then"))):
            if cmd["kind"] == "experiments/confirm.py":
                stages = cmd["tokens"][cmd["tokens"].index("--stage") + 1 :]
                assert stages and set(stages) <= set(STAGES)


def test_the_gate_lines_of_the_heldout_queue_survive_two_shells():
    """A gate line is parsed by ``bash -c`` twice: the whole line by the runner, its --then by the gate. The inner
    command stands between one pair of double quotes and holds nothing a shell would change inside them.
    """
    assert len(gate_lines()) == 2
    for line in gate_lines():
        assert line.count('"') == 2 and line.endswith('"') and "\\" not in line and "'" not in line
        then = option(shlex.split(line), "--then")
        assert f'--then "{then}"' in line
        assert not set(then) & set("$`!\\\"';|&<>(){}*?[]~#")
        # bash's own reading of the unchanged text, without running it: the words become the arguments of a function
        assert not set(line) & set("$`!;|&<>(){}*?[]~#")
        for text, words in ((line, 6), (then, 14)):
            said = subprocess.run(["/bin/bash", "-c", 'words() { printf "%s\\n" "$@"; }; words ' + text], capture_output=True, text=True, timeout=30)
            assert said.stdout.splitlines() == shlex.split(text) and len(shlex.split(text)) == words and said.stderr == ""
        assert shlex.split(line)[:5] == [PYTHON, "scripts/control_gate.py", "--tag", option(shlex.split(then), "--tag"), "--then"]


def test_every_block_of_the_heldout_queue_has_a_comment_before_it():
    raw = QUEUE.read_text(encoding="utf-8").splitlines()
    assert raw[0].startswith("# ") and "runs/queue.txt" in raw[0] and "frozen" in raw[0]
    # five blocks: the main model's stages, the two other models (each opens with its server line), @stop, the analysis
    firsts = [i for i, ln in enumerate(raw) if ln.startswith("@")]
    firsts += [next(i for i, ln in enumerate(raw) if ln.startswith(f"{PYTHON} {script}")) for script in ("experiments/confirm.py", "analysis/confirm.py")]
    assert len(firsts) == 5
    for i in firsts:
        assert raw[i - 1].startswith("# "), raw[i]


def test_the_whole_heldout_queue_runs_in_order_each_line_with_its_own_model_and_the_analysis_with_none(bench):
    """Every line of the queue in its own words, run by the real runner, with stand-ins for two programs: the
    interpreter of a line notes the model served and its arguments, and the gate reads and writes in the temporary
    directory (where its two sanity files are synthetic and pass). Reports go to the temporary directory as well.
    """
    lines = lines_of(QUEUE.read_text(encoding="utf-8"))
    stand_in = f"bash {bench.interpreter_script}"
    queue, expected = [], []
    for line in lines:
        if line.startswith("@"):
            queue.append(line)
            continue
        tokens = shlex.split(line)
        if tokens[1] == "scripts/control_gate.py":
            new, _ = bench.gate_line(line, inner_program=f"{stand_in} experiments/confirm.py")
            bench.sanity_files(option(tokens, "--tag"))
            args = shlex.split(option(tokens, "--then"))[1:]
        else:
            assert line.count(PYTHON) == 1 and line.count("> results/") == line.count(">") - line.count("2>&1")
            new = line.replace(PYTHON, stand_in).replace("> results/", f"> {bench.tmp}/results/")
            args = tokens[1 : tokens.index(">")] if ">" in tokens else tokens[1:]
        queue.append(new)
        # a model stage is served by the model it names (the default model if it names none); the analysis by none
        expected.append(("none" if args[0].startswith("analysis/") else option(args, "--model", DEFAULT_MODEL), args))
    (bench.tmp / "results").mkdir()
    bench.write_queue(queue)
    out = bench.run(server=True)

    got = [(up, shlex.split(rest)) for up, rest in (ln.split("|", 1) for ln in bench.log("lines"))]
    assert got == expected
    assert [up for up, _ in got].count("none") == 3 and [args[0] for _, args in got][-3:] == ["analysis/confirm.py"] * 3
    models = [m for i, (m, _) in enumerate(expected) if m != "none" and (i == 0 or expected[i - 1][0] != m)]
    assert len(models) == 3 and bench.log("nohup") == [serve(m) for m in models]  # each model is started once
    for tag in (MAIN_TAG, "medgemma2-e4b-udq4kxl", "gemma4-e4b-udq4kxl"):
        assert (bench.tmp / "results" / f"confirm_heldout_report_{tag}.txt").read_text() == "stand-in for analysis/confirm.py\n"
    assert bench.left() == [] and not bench.stopped_mark.exists()
    assert "QUEUE STOPPED" not in out and "queue runner finished (remaining lines: 0)" in out
