"""A slide deck for the five-minute talk, as one HTML file that needs no network.

    python paper/slides.py --split heldout [--author "Name, affiliation"]
    python paper/slides.py --split dev                      # a trial; every slide carries the trial's label

Reads paper/TALK_<split>.md, which paper/outreach.py wrote from the stored analysis, and lays out each slide of it:
the title, every bullet, the figure, a table (Part II's slide has one) and the speaker's notes. It writes no statement of its own: a bullet or a note
that is not in the outline is not in the deck, and none is dropped. Two slides also get the figure that the figure
scripts drew from the same analysis (the results by format, the sweep of the requirement) when that file exists.
Figures are embedded, so the file can be opened offline, sent as one attachment or printed to PDF, one slide to a
page.

Keys in the browser: arrows or space to move, N for the speaker's notes, F for full screen.
"""

from __future__ import annotations

import argparse
import base64
import html
import re
import sys
from dataclasses import dataclass, field
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PAPER = ROOT / "paper"
TAG = "medgemma2-e4b-q4km"
AUTHOR_MARK = "[Name], [affiliation]"
HEAD = re.compile(r"^## Slide (\S+?)(?: \(([^)]*)\))?\. (.+)$")
FIGURE = re.compile(r"^Figure: `([^`]+)`$")
TABLE_ROW = re.compile(r"^\|.*\|$")
RULE_ROW = re.compile(r"^\|(\s*:?-{3,}:?\s*\|)+$")
# a slide whose title starts with the key also shows this figure, if the file exists ({tag} is the model's tag)
EXTRA = {
    "heldout": {
        "Where the default format goes wrong": "figures/out/fig_sweep_confirm_heldout_sweep_{tag}.png",
        "The written-condition format": "figures/out/fig_results_heldout_{tag}.png",
    },
    "dev": {
        "Where the default format goes wrong": "figures/out/fig_sweep_{tag}.png",
        "The written-condition format": "figures/out/fig_results_dev_{tag}.png",
    },
}


@dataclass
class Slide:
    number: str
    kind: str
    title: str
    bullets: list[str] = field(default_factory=list)
    figures: list[str] = field(default_factory=list)
    notes: list[str] = field(default_factory=list)
    table: list[list[str]] = field(default_factory=list)  # a markdown table in the outline: the head row, then the rows


def parse(md: str) -> tuple[str, list[str], list[Slide]]:
    """The talk's title, the labels under it (a trial, an amended analysis) and the slides, in order."""
    lines = md.split("\n")
    if not lines or not lines[0].startswith("# "):
        sys.exit("the outline does not start with a title line")
    title = lines[0][2:].split(": ", 1)[-1].strip()
    labels: list[str] = []
    slides: list[Slide] = []
    for line in lines[1:]:
        line = line.rstrip()
        if not line:
            continue
        head = HEAD.match(line)
        if head:
            slides.append(Slide(head.group(1), head.group(2) or "", head.group(3)))
        elif not slides:
            labels.append(line.strip("*").strip())
        elif line.startswith("- "):
            figure = FIGURE.match(line[2:])
            (slides[-1].figures if figure else slides[-1].bullets).append(
                figure.group(1) if figure else line[2:]
            )
        elif line.startswith("> "):
            slides[-1].notes.append(line[2:])
        elif TABLE_ROW.match(line):
            if not RULE_ROW.match(line):  # the line under the head row carries no text
                slides[-1].table.append([cell.strip() for cell in line.strip()[1:-1].split("|")])
        else:  # nothing in the outline is dropped: an unexpected line is shown as a bullet
            slides[-1].bullets.append(line)
    if not slides:
        sys.exit("the outline holds no slide")
    return title, labels, slides


def inline(text: str) -> str:
    out = html.escape(text, quote=False)
    out = re.sub(r"`([^`]+)`", r"<code>\1</code>", out)
    return re.sub(r"\*\*([^*]+)\*\*", r"<strong>\1</strong>", out)


