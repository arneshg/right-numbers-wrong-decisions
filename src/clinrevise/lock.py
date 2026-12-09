"""One lock on everything reserved for the confirmatory run.

Reserved material: the held-out topics, and the second set of controlled intervals (design "d2"). Neither may reach
a model before docs/PROTOCOL.md is frozen, and afterwards only under the frozen plan: the caller hands in the hash
of the plan it has just computed, and that hash must be the one named in the protocol's status paragraph. The two
run loops in ``runner`` make this check for every reserved call. experiments/confirm.py is the only script that
computes the plan; it makes the same check before any stage, including its recognition stage, which talks to the
server directly. Two tools pass no run loop and are bound by the protocol's text, not by this file: the activation
tool under tools/, and scripts/replicate_full_precision.py, which asks ``require_reported``.

The status paragraph is the first paragraph of the protocol that begins "Status:". It is the only place read, so
quoting its words elsewhere in the document changes nothing. Frozen means that it begins

    Status: **FROZEN** on <date>; plan sha256 `<64 hexadecimal digits>`.
"""

from __future__ import annotations

import json
import re
from pathlib import Path

__all__ = ["FROZEN_MARK", "frozen_plan_hash", "is_frozen", "require_frozen", "require_reported", "reserved"]

ROOT = Path(__file__).resolve().parents[2]
PROTOCOL = ROOT / "docs" / "PROTOCOL.md"
SUMMARY = ROOT / "results" / "confirm_heldout_summary_medgemma2-e4b-q4km.json"  # written by analysis/confirm.py
FROZEN_MARK = "Status: **FROZEN**"
_PLAN = re.compile(r"plan sha256 `([0-9a-f]{64})`")


def _status() -> str:
    """The status paragraph: from the first line that begins "Status:" to the next blank line, white space collapsed
    (the paragraph may be wrapped anywhere between words).
    """
    if not PROTOCOL.exists():
        return ""
    lines = PROTOCOL.read_text(encoding="utf-8").splitlines()
    for i, line in enumerate(lines):
        if line.startswith("Status:"):
            para = []
            for x in lines[i:]:
                if not x.strip():
                    break
                para.append(x)
            return " ".join(" ".join(para).split())
    return ""


def frozen_plan_hash() -> str | None:
    """The plan hash named in the status paragraph, if that paragraph says frozen; otherwise None."""
    s = _status()
    m = _PLAN.search(s)
    return m.group(1) if m and s.startswith(FROZEN_MARK) else None


def is_frozen() -> bool:
    """Frozen means both: the status paragraph begins with the mark and it names a plan hash."""
    return frozen_plan_hash() is not None


def reserved(meta: dict) -> bool:
    """Does this call belong to material reserved for the confirmatory run?"""
    return meta.get("split") == "heldout" or meta.get("design") == "d2"


def require_frozen(what: str, plan_hash: str | None) -> None:
    """Refuse unless the protocol is frozen and names exactly the plan the caller computed."""
    if not is_frozen():
        raise SystemExit(f"locked: {what} is reserved for the confirmatory run and docs/PROTOCOL.md is not frozen")
    if plan_hash is None:
        raise SystemExit(f"locked: {what} is reserved for the confirmatory run, which goes through experiments/confirm.py only (no plan hash was handed in)")
    if frozen_plan_hash() != plan_hash:
        raise SystemExit(
            f"locked: the plan computed now ({plan_hash[:16]}...) is not the plan named in the frozen protocol "
            f"({(frozen_plan_hash() or 'none')[:16]}...). Prompts, formats, sample, code or inputs have changed since freezing."
        )


def require_reported(what: str) -> None:
    """For work outside the plan that touches reserved material (a replication on other weights, a page built from
    held-out outputs): allowed once the confirmatory analysis has been run on a complete run.
    """
    done = False
    if is_frozen() and SUMMARY.exists():
        try:
            done = json.loads(SUMMARY.read_text(encoding="utf-8")).get("complete") is True
        except json.JSONDecodeError:
            done = False
    if not done:
        raise SystemExit(f"locked: {what} waits until the confirmatory analysis has been run on a complete run ({SUMMARY.relative_to(ROOT)})")
