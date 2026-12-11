"""paper/assemble.py copies the generated title, abstract and section 7 into the manuscript and touches nothing else."""

from __future__ import annotations

import importlib.util
import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
_spec = importlib.util.spec_from_file_location("assemble", ROOT / "paper" / "assemble.py")
assemble = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(assemble)

# the manuscript itself is published on arXiv and is not part of the public repository
needs_manuscript = pytest.mark.skipif(not (ROOT / "paper" / "manuscript.md").exists(),
                                      reason="paper/manuscript.md is not in this copy of the repository")

MANUSCRIPT = """# An old title

**Working draft.** Sections wait for the analysis of the confirmatory run.

## Abstract

_(To be written.)_

## 1. Introduction

Text of section 1, with a line that mentions ## 7. in the middle of it.

## 6. Development findings

Text of section 6.

## 7. Confirmatory results

_(Empty until the frozen protocol has been run on the held-out topics.)_

## 8. What the activations show

Text of section 8.

### 9.1 What the results mean

_(To be written from sections 7 and 8, once the confirmatory analysis has run.)_
"""
ABSTRACT = f"""# A new title

_{assemble.fx.NOT_AFFILIATED}_

**A note that the analysis was amended.**

First paragraph of the abstract.

_5 words._
"""
SECTION7 = """## 7. Confirmatory results

### 7.1 The run

The run, in one paragraph.

### 7.2 The primary hypothesis

**H1.** A difference.
"""


def test_copies_the_three_pieces_and_nothing_else():
    out = assemble.assemble(MANUSCRIPT, ABSTRACT, SECTION7)
    assert out.startswith("# A new title\n\n**Working draft.**")
    assert (
        "## Abstract\n\n**A note that the analysis was amended.**\n\nFirst paragraph of the abstract.\n\n## 1. Introduction"
        in out
    )
    assert assemble.fx.NOT_AFFILIATED not in out and "5 words" not in out and "An old title" not in out
    assert SECTION7.strip() + "\n\n## 8. What the activations show" in out
    assert "_(Empty until" not in out
    # everything from section 1 to the head of section 7, and from section 8 on, is the manuscript's own text
    assert MANUSCRIPT[MANUSCRIPT.index("\n## 1. ") : MANUSCRIPT.index("\n## 7. ")] in out
    assert out.endswith(MANUSCRIPT[MANUSCRIPT.index("\n## 8. ") :])


def test_running_it_again_changes_nothing():
    once = assemble.assemble(MANUSCRIPT, ABSTRACT, SECTION7)
    assert assemble.assemble(once, ABSTRACT, SECTION7) == once


@needs_manuscript
def test_the_real_manuscript_keeps_every_other_section():
    manuscript = (ROOT / "paper" / "manuscript.md").read_text(encoding="utf-8")
    out = assemble.assemble(
        manuscript,
        (ROOT / "paper" / "ABSTRACT_dev.md").read_text(encoding="utf-8"),
        (ROOT / "paper" / "section7_dev.md").read_text(encoding="utf-8"),
    )
    lines = manuscript.split("\n")
    kept = [
        (assemble.line_of(lines, "## 1. ", "m"), assemble.line_of(lines, "## 7. ", "m")),
        (assemble.line_of(lines, "## 8. ", "m"), len(lines)),
    ]
    for a, b in kept:
        assert "\n".join(lines[a:b]) in out
    assert (ROOT / "paper" / "section7_dev.md").read_text(encoding="utf-8").strip() in out
    assert [h for h in out.split("\n") if h.startswith("## ")] == [h for h in lines if h.startswith("## ")]


@pytest.mark.parametrize(
    ("manuscript", "abstract", "section7"),
    [
        (
            MANUSCRIPT.replace("## 8. What the activations show", "## Eight"),
            ABSTRACT,
            SECTION7,
        ),  # a heading is missing
        (MANUSCRIPT + "\n## 7. Confirmatory results\n", ABSTRACT, SECTION7),  # a heading occurs twice
        (
            MANUSCRIPT,
            ABSTRACT.replace("# A new title", "A new title"),
            SECTION7,
        ),  # no title in the abstract file
        (
            MANUSCRIPT,
            ABSTRACT,
            SECTION7.replace("## 7. Confirmatory results", "## Results"),
        ),  # not a section 7
        (MANUSCRIPT, f"# A new title\n\n_{assemble.fx.NOT_AFFILIATED}_\n", SECTION7),  # no abstract text
    ],
)
def test_stops_on_a_file_it_does_not_recognise(manuscript, abstract, section7):
    with pytest.raises(SystemExit):
        assemble.assemble(manuscript, abstract, section7)


