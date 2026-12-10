"""Facts about the confirmatory run for its ledger entry, read from the queue log, the row counts and the stored
plan. It opens no output of a run: it counts lines, reads the runner's log and hashes the report and summary files.

    python scripts/run_facts.py [--split heldout]

Prints a block of Markdown: when each stage started and ended, how many rows each run file holds against the plan,
the pauses of the governor, steps that were run again, and the SHA-256 of the analysis reports and summaries.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MAIN = "medgemma2-e4b-q4km"
OTHERS = ("medgemma2-e4b-udq4kxl", "gemma4-e4b-udq4kxl")
STAMP = re.compile(r"^=== \[(\d{4}-\d\d-\d\d \d\d:\d\d:\d\d)\] (.*)$")


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest() if path.exists() else "missing"


def lines_of(path: Path) -> int | None:
    if not path.exists():
        return None
    with open(path, "rb") as fh:
        return sum(1 for _ in fh)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--split", default="heldout")
    ap.add_argument(
        "--since", default="2026-12-09 21:45:00", help="only log lines from this time on (the freeze)"
    )
    args = ap.parse_args()
    since = datetime.strptime(args.since, "%Y-%m-%d %H:%M:%S")
    events = []
    for line in (ROOT / "runs" / "queue.log").read_text(encoding="utf-8", errors="replace").splitlines():
        m = STAMP.match(line)
        if m and datetime.strptime(m.group(1), "%Y-%m-%d %H:%M:%S") >= since:
            events.append((datetime.strptime(m.group(1), "%Y-%m-%d %H:%M:%S"), m.group(2)))
    out = [
        "**Steps, from the runner's log.**\n",
        "| Step | Started | Ended | Hours | Exit |",
        "| --- | --- | --- | --- | --- |",
    ]
    open_steps: dict[str, datetime] = {}
    starts: dict[str, list[datetime]] = {}
    for t, text in events:
        if text.startswith("START "):
            open_steps[text[6:]] = t
            starts.setdefault(text[6:], []).append(t)
        elif text.startswith("END rc="):
            rc, cmd = text[7:].split(" ", 1)
            t0 = open_steps.pop(cmd, None)
            short = re.sub(
                r"--model \S+ --model-sha256 \S+", "--model …", cmd.replace("../.venv/bin/python ", "")
            )[:110]
            out.append(
                f"| `{short}` | {t0:%m-%d %H:%M} | {t:%m-%d %H:%M} | {(t - t0).total_seconds() / 3600:.2f} | {rc} |"
                if t0
                else f"| `{short}` | ? | {t:%m-%d %H:%M} | ? | {rc} |"
            )
    for cmd, t0 in open_steps.items():
        out.append(
            f"| `{cmd.replace('../.venv/bin/python ', '')[:110]}` | {t0:%m-%d %H:%M} | (no end line) | | |"
        )
    pauses = [(t, text) for t, text in events if text.startswith("GOVERNOR: paused")]
    resumes = [t for t, text in events if text.startswith("GOVERNOR: resumed")]
    paused = sum((r - p[0]).total_seconds() for p, r in zip(pauses, resumes, strict=False))
    again = [
        text
        for _, text in events
        if "running the step again" in text or "the governor stopped" in text or "QUEUE STOPPED" in text
    ]
    out.append(f"\nThe governor paused the model {len(pauses)} times, {paused / 60:.1f} minutes in all"
               + (": " + "; ".join(f"{t:%H:%M} {re.sub(r'^GOVERNOR: paused the model ', '', x)}" for t, x in pauses) if pauses else "") + ".")  # fmt: skip
    out.append("Steps stopped or run again by the runner: " + ("; ".join(again) if again else "none") + ".")
    runner_starts = [
        t for t, text in events if text.startswith("caffeinate holds off idle sleep until this runner")
    ]
    out.append(
        f"Starts of the runner: {len(runner_starts)} ({', '.join(f'{t:%m-%d %H:%M:%S}' for t in runner_starts)})."
    )
    repeated = {cmd: ts for cmd, ts in starts.items() if len(ts) > 1}
    for cmd, ts in repeated.items():
        short = re.sub(
            r"--model \S+ --model-sha256 \S+", "--model …", cmd.replace("../.venv/bin/python ", "")
        )[:70]
        out.append(
            f"Started {len(ts)} times (the table shows the last start): `{short}` at {', '.join(f'{t:%H:%M:%S}' for t in ts)}."
        )
    if not repeated:
        out.append("No step was started more than once.")

    plan = json.loads((ROOT / "benchmark" / f"confirm_plan_{args.split}.json").read_text())
    stages = (plan.get("body") or plan).get("stages") or {}
    out += ["\n**Rows against the plan.**\n", "| File | Rows | Planned calls |", "| --- | --- | --- |"]
    files = {"items": f"confirm_{args.split}_items_{MAIN}.jsonl", "sweep": f"confirm_{args.split}_sweep_{MAIN}.jsonl", "controlled": f"confirm_controlled_{MAIN}.jsonl",
             "probes": f"confirm_{args.split}_probes_{MAIN}.jsonl", "seq": f"confirm_{args.split}_seq_{MAIN}.jsonl",
             "recognition": f"confirm_{args.split}_recognition_{MAIN}.jsonl", "think": f"confirm_{args.split}_think_{MAIN}.jsonl"}  # fmt: skip
    for stage, name in files.items():
        n = (stages.get(stage) or {}).get("n")
        out.append(
            f"| `runs/{name}` | {lines_of(ROOT / 'runs' / name)} | {n if n is not None else 'not in the plan body'}{' (at most)' if stage == 'seq' else ''} |"
        )
    for tag in OTHERS:
        for name in (f"confirm_{args.split}_probes_{tag}.jsonl", f"confirm_controlled_{tag}.jsonl"):
            out.append(
                f"| `runs/{name}` | {lines_of(ROOT / 'runs' / name)} | {'1,896' if 'probes' in name else '4,275'} |"
            )
    out += ["\n**Files of the analysis.**\n", "| File | SHA-256 |", "| --- | --- |"]
    for tag in (MAIN, *OTHERS):
        for name in (
            f"confirm_{args.split}_report_{tag}.txt",
            f"confirm_{args.split}_summary_{tag}.json",
            f"control_gate_{tag}.json",
        ):
            if tag == MAIN and name.startswith("control_gate"):
                continue
            out.append(f"| `results/{name}` | `{sha(ROOT / 'results' / name)}` |")
    status = (
        (ROOT / "docs" / "PROTOCOL.md").read_text(encoding="utf-8").split("\n\n")[1][:160].replace("\n", " ")
    )
    out.append(f"\nPlan named by the protocol: {status}…")
    print("\n".join(out))


if __name__ == "__main__":
    main()
