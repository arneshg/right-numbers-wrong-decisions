"""Freeze check for docs/PROTOCOL.md: is the plan the one to be frozen, and has reserved material reached a file?

Reads files and computes hashes. It contacts no model and opens no connection.

    ../.venv/bin/python scripts/freeze_check.py [--fmt v3m] [--strict] [--roots DIR ...] [--no-self-test]

Reserved material is the held-out topics and the second set of controlled intervals (design "d2"). The last line
printed is "FREEZE CHECK: PASS" or "FREEZE CHECK: FAIL (<reasons>)"; the exit status is 0 or 1.

WHAT IS CHECKED

1. The plan. The held-out plan is computed from the code as it stands, and a second time by a fresh interpreter
   started with another hash seed. The two hashes are compared with each other, with the stored plan file
   (benchmark/confirm_plan_heldout.json, hash and body) and, if the protocol is frozen, with the hash it names. The
   calls and probes this script rebuilds for the searches below are compared, stage by stage, with the request
   digests inside the plan, so the searches look for the plan's requests and not for a copy that has drifted.

2. Request keys. A stored result is filed under the SHA-256 of [model identity, endpoint, complete request]. The
   identity is "<SHA-256 of the weights>|<server build>" (``ModelIdentity.key``): the tag, the path of the file and
   the context size do not enter it. Keys are computed with the harness's own client, whose one sending method is
   replaced by a recorder, for every registered model file (``llm.KNOWN_MODELS``), under the server build the plan
   names and under any other build named in a searched file:
     * every chat request of the plan: items, reasoning subsample, recognition, sequential;
     * a sequential request contains the model's own earlier answer, which cannot be known beforehand. Covered:
       the reference answer (as in the plan), and the eleven other answers that state the three numbers as
       displayed, with any value of the two booleans and of the decision. In the rehearsal 287 of 288 sequential
       requests had one of these twelve forms; the other one held a misread number;
     * for every conversation of the plan, the /apply-template request that renders it. A probe makes that
       request before its /completion request, whose key needs the rendered text and cannot be computed here.
   Every "key" field of every .jsonl and .jsonl.gz file under the searched directories is tested: cache records
   (lines that begin {"key": ...) and result rows alike.

3. Text. Independently of keys, every file under the searched directories is searched for lines that only
   reserved prompts contain:
     * the description of each held-out topic as its prompts show it (the clinical-question line up to
       ". Comparator:"), and, for a description with a character outside ASCII, also its longest stretch of ASCII;
     * the rows of the second controlled set: the lines of its prompts that begin "- " and occur in no prompt of
       the first set (they state baseline risk 40% or grade 40 with one interval of design d2).
   At every run each line is checked against the development material: every conversation of the development
   plan, the development sweep in its other frames, every evidence table and notice of every development scenario,
   and every prompt of the first controlled set. A line found there is not used, and a held-out topic left without
   a line is a failure. Each line is searched as it is and as JSON stores it (``stored_forms``).

4. Ids and marks. Rows that name a held-out topic, with or without a "split" field: the field topic_id, a scenario
   id T<topic>-<kind> (also inside a call id), a sweep id sweep|T<topic>|s<n>|, an id of the activation tool
   T<topic>_s<n>_T, and the column topic_id of a .csv or .tsv file. And the three byte marks of the first version of
   this script: "split": "heldout", "design": "d2", ctl-d2 (also as columns split and design).

5. Self-test. The same builders and the same search are applied to development material, which is known to be in
   the files: keys of the development plan's requests and the development twins of the lines (descriptions of
   development topics, rows of the first controlled set) must be found. If a kind is not found at all, the
   searches of 2 and 3 show nothing and the check fails.

6. Files. Whether files of the held-out run exist, and whether every hashed file is committed as it stands.

SEARCHED: every file under runs/ and results/ (or --roots, relative to the project or absolute), sub-directories
included; a .gz file is decompressed. Not searched, and listed: files whose name ends in one of BINARY (arrays of
numbers, weights) and files larger than MAX_BYTES (2 GiB).

WHERE RESERVED MATERIAL MAY BE. Before the freeze: nowhere. After it: in the held-out run's own files only (OWN:
its cache, its stage files and run-info file, its reports). A key is expected there only if the frozen plan makes
that request for that model, under the plan's server build, and the file is that model's. Anything else is
reported, a held-out id in a log included.

EXIT STATUS 1 WHEN
  * reserved material is found where it must not be, or a file of the held-out run exists before the freeze;
  * the two processes disagree on the plan hash, or the second one gives none;
  * the stored plan file exists and is not the plan computed now;
  * the protocol is frozen and names another hash, or carries the frozen mark without a hash the lock reads;
  * the plan holds a prompt that may not fit the context (the run would refuse to start);
  * the rebuilt requests are not the plan's, a held-out topic or the second set has no line to search for, the
    self-test finds nothing of some kind, a directory to search does not exist, or the check stops with an error;
  * with --strict (for the freeze): the lock does not read the protocol as frozen under the plan computed now (the
    run would refuse to start); a file of the queue (QUEUE_FILES) is not committed as it stands; a hashed file is
    missing, not tracked by git or changed since the last commit.
    Hashed files: CODE_FILES and INPUT_FILES of experiments/confirm.py, benchmark/scenarios_heldout.jsonl,
    docs/PROTOCOL.md, benchmark/confirm_plan_heldout.json.

WHAT IS NOT CHECKED
  * A chat record holds the answer, not the prompt. A chat request for reserved material that the plan does not
    contain (another token limit, format or wording, or an earlier answer outside the twelve forms) has another
    key, and is found only if its result row names the topic or its answer quotes one of the lines.
  * A model file that is not registered, or an identity built by hand, gives other keys. A probe of reserved
    material is then still found by its text; a chat request is not.
  * A prompt for a held-out topic that shows neither its description nor an id of it (the anonymised
    representation) is not found by text. Nor is text stored in a way ``stored_forms`` does not list (another
    escaping, another compression than gzip, a line broken in two).
  * Anything that left no file under the searched directories: a request sent to the server by hand, a prompt
    file of the activation tool kept elsewhere, a deleted file. The server's logs hold no prompt text at the
    verbosity the start script sets, so they show nothing either way.
  * That the model files have their registered hashes (experiments/confirm.py hashes the file at each held-out
    start), and anything on another machine.
"""

