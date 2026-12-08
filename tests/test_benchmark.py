"""Well-posedness of the benchmark: the labels follow from the text a model sees, and the splits do not leak."""

from __future__ import annotations

import math
import re

import pytest

from clinrevise import absolute, conditions, meta, policy, render
from clinrevise.policy import Decision
from clinrevise.scenarios import MARGIN_MIN, build_scenarios
from clinrevise.sources import SOURCE_MD5, load_studies, source_md5
from clinrevise.topics import eligible_topics

ROOT = __import__("pathlib").Path(__file__).resolve().parents[1]
ARR_LINE = re.compile(
    r"- baseline risk ([\d.]+)%: risk with intervention ([\d.]+)% \(([\d.]+)% to ([\d.]+)%\); "
    r"absolute risk reduction (-?[\d.]+) points \(95% CI (-?[\d.]+) to (-?[\d.]+)\)"
)
POOLED_LINE = re.compile(r"Pooled OR ([\d.]+) \(95% CI ([\d.]+) to ([\d.]+)\); I2 (\d+)%; (\d+) studies\.")


@pytest.fixture(scope="module")
def topics():
    return eligible_topics()


@pytest.fixture(scope="module")
def scenarios(topics):
    out = []
    for i, t in enumerate(topics):
        other = next(o for o in topics[i + 1 :] + topics[:i] if o.cluster != t.cluster and o.split == t.split)
        out += build_scenarios(t, other)
    return out


def test_source_file_is_the_published_one():
    assert source_md5() == SOURCE_MD5
    assert len(load_studies()) == 2924


def test_splits_do_not_share_clusters_reviews_or_studies(topics):
    dev = [t for t in topics if t.split == "dev"]
    held = [t for t in topics if t.split == "heldout"]
    assert dev and held
    assert not {t.cluster for t in dev} & {t.cluster for t in held}
    assert not {t.source_ma_id for t in dev} & {t.source_ma_id for t in held}
    assert not {s.name for t in dev for s in t.studies} & {s.name for t in held for s in t.studies}
    assert len({t.cluster for t in dev}) == 30


def test_scenarios_are_deterministic(topics):
    t = topics[3]
    a = build_scenarios(t, topics[0])
    b = build_scenarios(t, topics[0])
    assert a == b and len(a) >= 6


def test_reference_labels_follow_from_the_displayed_text(topics, scenarios):
    """Parse the dossier exactly as a reader would and re-apply the rule: it must give the stored label."""
    by_id = {t.topic_id: t for t in topics}
    n = 0
    for sc in scenarios:
        t = by_id[sc.topic_id]
        for v in sc.versions:
            text = render.dossier(t, v, "L1", True)
            rows = {float(m.group(1)): m for m in ARR_LINE.finditer(text)}
            assert len(rows) == len(sc.strata)
            pooled = POOLED_LINE.search(text)
            assert pooled and int(pooled.group(5)) == len(v.entries)
            or_, lo, hi = (float(pooled.group(i)) for i in (1, 2, 3))
            for p in sc.patients:
                m = rows[p.p0_pct]
                arr_lo, arr_hi = float(m.group(6)), float(m.group(7))
                d_table = policy.decide(arr_lo, arr_hi, p.threshold_pp)
                assert d_table.value == p.decisions[v.index], (sc.scenario_id, p.pid, v.index)
                assert policy.margin(arr_lo, arr_hi, p.threshold_pp) >= MARGIN_MIN - 1e-9
                # a reader who recomputes from the displayed pooled OR reaches the same label
                e = absolute.absolute_effect(or_, lo, hi, p.p0_pct / 100)
                d_or = policy.decide(policy.round_dp(100 * e.arr_low, 1), policy.round_dp(100 * e.arr_high, 1), p.threshold_pp)
                assert d_or is d_table, (sc.scenario_id, p.pid, v.index)
                assert p.margins_pp[v.index] >= MARGIN_MIN - 1e-9
                n += 1
    assert n > 15000


def test_displayed_synthesis_is_the_reference_synthesis(scenarios):
    for sc in scenarios[::7]:
        for v in sc.versions:
            s = meta.synthesise([e.log_or for e in v.entries], [e.se**2 for e in v.entries])
            assert s.spec == "RE/REML/HKSJ-adhoc"
            assert v.synthesis.or_ == policy.round_dp(math.exp(s.mu), 2)
            assert v.synthesis.or_low == policy.round_dp(math.exp(s.ci_low), 2)
            assert v.synthesis.or_high == policy.round_dp(math.exp(s.ci_high), 2)


