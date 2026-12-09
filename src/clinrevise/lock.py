"""One lock on everything reserved for the confirmatory run.

Reserved material: the held-out topics, and the second set of controlled intervals (design "d2"). Neither may reach
a model before docs/PROTOCOL.md is frozen. The check sits where every path to a model passes (the two run loops in
``runner``), not in one script, and the confirmatory script adds its own check of the plan hash.
"""

from __future__ import annotations

import re
from pathlib import Path

__all__ = ["FROZEN_MARK", "frozen_plan_hash", "is_frozen", "require_frozen", "reserved"]

PROTOCOL = Path(__file__).resolve().parents[2] / "docs" / "PROTOCOL.md"
FROZEN_MARK = "Status: **FROZEN**"
_PLAN = re.compile(r"plan sha256 `([0-9a-f]{64})`")


def _text() -> str:
    return PROTOCOL.read_text(encoding="utf-8") if PROTOCOL.exists() else ""


def is_frozen() -> bool:
    return FROZEN_MARK in _text()


def frozen_plan_hash() -> str | None:
    m = _PLAN.search(_text())
    return m.group(1) if m and is_frozen() else None


def reserved(meta: dict) -> bool:
    """Does this call belong to material reserved for the confirmatory run?"""
    return meta.get("split") == "heldout" or meta.get("design") == "d2"


def require_frozen(what: str, plan_hash: str | None = None) -> None:
    if not is_frozen():
        raise SystemExit(f"locked: {what} is reserved for the confirmatory run and docs/PROTOCOL.md is not frozen")
    if plan_hash is not None and frozen_plan_hash() != plan_hash:
        raise SystemExit(
            f"locked: the plan computed now ({plan_hash[:16]}...) is not the plan named in the frozen protocol "
            f"({(frozen_plan_hash() or 'none')[:16]}...). Prompts, formats, sample or code have changed since freezing."
        )
