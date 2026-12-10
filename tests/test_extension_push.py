"""The tool that brings a notebook session's rows back (extension/kaggle/push.py): a stored row is never replaced."""

from __future__ import annotations

import importlib.util
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
_spec = importlib.util.spec_from_file_location("extension_push", ROOT / "extension" / "kaggle" / "push.py")
push = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(push)


def row(i: str, answer: str) -> str:
    return json.dumps({"call_id": i, "content": answer}) + "\n"


def test_a_row_is_added_once_and_never_replaced(tmp_path):
    first, second, dest = tmp_path / "s1.jsonl", tmp_path / "s2.jsonl", tmp_path / "runs" / "heldout_gen_m.jsonl"
    first.write_text(row("a", "first") + row("b", "first"), encoding="utf-8")
    assert push.merge_rows(first, dest) == (2, 0)
    # a second session that started from nothing wrote a, b again (other bytes) and two more
    second.write_text(row("a", "again") + row("b", "again") + row("c", "new") + row("d", "new"), encoding="utf-8")
    assert push.merge_rows(second, dest) == (2, 2)
    kept = [json.loads(x) for x in dest.read_text(encoding="utf-8").splitlines()]
    assert [(r["call_id"], r["content"]) for r in kept] == [("a", "first"), ("b", "first"), ("c", "new"), ("d", "new")]
    assert push.merge_rows(second, dest) == (0, 4)  # fetching a session twice changes nothing
    assert dest.read_text(encoding="utf-8").count("\n") == 4


def test_a_torn_last_line_is_neither_merged_nor_glued_to_the_next_row(tmp_path):
    src, dest = tmp_path / "s.jsonl", tmp_path / "d.jsonl"
    dest.write_text(row("a", "x") + '{"call_id": "b", "conte', encoding="utf-8")  # a session ended in the middle of a line
    src.write_text(row("b", "whole") + '{"call_id": "c", "con', encoding="utf-8")
    assert push.merge_rows(src, dest) == (1, 0)
    lines = dest.read_text(encoding="utf-8").splitlines()
    assert json.loads(lines[-1]) == {"call_id": "b", "content": "whole"} and len(lines) == 3  # the torn line stays as it was, on a line of its own


def test_run_info_lines_have_no_id_and_are_kept_once(tmp_path):
    src, dest = tmp_path / "s.jsonl", tmp_path / "d.jsonl"
    a, b = json.dumps({"tag": "m", "split": "dev", "started": "1"}) + "\n", json.dumps({"tag": "m", "split": "heldout", "started": "2"}) + "\n"
    dest.write_text(a, encoding="utf-8")
    src.write_text(a + b, encoding="utf-8")
    assert push.merge_rows(src, dest) == (1, 1)
    assert dest.read_text(encoding="utf-8") == a + b


def test_what_is_uploaded_and_what_is_not():
    assert "extension/kaggle/sessions/" in push.SKIP and "extension/runs/" in push.SKIP and "extension/results/" in push.SKIP
    files = push.tracked()
    assert "extension/run.py" in files and "extension/models.json" in files and "docs/EXTENSION_PROTOCOL.md" in files
    # no model output and no weights, except the two outputs of the frozen study that the extension's plan hashes
    assert [f for f in files if f.startswith(("extension/runs/", "extension/results/", "runs/", "results/", "models/"))] == sorted(push.FROZEN_OUTPUTS)
