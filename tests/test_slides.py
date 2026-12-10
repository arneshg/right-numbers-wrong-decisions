"""paper/slides.py lays out the generated talk outline and adds no statement and drops none."""

from __future__ import annotations

import importlib.util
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
