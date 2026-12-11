"""paper/slides.py lays out the generated talk outline and adds no statement and drops none."""

from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
_spec = importlib.util.spec_from_file_location("slides", ROOT / "paper" / "slides.py")
slides = importlib.util.module_from_spec(_spec)
sys.modules["slides"] = slides  # the dataclass in the module looks its module up by name
_spec.loader.exec_module(slides)

TALK = (ROOT / "paper" / "TALK_dev.md").read_text(encoding="utf-8")
OUTLINE = """# Five-minute talk: A title: with a colon

**A label.**

## Slide 1. The question

- The first bullet
- [Name], [affiliation]

> Notes (about 20 seconds): What to say, with a <tag> & an ampersand.

## Slide 2. One figure

- Figure: `figures/out/fig_case_T20-withdraw_hi.png`
- A bullet with `code` and **weight**
A line that is neither a bullet nor a note

## Slide B (backup). Behind the talk

- Last bullet
"""


def page_of(md: str, **kw) -> str:
    title, labels, parsed = slides.parse(md)
    return slides.render(
        title, labels, parsed, kw.get("split", "dev"), slides.TAG, kw.get("author"), kw.get("extra", True)
    )


def test_parses_titles_labels_figures_and_notes():
    title, labels, parsed = slides.parse(OUTLINE)
    assert title == "A title: with a colon"
    assert labels == ["A label."]
    assert [(s.number, s.kind, s.title) for s in parsed] == [
        ("1", "", "The question"),
        ("2", "", "One figure"),
        ("B", "backup", "Behind the talk"),
    ]
    assert parsed[1].figures == ["figures/out/fig_case_T20-withdraw_hi.png"]
    assert parsed[1].bullets == [
        "A bullet with `code` and **weight**",
        "A line that is neither a bullet nor a note",
    ]
    assert parsed[0].notes == ["Notes (about 20 seconds): What to say, with a <tag> & an ampersand."]


def test_the_rehearsal_outline_is_laid_out_whole():
    title, labels, parsed = slides.parse(TALK)
    page = page_of(TALK)
    assert [s.number for s in parsed] == ["1", "2", "3", "4", "5", "6", "7", "8", "B"]
    assert page.count('<section class="slide') == len(parsed)
    for s in parsed:
        assert slides.inline(s.title) in page
        for text in (*s.bullets, *s.notes):
            assert slides.inline(text) in page, text
    assert labels and page.count(f'<span class="tag">{slides.inline(labels[0])}</span>') == len(parsed)
    assert slides.inline(title) in page


def test_figures_are_embedded_and_nothing_is_fetched():
    page = page_of(TALK)
    assert page.count('src="data:image/png;base64,') >= 1
    assert (
        "http://" not in page
        and "https://" not in page
        and "<link" not in page
        and 'src="figures' not in page
    )
    without = page_of(TALK, extra=False)
    assert without.count("<img") == 1  # the one figure the outline names
    assert page.count("<img") >= without.count("<img")


def test_text_is_escaped_and_marked_up():
    page = page_of(OUTLINE)
    assert "with a &lt;tag&gt; &amp; an ampersand." in page
    assert "<code>code</code> and <strong>weight</strong>" in page
    assert "<li>A line that is neither a bullet nor a note</li>" in page
    assert '<span class="kind">backup</span>B / 3' in page


def test_the_author_replaces_the_placeholder():
    assert slides.AUTHOR_MARK in page_of(OUTLINE)
    page = page_of(OUTLINE, author="A. Name, a hospital")
    assert slides.AUTHOR_MARK not in page and "A. Name, a hospital" in page


