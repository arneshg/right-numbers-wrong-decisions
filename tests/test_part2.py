"""Part II of the paper (paper/part2.py) may say only what the extension's analysis licenses.

extension/analyse.py is run end to end on stand-in rows made from the frozen study's stored rows, as
tests/test_extension_analysis.py runs it (its helpers are imported; fewer resamples, which changes no decision here),
once for each outcome below, and the section is written from its outputs:

  * base: X1 confirmed and X2 rejecting in four models of five (one model of family B has every default-format answer
    correct, and its gate failed), so X3 is not reached; family A confirmed throughout; arm G's sentence;
  * X1 fails: every model of family B has every default-format answer correct;
  * Q1 fails: arm A has every default-format answer correct;
  * family B open: one model of family B has no rows; family A open: arm A has no rows.

The numbers are the frozen study's, repeated; the branches are what is tested: every number of the section is one the
outputs hold, a licensed sentence appears exactly when its status is "confirmed", an open family gets no outcome,
"What did not hold" names every statement that was not confirmed, and --insert is idempotent on a copy of the paper
with either kind of marker. Row files are linked to one copy of each stage, not copied for every model.
"""

from __future__ import annotations

import copy
import importlib.util
import json
import re
import shutil
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "extension"))

import analyse  # noqa: E402
import common  # noqa: E402
import test_extension_analysis as tea  # noqa: E402

frozen_lines = tea.frozen_lines  # the frozen study's planned rows of each stage, read as the analysis's own tests read them