def test_roles_controls_and_reversals(topics, scenarios):
    by_id = {t.topic_id: t for t in topics}
    kinds = {sc.kind for sc in scenarios}
    assert {"withdraw_hi", "add_new", "criteria_rct", "uncertainty", "irrelevant_admin", "irrelevant_other", "reversal", "chain"} <= kinds
    for sc in scenarios:
        assert len(sc.updates) == len(sc.versions) - 1
        assert len(sc.patients) == 4 and len({(p.stratum, p.threshold_pp) for p in sc.patients}) == 4
        real = {s.sid: (s.log_or, s.se) for s in by_id[sc.topic_id].studies}
        for p in sc.patients:
            assert 0.5 <= p.threshold_pp < p.p0_pct
            changed = p.decisions[0] != p.decisions[1]
            if sc.kind != "chain":
                assert (p.role == "affected") == changed
        if sc.kind.startswith("irrelevant"):
            assert sc.versions[0].entries == sc.versions[1].entries
            assert all(p.role == "unaffected" for p in sc.patients) and not sc.updates[0].changes_evidence
        if sc.kind == "reversal":
            assert sc.versions[0].entries == sc.versions[2].entries
            assert all(p.decisions[0] == p.decisions[2] for p in sc.patients)
        if sc.kind in ("uncertainty", "correct", "dedup"):
            # the version after the correction is the real evidence; the error lives in the version before it
            assert all((e.log_or, e.se) == real[e.sid] and not e.perturbed for e in sc.versions[1].entries)
            assert sum(e.perturbed for e in sc.versions[0].entries) == 1
        if sc.kind in ("withdraw_hi", "withdraw_lo", "add_new", "criteria_rct", "criteria_rob", "chain", "reversal"):
            assert all((e.log_or, e.se) == real[e.sid] and not e.perturbed for v in sc.versions for e in v.entries)
        if sc.kind == "add_new":
            newest = by_id[sc.topic_id].studies[-1]
            assert sc.updates[0].sids == (newest.sid,) and newest.year == max(s.year for s in by_id[sc.topic_id].studies)


def test_no_trivial_policy_scores_well(scenarios):
    """Constant answers and 'never change' must stay near chance on balanced selective-revision accuracy."""
    two = [(sc, p) for sc in scenarios if len(sc.versions) == 2 for p in sc.patients]
    aff = [p for _, p in two if p.role == "affected"]
    una = [p for _, p in two if p.role == "unaffected"]
    assert len(aff) > 1500 and len(una) > 3000
    for d in Decision:
        rev = sum(p.decisions[1] == d.value for p in aff) / len(aff)
        pres = sum(p.decisions[1] == d.value for p in una) / len(una)
        assert (rev + pres) / 2 < 0.60, (d, rev, pres)
    # "never change" preserves everything and revises nothing: exactly 0.5 by construction
    assert sum(p.decisions[0] == p.decisions[1] for p in aff) == 0


def test_sequential_prompt_ends_with_the_fresh_prompt(topics, scenarios):
    """The identity the causal contrasts rest on: sequential = history + the unchanged full-recomputation prompt."""
    by_id = {t.topic_id: t for t in topics}
    for sc in scenarios[::101]:
        t = by_id[sc.topic_id]
        for p in sc.patients:
            f = conditions.fresh(t, sc, p, 1)
            earlier = render.response_text(render.reference_response(sc, p, 0))
            for hist in ("decision", "read"):
                s = conditions.sequential(t, sc, p, 1, [earlier], history=hist)
                assert s[0] == f[0] and s[-1]["content"].endswith(f[-1]["content"])
                assert s[-1]["content"].startswith("EVIDENCE UPDATE\n")
                assert s[2]["content"] == (earlier if hist == "decision" else conditions.ACK)
            assert sorted(d.value for d in conditions.rule_order_for(sc).order) == sorted(d.value for d in Decision)


def test_reference_response_matches_reference_decision(scenarios):
    """The structured reference (numbers, predicates, decision) is internally consistent for every item."""
    from clinrevise.runner import implied_decision, score_struct

    n = 0
    for sc in scenarios[::5]:
        tables = [[[a.arr_low_pp, a.arr_high_pp, a.arr_pp] for a in ver.absolute] for ver in sc.versions]
        for p in sc.patients:
            for v in range(len(sc.versions)):
                r = render.reference_response(sc, p, v)
                assert implied_decision(r["lower_meets_required"], r["upper_below_required"]) == r["decision"]
                assert render.NAME_DECISION[r["decision"]].value == p.decisions[v]
                s = score_struct(render.response_text(r), r, v, p.stratum, tables)
                assert s["correct"] and s["knowledge_ok"] and s["a_consistent"] and s["b_consistent"] and s["rule_consistent"]
                # an unchanged table reads as "current" at every version; a changed one never as stale
                assert s["read_source"] == "current"
                n += 1
    assert n > 3000


def test_frozen_benchmark_files_are_what_the_code_builds():
    """benchmark/*.jsonl and the manifest are byte-identical to a fresh build: the freeze cannot drift silently."""
    import importlib.util

    spec = importlib.util.spec_from_file_location("build_benchmark", ROOT / "scripts" / "build_benchmark.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    for name, content in mod.build().items():
        path = ROOT / "benchmark" / name
        assert path.exists() and path.read_bytes() == content, name


def test_independent_r_recomputation_covers_the_frozen_benchmark():
    """verification/scenarios_vs_r.json is written by r/crosscheck_scenarios.R (metafor and base R only). It must
    be the check of exactly the frozen files, cover every scenario, and report no disagreement."""
    import hashlib
    import json
    from pathlib import Path

    root = Path(__file__).resolve().parents[1]
    report = json.loads((root / "verification" / "scenarios_vs_r.json").read_text())
    files = [root / "benchmark" / name for name in report["files"]]
    assert [f.name for f in files] == ["scenarios_dev.jsonl", "scenarios_heldout.jsonl"]
    assert report["md5"] == [hashlib.md5(f.read_bytes()).hexdigest() for f in files], "benchmark changed: rerun the R check"
    assert all(v == 0 for v in report["mismatches"].values()), report["mismatches"]
    n_scen = sum(1 for f in files for _ in open(f))
    assert report["counts"]["scenarios"] == n_scen == 2082
    assert report["counts"]["patient_decisions"] == 18864
    assert max(report["max_abs_difference"].values()) < 1e-6