def embed(path: Path) -> str:
    kind = {".png": "image/png", ".svg": "image/svg+xml", ".jpg": "image/jpeg"}.get(path.suffix.lower())
    if kind is None:
        sys.exit(f"{path}: not a figure type the deck can embed")
    return f"data:{kind};base64,{base64.b64encode(path.read_bytes()).decode('ascii')}"


def figures_of(slide: Slide, split: str, tag: str, extra: bool) -> list[Path]:
    """The figures the outline names for the slide (they have to exist) and the extra one for its title (if it does)."""
    found = []
    for name in slide.figures:
        path = ROOT / name
        if not path.exists():
            sys.exit(f"slide {slide.number} names a figure that does not exist: {name}")
        found.append(path)
    if extra:
        for start, name in EXTRA[split].items():
            path = ROOT / name.format(tag=tag)
            if slide.title.startswith(start) and path.exists():
                found.append(path)
    return found


def table_html(rows: list[list[str]]) -> str:
    """The outline's table, its first row as the head; nothing if there is none."""
    if not rows:
        return ""
    head = "".join(f"<th>{inline(c)}</th>" for c in rows[0])
    body = "".join("<tr>" + "".join(f"<td>{inline(c)}</td>" for c in r) + "</tr>" for r in rows[1:])
    return f"<table><thead><tr>{head}</tr></thead><tbody>{body}</tbody></table>"


def render(
    title: str, labels: list[str], slides: list[Slide], split: str, tag: str, author: str | None, extra: bool
) -> str:
    label = "".join(f'<span class="tag">{inline(x)}</span>' for x in labels)
    parts = []
    for i, s in enumerate(slides):
        bullets = [b.replace(AUTHOR_MARK, author) if author else b for b in s.bullets]
        figs = "".join(
            f'<figure><img alt="Figure for slide {html.escape(s.number)}: {html.escape(s.title, quote=True)}" src="{embed(p)}"></figure>'
            for p in figures_of(s, split, tag, extra)
        )
        notes = "".join(f"<p>{inline(n)}</p>" for n in s.notes)
        kind = f'<span class="kind">{inline(s.kind)}</span>' if s.kind else ""
        foot = f'<div class="foot"><span>{label}</span><span>{kind}{html.escape(s.number)} / {len(slides)}</span></div>'
        if i == 0:
            lead, rest = (bullets[0], bullets[1:]) if bullets else ("", [])
            body = (
                f'<p class="kicker">{inline(s.title)}</p><h1>{inline(title)}</h1><p class="lead">{inline(lead)}</p>'
                + "".join(f'<p class="by">{inline(b)}</p>' for b in rest)
            )
            parts.append(
                f'<section class="slide title" id="s{i + 1}">{body}{foot}<aside>{notes}</aside></section>'
            )
        else:
            items = "".join(f"<li>{inline(b)}</li>" for b in bullets)
            wide = " wide" if figs and len(bullets) <= 3 else ""
            table = table_html(s.table)
            body = f'<h2>{inline(s.title)}</h2><div class="body{wide}"><div class="text"><ul>{items}</ul>{table}</div>{figs}</div>'
            parts.append(f'<section class="slide" id="s{i + 1}">{body}{foot}<aside>{notes}</aside></section>')
    return PAGE.replace("{{TITLE}}", html.escape(title)).replace("{{SLIDES}}", "\n".join(parts))


