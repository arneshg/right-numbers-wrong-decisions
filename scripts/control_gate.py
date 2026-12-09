"""The gate before the held-out probes of one of the two other models (docs/PROTOCOL.md, section 2). Reads files
only; calls no model.

    ../.venv/bin/python scripts/control_gate.py --tag <tag> --then "<command>"

The two queue lines before the gate (runs/queue_heldout.txt) run that model on development material and write

    runs/r1_dev_probes_<tag>.jsonl   experiments/r1_dev.py --stages P: probes on development topics
    runs/r6_sanity_<tag>.jsonl       experiments/r6_controlled.py --name r6_sanity: every fifth probe of the first set
                                     of controlled intervals, full display

Each row is one teacher-forced probe. Its field ``p_candidates`` is the next-token probability that the two (or
three) candidate tokens hold together; a model that answers in the expected form puts nearly all of it there.

Verdict. PASS if both files exist, hold at least 100 probes together, and at least 99% of those probes have
``p_candidates`` of at least 0.90. Anything else is FAIL. A probe is a row with a call id, counted once per id (the
first row is kept, as in the analysis). A probe without a number in ``p_candidates`` does not meet 0.90. A line that
is not a JSON object with a call id is not a probe; such lines are counted and reported.

What follows from the verdict:

    PASS     one line is printed, results/control_gate_<tag>.json is written, and the gate replaces itself with
             ``bash -c "<command>"``, so its exit status is that command's. bash in turn replaces itself with a
             command that is one program call, as in the queue: the process the runner started is then that program
             itself, and what stops it (a signal from the runner's governor) is seen by the runner as its failure
    FAIL     one line is printed, the file is written, the command is NOT run and the exit status is 0. The queue
             then moves on to the next model, and this model is reported as "not run"
    refusal  exit status 2 and the command is not run, so the queue stops at this line. Two cases: the tag is the
             main model's (the gate is for the other two models; nothing is read or written), or a sanity file holds
             a row of reserved material (split "heldout", design "d2", or an id of the second controlled set), which
             a development file must not contain (the file is written with the verdict REFUSED)

The command runs in the directory the gate was started from, as a line of the queue does.
"""

from __future__ import annotations

import argparse
import json
import os
import shutil
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MAIN_TAG = "medgemma2-e4b-q4km"
SANITY_FILES = ("r1_dev_probes_{tag}.jsonl", "r6_sanity_{tag}.jsonl")
MIN_MASS = 0.90  # next-token probability on the candidate tokens that a probe has to reach
MIN_SHARE_PERCENT = 99  # percent of the probes that have to reach it
MIN_PROBES = 100  # fewer probes than this are not a check
# for a line that cannot be parsed: the marks scripts/freeze_check.py looks for
RESERVED_MARKS = ('"split": "heldout"', '"design": "d2"', "ctl-d2")


def reserved(row: dict) -> bool:
    """The rule of ``clinrevise.lock.reserved``, and the id prefix of the second set of controlled intervals."""
    return row.get("split") == "heldout" or row.get("design") == "d2" or str(row.get("call_id", "")).startswith("ctl-d2")


def sanity_files(tag: str, runs_dir: Path) -> list[Path]:
    return [runs_dir / name.format(tag=tag) for name in SANITY_FILES]


def _shown(path: Path) -> str:
    try:
        return str(path.resolve().relative_to(ROOT))
    except ValueError:
        return str(path)


def read_file(path: Path) -> dict:
    """Counts for one sanity file. A missing file has ``exists`` false and no probes."""
    out = {"file": _shown(path), "exists": path.exists(), "probes": 0, "meeting": 0, "smallest_p_candidates": None,
           "repeated_ids": 0, "lines_that_are_not_probes": 0, "reserved_rows": 0}  # fmt: skip
    if not out["exists"]:
        return out
    seen: set[str] = set()
    with open(path, encoding="utf-8", errors="replace") as fh:
        for line in fh:
            line = line.strip()
            if not line:
                continue
            try:
                row = json.loads(line)
            except json.JSONDecodeError:
                row = None
            if not isinstance(row, dict) or "call_id" not in row:
                out["lines_that_are_not_probes"] += 1
                out["reserved_rows"] += any(mark in line for mark in RESERVED_MARKS)
                continue
            out["reserved_rows"] += reserved(row)
            cid = str(row["call_id"])
            if cid in seen:
                out["repeated_ids"] += 1
                continue
            seen.add(cid)
            out["probes"] += 1
            mass = row.get("p_candidates")
            if isinstance(mass, int | float) and not isinstance(mass, bool) and mass == mass:  # a number, not NaN
                smallest = out["smallest_p_candidates"]
                out["smallest_p_candidates"] = mass if smallest is None else min(smallest, mass)
                out["meeting"] += mass >= MIN_MASS
    return out


