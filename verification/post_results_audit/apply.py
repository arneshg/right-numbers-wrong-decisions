"""Lists the findings in the reviewers' notes of this folder and applies the ones named on the command line.

    python verification/post_results_audit/apply.py notes_C.md                  # list: id, file, whether the quote is found
    python verification/post_results_audit/apply.py notes_C.md --show C03 C04   # print the replacements in full
    python verification/post_results_audit/apply.py notes_C.md --apply C03 C04  # replace the quoted text

A finding is a heading "## <id>. <file> ..." (or "### <id>. ..." with the file given once for the notes), a "Quote:"
block and a "Replacement:" block. A replacement is applied only if its quote occurs exactly once in the file; it is
wrapped to the document's line length, with the indentation of a list item kept. Nothing is applied that the author
did not name: the notes are proposals by language-model reviewers, and each was read before it was applied. What was
applied is appended to applied.md in this folder.
"""

from __future__ import annotations

import argparse
import re
import sys
import textwrap
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
HEAD = re.compile(r"^#{2,3} ([A-Z]+\d+)\. (.*)$")
FILES = (
    "paper/manuscript.md",
    "README.md",
    "docs/LIMITATIONS.md",
    "docs/COVERAGE.md",
    "docs/outreach/RESEARCHERS.md",
)
FILES += (
    "paper/SUMMARY_heldout.md",
    "paper/TALK_heldout.md",
    "paper/EMAIL_heldout.md",
    "paper/ABSTRACT_heldout.md",
)
WIDTH = 115


def block(lines: list[str], start: int) -> tuple[str, int]:
    """The text of the fenced block that follows line `start`, and the index after it."""
    i = start
    while i < len(lines) and not lines[i].startswith("```"):
        i += 1
    j = i + 1
    while j < len(lines) and not lines[j].startswith("```"):
        j += 1
    return "\n".join(lines[i + 1 : j]), j + 1


def findings(path: Path, default_file: str | None) -> list[dict]:
    lines = path.read_text(encoding="utf-8").split("\n")
    out, i = [], 0
    while i < len(lines):
        m = HEAD.match(lines[i])
        if not m:
            i += 1
            continue
        item = {
            "id": m.group(1),
            "head": m.group(2),
            "file": next((f for f in FILES if f in m.group(2)), default_file),
        }
        j = i + 1
        while j < len(lines) and not HEAD.match(lines[j]):
            if lines[j].startswith("Quote"):
                item["quote"], j = block(lines, j)
            elif lines[j].startswith(("Replacement", "Corrected")):
                item["replacement"], j = block(lines, j)
            else:
                j += 1
        if "quote" in item and "replacement" in item:
            out.append(item)
        i = j
    return out


def fill(text: str, width: int, **kw) -> str:
    """Wrapped at spaces only: a line broken after a hyphen would read as two words once rendered."""
    return textwrap.fill(text, width, break_on_hyphens=False, break_long_words=False, **kw)


ITEM = re.compile(r"^(\s*)((?:[-*]|\d+\.)\s+)")


def wrapped(replacement: str, quote: str) -> str:
    """The replacement in lines of the document's length. Headings, table rows and fences are left as they are, a
    list item keeps its hanging indentation, and a paragraph that continues inside a list item keeps the
    indentation that the quoted text had."""
    qlines = quote.split("\n")
    first_indent = re.match(r"^\s*", qlines[0]).group(0)
    cont = re.match(r"^\s*", qlines[1]).group(0) if len(qlines) > 1 else first_indent
    quoted_item = ITEM.match(qlines[0])
    blocks: list[list[str]] = []
    for raw in replacement.strip("\n").split("\n"):
        line = raw.rstrip()
        if not line.strip():
            blocks.append(["blank", ""])
        elif line.lstrip().startswith(("#", "|", "```")):
            blocks.append(["verbatim", line])
        elif ITEM.match(line):
            blocks.append(["item", line.strip()])
        elif blocks and blocks[-1][0] in ("item", "para"):
            blocks[-1][1] += " " + line.strip()
        else:
            blocks.append(["para", line.strip()])
    out = []
    for k, (kind, text) in enumerate(blocks):
        if kind in ("blank", "verbatim"):
            out.append(text)
        elif kind == "item":
            lead = quoted_item.group(1) if quoted_item else ""
            hang = lead + " " * len(ITEM.match(text).group(2))
            out.append(fill(text, WIDTH, initial_indent=lead, subsequent_indent=hang))
        else:
            out.append(
                fill(text, WIDTH, initial_indent=first_indent if k == 0 else cont, subsequent_indent=cont)
            )
    return "\n".join(out)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("notes")
    ap.add_argument("--file", help="the file the notes are about, when their headings do not name it")
    ap.add_argument("--show", nargs="*", default=[])
    ap.add_argument("--apply", nargs="*", default=[])
    args = ap.parse_args()
    items = findings(HERE / args.notes, args.file)
    by_id = {x["id"]: x for x in items}
    for wanted in (*args.show, *args.apply):
        if wanted not in by_id:
            sys.exit(f"no finding {wanted} in {args.notes}")
    if not args.show and not args.apply:
        for x in items:
            n = (ROOT / x["file"]).read_text(encoding="utf-8").count(x["quote"]) if x["file"] else -1
            print(f"{x['id']:5} {x['file'] or '?':32} quote found {n} time(s)  {x['head'][:70]}")
        return
    for wanted in args.show:
        x = by_id[wanted]
        print(
            f"=== {wanted} ({x['file']}) {x['head'][:90]}\n--- quote\n{x['quote']}\n--- replacement\n{wrapped(x['replacement'], x['quote'])}\n"
        )
    log = []
    for wanted in args.apply:
        x = by_id[wanted]
        target = ROOT / x["file"]
        text = target.read_text(encoding="utf-8")
        if text.count(x["quote"]) != 1:
            sys.exit(
                f"{wanted}: the quote occurs {text.count(x['quote'])} times in {x['file']}; nothing was applied for it"
            )
        target.write_text(text.replace(x["quote"], wrapped(x["replacement"], x["quote"])), encoding="utf-8")
        log.append(f"- {wanted} ({args.notes}) applied to `{x['file']}`: {x['head'][:100]}")
        print(log[-1])
    if log:
        with open(HERE / "applied.md", "a", encoding="utf-8") as fh:
            fh.write("\n".join(log) + "\n")


if __name__ == "__main__":
    main()