def _trial(tmp_path: Path) -> tuple[Path, Path]:
    """Copies of the rehearsal's summary and of the two generated pieces, the pieces newer than the summary."""
    results, pieces = tmp_path / "results", tmp_path / "pieces"
    results.mkdir()
    pieces.mkdir()
    name = "confirm_dev_summary_medgemma2-e4b-q4km.json"
    shutil.copy(ROOT / "results" / name, results / name)
    os.utime(results / name, (1_000_000_000, 1_000_000_000))
    for piece in ("ABSTRACT_dev.md", "section7_dev.md"):
        shutil.copy(ROOT / "paper" / piece, pieces / piece)
    return results, pieces


def _run(*args: str) -> subprocess.CompletedProcess:
    return subprocess.run(
        [sys.executable, "-B", str(ROOT / "paper" / "assemble.py"), *args],
        capture_output=True,
        text=True,
        check=False,
    )


@needs_manuscript
def test_a_rehearsal_is_never_written_into_the_manuscript(tmp_path):
    results, pieces = _trial(tmp_path)
    where = ["--split", "dev", "--results-dir", str(results), "--pieces-dir", str(pieces)]
    before = (ROOT / "paper" / "manuscript.md").read_bytes()
    for extra in ([], ["--out", str(ROOT / "paper" / "manuscript.md")]):
        done = _run(*where, *extra)
        assert done.returncode != 0 and "rehearsal" in done.stderr
    done = _run(*where, "--out", str(tmp_path / "trial.md"))
    assert done.returncode == 0, done.stderr
    assert (tmp_path / "trial.md").read_text(encoding="utf-8").count("\n## 7. Confirmatory results\n") == 1
    assert (ROOT / "paper" / "manuscript.md").read_bytes() == before


def test_says_what_is_still_to_be_written_by_hand(tmp_path):
    """Checked on manuscripts of its own, so that it does not depend on how far the real one has been written."""
    results, pieces = _trial(tmp_path)
    where = ["--split", "dev", "--results-dir", str(results), "--pieces-dir", str(pieces)]
    where += ["--out", str(tmp_path / "trial.md")]
    (tmp_path / "waiting.md").write_text(MANUSCRIPT, encoding="utf-8")
    done = _run(*where, "--manuscript", str(tmp_path / "waiting.md"))
    assert done.returncode == 0, done.stderr
    assert "STILL TO WRITE BY HAND: section 9.1" in done.stdout
    assert "STILL TO WRITE BY HAND: the status paragraph under the title" in done.stdout
    written = MANUSCRIPT.replace("wait for the analysis of the confirmatory run", "report the analysis")
    written = written.replace("_(To be written from sections 7 and 8", "Written from sections 7 and 8")
    (tmp_path / "written.md").write_text(written, encoding="utf-8")
    done = _run(*where, "--manuscript", str(tmp_path / "written.md"))
    assert done.returncode == 0, done.stderr
    assert "STILL TO WRITE BY HAND" not in done.stdout


def test_stops_on_pieces_older_than_the_analysis_or_on_an_incomplete_analysis(tmp_path):
    results, pieces = _trial(tmp_path)
    where = [
        "--split",
        "dev",
        "--results-dir",
        str(results),
        "--pieces-dir",
        str(pieces),
        "--out",
        str(tmp_path / "trial.md"),
    ]
    os.utime(pieces / "section7_dev.md", (999_999_000, 999_999_000))
    done = _run(*where)
    assert done.returncode != 0 and "older than the analysis summary" in done.stderr
    os.utime(pieces / "section7_dev.md")
    summary = results / "confirm_dev_summary_medgemma2-e4b-q4km.json"
    summary.write_text(
        summary.read_text(encoding="utf-8").replace('"complete": true', '"complete": false', 1),
        encoding="utf-8",
    )
    os.utime(summary, (1_000_000_000, 1_000_000_000))
    done = _run(*where)
    assert done.returncode != 0 and "not complete" in done.stderr
    assert not (tmp_path / "trial.md").exists()