def _load(name: str):
    spec = importlib.util.spec_from_file_location(name, ROOT / "paper" / f"{name}.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


part2 = _load("part2")

A, A0 = tea.A, tea.A0
ALTERED = tea.ALTERED  # its default-format answers all correct, its gate failed (as in the analysis's own stand-in)
SCENARIOS = ("base", "x1_fails", "q1_fails", "b_open", "a_open")
STEP = {"X1": "X1", "X2": "X2", "X3a": "X3a", "X3b": "X3b", "Q1": "Q1", "Q2": "Q2", "Q3_v1": "Q3 for v1", "Q3_v3m": "Q3 for v3m"}
# a number as the section writes it: "2,528", "36.8", "-0.2", "0.00000"; not the digits inside a name ("o1-7B", "E4B",
# "4-bit", "v3m", "C12")
NUMBER = re.compile(r"(?<![\w.])-?(?:\d{1,3}(?:,\d{3})+|\d+)(?:\.\d+)?(?!\w|-[A-Za-z])")
FIXED = {"50", "90"}  # the two thresholds of the description "fails in the same way", fixed in protocol section 4


@dataclass
class Run:
    results: Path
    P: dict
    S: dict
    text: str


@pytest.fixture(scope="module")
def pool(tmp_path_factory, frozen_lines) -> Path:
    """One file of each stage's rows, and the answers with every default-format answer made correct."""
    root = tmp_path_factory.mktemp("pool")
    for stage, rows in frozen_lines.items():
        (root / f"{stage}.jsonl").write_text("\n".join(rows.values()) + "\n", encoding="utf-8")
    (root / "gen_perfect.jsonl").write_text("\n".join(tea.perfect_v1(x) for x in frozen_lines["gen"].values()) + "\n", encoding="utf-8")
    return root


def outputs(root: Path, pool: Path, perfect: tuple[str, ...] = (ALTERED,), absent: tuple[str, ...] = ()) -> Run:
    """The analysis's outputs on stand-in rows made as the analysis's own stand-in makes them (every registered model
    with the frozen study's rows, the altered model's gate failed, one held-out session that listed every model with
    its outputs in), and the section written from them. A model in ``perfect`` has every default-format answer
    correct; one in ``absent`` has no rows at all.
    """
    tea.folders(root)
    reg = common.registry()
    for m in reg["models"]:
        t, stages = m["tag"], reg["stages"][m["family"]]
        if t in absent:
            continue
        gate = "FAIL" if t == ALTERED else "PASS"
        for s in stages:
            if s in analyse.STAGES and not (gate == "FAIL" and s in analyse.PROBE_STAGES):
                (root / "runs" / f"heldout_{s}_{t}.jsonl").symlink_to(pool / ("gen_perfect.jsonl" if s == "gen" and t in perfect else f"{s}.jsonl"))
        if "gate" in stages:
            (root / "results" / f"gate_{t}.json").write_text(json.dumps({"verdict": gate}))
    session = {"name": "h1", "time": "2026-12-12 00:00:00", "kind": "models", "split": "heldout", "models": [m["tag"] for m in reg["models"]]}
    (root / "sessions" / "log.jsonl").write_text(json.dumps(session) + "\n")
    tea.fetched_session(root, "h1")
    with pytest.MonkeyPatch.context() as mp:
        mp.setattr(analyse, "TEST", tea.FEW)
        tea.analyse_in(mp, root, ["--split", "heldout"])
    P, S = part2.load(root / "results", "heldout")
    return Run(root / "results", P, S, part2.section(P, S, "heldout"))


@pytest.fixture(scope="module")
def base(tmp_path_factory, pool) -> Run:
    return outputs(tmp_path_factory.mktemp("base"), pool)


@pytest.fixture(scope="module")
def x1_fails(tmp_path_factory, pool) -> Run:
    return outputs(tmp_path_factory.mktemp("x1_fails"), pool, perfect=tuple(tea.b_tags()))


@pytest.fixture(scope="module")
def q1_fails(tmp_path_factory, pool) -> Run:
    return outputs(tmp_path_factory.mktemp("q1_fails"), pool, perfect=(ALTERED, A))


@pytest.fixture(scope="module")
def b_open(tmp_path_factory, pool) -> Run:
    return outputs(tmp_path_factory.mktemp("b_open"), pool, absent=(tea.b_tags()[0],))


@pytest.fixture(scope="module")
def a_open(tmp_path_factory, pool) -> Run:
    return outputs(tmp_path_factory.mktemp("a_open"), pool, absent=(A,))


@pytest.fixture(params=SCENARIOS)
def run(request) -> Run:
    return request.getfixturevalue(request.param)


def subsection(text: str, title: str) -> str:
    """The text of one subsection, from its heading to the next."""
    m = re.search(rf"^### 8\.\d+ {re.escape(title)}\n(.*?)(?=^### |\Z)", text, flags=re.M | re.S)
    assert m, title
    return m.group(1)


def families(run: Run) -> list[dict]:
    return [f for f in (run.P["families"]["B"], run.P["families"]["A"]) if not part2.is_open(f)]


# ------------------------------------------------------------------------------------------------ numbers


def numbers_held(docs: list[dict]) -> tuple[set[str], set[float]]:
    """Every way the section may write a number that the outputs hold (a fraction as a percentage or in points with one
    decimal, a level, a share of resamples, a mass, a count, a length, a number inside a stored string), and every
    float they hold.
    """
    written, floats = set(), set()

    def walk(x) -> None:
        if isinstance(x, bool) or x is None:
            return
        if isinstance(x, int):
            written.update({str(x), f"{x:,}"})
            floats.add(float(x))
        elif isinstance(x, float):
            if x == x:
                floats.add(x)
                written.update({f"{100 * x:.1f}", f"{x:.5f}", f"{x:.6g}", f"{x:.0f}", f"{100 * x:g}", f"{100 * (1 - x) / 2:g}"})
        elif isinstance(x, str):
            written.update(NUMBER.findall(x))
        else:
            written.add(str(len(x)))
            for k, v in x.items() if isinstance(x, dict) else enumerate(x):
                written.update(NUMBER.findall(k.replace("_", " ")) if isinstance(k, str) else ())  # "at_or_above_0.90"
                walk(v)

    for d in docs:
        walk(d)
    return written, floats


def without_structure(text: str) -> str:
    """The section without what is structure and not a result: headings, numbers of tables and sections, code spans."""
    text = re.sub(r"^### 8\.\d+ ", "", text, flags=re.M)
    text = re.sub(r"`[^`]*`", "", text)
    return re.sub(r"\b(?:Tables?|[Ss]ections?) \d+(?:\.\d+)?", "", text)


def test_every_number_comes_from_the_outputs(run, monkeypatch):
    docs = [run.P, *run.S.values()]
    written, floats = numbers_held(docs)
    counts = {str(i) for i in range(len(run.S) + 1)}  # how many models: in a set, with a verdict, rejected by Holm's procedure
    found = NUMBER.findall(without_structure(run.text))
    assert len(found) > 100
    assert not sorted({x for x in found if x not in written | counts | FIXED})
    # every float formatted into the section is one that the outputs hold, by value (a number computed here could round
    # like one of them by chance)
    seen: list[float] = []

    def keep(f):
        def recorded(x, *a, **kw):
            seen.append(x)
            return f(x, *a, **kw)

        return recorded

    monkeypatch.setattr(part2.rt, "pct", keep(part2.rt.pct))  # the frozen tables' ci and both look it up when called
    for name in ("p5", "mass", "tok", "share", "tail"):
        monkeypatch.setattr(part2, name, keep(getattr(part2, name)))
    assert part2.section(run.P, run.S, "heldout") == run.text
    assert len(seen) > 20 and [x for x in seen if x == x and x not in floats] == []


# ------------------------------------------------------------------------------------------------ the licensed sentences


def protocol_sentences(run: Run) -> dict[str, tuple[str, bool]]:
    """Each sentence that protocol section 5 licenses, word for word with the numbers of the outputs, and whether the
    analysis licensed it: its status is "confirmed" (for X2, the model is one the analysis lists as licensed: Holm's
    procedure rejected in it after X1 was confirmed, as section 5 has it, "for each model in which it holds").
    """
    out = {}
    fb, fa = run.P["families"]["B"], run.P["families"]["A"]
    if not part2.is_open(fb):
        n = len(fb["X1"]["models"])
        d = f"{100 * fb['X1']['difference']['cluster'][0]:.1f}"
        out["X1"] = (f"across the 4-bit conversions of {n} medical models from {n} developers, format v3m is more accurate than the default by {d} points "
                     "of BSRA on average (greedy decoding under a grammar; the 632 decisions of this benchmark's stated rule)", fb["X1"]["status"] == "confirmed")  # fmt: skip
        out["X3a"] = (f"more accurate than a generic reasoning field, on average over the {n} models", fb["X3a"]["status"] == "confirmed")
        out["X3b"] = (f"writing the condition is what helps, on average over the {n} models", fb["X3b"]["status"] == "confirmed")
        for t in tea.b_tags():
            out[f"X2 {t}"] = (f"in this 4-bit file of model {run.S[t]['name']} format v3m is more accurate than the default", t in fb["X2"]["licensed_models"])
    if not part2.is_open(fa):
        d = f"{100 * fa['Q1']['difference']['cluster'][0]:.1f}"
        out["Q1"] = (f"at full precision format v3m is more accurate than the default by {d} points of BSRA", fa["Q1"]["status"] == "confirmed")
        out["Q2, H2"] = ("at full precision, in intervals that exclude zero, comparison a is wrongly affirmed for most requirements between the lower limit "
                         "and the point estimate, for fewer than half of those above it, and more often than in intervals that include zero",
                         fa["Q2"]["status"] == "confirmed")  # fmt: skip
        out["Q2, H3"] = ("at full precision, comparison b is affirmed for fewer than half of the requirements that lie above the upper limit", fa["Q2"]["status"] == "confirmed")
        for x in ("v1", "v3m"):
            out[f"Q3_{x}"] = (f"the 4-bit conversion and the official weights agree within 5 points of BSRA in format {x}", fa[f"Q3_{x}"]["status"] == "confirmed")
    return out


def test_a_licensed_sentence_appears_exactly_when_its_status_is_confirmed(run):
    sentences = protocol_sentences(run)
    assert sentences or run is None
    for key, (sentence, licensed) in sentences.items():
        assert run.text.count(sentence) == (1 if licensed else 0), key
    fb = run.P["families"]["B"]
    if not part2.is_open(fb):  # X2's sentences belong to models in which Holm's procedure rejected, and only after X1 was confirmed
        x2 = fb["X2"]
        assert x2["licensed_models"] == ([t for t in x2["holm_rejects"] if x2["holm_rejects"][t]] if fb["X1"]["status"] == "confirmed" else [])
    for fam in families(run):
        for k in fam["sequence"]:
            assert (f"**{STEP[k]} was confirmed.**" in run.text) == (fam[k]["status"] == "confirmed"), k


def test_x2_rejecting_in_some_models_licenses_their_sentences_and_stops_the_sequence(base):
    fb, b = base.P["families"]["B"], tea.b_tags()
    assert [fb[k]["status"] for k in fb["sequence"]] == ["confirmed", "not confirmed", "not tested", "not tested"]
    assert fb["X2"]["holm_rejects"] == {t: t != ALTERED for t in b} and fb["X2"]["m"] == 5
    text = subsection(base.text, "Family B: other medical models")
    assert "**X2 was not confirmed.**" in text and "It rejected in 4 of the 5 models, not in BioMistral-7B." in text
    assert "“in this 4-bit file of model HuatuoGPT-o1-7B format v3m is more accurate than the default”" in text
    assert "model BioMistral-7B format v3m" not in base.text
    for k in ("X3a", "X3b"):
        assert f"**{k} was not tested** (not reached: X2 was not confirmed)." in text
    # X3's intervals are still reported, marked as not tested
    assert f"{100 * fb['X3a']['difference']['cluster'][0]:.1f} points (97.5% interval" in text
    held = subsection(base.text, "What did not hold")
    assert "Holm's procedure did not reject in BioMistral-7B" in held and "**Confirmed:** X1; Q1; Q2; Q3 for v1; Q3 for v3m." in held
    # family A, every step confirmed, and the readings as stored
    fa = base.P["families"]["A"]
    assert fa["reading"]["reading"] == analyse.NO_READING and fa["reading"]["sentence"] == analyse.FAITHFUL
    assert f"these outcomes give “{analyse.NO_READING}”" in base.text and f"“{analyse.FAITHFUL}”" in base.text
    assert base.P["descriptive"]["G"]["sentence"] == analyse.IN_THE_BASE_MODEL and f"“{analyse.IN_THE_BASE_MODEL}”" in base.text


def test_x1_failing_licenses_nothing_in_family_b(x1_fails, base):
    fb = x1_fails.P["families"]["B"]
    assert fb["X1"]["status"] == "not confirmed" and not any(fb[k]["reached"] for k in ("X2", "X3a", "X3b")) and fb["X2"]["licensed_models"] == []
    text = subsection(x1_fails.text, "Family B: other medical models")
    assert "**X1 was not confirmed.**" in text and "Its criterion did not hold on X1's set and did not hold on the pre-results set" in text
    for k in ("X2", "X3a", "X3b"):
        assert f"**{k} was not tested** (not reached: X1 was not confirmed)." in text
    for words in ("across the 4-bit conversions", "in this 4-bit file of model", "on average over the 5 models”", "licenses"):
        assert words not in text, words
    # family A is untouched: its sentences stand
    assert x1_fails.P["families"]["A"]["Q1"]["status"] == "confirmed" and protocol_sentences(x1_fails)["Q1"][0] in x1_fails.text
    assert protocol_sentences(base)["X1"][0] in base.text


def test_q1_failing_licenses_nothing_in_family_a_and_gives_no_reading(q1_fails):
    fa = q1_fails.P["families"]["A"]
    assert [fa[k]["status"] for k in fa["sequence"]] == ["not confirmed", "not tested", "not tested", "not tested"]
    assert fa["reading"]["reading"] == analyse.NO_READING and fa["reading"]["sentence"] is None
    text = subsection(q1_fails.text, "Family A: precision")
    assert "**Q1 was not confirmed.**" in text and "licenses" not in text
    for k in ("Q2", "Q3 for v1", "Q3 for v3m"):
        assert f"**{k} was not tested** (not reached: Q1 was not confirmed)." in text
    for words in ("at full precision format v3m is more accurate", "at full precision, in intervals", "agree within 5 points of BSRA in format", analyse.FAITHFUL):
        assert words not in q1_fails.text, words
    assert f"these outcomes give “{analyse.NO_READING}”" in text and "The inputs, as the analysis stored them: Q1 not confirmed;" in text
    # family B is untouched: X1's sentence stands
    assert q1_fails.P["families"]["B"]["X1"]["status"] == "confirmed" and protocol_sentences(q1_fails)["X1"][0] in q1_fails.text


# ------------------------------------------------------------------------------------------------ open families


def test_an_open_family_prints_no_outcome(b_open, a_open):
    fb = b_open.P["families"]["B"]
    assert part2.is_open(fb) and fb["waiting"] == [tea.b_tags()[0]] and not part2.is_open(b_open.P["families"]["A"])
    text = subsection(b_open.text, "Family B: other medical models")
    assert text.startswith("\nFamily B is open.") and "it waits for HuatuoGPT-o1-7B" in text
    assert NUMBER.findall(without_structure(text)) == [] and "**X" not in text and "confirmed" not in text and "|" not in text
    assert "Family B is open: X1, X2, X3a and X3b have no outcome yet" in subsection(b_open.text, "What did not hold")
    assert "**Q1 was confirmed.**" in b_open.text and "| Quantity | HuatuoGPT" not in b_open.text and "Pattern verdicts of the default format" not in b_open.text
    # while family B is open its gates are not shown, only whether a verdict exists
    rows = [x for x in b_open.text.splitlines() if x.startswith("| ") and x.split(" | ")[1] == "B"]
    assert len(rows) == 5 and not any("PASS" in x or "FAIL" in x for x in rows)

    fa = a_open.P["families"]["A"]
    assert part2.is_open(fa) and fa["waiting"] == [A] and all(part2.is_open(v) for v in a_open.P["descriptive"].values())
    text = subsection(a_open.text, "Family A: precision")
    assert text.startswith("\nFamily A is open.") and NUMBER.findall(without_structure(text)) == [] and "**Q" not in text and "“" not in text
    assert "nor what section 5 says the outcomes mean" in text
    arms = subsection(a_open.text, "The descriptive arms")
    assert "Arms A0R, S and G are open, waiting for arm A; nothing about them is reported." in arms
    assert NUMBER.findall(without_structure(arms)) == [] and "|" not in arms and "it waits for arm A." in text
    for words in (analyse.IN_THE_BASE_MODEL, analyse.NO_CLAIM_ABOUT_TUNING, f"“{analyse.NO_READING}”", "at full precision format v3m"):
        assert words not in a_open.text, words
    assert "Family A is open: Q1, Q2 and Q3 have no outcome yet" in subsection(a_open.text, "What did not hold")
    assert "**X1 was confirmed.**" in a_open.text


# ------------------------------------------------------------------------------------------------ what did not hold


def test_what_did_not_hold_lists_every_statement_that_was_not_confirmed(run):
    held = subsection(run.text, "What did not hold")
    bullets = [x for x in held.splitlines() if x.startswith("- **")]
    confirmed_line = next(x for x in held.splitlines() if x.startswith("**Confirmed:**"))
    expected = []
    for fam in families(run):
        for k in fam["sequence"]:
            status = fam[k]["status"]
            if status == "confirmed":
                assert STEP[k] in confirmed_line, k
                continue
            line = next((x for x in bullets if x.startswith(f"- **{STEP[k]}** (")), None)
            assert line, k
            word = "not confirmed" if status == "not confirmed" else "not tested ("
            assert f"): {word}" in line, (k, line)
            expected.append(k)
    assert len(bullets) == len(expected)
    for f in ("B", "A"):
        assert (f"Family {f} is open" in held) == part2.is_open(run.P["families"][f])


# ------------------------------------------------------------------------------------------------ the words fixed beforehand


def test_the_licensed_words_are_the_protocol_s_and_a_stored_sentence_that_is_not_stops_the_section(base):
    protocol = " ".join((ROOT / "docs" / "EXTENSION_PROTOCOL.md").read_text(encoding="utf-8").split())
    frozen = " ".join((ROOT / "docs" / "PROTOCOL.md").read_text(encoding="utf-8").split())
    for words in (part2.X1_WORDS.format(N="N", D="Δ", n="632"), part2.X2_WORDS.format(M="M"), part2.X3A_WORDS.removeprefix("format v3m is ").format(N="N"),
                  part2.X3B_WORDS.format(N="N"), part2.Q1_WORDS.format(D="Δ"), part2.Q3_WORDS.format(X="X"), part2.NOT_SHOWN, part2.IN_THE_BASE_MODEL,
                  part2.NOT_THIS_MACHINE):  # fmt: skip
        assert f'"{words}"' in protocol, words
    assert f'"{part2.H2_WORDS}"' in frozen and f'"{part2.H3_WORDS}"' in frozen
    # the readings and arm G's sentence are the analysis's own, word for word
    for name in ("NOT_AN_ARTEFACT", "AN_ARTEFACT", "NOT_THIS_MACHINE", "NO_READING", "IN_THE_BASE_MODEL", "NO_CLAIM_ABOUT_TUNING"):
        assert getattr(part2, name) == getattr(analyse, name), name
    # a sentence the analysis stored that is not the protocol's (or not with these numbers) stops the section
    for path, change in ((("B", "X1"), ("on average", "on the whole")), (("A", "Q1"), (" by ", " by about ")),(("A", "Q3_v1"), ("5 points", "6 points"))):
        P = copy.deepcopy(base.P)
        step = P["families"][path[0]][path[1]]
        assert change[0] in step["sentence"], path
        step["sentence"] = step["sentence"].replace(*change)
        with pytest.raises(SystemExit, match="protocol section 5"):
            part2.section(P, base.S, "heldout")


def test_the_other_branches_on_outputs_edited_by_hand(base):
    """Branches that the stand-in rows do not reach, on outputs edited as the analysis would write them: X2 confirmed
    with X3a confirmed and X3b not; X3a's fallback words; Q3 not shown to agree; arm G without its sentence.
    """
    P = copy.deepcopy(base.P)
    fb, b = P["families"]["B"], tea.b_tags()
    fb["X2"].update(status="confirmed", licensed=True, criterion_met=True, holm_rejects=dict.fromkeys(b, True), licensed_models=b)
    fb["X3a"].update(status="confirmed", licensed=True, reached=True)
    fb["X3b"].update(status="not confirmed", reached=True, criterion_met=False)
    text = part2.section(P, base.S, "heldout")
    assert "“format v3m is more accurate than a generic reasoning field, on average over the 5 models”" in text
    assert "**X3b was not confirmed.**" in text and "no claim is made about which part of the format helps" in text and "writing the condition is what helps" not in text
    assert sum(f"“in this 4-bit file of model {base.S[t]['name']} format v3m" in text for t in b) == 5
    fb["X3a"].update(status="not confirmed", licensed=False, fallback_wording="less accurate than a generic reasoning field")
    fb["X3b"].update(status="not tested", reached=False)
    fa = P["families"]["A"]
    fa["Q3_v1"].update(status="not confirmed", licensed=False)
    fa["Q3_v3m"].update(status="not tested", reached=False, licensed=False)
    P["descriptive"]["G"].update(sentence=analyse.NO_CLAIM_ABOUT_TUNING, lower_end_above_zero_95=False)
    text = part2.section(P, base.S, "heldout")
    assert "format v3m is “less accurate than a generic reasoning field”" in text and "more accurate than a generic reasoning field, on average" not in text
    assert "**X3b was not tested** (not reached: X3a was not confirmed)." in text
    assert "the 4-bit conversion and the official weights were not shown to agree within the margin" in text and "agree within 5 points of BSRA in format" not in text
    assert "**Q3 for v3m was not tested** (not reached: Q3 for v1 was not confirmed)." in text
    assert f"“{analyse.NO_CLAIM_ABOUT_TUNING}”" in text and analyse.IN_THE_BASE_MODEL not in text
    held = subsection(text, "What did not hold")
    assert "- **X3a** (v3m minus v1r, averaged over the models): not confirmed; format v3m is “less accurate than a generic reasoning field”." in held
    assert "- **Q3 for v1** (full precision against the 4-bit file within the margin, format v1): not confirmed; not shown to agree." in held


# ------------------------------------------------------------------------------------------------ the paper


def test_insert_is_idempotent_with_either_kind_of_marker(base, tmp_path):
    text = base.text
    # the paper as it stood when the generator was committed (ae6a9f4), with its one comment line: the paper of today
    # carries hand-written Part II results and keeps the generated text in the supplement (Appendix G)
    # ae6a9f4 in the original history, 2b79b9d in the public one (docs/COMMIT_MAP.md); "./" resolves the path from ROOT
    shows = [subprocess.run(["git", "-C", str(ROOT), "show", f"{c}:./paper/paper.md"], capture_output=True, text=True)
             for c in ("ae6a9f4", "2b79b9d")]
    found = [s.stdout for s in shows if s.returncode == 0]
    if not found:
        pytest.skip("the manuscript is not in this copy of the repository (it is published on arXiv)")
    original = found[0]
    comment = [x for x in original.splitlines() if x.startswith(part2.COMMENT)]
    assert len(comment) == 1 and part2.BEGIN not in original and part2.END not in original
    # the paper as it stands: its one comment line becomes the two markers around the section, and nothing else changes
    paper = tmp_path / "paper.md"
    paper.write_text(original, encoding="utf-8")
    part2.insert(paper, text)
    once = paper.read_text(encoding="utf-8")
    assert once == original.replace(comment[0], "\n".join([part2.BEGIN, "", text.rstrip("\n"), "", part2.END]))
    part2.insert(paper, text)
    assert paper.read_text(encoding="utf-8") == once
    # a paper with the markers: what is between them is replaced, and a second run changes nothing
    marked = tmp_path / "marked.md"
    marked.write_text(f"# A paper\n\nBefore.\n\n{part2.BEGIN}\nan earlier version of the section\n{part2.END}\n\nAfter.\n", encoding="utf-8")
    part2.insert(marked, text)
    one = marked.read_text(encoding="utf-8")
    part2.insert(marked, text)
    assert marked.read_text(encoding="utf-8") == one == f"# A paper\n\nBefore.\n\n{part2.BEGIN}\n\n{text.rstrip()}\n\n{part2.END}\n\nAfter.\n"
    # neither kind of marker, or markers out of order: refused, and the file is not touched
    for body in ("# A paper\n\nNo place for the results.\n", f"{part2.END}\nx\n{part2.BEGIN}\n", f"{part2.BEGIN}\nx\n", "<!-- PART II RESULTS: a -->\n<!-- PART II RESULTS: b -->\n"):
        bad = tmp_path / "bad.md"
        bad.write_text(body, encoding="utf-8")
        with pytest.raises(SystemExit, match="nothing is changed"):
            part2.insert(bad, text)
        assert bad.read_text(encoding="utf-8") == body
    # the command line, twice: the section is written where --out says and put into the paper --paper names
    cli = tmp_path / "cli.md"
    cli.write_text(original, encoding="utf-8")
    argv = ["--split", "heldout", "--results", str(base.results), "--out", str(tmp_path / "section.md"), "--insert", "--paper", str(cli)]
    part2.main(argv)
    first = cli.read_text(encoding="utf-8")
    part2.main(argv)
    assert cli.read_text(encoding="utf-8") == first == once and (tmp_path / "section.md").read_text(encoding="utf-8") == text
    with pytest.raises(SystemExit, match="rehearsal"):
        part2.main(["--split", "dev", "--results", str(base.results), "--out", str(tmp_path / "dev.md"), "--insert", "--paper", str(cli)])


def test_an_amended_analysis_beside_the_registered_one_is_never_passed_over(base, tmp_path):
    for f in base.results.glob("*_heldout*.json"):
        shutil.copy(f, tmp_path / f.name)
    P = json.loads((tmp_path / "pooled_heldout.json").read_text(encoding="utf-8"))
    P["analysis"].update(amended="fix-1", plan_json=None, differences_from_plan_json=["extension/plan.json is missing"])
    (tmp_path / "pooled_heldout_amended-fix-1.json").write_text(json.dumps(P), encoding="utf-8")
    for t in base.S:
        shutil.copy(tmp_path / f"summary_heldout_{t}.json", tmp_path / f"summary_heldout_{t}_amended-fix-1.json")
    with pytest.raises(SystemExit, match="an amended analysis exists"):
        part2.load(tmp_path, "heldout")
    P2, S2 = part2.load(tmp_path, "heldout", "fix-1")
    text = part2.section(P2, S2, "heldout", "_amended-fix-1")
    assert "**Amended analysis, not the registered one (fix-1).**" in text and "pooled_heldout_amended-fix-1.json" in text
    (tmp_path / f"summary_heldout_{A}_amended-fix-1.json").unlink()
    with pytest.raises(SystemExit, match="not whole"):
        part2.load(tmp_path, "heldout", "fix-1")


def test_a_trial_on_the_rehearsal_says_so_and_claims_no_confirmation(base):
    text = part2.section(base.P, base.S, "dev")
    assert text.count("_Trial of the generator on the extension's development rehearsal. These are not results of Part II._") == 1
    # no statement is reported as confirmed (the rules of the sequence, "X2 is confirmed only if ...", may still be stated)
    assert not re.search(r"was (?:not )?confirmed|\*\*(?:Not c|C)onfirmed", text) and "held-out sessions" not in text
    assert "**X1: criterion met on the rehearsal.**" in text and "**X2: criterion not met on the rehearsal.**" in text
    assert "**Criterion met on the rehearsal:** X1; Q1; Q2; Q3 for v1; Q3 for v3m." in text