def evaluate(tag: str, runs_dir: Path) -> dict:
    """Read the two sanity files of ``tag`` and decide. Returns everything that is written to the result file."""
    files = [read_file(p) for p in sanity_files(tag, runs_dir)]
    n = sum(f["probes"] for f in files)
    k = sum(f["meeting"] for f in files)
    missing = [f["file"] for f in files if not f["exists"]]
    with_reserved = [f["file"] for f in files if f["reserved_rows"]]
    if with_reserved:
        verdict, reason = "REFUSED", f"reserved material in a development file: {', '.join(with_reserved)}"
    elif missing:
        verdict, reason = "FAIL", f"missing: {', '.join(missing)}"
    elif n < MIN_PROBES:
        verdict, reason = "FAIL", f"{n} probes, fewer than {MIN_PROBES}"
    elif 100 * k < MIN_SHARE_PERCENT * n:
        verdict, reason = "FAIL", f"{k} of {n} probes have at least {MIN_MASS:.2f} on the candidate tokens, fewer than {MIN_SHARE_PERCENT}%"
    else:
        verdict, reason = "PASS", f"{k} of {n} probes have at least {MIN_MASS:.2f} on the candidate tokens, at least {MIN_SHARE_PERCENT}%"
    return {
        "tag": tag, "verdict": verdict, "reason": reason, "files": files, "n_probes": n, "n_meeting": k,
        "share": k / n if n else None,
        "thresholds": {"p_candidates_at_least": MIN_MASS, "share_at_least": MIN_SHARE_PERCENT / 100, "probes_at_least": MIN_PROBES},
        "time": time.strftime("%Y-%m-%d %H:%M:%S"),
    }  # fmt: skip


def main() -> None:
    ap = argparse.ArgumentParser(description="Gate before the held-out probes of one of the two other models; reads files only.")
    ap.add_argument("--tag", required=True, help="the tag of the model; not the main model's")
    ap.add_argument("--then", required=True, help="the command to run through bash if the verdict is PASS")
    ap.add_argument("--runs-dir", type=Path, default=ROOT / "runs", help="where the two sanity files are (for tests)")
    ap.add_argument("--results-dir", type=Path, default=ROOT / "results", help="where control_gate_<tag>.json is written (for tests)")
    args = ap.parse_args()

    if args.tag == MAIN_TAG:
        print(f"control gate: refused. {MAIN_TAG} is the main model; the gate is for the two other models. Nothing was read or run.", file=sys.stderr)
        raise SystemExit(2)
    if not args.then.strip():
        print("control gate: refused. --then names no command.", file=sys.stderr)
        raise SystemExit(2)

    res = evaluate(args.tag, args.runs_dir)
    res["then"] = args.then  # the command; it is run only on PASS, after this file has been written
    args.results_dir.mkdir(parents=True, exist_ok=True)
    (args.results_dir / f"control_gate_{args.tag}.json").write_text(json.dumps(res, indent=1) + "\n", encoding="utf-8")

    if res["verdict"] == "REFUSED":
        print(f"control gate {args.tag}: REFUSED ({res['reason']}); the command is not run", file=sys.stderr)
        raise SystemExit(2)
    if res["verdict"] == "FAIL":
        print(f'control gate {args.tag}: FAIL ({res["reason"]}); the command is not run and the model is reported as "not run"', flush=True)
        return
    print(f"control gate {args.tag}: PASS ({res['reason']}); running: {args.then}", flush=True)
    sys.stderr.flush()
    bash = shutil.which("bash") or "/bin/bash"
    os.execv(bash, [bash, "-c", args.then])


if __name__ == "__main__":
    main()