PAGE = """<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{{TITLE}}</title>
<style>
:root { --ink: #14181f; --muted: #5b6573; --accent: #1a5fb4; --line: #d9dee5; --paper: #ffffff; --room: #101216;
  --tag: #7a4f00; --tag-bg: #fff1cc; --notes: #1b1e24; --notes-ink: #e8ebf0; }
* { box-sizing: border-box; }
html, body { margin: 0; height: 100%; background: var(--room); color: var(--ink);
  font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Helvetica, Arial, sans-serif; }
.deck { position: fixed; left: 0; right: 0; top: 0; bottom: 0; display: flex; align-items: center;
  justify-content: center; overflow: hidden; }
.slide { position: absolute; width: 1280px; height: 720px; background: var(--paper); padding: 54px 72px 62px;
  display: none; flex-direction: column; overflow: hidden; }
.slide.on { display: flex; }
h1 { font-size: 46px; line-height: 1.12; margin: 0 0 30px; font-weight: 650; letter-spacing: -0.01em;
  text-wrap: balance; max-width: 1040px; }
h2 { font-size: 40px; line-height: 1.14; margin: 0 0 26px; font-weight: 650; letter-spacing: -0.01em;
  text-wrap: balance; padding-bottom: 18px; border-bottom: 2px solid var(--line); }
.body { flex: 1; min-height: 0; display: flex; gap: 40px; align-items: stretch; overflow: hidden; }
.text { flex: 1; min-width: 0; font-size: 27px; line-height: 1.33; }
/* a slide with a figure and few bullets: the figure takes the height, the text a narrow column beside it */
.body.wide { gap: 36px; }
.body.wide .text { flex: 0 0 260px; font-size: 20px; line-height: 1.36; }
.body.wide figure { flex: 1 1 0; }
ul { margin: 0; padding: 0; list-style: none; }
li { margin: 0 0 0.62em; padding-left: 1.05em; position: relative; text-wrap: pretty; }
li::before { content: ""; position: absolute; left: 0; top: 0.52em; width: 0.36em; height: 0.36em;
  border-radius: 50%; background: var(--accent); }
code { font-family: ui-monospace, SFMono-Regular, Menlo, monospace; font-size: 0.86em; }
table { border-collapse: collapse; width: 100%; margin: 0.2em 0 0.6em; font-size: 0.7em; line-height: 1.32; }
th, td { text-align: left; vertical-align: top; padding: 0.42em 0.6em; border-top: 1px solid var(--line); }
th { color: var(--muted); font-weight: 650; border-top: 0; border-bottom: 2px solid var(--line); }
td:first-child { font-weight: 650; width: 28%; }
figure { flex: 1.1; min-width: 0; margin: 0; display: flex; align-items: center; justify-content: center; }
figure img { max-width: 100%; max-height: 100%; object-fit: contain; }
.title { justify-content: center; }
.kicker { font-size: 20px; letter-spacing: 0.08em; text-transform: uppercase; color: var(--accent);
  font-weight: 650; margin: 0 0 18px; }
.lead { font-size: 27px; line-height: 1.35; color: var(--ink); margin: 0 0 30px; max-width: 980px;
  text-wrap: pretty; }
.by { font-size: 20px; color: var(--muted); margin: 0 0 6px; }
.foot { position: absolute; left: 72px; right: 72px; bottom: 20px; display: flex; justify-content: space-between;
  align-items: center; font-size: 14px; color: var(--muted); font-variant-numeric: tabular-nums; }
.tag { background: var(--tag-bg); color: var(--tag); padding: 3px 10px; border-radius: 4px; font-weight: 650;
  margin-right: 8px; }
.kind { text-transform: uppercase; letter-spacing: 0.06em; margin-right: 12px; }
aside { display: none; }
#notes { display: none; position: fixed; left: 0; right: 0; bottom: 0; max-height: 30%; overflow: auto;
  background: var(--notes); color: var(--notes-ink); padding: 14px 28px; font-size: 18px; line-height: 1.45; }
#notes p { margin: 0 0 8px; max-width: 1100px; }
body.notes #notes { display: block; }
#hint { position: fixed; right: 14px; top: 10px; font-size: 13px; color: #9aa3b0; transition: opacity 0.6s; }
@media print {
  @page { size: 1280px 720px; margin: 0; }
  html, body { height: auto; background: #fff; }
  .deck { position: static; display: block; }
  .slide { position: relative; display: flex !important; transform: none !important; break-after: page; }
  #notes, #hint { display: none !important; }
}
</style>
</head>
<body>
<div class="deck" id="deck">
{{SLIDES}}
</div>
<div id="notes"></div>
<div id="hint">← → to move · N notes · F full screen</div>
<script>
(function () {
  var slides = Array.prototype.slice.call(document.querySelectorAll(".slide"));
  var deck = document.getElementById("deck"), notes = document.getElementById("notes");
  var at = Math.min(Math.max(parseInt(location.hash.slice(1), 10) || 1, 1), slides.length) - 1;
  function fit(s) {
    var text = s.querySelector(".text"), body = s.querySelector(".body");
    if (!text || !body) return;
    s.classList.add("on");
    var size = Math.round(parseFloat(getComputedStyle(text).fontSize)) || 27;
    while (size > 15 && text.scrollHeight > body.clientHeight) { size -= 1; text.style.fontSize = size + "px"; }
    s.classList.remove("on");
  }
  function scale() {
    var room = window.innerHeight - (document.body.classList.contains("notes") ? notes.offsetHeight : 0);
    var k = Math.min(window.innerWidth / 1280, room / 720);
    deck.style.bottom = (window.innerHeight - room) + "px";
    slides.forEach(function (s) { s.style.transform = "scale(" + k + ")"; });
  }
  function show(i) {
    at = Math.min(Math.max(i, 0), slides.length - 1);
    slides.forEach(function (s, j) { s.classList.toggle("on", j === at); });
    notes.innerHTML = slides[at].querySelector("aside").innerHTML;
    history.replaceState(null, "", "#" + (at + 1));
    scale();
  }
  slides.forEach(fit);
  show(at);
  window.addEventListener("resize", scale);
  window.addEventListener("hashchange", function () {
    var n = parseInt(location.hash.slice(1), 10);
    if (n && n - 1 !== at) show(n - 1);
  });
  document.addEventListener("keydown", function (e) {
    if (e.repeat) return;
    if (e.key === "ArrowRight" || e.key === "PageDown" || e.key === " ") { e.preventDefault(); show(at + 1); }
    else if (e.key === "ArrowLeft" || e.key === "PageUp") { e.preventDefault(); show(at - 1); }
    else if (e.key === "Home") show(0);
    else if (e.key === "End") show(slides.length - 1);
    else if (e.key === "n" || e.key === "N") { document.body.classList.toggle("notes"); scale(); }
    else if (e.key === "f" || e.key === "F") {
      if (document.fullscreenElement) document.exitFullscreen(); else document.documentElement.requestFullscreen();
    }
  });
  deck.addEventListener("click", function (e) { show(at + (e.clientX < window.innerWidth / 3 ? -1 : 1)); });
  setTimeout(function () { document.getElementById("hint").style.opacity = 0; }, 5000);
})();
</script>
</body>
</html>
"""


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--split", required=True, choices=["dev", "heldout"])
    ap.add_argument("--tag", default=TAG)
    ap.add_argument("--talk", type=Path, help="the outline to lay out (default: paper/TALK_<split>.md)")
    ap.add_argument("--out", type=Path, help="default: paper/slides_<split>.html")
    ap.add_argument("--author", help=f'replaces "{AUTHOR_MARK}" on the first slide')
    ap.add_argument(
        "--no-extra-figures", action="store_true", help="only the figures the outline itself names"
    )
    args = ap.parse_args()
    talk = args.talk or PAPER / f"TALK_{args.split}.md"
    if not talk.exists():
        sys.exit(f"{talk} does not exist: run scripts/after_analysis.sh first")
    title, labels, slides = parse(talk.read_text(encoding="utf-8"))
    page = render(title, labels, slides, args.split, args.tag, args.author, not args.no_extra_figures)
    dest = args.out or PAPER / f"slides_{args.split}.html"
    dest.write_text(page, encoding="utf-8")
    print(f"written {dest}: {len(slides)} slides, {len(page) // 1024} KB")
    if AUTHOR_MARK in page:
        print(f'STILL TO FILL IN: the first slide holds "{AUTHOR_MARK}" (give --author "Name, affiliation")')


if __name__ == "__main__":
    main()