def _paper(name: str):
    spec = importlib.util.spec_from_file_location(name, ROOT / "paper" / f"{name}.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


POOLED = ROOT / "extension" / "results" / "pooled_heldout.json"


def part2_deck(P: dict) -> tuple[list, str]:
    """The held-out talk written with Part II from ``P``, and its deck."""
    fx, outreach = _paper("findings"), _paper("outreach")
    S = json.loads((ROOT / "results" / "confirm_heldout_summary_medgemma2-e4b-q4km.json").read_text())
    fd = fx.Findings(S, {}, "v3m")
    md = outreach.talk(fd, None, fx.Part2(P))
    title, labels, parsed = slides.parse(md)
    return parsed, slides.render(title, labels, parsed, "heldout", slides.TAG, None, False)


@pytest.mark.skipif(not POOLED.exists(), reason="Part II's pooled output is not there")
def test_the_part2_slide_is_a_compact_table_read_from_the_pooled_analysis():
    fx = _paper("findings")
    P = json.loads(POOLED.read_text())
    A, B, G = P["families"]["A"], P["families"]["B"], P["descriptive"]["G"]
    parsed, page = part2_deck(P)
    assert [s.number for s in parsed] == ["1", "2", "3", "4", "5", "6", "7", "8", "9", "B"]
    s8 = parsed[7]
    assert s8.title == "Part II: a registered extension" and len(s8.table) == 4  # the head row, then three rows
    rows = {r[0]: r[1] for r in s8.table[1:]}
    assert list(rows) == ["Official weights, full precision (family A)", f"{len(B['X1']['models'])} other medical models, 4-bit files (family B)",
                          "Base model Gemma 4 E4B, full precision (description)"]  # fmt: skip
    a, b, g = rows.values()
    for k in A["sequence"]:
        assert f"{k.replace('_', ' for ')} {A[k]['status']}" in a, k
    for k in B["sequence"]:
        assert f"{k} {B[k]['status']}" in b, k
    for cell, r, level in ((a, A["Q1"]["difference"], "97.5%"), (b, B["X1"]["difference"], "97.5%"), (g, G["v3m_minus_v1_95"], "95%")):
        (e, lo, hi), (_, lo2, hi2) = r["cluster"], r["review"]
        assert f"{fx.p(e)} points ({level}: {fx.p(lo)} to {fx.p(hi)} by cluster, {fx.p(lo2)} to {fx.p(hi2)} by review)" in cell
    assert f"rejects in {sum(map(bool, B['X2']['holm_rejects'].values()))} of {len(B['X1']['models'])}" in b
    assert ("nothing found is specific to medical tuning" in g) == (G["lower_end_above_zero_95"] is True)
    # laid out as a table, with nothing dropped, and the deck still offline with its keys
    assert page.count("<table>") == 1 and page.count("<tr>") == 4
    for cell in (c for r in s8.table for c in r):
        assert slides.inline(cell) in page, cell
    for text in (*s8.bullets, *s8.notes):
        assert slides.inline(text) in page, text
    assert "http://" not in page and "https://" not in page and "<link" not in page
    for key in ('"ArrowRight"', '"ArrowLeft"', '"n" || e.key === "N"', '"f" || e.key === "F"'):
        assert key in page, key
    assert "the same probes at full precision and on the 26B checkpoint (script written, never run)" not in page


@pytest.mark.skipif(not POOLED.exists(), reason="Part II's pooled output is not there")
def test_the_part2_slide_claims_nothing_that_was_not_confirmed():
    P = json.loads(POOLED.read_text())
    P["families"]["B"]["X1"]["status"] = "not confirmed"
    P["descriptive"]["G"]["lower_end_above_zero_95"] = False
    parsed, page = part2_deck(P)
    s8 = parsed[7]
    b, g = s8.table[2][1], s8.table[3][1]
    assert b.startswith("X1 not confirmed") and "X1 was confirmed" not in " ".join(s8.notes)
    assert "specific to medical tuning" not in page and "no claim about tuning" in g
    assert "X1 not confirmed" in " ".join(s8.bullets)


@pytest.mark.parametrize(
    "md",
    [
        "No title line\n\n## Slide 1. A\n\n- b\n",
        "# Five-minute talk: T\n\nNo slide at all\n",
        "# Five-minute talk: T\n\n## Slide 1. A\n\n- Figure: `figures/out/not_there.png`\n",
    ],
)
def test_stops_on_an_outline_it_cannot_lay_out(md):
    with pytest.raises(SystemExit):
        page_of(md)
