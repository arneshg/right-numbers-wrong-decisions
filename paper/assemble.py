"""Copies the pieces written from the analysis into the manuscript: the title, the abstract and section 7.

    python paper/assemble.py --split heldout                # after scripts/after_analysis.sh
    python paper/assemble.py --split dev --out trial.md     # a trial; a rehearsal is never written into the manuscript

It copies text and writes none. The title and the abstract come from paper/ABSTRACT_<split>.md and section 7 from
paper/section7_<split>.md, which the generators wrote from the stored analysis; copying them by script keeps the
manuscript's statements of result identical to the generated ones. Section 9.1 and the status paragraph under the
title are written by hand, and the script says so while they still read as if the results were awaited. Running it
again changes nothing unless the generated pieces changed.
"""

from __future__ import annotations

import argparse
import importlib.util
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PAPER = ROOT / "paper"
TAG = "medgemma2-e4b-q4km"
_spec = importlib.util.spec_from_file_location("findings", PAPER / "findings.py")
fx = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(fx)

ABSTRACT, INTRO, SECTION7, SECTION8 = "## Abstract", "## 1. ", "## 7. ", "## 8. "
AWAITED = {
    "the status paragraph under the title": "wait for the analysis of the confirmatory run",
    "section 9.1": "_(To be written from sections 7 and 8",
}


def line_of(lines: list[str], start: str, what: str) -> int:
    """Index of the one line that starts with `start`; stops if there is none or more than one."""
    hits = [i for i, line in enumerate(lines) if line.startswith(start)]
    if len(hits) != 1:
        sys.exit(f"{what}: {len(hits)} lines start with {start!r}, expected exactly one")
    return hits[0]


def abstract_parts(abstract_md: str) -> tuple[str, str]:
    """The title line and the abstract's paragraphs, without the line on affiliation (the manuscript's header has it)
    and without the count of words.
    """
    paragraphs = [p.strip() for p in abstract_md.strip().split("\n\n") if p.strip()]
    if not paragraphs or not paragraphs[0].startswith("# "):
        sys.exit("the abstract file does not start with a title line")
    body = [
        p
        for p in paragraphs[1:]
        if p.strip("_") != fx.NOT_AFFILIATED and not (p.startswith("_") and p.endswith(" words._"))
    ]
    if not body:
        sys.exit("the abstract file holds no text under its title")
    return paragraphs[0], "\n\n".join(body)


def assemble(manuscript: str, abstract_md: str, section7_md: str) -> str:
    title, abstract = abstract_parts(abstract_md)
    section7 = section7_md.strip()
    if not section7.startswith(SECTION7):
        sys.exit(f"the section file does not start with a heading {SECTION7!r}")
    lines = manuscript.split("\n")
    if not lines[0].startswith("# "):
        sys.exit("the manuscript does not start with a title line")
    a, i = line_of(lines, ABSTRACT, "manuscript"), line_of(lines, INTRO, "manuscript")
    s7, s8 = line_of(lines, SECTION7, "manuscript"), line_of(lines, SECTION8, "manuscript")
    if not 0 < a < i < s7 < s8:
        sys.exit("the manuscript's headings are not in the order abstract, section 1, section 7, section 8")
    out = [title, *lines[1 : a + 1], "", abstract, "", *lines[i:s7], section7, "", *lines[s8:]]
    return "\n".join(out)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--split", required=True, choices=["dev", "heldout"])
    ap.add_argument("--tag", default=TAG)
    ap.add_argument("--results-dir", type=Path, default=ROOT / "results")
    ap.add_argument(
        "--pieces-dir", type=Path, default=PAPER, help="where ABSTRACT_<split>.md and section7_<split>.md are"
    )
    ap.add_argument("--manuscript", type=Path, default=PAPER / "manuscript.md")
    ap.add_argument(
        "--out", type=Path, help="where to write (default for the held-out run: the manuscript itself)"
    )
    args = ap.parse_args()
    if args.split == "dev" and args.out is None:
        sys.exit("a rehearsal is not written into the manuscript: give --out for a trial")
    dest = args.out or args.manuscript
    if args.split == "dev" and dest.resolve() == (PAPER / "manuscript.md").resolve():
        sys.exit("a rehearsal is not written into the manuscript: give another --out")
    summaries = [
        p
        for p in (
            args.results_dir / f"confirm_{args.split}_summary_{args.tag}{s}.json" for s in ("", "_amended")
        )
        if p.exists()
    ]
    if not summaries:
        sys.exit(f"no analysis summary for {args.split} in {args.results_dir}")
    if json.loads(summaries[0].read_text(encoding="utf-8")).get("complete") is not True:
        sys.exit(f"the analysis in {summaries[0]} is not complete: nothing is written from an incomplete run")
    pieces = [args.pieces_dir / f"ABSTRACT_{args.split}.md", args.pieces_dir / f"section7_{args.split}.md"]
    newest = max(p.stat().st_mtime for p in summaries)
    for piece in pieces:
        if not piece.exists():
            sys.exit(f"{piece} does not exist: run scripts/after_analysis.sh first")
        if piece.stat().st_mtime < newest:
            sys.exit(f"{piece} is older than the analysis summary: run scripts/after_analysis.sh again")
    before = args.manuscript.read_text(encoding="utf-8")
    after = assemble(before, pieces[0].read_text(encoding="utf-8"), pieces[1].read_text(encoding="utf-8"))
    dest.write_text(after, encoding="utf-8")
    print(
        f"written {dest}: {len(after.split())} words ({len(after.split()) - len(before.split()):+d}); title: {after.split(chr(10), 1)[0][2:]}"
    )
    for what, mark in AWAITED.items():
        if mark in after:
            print(f"STILL TO WRITE BY HAND: {what} (it still holds {mark!r})")


if __name__ == "__main__":
    main()