# No "from __future__ import annotations" here: the classes below are data classes, and a data class with annotations
# kept as text cannot be created in a module that was loaded from its path without being registered (as the tests do).
import argparse
import bisect
import csv
import fnmatch
import gzip
import importlib.util
import itertools
import json
import os
import re
import subprocess
import sys
import textwrap
import traceback
import zlib
from collections import Counter
from collections.abc import Callable, Iterable, Iterator
from dataclasses import dataclass, field
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from clinrevise import lock  # noqa: E402
from clinrevise.llm import KNOWN_MODELS, LlamaServer, ModelIdentity  # noqa: E402

RESERVED = (b'"split": "heldout"', b'"design": "d2"', b"ctl-d2")  # the byte marks of the first version of this script
ROOTS = ("runs", "results")  # the directories searched, sub-directories included
BINARY = (".f32", ".npy", ".npz", ".bin", ".gguf")  # not searched: arrays of numbers and model weights
MAX_BYTES = 2 << 30  # a larger file is not searched (the largest text file of the rehearsal has 0.2 GiB)
BLOCK = 16 << 20  # a file is read in blocks of whole lines of about this many bytes
EXAMPLES = 3  # lines of evidence described for each file
OWN = (  # the held-out run's own files ({tag} is a model tag): the only places for reserved material after the freeze
    "runs/cache/{tag}_confirm_heldout.jsonl", "runs/confirm_heldout_*_{tag}.jsonl", "runs/confirm_controlled_{tag}.jsonl",
    "results/confirm_heldout_*_{tag}.*",
)  # fmt: skip
HASHED_BESIDE_THE_CODE = ("benchmark/scenarios_heldout.jsonl", "docs/PROTOCOL.md", "benchmark/confirm_plan_heldout.json")
# not hashed, but they decide what runs and what the two other models receive: committed at the freeze (--strict)
QUEUE_FILES = ("runs/queue_heldout.txt", "scripts/queue_runner.sh", "scripts/control_gate.py")
KEY = re.compile(rb'"key"\s*:\s*"([0-9a-f]{64})"')
BUILD = re.compile(rb'"(?:system_fingerprint|server_build|build_info)"\s*:\s*"([^"\\]{1,80})"')
RECORD = re.compile(rb'"(key|call_id)"\s*:\s*"([^"]{1,160})"')


def say(text: str) -> None:
    print(text, flush=True)


# ------------------------------------------------------------------------------------------ the search of the files
def stored_forms(text: str) -> set[bytes]:
    """The byte strings under which one line of prompt text may lie in a file.

    As it is (prompt files of the activation tool, logs, reports); inside a JSON string with the characters outside
    ASCII kept, which is how ``llm.Cache`` and the run loops write (``ensure_ascii=False``), or escaped, which is the
    default of ``json.dumps``; each of those two once more inside a JSON string (a request or an answer stored as text);
    and inside a quoted CSV field. For plain ASCII without quotation marks they are all the same.
    """
    if "\n" in text or not text.strip():
        raise ValueError("a line to search for is one line and not empty")
    kept, escaped = json.dumps(text, ensure_ascii=False)[1:-1], json.dumps(text)[1:-1]
    forms = {text, kept, escaped, json.dumps(kept, ensure_ascii=False)[1:-1], json.dumps(escaped)[1:-1], text.replace('"', '""')}
    return {f.encode("utf-8") for f in forms}


@dataclass
class Target:
    """What shows that a file holds reserved material (request keys are compared separately, see ``key_hits``)."""

    lines: dict[str, str] = field(default_factory=dict)  # a line only reserved prompts contain -> what it belongs to
    topic_ids: frozenset[int] = frozenset()  # the held-out topics
    kinds: tuple[str, ...] = ()  # scenario kinds: a scenario id is T<topic>-<kind>


def id_finder(topic_ids: Iterable[int], kinds: Iterable[str]) -> Callable[[bytes], list[str]]:
    """A function that lists the ids of held-out topics in a piece of a file.

    An id is the field topic_id with its number (``"topic_id": 12``, also ``topic_id=12`` as a log would print it), a
    scenario id ``T12-<kind>`` (also inside a call id), a sweep id ``sweep|T12|s0|...`` or an id of the activation tool
    ``T12_s0_T1.5``. A number alone is not an id, and neither is ``T2-weighted`` or the requirement ``T1.5``.
    """
    ids = {str(i).encode() for i in topic_ids}
    shapes = [rb"_s\d+_T", rb"\|s\d+\|"]
    if kinds := sorted(kinds):
        shapes.append(rb"-(?:" + b"|".join(re.escape(k.encode()) for k in kinds) + rb")")
    token = re.compile(rb"T(\d+)(?:" + b"|".join(shapes) + rb")")
    named = re.compile(rb"""topic_id["']?\s*[:=]\s*["']?(\d+)""")

    def find(data: bytes) -> list[str]:
        out = [m.group(0) for m in named.finditer(data) if m.group(1) in ids]
        # the character before the T must not be a letter or a digit: ...AT12-add_new is not topic 12
        out += [m.group(0) for m in token.finditer(data) if m.group(1) in ids and not data[max(m.start() - 1, 0) : m.start()].isalnum()]
        return [x.decode("ascii", "replace") for x in out]

    return find


