"""Facts for the freeze of docs/PROTOCOL.md and its ledger entry. Reads only; calls no model.

    python scripts/freeze_check.py [--fmt v3m]

Prints
  * the hash of the held-out plan computed from the code as it stands, and the hash named in the protocol (if frozen);
  * whether any stored model output or cache row belongs to reserved material (a held-out topic, or the second set of
    controlled intervals), which must not be the case before the freeze;
  * whether the held-out output and cache files exist;
  * whether the files the plan hash covers are committed as they stand.
Exits with status 1 if reserved material has reached a file under runs/ while the protocol is not frozen.
"""

from __future__ import annotations

import argparse
import importlib.util
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from clinrevise import lock  # noqa: E402
from clinrevise.topics import eligible_topics  # noqa: E402

RESERVED = (b'"split": "heldout"', b'"design": "d2"', b"ctl-d2")


def reserved_rows(path: Path) -> int:
    n = 0
    with open(path, "rb") as fh:
        for line in fh:
            if any(mark in line for mark in RESERVED):
                n += 1
    return n


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--fmt", default="v3m")
    ap.add_argument("--tag", default="medgemma2-e4b-q4km")
    args = ap.parse_args()

    spec = importlib.util.spec_from_file_location("confirm_experiment", ROOT / "experiments" / "confirm.py")
    cf = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(cf)
    pl = cf.plan(eligible_topics(), "heldout", args.fmt)
    print(f"held-out plan computed now: {pl['sha256']}")
    print(f"   scenarios {pl['scenarios']}, patients {pl['patients']}, calls {pl['calls']}")
    print(f"   longest prompts (estimated tokens) {pl['longest_prompt_estimated_tokens']}; room {pl['room']}; too long: {pl['too_long'] or 'none'}")
    stored = ROOT / "benchmark" / "confirm_plan_heldout.json"
    if stored.exists():
        s = json.loads(stored.read_text())["sha256"]
        print(f"stored plan file: {s} ({'the same' if s == pl['sha256'] else 'DIFFERENT from the plan computed now'})")
    else:
        print("stored plan file: none yet")
    print(f"protocol frozen: {lock.is_frozen()}; plan named in the protocol: {lock.frozen_plan_hash()}")
    if lock.is_frozen():
        print("   the run would " + ("start" if lock.frozen_plan_hash() == pl["sha256"] else "REFUSE to start: the hashes differ"))

    runs = ROOT / "runs"
    hits = {}
    for path in sorted([*runs.glob("*.jsonl"), *(runs / "cache").glob("*.jsonl")]):
        n = reserved_rows(path)
        if n:
            hits[str(path.relative_to(ROOT))] = n
    print(f"files under runs/ with rows of reserved material: {hits or 'none'}")
    held = sorted(str(p.relative_to(ROOT)) for p in [*runs.glob("confirm_heldout_*"), *runs.glob("confirm_controlled_*"), *(runs / "cache").glob("*_confirm_heldout.jsonl")])
    print(f"held-out output and cache files: {held or 'none'}")

    def git(*a: str) -> str:
        return subprocess.run(["git", "-C", str(ROOT), *a], capture_output=True, text=True, timeout=60).stdout.strip()

    dirty = git("status", "--porcelain", "--", *cf.CODE_FILES, "benchmark/scenarios_heldout.jsonl", "docs/PROTOCOL.md", "benchmark/confirm_plan_heldout.json")
    print(f"git HEAD {git('rev-parse', 'HEAD')}; hashed files with uncommitted changes: {dirty or 'none'}")
    if hits and not lock.is_frozen():
        raise SystemExit(1)


if __name__ == "__main__":
    main()