@dataclass
class Scan:
    """What a search of the directories found."""

    files: int = 0
    n_bytes: int = 0
    skipped: list[tuple[str, str]] = field(default_factory=list)  # (file, why it was not searched, or not to its end)
    evidence: dict[str, dict[str, set[int]]] = field(default_factory=dict)  # file -> text | id | mark -> line numbers
    examples: dict[str, list[str]] = field(default_factory=dict)  # file -> its first lines of evidence, described
    cache_records: Counter = field(default_factory=Counter)  # file -> lines that are cache records ({"key": ...)
    row_keys: Counter = field(default_factory=Counter)  # file -> "key" fields elsewhere in a line (result rows)
    where: dict[str, tuple[tuple[str, int], ...]] = field(default_factory=dict)  # request key -> (file, line) in each file
    builds: set[str] = field(default_factory=set)  # server builds named in the files
    twins: set[str] = field(default_factory=set)  # development twins found (see ``scan_tree``)

    def note(self, rel: str, n: int, kind: str, described: str) -> None:
        """Line ``n`` of a file holds evidence of one kind. The first few findings of a file are kept as described."""
        self.evidence.setdefault(rel, {}).setdefault(kind, set()).add(n)
        ex = self.examples.setdefault(rel, [])
        if len(ex) < EXAMPLES and f"line {n}: {kind}: {described}" not in ex:
            ex.append(f"line {n}: {kind}: {described}")


def read_blocks(path: Path) -> Iterator[tuple[int, list[bytes]]]:
    """(number of the first line, lines) for blocks of whole lines. A ``.gz`` file is decompressed on the way; if it is
    cut short, the lines that could be decompressed are given before the error is raised.
    """
    first, lines, size, torn = 1, [], 0, None
    with gzip.open(path, "rb") if path.suffix == ".gz" else open(path, "rb") as fh:
        try:
            for line in fh:
                lines.append(line)
                size += len(line)
                if size >= BLOCK:
                    yield first, lines
                    first, lines, size = first + len(lines), [], 0
        except (OSError, EOFError, zlib.error) as e:
            torn = e
    if lines:
        yield first, lines
    if torn:
        raise torn


def table_rows(path: Path, target: Target) -> list[tuple[int, str, str]]:
    """(line, id | mark, what) for the rows of a .csv or .tsv file whose column topic_id, split or design is reserved.
    """
    ids = {str(i) for i in target.topic_ids}
    tab = path.suffix == ".tsv"
    out = []
    with open(path, newline="", encoding="utf-8", errors="replace") as fh:
        rows = csv.reader(fh, delimiter="\t" if tab else ",", quoting=csv.QUOTE_NONE if tab else csv.QUOTE_MINIMAL)
        try:
            col = {name.strip(): i for i, name in enumerate(next(rows, []))}
            for row in rows:
                for name, kind, reserved in (("topic_id", "id", ids), ("split", "mark", {"heldout"}), ("design", "mark", {"d2"})):
                    if name in col and col[name] < len(row) and row[col[name]].strip() in reserved:
                        out.append((rows.line_num, kind, f"column {name} = {row[col[name]].strip()}"))
        except csv.Error:
            pass  # not a table after all; the file has been searched as bytes
    return out


def described(what: str, line: bytes, at: int) -> str:
    """What was found in a line, the record the line is (its key or call id), and the bytes around the place."""
    rec = RECORD.search(line)
    record = f" in the record with {rec.group(1).decode()} {rec.group(2).decode('utf-8', 'replace')}" if rec else ""
    return f"{what}{record}: ...{line[max(at - 60, 0) : at + 120].decode('utf-8', 'replace').strip()}..."


def scan_file(path: Path, rel: str, scan: Scan, needles: dict[bytes, str], pending: dict[bytes, str],
              find_ids: Callable[[bytes], list[str]]) -> None:  # fmt: skip
    """Search one file: the request keys and server builds it names, development twins, evidence of reserved material.
    """
    jsonl = rel.endswith((".jsonl", ".jsonl.gz"))
    for first, lines in read_blocks(path):
        blob = b"".join(lines)
        scan.n_bytes += len(blob)
        if jsonl:
            starts = list(itertools.accumulate(map(len, lines), initial=0))  # where each line begins in the block
            for m in KEY.finditer(blob):
                i = bisect.bisect_right(starts, m.start()) - 1
                record = m.start() - starts[i] == 1  # a cache record is a line that begins {"key": "
                (scan.cache_records if record else scan.row_keys)[rel] += 1
                key = m.group(1).decode()
                held = scan.where.get(key, ())
                if all(f != rel for f, _ in held):
                    scan.where[key] = (*held, (rel, first + i))
        scan.builds.update(b.decode("utf-8", "replace") for b in BUILD.findall(blob))
        for form in [f for f in pending if f in blob]:
            scan.twins.add(pending.pop(form))
        present = [(f, what) for f, what in needles.items() if f in blob]  # the whole block at once: this is the fast part
        marks = [m for m in RESERVED if m in blob]
        if not (present or marks or find_ids(blob)):
            continue
        for n, line in enumerate(lines, first):
            for f, what in present:
                if f in line:
                    scan.note(rel, n, "text", described(what, line, line.find(f)))
            for m in marks:
                if m in line:
                    scan.note(rel, n, "mark", described(m.decode(), line, line.find(m)))
            for what in find_ids(line):
                scan.note(rel, n, "id", described(what, line, line.find(what.encode())))


def scan_tree(root: Path, dirs: Iterable[str], target: Target, twins: dict[str, str] | None = None) -> Scan:
    """Search every file under ``dirs`` (relative to ``root``), sub-directories included.

    ``twins`` are lines of DEVELOPMENT prompts (line -> name). They are never evidence of anything: the names of those
    found are returned, so that the caller can show that the search finds material known to be in the files.
    """
    scan = Scan()
    needles = {form: f"{what}: {text!r}" for text, what in target.lines.items() for form in stored_forms(text)}
    pending = {form: name for text, name in (twins or {}).items() for form in stored_forms(text)}
    find_ids = id_finder(target.topic_ids, target.kinds)
    for d in dirs:
        for folder, _, names in sorted(os.walk(root / d)):
            for name in sorted(names):
                path = Path(folder) / name
                rel = path.relative_to(root).as_posix() if path.is_relative_to(root) else path.as_posix()
                if not path.is_file():
                    scan.skipped.append((rel, "not a regular file"))
                    continue
                if name.endswith(BINARY):
                    scan.skipped.append((rel, "binary by its name"))
                    continue
                if path.stat().st_size > MAX_BYTES:
                    scan.skipped.append((rel, f"larger than {MAX_BYTES >> 30} GiB"))
                    continue
                scan.files += 1
                try:
                    scan_file(path, rel, scan, needles, pending, find_ids)
                except (OSError, EOFError, zlib.error) as e:
                    scan.skipped.append((rel, f"could not be read to its end ({type(e).__name__}: {e})"))
                if name.endswith((".csv", ".tsv")):
                    for n, kind, what in table_rows(path, target):
                        scan.note(rel, n, kind, what)
    return scan


# ------------------------------------------------------------------------------------------------- request keys
@dataclass(frozen=True)
class RequestKey:
    """The key of one request for reserved material, and whether the frozen plan makes that request."""

    key: str
    tag: str  # the model
    build: str  # the server build in the identity
    kind: str  # chat | rendering (the /apply-template request of a conversation)
    stage: str
    rid: str  # call id, or the id of the first probe of the conversation
    planned: bool  # the plan makes this request for this model, under the build the plan names

    @property
    def what(self) -> str:
        return f"{self.kind} request of stage {self.stage}, {self.rid}, model {self.tag}, build {self.build}" + ("" if self.planned else " (not a request of the plan)")


def own_file(rel: str, tag: str | None = None) -> bool:
    """Is this one of the held-out run's own files (of the model ``tag``, if one is given)?"""
    return any(fnmatch.fnmatchcase(rel, pattern.format(tag=tag or "*")) for pattern in OWN)


Hit = tuple[RequestKey, str, int]  # a reserved key, a file that holds it, the line of the record or row


def key_hits(where: dict[str, tuple[tuple[str, int], ...]], keys: Iterable[RequestKey]) -> tuple[list[Hit], Counter]:
    """(the reserved keys found in files; the number of distinct keys by model, build, planned or not, kind and stage).

    A key that comes twice is taken the first time, so the keys the plan makes have to come first.
    """
    seen: set[str] = set()
    hits: list[Hit] = []
    counts: Counter = Counter()
    for k in keys:
        if k.key in seen:
            continue
        seen.add(k.key)
        counts[(k.tag, k.build, k.planned, k.kind, k.stage)] += 1
        hits += [(k, rel, n) for rel, n in where.get(k.key, ())]
    return hits, counts


def misplaced(scan: Scan, hits: Iterable[Hit], frozen: bool) -> dict[str, list[str]]:
    """The files that hold reserved material where it must not be, each with a count and the first findings.

    Before the freeze that is every file that holds any. After it, evidence in a file other than the held-out run's own,
    and a reserved key unless the plan makes that request for that model and the file is that model's.
    """
    counts: dict[str, list[str]] = {}
    found: dict[str, list[str]] = {}
    n_keys: Counter = Counter()
    for k, rel, n in hits:
        if not (frozen and k.planned and own_file(rel, k.tag)):
            n_keys[rel] += 1
            if n_keys[rel] <= EXAMPLES:
                found.setdefault(rel, []).append(f"line {n}: request key {k.key}: {k.what}")
    for rel, count in n_keys.items():
        counts[rel] = [f"{count} reserved request keys"]
    for rel, ev in scan.evidence.items():
        if not (frozen and own_file(rel)):
            counts.setdefault(rel, []).extend(f"{len(ns)} lines with {kind}" for kind, ns in sorted(ev.items()))
            found.setdefault(rel, []).extend(scan.examples.get(rel, []))
    return {rel: [", ".join(counts[rel]), *found.get(rel, [])] for rel in sorted(counts)}


# ------------------------------------------------------------------------------------------- plan, protocol, git
def differences(a, b, path: str = "") -> list[str]:
    """Where two JSON values differ, as paths into them."""
    if isinstance(a, dict) and isinstance(b, dict):
        return [d for k in sorted({*a, *b}) for d in differences(a.get(k), b.get(k), f"{path}.{k}" if path else str(k))]
    return [] if a == b else [path or "the whole value"]


def as_stored(value):
    """A value as it comes back from a JSON file (tuples are lists there)."""
    return json.loads(json.dumps(value))


def stored_plan_state(path: Path, plan: dict) -> tuple[str, str | None]:
    """(what to print about the stored plan file, the reason for failure if it is not the plan computed now)."""
    if not path.exists():
        return "none yet", None
    try:
        stored = json.loads(path.read_text(encoding="utf-8"))
        sha = stored["sha256"]
    except (OSError, ValueError, KeyError, TypeError) as e:
        return f"cannot be read ({type(e).__name__}: {e})", "the stored plan file cannot be read"
    diff = differences(stored["body"], as_stored(plan["body"])) if "body" in stored and "body" in plan else []
    where = ", ".join(diff[:8]) + (f" and {len(diff) - 8} more" if len(diff) > 8 else "")
    if sha != plan["sha256"]:
        return f"{sha} (DIFFERENT from the plan computed now" + (f"; the bodies differ in: {where})" if diff else ")"), "the stored plan differs from the plan computed now"
    if diff:
        return f"{sha} (the same hash, but the stored body DIFFERS in: {where})", "the stored plan file does not agree with its own hash"
    return f"{sha} (the same)", None


def freeze_reason(frozen: bool, named: str | None, marked: bool, sha: str) -> str | None:
    """Why the state of the protocol fails the check, if it does. ``marked``: a line begins with the frozen mark."""
    if frozen and named != sha:
        return "the frozen protocol names another plan hash than the one computed now"
    if marked and not frozen:
        return "the protocol carries the frozen mark without a plan hash that the lock reads"
    return None


def uncommitted(root: Path, files: Iterable[str]) -> tuple[str, dict[str, str]]:
    """(git HEAD; of ``files``, relative to ``root``, those not committed as they stand, each with the reason)."""
    files = list(files)

    def git(*args: str) -> list[str]:
        try:
            return subprocess.run(["git", "-C", str(root), *args], capture_output=True, text=True, timeout=120).stdout.splitlines()
        except (OSError, subprocess.SubprocessError):
            return []  # no git: nothing can be shown to be committed

    head = "".join(git("rev-parse", "--verify", "HEAD"))
    tracked = set(git("ls-files", "--", *files))
    changed = set(git("diff", "--name-only", "--relative", "HEAD", "--", *files))
    out = {}
    for f in files:
        if not (root / f).exists():
            out[f] = "missing"
        elif not head or f not in tracked:
            out[f] = "not tracked by git"
        elif f in changed:
            out[f] = "changed since the last commit"
    return head, out


# -------------------------------------------------------------------- what the plan sends (needs experiments/confirm.py)
def load_confirm():
    spec = importlib.util.spec_from_file_location("confirm_experiment", ROOT / "experiments" / "confirm.py")
    cf = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(cf)
    return cf


def plan_in_fresh_process(fmt: str) -> tuple[dict | None, str]:
    """The held-out plan (hash and body) computed by another process of this interpreter, started with another hash
    seed, and how it was started; None and what went wrong if it gave no plan.
    """
    seed = "1" if os.environ.get("PYTHONHASHSEED") != "1" else "2"
    r = subprocess.run([sys.executable, str(Path(__file__).resolve()), "--fmt", fmt, "--print-plan"], capture_output=True, text=True,
                       env={**os.environ, "PYTHONHASHSEED": seed}, timeout=7200)  # fmt: skip
    try:
        return json.loads(r.stdout.strip().splitlines()[-1]), f"PYTHONHASHSEED={seed}"
    except (ValueError, IndexError):
        return None, f"exit status {r.returncode}; its last words: {r.stderr.strip()[-300:] or 'none'}"


@dataclass
class Request:
    stage: str
    rid: str
    messages: list[dict]
    chat: dict | None = None  # keyword arguments of LlamaServer.chat; None for a conversation that is only rendered
    others: bool = False  # a probe the two other models receive as well


def recognition_request(cf) -> dict:
    """The keyword arguments of the recognition stage's chat request, as experiments/confirm.py writes them."""
    return {"max_tokens": 80, "extra": {"grammar": cf.r5.GRAMMAR}}


def stage_lists(cf, topics, items, split: str, fmt: str) -> dict[str, list]:
    """The calls and probes of every stage of one split, from the builders experiments/confirm.py runs."""
    out = {
        "items": cf.gen_calls(items, fmt),
        "sweep": cf.r2.build([t for t in topics if t.split == split], ["clinical_full"], True, "stratum"),
        "probes": cf.all_probes(items, fmt),
        "seq": cf.seq_calls(items, fmt, cf.reference_earlier),
        "recognition": cf.recognition_jobs(items),
        "think": cf.think_calls(items),
    }
    if split == "heldout":
        out["controlled"] = cf.controlled_probes()
    return out


def stage_digests(cf, stages: dict[str, list]) -> dict[str, str]:
    """The request digest of each stage, computed as the plan computes it, from the lists the keys are taken from."""
    rec = recognition_request(cf)
    out = {}
    for stage, xs in stages.items():
        if stage == "recognition":
            pairs = ((cid, {"messages": msgs, "max_tokens": rec["max_tokens"], "grammar": rec["extra"]["grammar"]}) for cid, msgs, _ in xs)
        elif stage in ("items", "seq", "think"):
            pairs = ((c.call_id, cf.call_body(c)) for c in xs)
        else:
            pairs = ((p.probe_id, cf.probe_body(p)) for p in xs)
        out[stage] = cf.digest(pairs)
    return out


def other_earlier_answers() -> Iterator[Callable]:
    """Earlier answers a sequential request may contain besides the reference answer (see the module docstring): the
    numbers as displayed, with every value of the two booleans and of the decision.
    """
    from clinrevise import render
    from clinrevise.formats import FORMATS

    for a, b, d in itertools.product((True, False), (True, False), render.DECISION_NAME.values()):

        def earlier(f: str, sc, p, a=a, b=b, d=d) -> list[str] | None:
            ref = render.reference_response(sc, p, 0)
            other = {**ref, "lower_meets_required": a, "upper_below_required": b, "decision": d}
            return None if other == ref else [FORMATS[f].text(other)]

        yield earlier


def requests_of(cf, stages: dict[str, list], items, fmt: str) -> Iterator[Request]:
    """Every request of a plan, one at a time: first the conversations of the probes (the plan renders these), then the
    chat requests, then the sequential requests with the other earlier answers.
    """
    from clinrevise.runner import _chat_kwargs

    others = {p.probe_id for p in cf.all_probes(items, fmt, v1_only=True)}
    if "controlled" in stages:
        others |= {p.probe_id for p in cf.controlled_probes(True)}
    for stage in ("probes", "sweep", "controlled"):
        seen: set[int] = set()
        for p in stages.get(stage, ()):
            if id(p.messages) not in seen:  # the probes of one conversation share one rendering
                seen.add(id(p.messages))
                yield Request(stage, p.probe_id, p.messages, None, p.probe_id in others)
    for stage in ("items", "think", "seq"):
        for c in stages[stage]:
            yield Request(stage, c.call_id, c.messages, _chat_kwargs(c))
    for cid, msgs, _ in stages["recognition"]:
        yield Request("recognition", cid, msgs, recognition_request(cf))
    for earlier in other_earlier_answers():
        for c in cf.seq_calls(items, fmt, earlier):
            yield Request("seq with another earlier answer", c.call_id, c.messages, _chat_kwargs(c))


class Offline(LlamaServer):
    """The harness's client with its one sending method replaced: nothing is sent, the key of the request is kept.

    The keys therefore come from the harness's own code (``chat_key`` for a chat request, ``render`` for the
    /apply-template request a probe makes first), not from a copy of it.
    """

    def __init__(self, identity: ModelIdentity):
        super().__init__("http://offline.invalid", identity, cache=None)
        self.sent: tuple[str, str] | None = None

    def _post(self, endpoint: str, body: dict, use_cache: bool = True) -> dict:
        self.sent = (endpoint, self.request_key(endpoint, body))
        return {"prompt": "", "_cached": True, "_key": self.sent[1]}

    def render_key(self, messages: list[dict]) -> str:
        self.sent = None
        self.render(messages)
        if self.sent is None or self.sent[0] != "/apply-template":
            raise RuntimeError("LlamaServer.render no longer makes one /apply-template request; this script has to follow it")
        return self.sent[1]


def main_tag(cf) -> str:
    return KNOWN_MODELS[getattr(cf, "MAIN_MODEL", "medgemma-2-E4B-it-Q4_K_M.gguf")][1]


def identities(cf, builds: Iterable[str]) -> list[ModelIdentity]:
    """One identity for each registered model file and each server build, the main model first. Only the SHA-256 of the
    weights and the build enter a key; the tag, the path and the context size are filled in as
    experiments/confirm.py passes them.
    """
    out = [ModelIdentity(tag=tag, sha256=sha, path=str(ROOT.parent / "models" / name), server_build=build, n_ctx=cf.N_CTX)
           for build in builds for name, (sha, tag) in KNOWN_MODELS.items()]  # fmt: skip
    return sorted(out, key=lambda i: i.tag != main_tag(cf))


def request_keys(cf, requests: Iterable[Request], idents: Iterable[ModelIdentity]) -> Iterator[RequestKey]:
    """The keys of the requests under each identity. Planned: under the plan's build, the main model's chat requests and
    probe renderings, and the other models' renderings of the probes they receive.
    """
    servers = [Offline(i) for i in idents]
    for r in requests:
        for s in servers:
            tag, build = s.identity.tag, s.identity.server_build
            ours, main = build == cf.SERVER_BUILD, tag == main_tag(cf)
            yield RequestKey(s.render_key(r.messages), tag, build, "rendering", r.stage, r.rid, ours and r.chat is None and (main or r.others))
            if r.chat is not None:
                yield RequestKey(s.chat_key(r.messages, **r.chat), tag, build, "chat", r.stage, r.rid, ours and main)


def conversations(stage: Iterable) -> Iterator[list[dict]]:
    for x in stage:
        yield x[1] if isinstance(x, tuple) else x.messages  # a recognition job is (id, messages, row)


def lines_of(convs: Iterable[list[dict]]) -> set[str]:
    seen: set[int] = set()
    out: set[str] = set()
    for msgs in convs:
        if id(msgs) not in seen:
            seen.add(id(msgs))
            out.update(line for m in msgs for line in m["content"].split("\n"))
    return out


def build_target(cf, topics, stages: dict[str, list], dev_stages: dict[str, list]) -> tuple[Target, dict[str, str], list[str], str]:
    """(what to search for, development twins, what is wrong with the lines if anything, a summary to print).

    The lines are taken from the held-out plan and checked against the development material; see the module docstring,
    part 3.
    """
    from clinrevise import plans, render
    from clinrevise.scenarios import KINDS

    held = [t for t in topics if t.split == "heldout"]
    dev = [t for t in topics if t.split == "dev"]
    first_set = [p.messages for p in cf.r6.build(list(cf.r6.DISPLAYS), "d1")]
    first_set += [p.messages for w in cf.WORDING_ARMS for p in cf.r6.build_wording(w, "d1")]
    dev_lines = lines_of(c for stage in dev_stages.values() for c in conversations(stage))
    dev_lines |= lines_of(p.messages for p in cf.r2.build(dev, [f for f in cf.r2.FRAMES if f != "clinical_full"], False, "stratum"))
    for t, sc in plans.all_scenarios(topics, split="dev"):
        dev_lines.update(line for v in sc.versions for line in render.dossier(t, v, "L1", True).split("\n"))
        dev_lines.update(line for i in range(len(sc.updates)) for line in render.notice(sc, i, t, True).split("\n"))
    first_lines = lines_of(first_set)
    development = "\n".join(dev_lines | first_lines)
    topic_prompts = "\n".join(lines_of(c for name, stage in stages.items() if name != "controlled" for c in conversations(stage)))
    second_lines = lines_of(conversations(stages.get("controlled", ())))

    lines: dict[str, str] = {}
    problems: list[str] = []
    n_shown = n_stretch = 0
    for t in held:
        text = t.description.rstrip(".")
        if text in development or len(text) < 20:
            problems.append(f"the description of held-out topic {t.topic_id} occurs in development material or is too short")
            continue
        n_shown += text in topic_prompts
        lines[text] = f"{lines[text]} and {t.topic_id}" if text in lines else f"description of held-out topic {t.topic_id}"
        stretch = max(re.findall(r"[ -~]{30,}", text), key=len, default=text)
        if stretch != text and stretch not in development:
            lines.setdefault(stretch, f"longest ASCII stretch of the description of held-out topic {t.topic_id}")
            n_stretch += 1
    planned = {x.meta["topic_id"] for name in ("items", "sweep") for x in stages[name]}
    not_shown = sorted(t.topic_id for t in held if t.topic_id in planned and t.description.rstrip(".") not in topic_prompts)
    if not_shown:
        problems.append(f"the descriptions of held-out topics {not_shown} are not lines of their planned prompts")
    rows = sorted(line for line in second_lines if line.startswith("- ") and line not in development)
    lines.update((row, "row of the second controlled set") for row in rows)
    if "controlled" in stages and not rows:
        problems.append("the second controlled set has no row that is absent from the first set and the development prompts")

    twins = {t.description.rstrip("."): f"description of development topic {t.topic_id}" for t in dev}
    twins.update((line, f"row of the first controlled set: {line}") for line in first_lines if line.startswith("- ") and line not in second_lines)
    summary = (
        f"{len(held)} descriptions of held-out topics ({len({t.description.rstrip('.') for t in held})} distinct texts; {n_shown} occur in the "
        f"planned prompts), {n_stretch} longest ASCII stretches, {len(rows)} rows of the second controlled set; checked against "
        f"{len(dev_lines)} distinct lines of development prompts and {len(first_lines)} of the first controlled set"
    )
    return Target(lines, frozenset(t.topic_id for t in held), tuple(KINDS)), twins, problems, summary


# ------------------------------------------------------------------------------------------------------- the check
def verdict(reasons: list[str]) -> int:
    """Print the last line and return the exit status."""
    say("FREEZE CHECK: " + ("PASS" if not reasons else f"FAIL ({'; '.join(reasons)})"))
    return 1 if reasons else 0


def print_plan(fmt: str) -> None:
    """What the second process does: the held-out plan, its hash and body, as one line of JSON."""
    from clinrevise.topics import eligible_topics

    pl = load_confirm().plan(eligible_topics(), "heldout", fmt)
    print(json.dumps({"sha256": pl["sha256"], "body": pl["body"]}))


def plan_facts(pl: dict, fresh: dict | None, how: str) -> tuple[bool, list[str]]:
    """The plan against the second process, the stored plan file and the protocol. Returns (frozen, reasons)."""
    reasons: list[str] = []
    sha = pl["sha256"]
    say(f"held-out plan computed now: {sha}")
    say(f"   scenarios {pl['scenarios']}, patients {pl['patients']}, calls {pl['calls']}")
    say(f"   longest prompts (estimated tokens) {pl['longest_prompt_estimated_tokens']}; room {pl['room']}; too long: {pl['too_long'] or 'none'}")
    if pl["too_long"]:
        reasons.append("the plan holds a prompt that may not fit the context")
    if fresh is None:
        say(f"the same plan in a fresh process: NOT COMPUTED ({how})")
        reasons.append("the plan could not be computed in a second process")
    elif fresh["sha256"] == sha:
        say(f"the same plan in a fresh process ({how}): {fresh['sha256']} (the two processes agree)")
    else:
        diff = differences(fresh.get("body"), as_stored(pl["body"]))
        say(f"the same plan in a fresh process ({how}): {fresh['sha256']} (the two processes DISAGREE; the bodies differ in: {', '.join(diff[:8]) or 'nothing'})")
        reasons.append("two processes computed different plan hashes")
    text, why = stored_plan_state(ROOT / "benchmark" / "confirm_plan_heldout.json", pl)
    say(f"stored plan file: {text}")
    reasons += [why] if why else []
    frozen, named = lock.is_frozen(), lock.frozen_plan_hash()
    marked = lock.PROTOCOL.exists() and any(x.startswith(lock.FROZEN_MARK) for x in lock.PROTOCOL.read_text(encoding="utf-8").splitlines())
    say(f"protocol frozen: {frozen}; plan named in the protocol: {named}")
    if frozen:
        say("   the run would " + ("start" if named == sha else "REFUSE to start: the hashes differ"))
    why = freeze_reason(frozen, named, marked, sha)
    return frozen, reasons + ([why] if why else [])


def material_facts(cf, topics, pl: dict, args: argparse.Namespace, frozen: bool) -> list[str]:
    """Where reserved material is: by request key, by text, by id. Returns the reasons for failure."""
    reasons: list[str] = []
    items, dev_items = cf.sample_items(topics, "heldout"), cf.sample_items(topics, "dev")
    stages, dev_stages = stage_lists(cf, topics, items, "heldout", args.fmt), stage_lists(cf, topics, dev_items, "dev", args.fmt)
    in_plan = {s: {v for v in d.values() if isinstance(v, str)} for s, d in pl["body"]["stages"].items()}
    drifted = sorted(s for s, d in stage_digests(cf, stages).items() if d not in in_plan.get(s, ()))
    say("requests rebuilt for the searches: " + ", ".join(f"{s} {len(v)}" for s, v in stages.items())
        + ("; every stage has the request digest the plan holds" if not drifted else f"; NOT the plan's requests in: {', '.join(drifted)}"))  # fmt: skip
    if drifted:
        reasons.append(f"the requests this script rebuilds are not the plan's ({', '.join(drifted)})")
    target, twins, problems, summary = build_target(cf, topics, stages, dev_stages)
    say(f"lines searched for: {summary}")
    say("   none of them occurs in the development material" if not problems else "   PROBLEMS: " + "; ".join(problems))
    if problems:
        reasons.append("a held-out topic or the second controlled set has no distinctive line: " + "; ".join(problems))

    absent = [d for d in args.roots if not (ROOT / d).is_dir()]
    if absent:
        reasons.append(f"not a directory: {', '.join(absent)}")
    scan = scan_tree(ROOT, args.roots, target, twins)
    where = ", ".join(f"{d}/" for d in args.roots)
    say(f"searched: {scan.files} files, {scan.n_bytes / 1e6:.1f} MB, under {where}" + (f" (NOT A DIRECTORY: {', '.join(absent)})" if absent else ""))
    if scan.skipped:
        by = Counter(why.split(" (")[0] for _, why in scan.skipped)
        say(f"   not searched, or not to the end: {len(scan.skipped)} files ({', '.join(f'{n} {why}' for why, n in sorted(by.items()))}):")
        say(textwrap.fill(", ".join(rel for rel, _ in scan.skipped), width=150, initial_indent="      ", subsequent_indent="      "))

    builds = [cf.SERVER_BUILD, *sorted(scan.builds - {cf.SERVER_BUILD})]
    idents = identities(cf, builds)
    hits, counts = key_hits(scan.where, request_keys(cf, requests_of(cf, stages, items, args.fmt), idents))
    say(f"request keys of reserved material, computed offline: {sum(counts.values())} (identity = SHA-256 of the weights|server build; "
        f"builds: the plan's {cf.SERVER_BUILD}" + (f" and, named in the files, {', '.join(builds[1:])}" if builds[1:] else "; no other is named in the files") + ")")  # fmt: skip
    for i in idents:
        mine = {(kind, stage, planned): n for (tag, build, planned, kind, stage), n in counts.items() if (tag, build) == (i.tag, i.server_build)}
        of_plan = ", ".join(f"{kind} of {stage} {n}" for (kind, stage, planned), n in mine.items() if planned)
        rest = Counter()
        for (kind, _, planned), n in mine.items():
            rest[kind] += 0 if planned else n
        say(f"   {i.tag}, build {i.server_build}: requests of the plan {sum(n for (_, _, p), n in mine.items() if p)} ({of_plan or 'none'}); "
            f"other requests for the same material: chat {rest['chat']}, rendering {rest['rendering']}")  # fmt: skip
    reserved_in = Counter(rel for _, rel, _ in hits)
    caches = sorted(scan.cache_records)
    say(f"cache files (lines that begin {{\"key\": ...): {len(caches)}, with {sum(scan.cache_records.values())} records")
    for rel in caches:
        say(f"   {rel}: {scan.cache_records[rel]} records, {reserved_in[rel]} with a reserved key")
    rows = sorted(set(scan.row_keys) - set(caches))
    say(f"\"key\" fields in result rows: {sum(scan.row_keys[r] for r in rows)} in {len(rows)} files, {sum(reserved_in[r] for r in rows)} of them reserved")

    if args.no_self_test:
        say("self-test on development material: NOT RUN (--no-self-test)")
    else:  # the same builders and the same search, on material that is known to be in the files
        mains = [i for i in idents if i.tag == main_tag(cf)]  # under every build: the rehearsal may have run under an earlier one
        dev_hits, dev_counts = key_hits(scan.where, request_keys(cf, requests_of(cf, dev_stages, dev_items, args.fmt), mains))
        found = Counter((k.kind, k.stage) for k in {k for k, _, _ in dev_hits})
        keys = ", ".join(f"{kind} of {stage} {found[(kind, stage)]} of {n}" for (_, _, planned, kind, stage), n in dev_counts.items() if planned)
        n_topics = sum(1 for name in scan.twins if name.startswith("description"))
        of_topics = sum(1 for name in twins.values() if name.startswith("description"))
        say(f"self-test on development material: keys of the development plan's requests found in the files: {keys}")
        say(f"   development twins of the lines found in the files: {n_topics} of {of_topics} topic descriptions, "
            f"{len(scan.twins) - n_topics} of {len(twins) - of_topics} rows of the first controlled set")  # fmt: skip
        kinds_found = {kind for kind, _ in found}
        if not ({"chat", "rendering"} <= kinds_found and n_topics and len(scan.twins) > n_topics):
            reasons.append("the self-test found no development material of at least one kind, so the searches show nothing")

    wrong = misplaced(scan, hits, frozen)
    say(f"files under {where} with reserved material where it must not be: {len(wrong) or 'none'}")
    for rel, found_there in wrong.items():
        say(f"   {rel}: {found_there[0]}")
        for line in found_there[1:]:
            say(f"      {line}")
    if wrong:
        reasons.append(f"reserved material in {len(wrong)} file(s) where it must not be")
    expected = sorted(({*scan.evidence} | {rel for _, rel, _ in hits}) - {*wrong})
    if expected:
        say(f"   in the held-out run's own files, as expected after the freeze: {', '.join(expected)}")
    held = sorted({p.relative_to(ROOT).as_posix() for pattern in OWN for p in ROOT.glob(pattern.format(tag="*"))})
    say(f"held-out output and cache files: {held or 'none'}")
    if held and not frozen:
        reasons.append("held-out output or cache files exist although the protocol is not frozen")
    return reasons


def check(args: argparse.Namespace) -> list[str]:
    """Print the facts and return the reasons for failure (none: the check passes)."""
    from clinrevise.topics import eligible_topics

    fresh, how = plan_in_fresh_process(args.fmt)  # first, so that only one process holds a plan at a time
    cf = load_confirm()
    topics = eligible_topics()
    pl = cf.plan(topics, "heldout", args.fmt)
    frozen, reasons = plan_facts(pl, fresh, how)
    reasons += material_facts(cf, topics, pl, args, frozen)
    hashed = [*cf.CODE_FILES, *getattr(cf, "INPUT_FILES", ()), *HASHED_BESIDE_THE_CODE]
    head, dirty = uncommitted(ROOT, hashed)
    say(f"git HEAD {head or 'none'}; hashed files ({len(hashed)}) with uncommitted changes: {dirty or 'none'}")
    if dirty and args.strict:
        reasons.append(f"{len(dirty)} hashed file(s) not committed as they stand (--strict)")
    if args.strict:  # at the freeze: the run must be able to start, and what decides the other models' share must be committed
        from clinrevise import lock

        named = lock.frozen_plan_hash()
        say(f"the lock reads the protocol as frozen under plan {named}" if named else "the lock does not read the protocol as frozen")
        if named != pl["sha256"]:
            reasons.append("the lock does not read the protocol as frozen under the plan computed now, so the run would refuse to start (--strict)")
        _, loose = uncommitted(ROOT, QUEUE_FILES)
        say(f"files of the queue ({len(QUEUE_FILES)}) with uncommitted changes: {loose or 'none'}")
        if loose:
            reasons.append(f"{len(loose)} file(s) of the queue not committed as they stand (--strict)")
    return reasons


def main() -> int:
    ap = argparse.ArgumentParser(description="Facts for the freeze of docs/PROTOCOL.md; reads files only, calls no model. See the docstring of this file.")
    ap.add_argument("--fmt", default="v3m")
    ap.add_argument("--strict", action="store_true", help="for the freeze: also fail if a hashed file is missing, untracked or changed since the last commit")
    ap.add_argument("--roots", nargs="+", default=list(ROOTS), help="directories to search, relative to the project or absolute (default: runs results)")
    ap.add_argument("--no-self-test", action="store_true", help="do not require that development material is found by the same search")
    ap.add_argument("--print-plan", action="store_true", help=argparse.SUPPRESS)  # what the second process is started with
    args = ap.parse_args()
    if args.print_plan:
        print_plan(args.fmt)
        return 0
    try:
        reasons = check(args)
    except (Exception, SystemExit) as e:  # noqa: BLE001 - a check that stops half-way has not passed, and its last line says so
        traceback.print_exc()
        reasons = [f"the check stopped with an error: {type(e).__name__}: {e}"]
    return verdict(reasons)


if __name__ == "__main__":
    sys.exit(main())
