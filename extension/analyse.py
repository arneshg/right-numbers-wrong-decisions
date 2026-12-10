"""The extension's analysis (docs/EXTENSION_PROTOCOL.md, sections 4 to 7; its specification is
verification/extension_review/adjudication.md, sections A1, A2, A8, A9, A10 and B). No model is called.

    python extension/analyse.py --split heldout                    # refuses unless the protocol is frozen under this plan
    python extension/analyse.py --split heldout --amended LABEL    # a recorded fix: writes beside the registered outputs
    python extension/analyse.py --split heldout --status           # rows per stage of every model, and nothing about outcomes
    python extension/analyse.py --split dev                        # the rehearsal, under the same lock

Reads extension/runs/ and writes extension/results/summary_<split>_<tag>.json for every model, pooled_<split>.json and
the readable report_<split>.md (with --amended LABEL the same names ending in _amended-LABEL). The development split
is under the lock as well: before the freeze no accuracy of a model of the extension is computed (protocol,
section 0), and before the freeze --status reads none of its rows either. An outcome, once written, is never
replaced: a run that would change one stops and writes nothing. Every output is written whole or not at all.

The endpoint, the two units of inference, the bootstrap, the unit minimum, the rule for a margin, the fixed sequence,
H2, H3, H4, the controlled set and the pattern verdict are the frozen analysis's own functions, imported and called.
What is written here is what a study of several models needs and the frozen analysis does not have: completeness for
each statement, sessions and the closing of a model, the two families decided in their fixed order, Holm's order
over models, estimates pooled over models with one resampling of the units, two runs of the same items compared,
the read-out check on held-out probes, the description "fails in the same way", the columns of the solver, and the
readings that section 5 of the protocol fixes for family A and for arm G.
"""

from __future__ import annotations

import argparse
import functools
import hashlib
import importlib.util
import json
import os
import re
import sys
import tempfile
from pathlib import Path

import common
import numpy as np
import pandas as pd
import solver
from common import EXT, MIN_MASS, MIN_PROBES, MIN_SHARE_PERCENT, RESULTS, ROOT, RUNS, cf

from clinrevise.stats import N_BOOT, SEED, boot, bsra_ci, bsra_diff_ci, cluster_totals, fmt_ci, rate_ci

spec = importlib.util.spec_from_file_location("confirm_analysis_frozen", ROOT / "analysis" / "confirm.py")
an = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = an
spec.loader.exec_module(an)

TEST = {"level": 0.975, "n_boot": 20000}  # every test: one-sided 1.25%, the lower end of a 97.5% interval
ALPHA = 0.0125  # Holm's level over the models of X2
MARGIN = 0.05  # Q3: two runs agree if the paired difference of BSRA lies inside -5 to +5 points
MIN_MODELS = 3  # X1 needs at least this many models in each of its two sets
MAX_SESSIONS = 6  # a model listed in this many held-out sessions whose outputs are in is closed
REASONING = ("huatuogpt-o1-7b-q4km", "ii-medical-8b-q4km")  # the two models of family B trained to reason before they answer
ARMS = (("A0R", "A0"), ("S", "A0"), ("G", "A"))  # the descriptive arms (A8), each set beside the run it repeats or varies
STAGES = ("gen", "gen0", "free", "probes", "controlled", "sweep")  # the stages that write rows, in their order
PROBE_STAGES = ("probes", "controlled", "sweep")
FORMATS = (("v1", "default"), ("R", "reasoning field first"), ("K", "numbers side by side"), ("F", "each condition written"))
FORMAT_NAME = {"v1": "v1", "R": "v1r", "K": "v3mn", "F": common.FMT}
CONTRASTS = (("F_minus_v1", "ok_F", "ok_v1"), ("F_minus_R", "ok_F", "ok_R"), ("F_minus_K", "ok_F", "ok_K"))
MAIN = "medgemma2-e4b-q4km"  # the frozen study's model: its stored rows are Q3's comparator and the reference of A9
FROZEN_STAGE = {"gen": "items", "gen0": "items", "free": "think", "probes": "probes", "sweep": "sweep"}
SESSIONS = EXT / "kaggle" / "sessions"
PLAN_JSON = EXT / "plan.json"
# what the outcomes of family A mean, and the one sentence fixed for arm G (protocol, section 5), word for word
NOT_AN_ARTEFACT = "not an artefact of 4-bit conversion"
AN_ARTEFACT = "an artefact of 4-bit conversion"
NOT_THIS_MACHINE = "the frozen study's findings did not reproduce on this machine; precision is not what differs"
NO_READING = "no reading"
FAITHFUL = "a faithful replication licenses the sentences of Q1, Q2 and Q3 as they come out, and nothing more"
IN_THE_BASE_MODEL = "the default format's failure and its repair are also present in the base model; nothing found here is specific to medical tuning"
NO_CLAIM_ABOUT_TUNING = "no claim about tuning"


# ------------------------------------------------------------------------------------------------ small tools


def finite(res: dict) -> bool:
    """Both ends of an interval are numbers under both units."""
    return all(np.isfinite(res[u][1]) and np.isfinite(res[u][2]) for u in an.UNITS)


def is_open(x) -> bool:
    return isinstance(x, dict) and x.get("status") == "open"


def untestable(w: pd.DataFrame, *res: dict | None) -> str | None:
    """Why a test on this item table and these intervals cannot be made (A1): the unit minimum of the frozen analysis is
    applied before every test, and an end of an interval that is not a number is never passed over.
    """
    if not an.bsra_units_ok(w):
        return f"fewer than {an.MIN_UNITS} units hold an item of each role"
    if not all(r is not None and finite(r) for r in res):
        return "not computable: an end of an interval is not a number"
    return None


def share_at_or_below_zero(w: pd.DataFrame, a: str, b: str, unit: str) -> float:
    """The share of bootstrap resamples in which the paired difference of BSRA (a minus b) is at or below zero: the same
    units, seed, number of resamples and statistic as ``clinrevise.stats.bsra_diff_ci`` at the level of a test,
    which returns the interval only. Not a number when more than a tenth of the resamples are undefined, as there.
    """
    n_boot = TEST["n_boot"]
    aff = (w.role == "affected").to_numpy()
    x = w[a].astype(float).to_numpy() - w[b].astype(float).to_numpy()
    t = cluster_totals(w, {"da": x * aff, "na": aff.astype(float), "du": x * ~aff, "nu": (~aff).astype(float)}, unit)
    k = len(t["na"])
    draws = np.random.default_rng(SEED).integers(0, k, size=(n_boot, k))
    with np.errstate(divide="ignore", invalid="ignore"):
        vals = 0.5 * (t["da"][draws].sum(axis=1) / t["na"][draws].sum(axis=1) + t["du"][draws].sum(axis=1) / t["nu"][draws].sum(axis=1))
    vals = vals[np.isfinite(vals)]
    return float((vals <= 0).mean()) if vals.size >= 0.9 * n_boot else float("nan")


def larger(p: dict[str, float]) -> float:
    """The larger of a model's two p-values; not a number if either is not one (``max`` would pass over it)."""
    v = list(p.values())
    return max(v) if all(np.isfinite(x) for x in v) else float("nan")


def holm(p: dict[str, float], alpha: float = ALPHA) -> dict[str, bool]:
    """Holm's step-down procedure: the smallest p against alpha/m, the next against alpha/(m-1), and so on; the first
    that fails stops it. A p that is not a number fails.
    """
    order = sorted(p, key=lambda k: (not np.isfinite(p[k]), p[k]))
    out, alive = {}, True
    for i, k in enumerate(order):
        alive = alive and np.isfinite(p[k]) and p[k] <= alpha / (len(order) - i)
        out[k] = bool(alive)
    return out


def decide(entries: list[tuple[str, dict]]) -> dict:
    """A family's fixed sequence (A1), through the frozen ``an.fixed_sequence``: a step is tested only if every step
    before it was confirmed. A step that is not reached is "not tested" (its numbers are still reported, as the
    protocol says); a step that cannot be computed is "not tested: <reason>" and stops the sequence. Every entry
    comes back with criterion_met, reached, licensed and its status in words.
    """
    steps = an.fixed_sequence([(e["sentence"], e.get("not_tested") is None and bool(e.get("criterion"))) for _, e in entries])
    out: dict = {"sequence": [name for name, _ in entries]}
    for (name, e), s in zip(entries, steps, strict=True):
        why = e.get("not_tested")
        status = f"not tested: {why}" if why else "confirmed" if s["licensed"] else "not confirmed" if s["reached"] else "not tested"
        out[name] = {**{k: v for k, v in e.items() if k not in ("criterion", "not_tested")}, **s, "status": status}
    return out


# ------------------------------------------------------------------------------------------------ rows, sessions, closure


@functools.cache
def _stage_ids(split: str) -> dict[str, frozenset]:
    """The ids of every stage of the split. A stage's requests are the frozen study's own and the same for every model,
    so they are built once (a build takes some seconds).
    """
    return {s: frozenset(getattr(x, "call_id", None) or x.probe_id for x in xs) for s, xs in common.stage_sets(split, STAGES).items()}


def planned_ids(split: str, family: str) -> dict[str, set]:
    """The planned ids of every stage that the registry gives this family and that writes rows on this split."""
    stages = common.registry()["stages"][family]
    return {s: set(ids) for s, ids in _stage_ids(split).items() if s in stages}


def load(tag: str, split: str, stage: str) -> pd.DataFrame:
    return an.read(RUNS / f"{split}_{stage}_{tag}.jsonl")


def planned_rows(rows: pd.DataFrame, planned: set) -> pd.DataFrame:
    """The rows of a stage whose id is planned. A row with another id is counted apart (``unplanned_rows``) and left out
    of the analysis: it never makes a stage incomplete and never becomes an item.
    """
    return rows[rows.call_id.isin(planned)] if len(rows) else rows


def gate_verdict(tag: str, plan: dict[str, set]) -> str:
    """The gate's verdict for a model whose family has probe stages (and so a gate)."""
    if "probes" not in plan:
        return "not part of this arm"
    f = RESULTS / f"gate_{tag}.json"
    return json.loads(f.read_text(encoding="utf-8"))["verdict"] if f.exists() else "missing"


def gate_shown(p: dict) -> str:
    """Whether a gate verdict exists, without the verdict: what --status prints, and what the rows per stage show while
    the model's family is open on the held-out split.
    """
    g = p["gate"]
    return g if g == "not part of this arm" else "no verdict yet" if g == "missing" else "a verdict exists"


def session_log() -> list[dict]:
    f = SESSIONS / "log.jsonl"
    return [json.loads(x) for x in f.read_text(encoding="utf-8").splitlines() if x.strip()] if f.exists() else []


def closed_models() -> dict:
    f = SESSIONS / "closed.json"
    return json.loads(f.read_text(encoding="utf-8")) if f.exists() else {}


def fetched(entry: dict) -> bool:
    """A session's outputs are in once its folder holds the summary that the fetch brings with its rows
    (extension/kaggle/sessions/<name>/session_summary.json).
    """
    name = entry.get("name")
    return bool(name) and (SESSIONS / str(name) / "session_summary.json").is_file()


def outputs_not_in(log: list[dict]) -> list[str]:
    """The held-out sessions in the log whose outputs are not in yet. While there is one, no outcome is computed: its
    rows could still change what a family is computed on (A2: no interim look).
    """
    return list(dict.fromkeys(str(e.get("name")) for e in log if e.get("split") == "heldout" and not fetched(e)))


def progress(m: dict, split: str, plan: dict[str, set], log: list[dict], closed: dict) -> dict:
    """Rows per stage (the planned ids present, and apart from them the rows whose id is not planned), the gate's
    verdict, the sessions of this split that listed the model and whose outputs are in, and whether the model is
    closed (A2): its registered stages are complete (a probe stage counts as done when the gate failed, since it is
    then not run), it is named in closed.json, or it has been listed in MAX_SESSIONS such sessions. A stage is
    complete when every planned id has a row. A session counts only once its outputs are in, so that a run made
    while a session is out cannot close a model on rows that are still to come.
    """
    tag = m["tag"]
    ids = {s: set(load(tag, split, s).get("call_id", [])) for s in plan}
    complete = {s: plan[s] <= ids[s] for s in plan}
    gate = gate_verdict(tag, plan)
    sessions = sum(1 for e in log if e.get("split") == split and tag in (e.get("models") or []) and fetched(e))
    done = all(complete[s] or (s in PROBE_STAGES and gate == "FAIL") for s in plan)
    closed_by = ("its registered stages are complete" if done else f"named in closed.json: {closed[tag]}" if tag in closed
                 else f"listed in {sessions} {split} sessions" if sessions >= MAX_SESSIONS else None)  # fmt: skip
    return {"rows": {s: [len(ids[s] & plan[s]), len(plan[s])] for s in plan}, "unplanned_rows": {s: len(ids[s] - plan[s]) for s in plan if ids[s] - plan[s]},
            "complete": complete, "gate": gate, "sessions": sessions, "closed": closed_by}  # fmt: skip


def waiting(reg: dict, prog: dict, split: str, late: list[str] = ()) -> dict[str, list[str]]:
    """A2: for each family and each descriptive arm, what one of its statements needs and does not have yet. While a
    list is not empty nothing about its outcomes is computed. Every list starts with the logged held-out sessions
    whose outputs are not in (``late``). Family B needs the answers at the revised version of each of its models
    and, for X1's pre-results set, each model's gate verdict (the gate runs after the answers); family A needs those
    of A with gate PASS and its sweep, or with gate FAIL, and those of A0; a descriptive arm needs its own answers,
    and family A, which it is set beside. A model that is closed is waited for no longer. A rehearsal waits
    for nothing.
    """
    def tags(fam: str) -> list[str]:
        return [m["tag"] for m in reg["models"] if m["family"] == fam]

    def done(t: str, *stages: str, gate: tuple | None = None) -> bool:
        """Closed, or every named stage complete and, if ``gate`` is given, the gate's verdict one of it."""
        p = prog[t]
        return p["closed"] is not None or (all(p["complete"].get(s, False) for s in stages) and (gate is None or p["gate"] in gate))

    if split != "heldout":
        return {k: [] for k in ("B", "A", *(arm for arm, _ in ARMS))}
    a = [t for t in tags("A") if not (done(t, "gen", "sweep", gate=("PASS",)) or done(t, "gen", gate=("FAIL",)))] + [t for t in tags("A0") if not done(t, "gen")]
    need = {"B": [t for t in tags("B") if not done(t, "gen", gate=("PASS", "FAIL"))], "A": a, **{arm: [t for t in tags(arm) if not done(t, "gen")] + a for arm, _ in ARMS}}
    return {k: [f"the outputs of session {n}" for n in late] + v for k, v in need.items()}


# ------------------------------------------------------------------------------------------------ one model


def by_position(pr: pd.DataFrame) -> dict:
    """The default format's probes by step and position of the requirement: the lines of the frozen analysis's main."""
    pr = pr.copy()
    pr["hat"] = pr.p.apply(lambda q: max(q, key=q.get))
    pr["target"] = [t["decision"] if f == "decision" else ("true" if t[f] else "false") for t, f in zip(pr.truth, pr.field, strict=True)]
    pr["ok"] = pr.hat == pr.target
    short = {"lower_meets_required": "a", "upper_below_required": "b", "decision": "decision"}
    return {f"{short[fld]}|{pos}": [int(g.ok.sum()), len(g)] for (fld, pos), g in pr[pr.fmt == "v1"].groupby(["field", "stratum_label"])}


def readout(fr: pd.DataFrame) -> dict:
    """The read-out check of section 4 on one probe stage of one model: the gate's own criterion on these probes. A
    probe without a number in p_candidates does not meet it, as in the gate. A probe whose candidate tokens rule C1
    could not name keeps the frozen names and is counted here, not excluded (section 2, rule C1).
    """
    mass = pd.to_numeric(fr["p_candidates"], errors="coerce") if "p_candidates" in fr else pd.Series(dtype=float)
    n, ok = len(fr), int((mass >= MIN_MASS).sum())
    return {"rows": n, "at_or_above_0.90": ok, "share": ok / n if n else float("nan"), "smallest": float(mass.min()) if mass.notna().any() else float("nan"),
            "meets_the_gate_criterion": bool(n >= MIN_PROBES and 100 * ok >= MIN_SHARE_PERCENT * n)}  # fmt: skip


def pattern_verdict(frames: dict, complete: dict, gate: str, split: str) -> dict:
    """The pattern verdict by the frozen definitions (A2): it needs gate PASS and both probe stages complete, and the
    second controlled set, which a rehearsal does not have. It becomes "no conclusion (read-out)" when the
    default-format probes or the controlled probes miss the gate's own criterion. Every probe of the planned set
    enters, those that rule C1 could not name included (they are counted, not excluded: section 2).
    """
    if "probes" not in frames:
        return {"pattern": {"verdict": "not part of this arm"}}
    if gate == "FAIL":
        return {"pattern": {"verdict": "not run (gate)"}}
    if gate != "PASS" or not (complete["probes"] and complete["controlled"]):
        return {"pattern": {"verdict": "incomplete", "why": f"gate {gate}; probes complete {complete['probes']}; controlled complete {complete['controlled']}"}}
    if split != "heldout":
        return {"pattern": {"verdict": "no conclusion", "why": "a rehearsal has no second controlled set"}}
    pos = by_position(frames["probes"])
    ctl = an.controlled(frames["controlled"], cf.r6.DESIGNS["d2"]["series"])
    verdict = an.pattern(ctl, pos)
    missed = [s for s in ("probes", "controlled") if not readout(frames[s])["meets_the_gate_criterion"]]
    if missed:
        verdict = {**verdict, "verdict": "no conclusion (read-out)", "verdict_by_the_frozen_definitions": verdict["verdict"], "read_out_missed_in": missed}
    return {"probes_v1_by_position": pos, "controlled_v1": ctl, "pattern": verdict}


def free_form(fr: pd.DataFrame, planned: int) -> dict:
    """The exploratory free-form arm (no test). An answer cut at its token limit is counted apart from a wrong one."""
    ok = fr.correct.fillna(False).astype(bool)
    valid = fr.valid.fillna(False).astype(bool)
    cut = (fr.finish_reason == "length") & ~ok
    return {"answers": int(len(fr)), "planned": planned, "correct": int(ok.sum()), "wrong_decision": int((valid & ~ok & ~cut).sum()),
            "no_decision_line": int((~valid & ~cut).sum()), "cut_at_the_token_limit": int(cut.sum()), "tokens_mean": float(fr.gen_tokens.mean())}  # fmt: skip


def same_way(w: pd.DataFrame, reference: dict | None = None) -> dict:
    """A9, a fixed description without a test: the default format's accuracy in free generation by position of the
    requirement, and the direction of its errors (the counts of the frozen H4 and its table of reference by
    decision). Given the frozen study's own row, it says whether the model fails "the same way": below 50% at each
    position where the frozen study's default format was below 50%, and at or above 90% at each position where it
    was at or above 90%.
    """
    by = {str(p): [int(g.ok_v1.sum()), len(g)] for p, g in w.groupby("stratum_label")}
    h4 = an.h4(w)
    out = {"v1_correct_by_position": by, "errors_where_the_reference_is_insufficient": {k: int(h4[k]) for k in ("errors", "to_intervention", "to_comparator")},
           "v1_decisions_by_reference": pd.crosstab(w.ref_decision, w.dec_v1.fillna("invalid")).to_dict(orient="index")}  # fmt: skip
    if reference is not None:
        ref = {p: k / n for p, (k, n) in reference["v1_correct_by_position"].items()}
        rate = {p: k / n for p, (k, n) in by.items()}
        low, high = sorted(p for p, r in ref.items() if r < 0.5), sorted(p for p, r in ref.items() if r >= 0.9)
        out["rule"] = {"below_0.5_at": low, "at_or_above_0.9_at": high}
        out["the_same_way"] = bool(all(rate.get(p, np.nan) < 0.5 for p in low) and all(rate.get(p, np.nan) >= 0.9 for p in high))
    return out


def model_summary(m: dict, split: str, topics: pd.DataFrame, plan: dict[str, set], reference: dict | None = None) -> tuple[dict, pd.DataFrame | None]:
    """What one model's own rows give, each part from the stages it needs (A2): the read-out of its probe stages and its
    pattern verdict, H2 and H3 on the control's sweep (description beside Q2), its free-form answers, and, when its
    answers at the revised version are all present, the item table with the formats, the contrasts, the solver's
    columns and "fails in the same way". Only rows of planned ids enter; the others are counted in
    ``unplanned_rows``. Returns the summary and the item table, or None when those answers are not all present (the
    model then enters no statement that needs them).
    """
    tag = m["tag"]
    rows = {s: load(tag, split, s) for s in plan}
    frames = {s: planned_rows(x, plan[s]) for s, x in rows.items()}
    complete = {s: plan[s] <= set(frames[s].get("call_id", [])) for s in plan}
    gate = gate_verdict(tag, plan)
    out: dict = {"tag": tag, "name": m["name"], "family": m["family"], "split": split, "status": None, "gate": gate, "complete": complete,
                 "unplanned_rows": {s: len(rows[s]) - len(frames[s]) for s in plan if len(rows[s]) > len(frames[s])},
                 "readout": {s: readout(frames[s]) for s in PROBE_STAGES if s in plan and len(frames[s])}}  # fmt: skip
    out.update(pattern_verdict(frames, complete, gate, split))
    if "sweep" in plan and m["family"] != "A" and gate == "PASS" and complete["sweep"]:  # the control's, beside Q2; arm A's sweep is Q2 itself
        fa, fb = an.sweep_frames(frames["sweep"].merge(topics[["topic_id", "review"]], on="topic_id", how="left"))
        out["sweep_h2_h3"] = {"H2": an.h2(fa), "H3": an.h3(fb)}
    if "free" in plan:
        out["free_form"] = free_form(frames["free"], len(plan["free"])) if complete["free"] else {"status": "not complete", "rows": [len(frames["free"]), len(plan["free"])]}
    if not complete["gen"]:
        out["status"] = "not run" if len(frames["gen"]) == 0 else "incomplete"
        return out, None
    out["status"] = "complete"
    gen = pd.concat([frames["gen"], *([frames["gen0"]] if complete.get("gen0") else [])], ignore_index=True)
    for c in ("valid", "decision_ok", "read_ok", "a_ok", "b_ok", "rule_consistent"):
        if c not in gen:
            gen[c] = False  # absent from a file in which no answer is valid; the frozen item table reads them
    w = an.item_table(gen, common.FMT, cf.CONTROL_FMT, topics)
    units_ok = an.bsra_units_ok(w)
    out["items"] = {"n": int(len(w)), "affected": int((w.role == "affected").sum()), "units": an.units_in(w), "units_ok": bool(units_ok)}
    latest = gen[gen.v == 1]
    out["invalid"] = {f: int((~latest[latest.fmt == f].valid.fillna(False).astype(bool)).sum()) for f in FORMAT_NAME.values()}
    out["cut_at_token_limit"] = {f: int((latest[latest.fmt == f].finish_reason == "length").sum()) for f in FORMAT_NAME.values()}
    # what code gives for the numbers the model wrote, for each format
    latest = latest.assign(item=latest.scenario_id + "|" + latest.pid, sv=[solver.on_answer(r) == r["truth"]["decision"] for r in latest.to_dict("records")])
    for n, f in FORMAT_NAME.items():
        w[f"sv_{n}"] = latest[latest.fmt == f].set_index("item").sv.reindex(w["item"]).fillna(False).to_numpy()
    out["formats"] = {}
    for n, label in FORMATS:
        col = f"ok_{n}"
        right = int(w[col].sum())
        out["formats"][n] = {"label": label, "correct": right, "bsra": an.both(bsra_ci, w, col),
                             "revision": an.both(rate_ci, w[w.role == "affected"], col), "preservation": an.both(rate_ci, w[w.role == "unaffected"], col),
                             "code_on_model_numbers": {"correct": int(w[f"sv_{n}"].sum()), "bsra": an.both(bsra_ci, w, f"sv_{n}")},
                             "tokens_per_correct_decision": float(w[f"tok_{n}"].sum() / right) if right else float("nan")}  # fmt: skip  # as the frozen cost_row
    # the numbers of every contrast; a flag is stored only as a description (A1, last bullet). Arm A's v3m minus v1 is
    # the registered test Q1, decided in family A, so it has no flag here
    out["contrasts"], out["description_not_a_test"] = {}, {}
    for name, a, b in CONTRASTS:
        d97, d95 = an.both(bsra_diff_ci, w, a, b, **TEST), an.both(bsra_diff_ci, w, a, b)
        out["contrasts"][name] = {"interval_97.5": d97, "interval_95": d95, "p_one_sided": {u: share_at_or_below_zero(w, a, b, u) for u in an.UNITS}}
        if not (m["family"] == "A" and name == "F_minus_v1"):
            out["description_not_a_test"][name] = {"lower_end_above_zero_97.5": bool(units_ok and an.end_above(d97, 0.0)), "lower_end_above_zero_95": bool(units_ok and an.end_above(d95, 0.0))}
    if complete.get("gen0"):  # needed by nothing but its own description (A2)
        out["earlier_version"] = {FORMAT_NAME[n]: {"answers": int(len(w)), "valid": int(w[f"valid0_{n}"].sum()), "correct": int(w[f"init_{n}"].sum())} for n in ("v1", "F")}
    out["same_way"] = same_way(w, reference)
    return out, w


# ------------------------------------------------------------------------------------------------ two runs of the same items


def frozen_path(split: str, stage: str) -> Path:
    """The frozen study's stored rows of its main model for one of the extension's stages, on the same split. The
    controlled stage is the second set of controlled intervals on the held-out split, and on the development split
    every fifth probe of the first set, which the frozen study ran with experiments/r6_controlled.py.
    """
    if stage == "controlled":
        return ROOT / "runs" / (f"confirm_controlled_{MAIN}.jsonl" if split == "heldout" else f"r6_controlled_{MAIN}.jsonl")
    return ROOT / "runs" / f"confirm_{split}_{FROZEN_STAGE[stage]}_{MAIN}.jsonl"


def keys_against_frozen(tag: str, split: str, plan: dict[str, set]) -> dict:
    """For the frozen study's own file asked again (A0, A0R): per stage, how many rows carry the key of the frozen
    study's stored row of the same id. The key covers the file's hash, the server's build and the whole request, so
    an equal key means that the request was the frozen one. Every row of the file counts, a row whose id is not
    planned as well (it is also counted apart): Q3 needs every row of A0 to carry the frozen key (section 5).
    """
    out = {}
    for s in plan:
        mine, ref = load(tag, split, s), an.read(frozen_path(split, s))
        frozen = dict(zip(ref.call_id, ref["key"], strict=True)) if "key" in ref else {}
        ids = list(mine.get("call_id", []))
        pairs = [(frozen[c], k) for c, k in zip(ids, mine.get("key", [None] * len(mine)), strict=True) if c in frozen]
        out[s] = {"rows": len(ids), "unplanned_rows": sum(c not in plan[s] for c in ids), "with_a_frozen_row": len(pairs), "key_equal": sum(a == b for a, b in pairs)}
    return out


def paired(wa: pd.DataFrame, wb: pd.DataFrame) -> pd.DataFrame | None:
    """The item table of a with the answers of b to the same items beside it (other_ok_<n>, other_valid_<n>,
    other_dec_<n> for v1 and v3m), matched by item; None if b lacks an item of a.
    """
    b = wb.set_index("item")
    if not set(wa["item"]) <= set(b.index):
        return None
    b = b.loc[wa["item"]]
    return wa.assign(**{f"other_{c}_{n}": b[f"{c}_{n}"].to_numpy() for n in ("v1", "F") for c in ("ok", "valid", "dec")})


def margin_rule(x: pd.DataFrame, n: str) -> dict:
    """Q3 for one format and one comparison (A1): the frozen study's own rule for a margin (H5 (ii) of the frozen
    analysis) at the level of a test here, on both sides. The interval of the paired difference of BSRA has to lie
    inside -5 to +5 points under both units; with fewer units than the frozen helper finds a margin of 5 points
    needs at this level it is not decided (and so not inside, as in H5 (ii)); when no item differs it is decided by
    the exact bound on the share of units that would differ.
    """
    a, b = f"ok_{n}", f"other_ok_{n}"
    alpha = (1 - TEST["level"]) / 2
    d = an.both(bsra_diff_ci, x, a, b, **TEST)
    k, need = an.units_in(x), an.units_for_none(MARGIN, alpha)
    out = {"difference": d, "units": k, "units_needed": need}
    if not an.bsra_units_ok(x):
        return {**out, "inside": False, "not_tested": f"fewer than {an.MIN_UNITS} units hold an item of each role"}
    if min(k.values()) < need:
        return {**out, "inside": False, "how": f"{k['cluster']} clusters and {k['review']} reviews: fewer than the {need} units a margin of {100 * MARGIN:.0f} points needs; not decided"}
    if bool((x[a] == x[b]).all()):
        inside = all(an.exact_none(k[u], MARGIN, alpha) for u in an.UNITS)
        how = "no item differs; upper bound on the share of units that would differ " + ", ".join(f"{100 * (1 - alpha ** (1 / k[u])):.2f}% of {k[u]} by {u}" for u in an.UNITS)
        return {**out, "inside": bool(inside), "how": how + f", needed below {100 * MARGIN:.0f}%"}
    if not finite(d):
        return {**out, "inside": False, "not_tested": "not computable: an end of an interval is not a number"}
    inside = an.end_above(d, -MARGIN) and an.end_below(d, MARGIN)
    how = "interval of the difference " + ", ".join(f"{100 * d[u][1]:.2f} to {100 * d[u][2]:.2f} by {u}" for u in an.UNITS) + f", needed inside -{100 * MARGIN:.0f} to +{100 * MARGIN:.0f}"
    return {**out, "inside": bool(inside), "how": how}


def describe_pair(wa: pd.DataFrame | None, wb: pd.DataFrame | None) -> dict:
    """Two runs of the same items (a minus b), a description without a test: for v1 and v3m the paired difference of
    BSRA with its 95% interval, and the share of items on which both gave the same decision (an answer that is not a
    valid object counts as the decision "no valid answer").
    """
    x = paired(wa, wb) if wa is not None and wb is not None else None
    if x is None:
        return {"not_computed": "the answers of both runs at the revised version are needed"}
    out = {}
    for n in ("v1", "F"):
        mine = np.where(x[f"valid_{n}"], x[f"dec_{n}"], "no valid answer")
        other = np.where(x[f"other_valid_{n}"].astype(bool), x[f"other_dec_{n}"], "no valid answer")
        out[FORMAT_NAME[n]] = {"difference_95": an.both(bsra_diff_ci, x, f"ok_{n}", f"other_ok_{n}"), "same_decision": float((mine == other).mean())}
    return out


# ------------------------------------------------------------------------------------------------ the two families


def pooled(ws: dict[str, pd.DataFrame], a: str, b: str) -> dict:
    """The paired difference of BSRA (a minus b) averaged over models, at the level of a test, with the units resampled
    once for all models and the items matched by id.
    """
    tags = sorted(ws)
    base = ws[tags[0]]
    keyed = {t: ws[t].set_index("item") for t in tags}
    idx = keyed[tags[0]].index
    aff = (keyed[tags[0]].role == "affected").to_numpy()
    res = {}
    for u in an.UNITS:
        cols = {"na": aff.astype(float), "nu": (~aff).astype(float)}
        for i, t in enumerate(tags):
            x = keyed[t].loc[idx, a].astype(float).to_numpy() - keyed[t].loc[idx, b].astype(float).to_numpy()
            cols[f"da{i}"], cols[f"du{i}"] = x * aff, x * ~aff
        tot = cluster_totals(base, cols, u)
        res[u] = boot(tot, lambda s: np.mean([0.5 * (s[f"da{i}"] / s["na"] + s[f"du{i}"] / s["nu"]) for i in range(len(tags))], axis=0), **TEST)
    return res


def family_b(ws: dict[str, pd.DataFrame], test_set: list[str], pre_set: list[str], giant: str) -> dict:
    """Family B in its fixed order (A1): X1, X2, X3a, X3b. ``test_set`` holds the models whose answers at the revised
    version are all present (X1's set: the test); ``pre_set`` those of them that also passed the gate (the
    pre-results definition), on which X1 has to hold as well, with at least three models, for its sentence: X1 is
    confirmed, and X2 reached, only if it holds on both sets. X2 is Holm's procedure over the m models of X1; it is
    confirmed only if it rejects in every one of them, and each model in which it rejects has its sentence licensed
    if X1 was confirmed. X3a and X3b use X1's set; the pre-results set is described beside.
    """
    m = len(test_set)
    wt, wp = {t: ws[t] for t in test_set}, {t: ws[t] for t in pre_set}
    why = f"fewer than {MIN_MODELS} models of family B have their answers at the revised version ({m})" if m < MIN_MODELS else untestable(ws[test_set[0]])
    x1, x3a, x3b = (pooled(wt, "ok_F", c) if m else None for c in ("ok_v1", "ok_R", "ok_K"))
    x1p = pooled(wp, "ok_F", "ok_v1") if pre_set else None
    pre_met = len(pre_set) >= MIN_MODELS and an.end_above(x1p, 0.0)
    n_items = len(ws[test_set[0]]) if m else 0
    est = 100 * x1["cluster"][0] if m else float("nan")
    X1 = {"sentence": f"across the 4-bit conversions of {m} medical models from {m} developers, format v3m is more accurate than the default by {est:.1f} points of BSRA "
                      f"on average (greedy decoding under a grammar; the {n_items} decisions of this benchmark's stated rule)",
          "models": test_set, "difference": x1, "criterion_met_on_the_test_set": bool(m and an.end_above(x1, 0.0)),
          "pre_results_set": pre_set, "difference_on_the_pre_results_set": x1p, "criterion_met_on_the_pre_results_set": bool(pre_met)}  # fmt: skip
    X1["criterion"] = X1["criterion_met_on_the_test_set"] and pre_met
    X1["not_tested"] = why or untestable(ws[test_set[0]], x1, *([x1p] if len(pre_set) >= MIN_MODELS else []))
    pu = {t: {u: share_at_or_below_zero(ws[t], "ok_F", "ok_v1", u) for u in an.UNITS} for t in test_set}
    p = {t: larger(pu[t]) for t in test_set}
    rejects = holm(p)
    nan = [t for t in test_set if not np.isfinite(p[t])]
    X2 = {"sentence": "in this 4-bit file of model M format v3m is more accurate than the default (for each model M in which Holm's procedure rejects)",
          "m": m, "alpha": ALPHA, "p_by_unit": pu, "p": p, "holm_rejects": rejects, "criterion": bool(m and all(rejects.values())),
          "not_tested": why or (f"not computable: the p-value of {', '.join(nan)} is not a number" if nan else None)}  # fmt: skip
    X3a = {"sentence": f"format v3m is more accurate than a generic reasoning field, on average over the {m} models", "difference": x3a,
           "criterion": bool(m and an.end_above(x3a, 0.0)), "not_tested": why or untestable(ws[test_set[0]], x3a)}  # fmt: skip
    X3b = {"sentence": f"writing the condition is what helps, on average over the {m} models", "difference": x3b,
           "criterion": bool(m and an.end_above(x3b, 0.0)), "not_tested": why or untestable(ws[test_set[0]], x3b)}  # fmt: skip
    out = decide([("X1", X1), ("X2", X2), ("X3a", X3a), ("X3b", X3b)])
    tested = out["X2"]["reached"] and not out["X2"]["status"].startswith("not tested")
    out["X2"]["licensed_models"] = [t for t in test_set if tested and rejects[t]]
    if out["X3a"]["reached"] and out["X3a"]["status"] == "not confirmed":  # the frozen study's wording, from the same interval
        out["X3a"]["fallback_wording"] = "less accurate than a generic reasoning field" if an.end_below(x3a, 0.0) else "not distinguished from a generic reasoning field"
    desc: dict = {}
    if pre_set:
        desc["pre_results_set"] = {"models": pre_set, "X1": x1p, "X3a": pooled(wp, "ok_F", "ok_R"), "X3b": pooled(wp, "ok_F", "ok_K")}
    if m:  # the companions of X1 (A10)
        rest = [t for t in test_set if t not in REASONING]
        desc["X1_without_the_largest_cluster"] = {"cluster": giant, "items": int((ws[test_set[0]].cluster != giant).sum()),
                                                  "difference": pooled({t: w[w.cluster != giant] for t, w in wt.items()}, "ok_F", "ok_v1")}  # fmt: skip
        desc["X1_leaving_one_model_out"] = {t: pooled({u: w for u, w in wt.items() if u != t}, "ok_F", "ok_v1") for t in test_set} if m > 1 else {}
        desc["X1_without_the_two_models_trained_to_reason"] = {"left_out": [t for t in test_set if t in REASONING], "models": rest,
                                                               "difference": pooled({t: wt[t] for t in rest}, "ok_F", "ok_v1") if rest else None}  # fmt: skip
    out["description"] = desc
    return out


def sweep_for(tag: str | None, split: str, prog: dict, topics: pd.DataFrame, planned: set) -> pd.DataFrame | str:
    """The sweep of a model of family A (its planned rows) with the review of each topic, merged as the frozen main
    merges it; or why there is none to analyse (Q2 needs gate PASS and the sweep complete).
    """
    if tag is None:
        return "no such model in the registry"
    p = prog[tag]
    if p["gate"] != "PASS":
        return f"the gate's verdict for {tag} is {p['gate']}"
    if not p["complete"].get("sweep"):
        return f"the sweep of {tag} is not complete ({p['rows']['sweep'][0]} of {p['rows']['sweep'][1]})"
    return planned_rows(load(tag, split, "sweep"), planned).merge(topics[["topic_id", "review"]], on="topic_id", how="left")


def family_a(wa: pd.DataFrame | None, wa0: pd.DataFrame | None, wf: pd.DataFrame, a0_requests_frozen: bool, sweep_a: pd.DataFrame | str, giant: str) -> dict:
    """Family A in its fixed order (A1): Q1, Q2 (H2 and H3 of the frozen study by its own functions and level, confirmed
    only if both are), Q3 for v1, Q3 for v3m. Q3 has to hold against the frozen study's stored answers (``wf``) and
    against the control A0, whose requests have to be the frozen ones. The comparisons of two runs at 95% and Q1
    without the largest cluster are described beside; H2 and H3 on the control's sweep are in the control's summary.
    What the outcomes mean (``reading``) is added by main once arm A and the control are closed.
    """
    q1: dict = {"sentence": "at full precision format v3m is more accurate than the default"}
    if wa is None:
        q1["not_tested"] = "the answers of arm A at the revised version are not all present"
    else:
        d = an.both(bsra_diff_ci, wa, "ok_F", "ok_v1", **TEST)
        q1.update(sentence=f"at full precision format v3m is more accurate than the default by {100 * d['cluster'][0]:.1f} points of BSRA", difference=d,
                  criterion=an.end_above(d, 0.0), not_tested=untestable(wa, d))  # fmt: skip
    q2: dict = {"sentence": "the frozen study's sentences for H2 and H3, at full precision"}
    if isinstance(sweep_a, str):
        q2["not_tested"] = sweep_a
    else:
        fa, fb = an.sweep_frames(sweep_a)
        h2, h3 = an.h2(fa), an.h3(fb)
        q2.update(H2=h2, H3=h3, criterion=bool(h2["met"] and h3["met"]))
        if not (h2["tested"] and h3["tested"]):
            q2["not_tested"] = "; ".join(f"{k}: {r['why']}" for k, r in (("H2", h2), ("H3", h3)) if not r["tested"])
        elif not all(finite(r) for r in (h2["p_in"], h2["p_out"], h2["gate_difference"], h3["p_b"])):
            q2["not_tested"] = "not computable: an end of an interval is not a number"
    entries = [("Q1", q1), ("Q2", q2)]
    for n in ("v1", "F"):
        q: dict = {"sentence": f"the 4-bit conversion and the official weights agree within {100 * MARGIN:.0f} points of BSRA in format {FORMAT_NAME[n]}"}
        xf, x0 = (paired(wa, wf), paired(wa, wa0)) if wa is not None and wa0 is not None else (None, None)
        if wa is None or wa0 is None:
            q["not_tested"] = "the answers at the revised version of arm A and of the control A0 are both needed"
        elif not a0_requests_frozen:
            q["not_tested"] = "A0's requests were not the frozen ones"
        elif xf is None or x0 is None:
            q["not_tested"] = "the frozen study's stored rows or the control's rows lack an item of arm A"
        else:
            rf, r0 = margin_rule(xf, n), margin_rule(x0, n)
            q.update(A_minus_frozen=rf, A_minus_A0=r0, criterion=rf["inside"] and r0["inside"], not_tested=rf.get("not_tested") or r0.get("not_tested"))
        entries.append((f"Q3_{FORMAT_NAME[n]}", q))
    out = decide(entries)
    desc: dict = {"pairs": {"A_minus_frozen": describe_pair(wa, wf), "A_minus_A0": describe_pair(wa, wa0), "A0_minus_frozen": describe_pair(wa0, wf)}}
    if wa is not None:  # the companion of Q1 (A10)
        small = wa[wa.cluster != giant]
        desc["Q1_without_the_largest_cluster"] = {"cluster": giant, "items": int(len(small)), "difference": an.both(bsra_diff_ci, small, "ok_F", "ok_v1", **TEST)}
    out["description"] = desc
    return out


def family_a_reading(q1: str, own_a: dict, own_a0: dict) -> dict:
    """What family A's outcomes mean, as section 5 fixed it before the results, from fixed inputs: Q1's status, the
    pattern verdict of arm A (the field "verdict", after the read-out check), and the control's two conditions: A0's
    verdict is not "applies the rule", and A0's own difference v3m minus v1 has the lower end of its 97.5% interval
    (the family's level) above zero under both units, with the unit minimum met.

    "Not an artefact of 4-bit conversion": Q1 confirmed and arm A's verdict "same pattern". With arm A's verdict
    "applies the rule" and Q1 not confirmed: "an artefact of 4-bit conversion" if the control's conditions hold,
    otherwise "the frozen study's findings did not reproduce on this machine; precision is not what differs". Anything
    else is "no reading"; with Q1 confirmed and arm A's verdict "no conclusion" it carries the sentence on a faithful
    replication. Read strictly, so that no reading is reached by default: Q1 counts as not confirmed only if it was
    tested and not confirmed, and a control whose own difference cannot be computed shows nothing, so that neither
    sentence that rests on it is written.
    """
    va, v0 = own_a.get("pattern", {}).get("verdict"), own_a0.get("pattern", {}).get("verdict")
    d0 = own_a0.get("contrasts", {}).get("F_minus_v1", {}).get("interval_97.5")
    known = d0 is not None and bool(own_a0.get("items", {}).get("units_ok")) and finite(d0)
    above = bool(known and an.end_above(d0, 0.0))
    holds = bool(v0 != "applies the rule" and above)
    out = {"sentence": None, "inputs": {"Q1": q1, "A_verdict": va, "A0_verdict": v0, "A0_v3m_minus_v1_97.5": d0, "A0_lower_end_above_zero_97.5": above if known else None,
                                        "A0_conditions_hold": holds if known else None}}  # fmt: skip
    if q1 == "confirmed" and va == "same pattern":
        return {"reading": NOT_AN_ARTEFACT, **out}
    if q1 == "not confirmed" and va == "applies the rule":
        if not known:
            return {"reading": NO_READING, **out, "why": "the control's own difference v3m minus v1 cannot be computed, so the control shows nothing"}
        return {"reading": AN_ARTEFACT if holds else NOT_THIS_MACHINE, **out}
    return {"reading": NO_READING, **out, "sentence": FAITHFUL if q1 == "confirmed" and va == "no conclusion" else None}


def arm_g_sentence(own_g: dict | None) -> dict:
    """The one sentence section 5 fixes for arm G, the base model: if the 95% interval of its own v3m minus v1 has its
    lower end above zero under both units (with the unit minimum met), the failure and its repair are not specific
    to medical tuning; otherwise no claim about tuning is made, and what the base model does is reported as
    it stands.
    """
    c = (own_g or {}).get("contrasts", {}).get("F_minus_v1")
    d = c["interval_95"] if c else None
    above = bool(c is not None and own_g["items"]["units_ok"] and an.end_above(d, 0.0))
    return {"v3m_minus_v1_95": d, "lower_end_above_zero_95": above, "sentence": IN_THE_BASE_MODEL if above else NO_CLAIM_ABOUT_TUNING}


# ------------------------------------------------------------------------------------------------ lock and outputs


def plan_differences(stored: dict, now: dict, where: str = "") -> list[str]:
    """Every entry in which the plan computed now differs from extension/plan.json, key by key, down to each file of the
    code and of the frozen outputs.
    """
    out = []
    for k in sorted(set(stored) | set(now)):
        key, a, b = f"{where}{k}", stored.get(k), now.get(k)
        if k not in now or k not in stored:
            out.append(f"{key}: {'only in extension/plan.json' if k not in now else 'not in extension/plan.json'}")
        elif isinstance(a, dict) and isinstance(b, dict):
            out += plan_differences(a, b, f"{key}/")
        elif json.dumps(a, sort_keys=True) != json.dumps(b, sort_keys=True):
            plain = all(x is None or isinstance(x, str | int | float | bool) for x in (a, b))
            out.append(f"{key}: {a} in extension/plan.json, {b} now" if plain else f"{key}: differs")
    return out


def check_lock(split: str, amended: str) -> dict:
    """B, last bullet. Without --amended the analysis runs only under the registered plan: the frozen study is reported
    and docs/EXTENSION_PROTOCOL.md is frozen under the plan hash computed now. With --amended LABEL (a recorded fix,
    named in the ledger) the protocol has to be frozen and the plan hash may differ; the outputs are written beside
    the registered ones, and the record holds both hashes, extension/plan.json's own hash with whether it is the
    registered plan, and every entry of the plan computed now that differs from extension/plan.json.
    """
    plan = common.extension_plan()
    named = common.registered_extension_hash()
    out = {"extension_plan_sha256": plan["sha256"], "registered_extension_plan_sha256": named, "amended": amended or None}
    if not amended:
        common.require_extension_frozen(f"the extension's analysis ({split} split)", plan["sha256"])
        return out
    if not re.fullmatch(r"[A-Za-z0-9-]+", amended):
        raise SystemExit("--amended LABEL: letters, digits and hyphens only (the label becomes part of the output file names)")
    common.lock.require_reported("an amended analysis of the extension")
    if named is None:
        raise SystemExit("--amended: docs/EXTENSION_PROTOCOL.md is a draft; an amendment is a recorded fix of a registered analysis")
    if not PLAN_JSON.exists():
        return {**out, "plan_json": None, "differences_from_plan_json": ["extension/plan.json is missing"]}
    stored = json.loads(PLAN_JSON.read_text(encoding="utf-8"))
    body = stored.get("body", {})
    own = hashlib.sha256(json.dumps(body, sort_keys=True).encode()).hexdigest()  # as common.extension_plan hashes a body
    out["plan_json"] = {"sha256": stored.get("sha256"), "equals_the_registered_hash": stored.get("sha256") == named, "sha256_of_its_body": own,
                        "its_body_hashes_to_its_sha256": own == stored.get("sha256")}  # fmt: skip
    out["differences_from_plan_json"] = plan_differences(body, plan["body"])
    return out


def dumps(doc: dict) -> str:
    return json.dumps(doc, indent=1, default=lambda o: o.item() if isinstance(o, np.generic) else str(o)) + "\n"


def outcome_parts(doc: dict) -> dict:
    """The parts of an output that hold an outcome: each family's entry and each descriptive arm's in the pooled file, a
    model's outcome in its own.
    """
    parts = {f"{group}/{k}": v for group in ("families", "descriptive") for k, v in doc.get(group, {}).items()}
    if "outcome" in doc:
        parts["outcome"] = doc["outcome"]
    return parts


def changes(old, new, where: str) -> list[str]:
    """Where ``new`` would change an outcome that ``old`` holds, key by key. A part that says "open" may be filled in (a
    family's reading, say, once arm A and the control are closed); every other part has to stay as it was.
    """
    if is_open(old):
        return []
    if isinstance(old, dict) and isinstance(new, dict):
        one_sided = [f"{where}/{k}" for k in sorted(old.keys() ^ new.keys())]
        return one_sided + [x for k in sorted(old.keys() & new.keys()) for x in changes(old[k], new[k], f"{where}/{k}")]
    return [] if json.dumps(old, sort_keys=True) == json.dumps(new, sort_keys=True) else [where]


def overwrites(path: Path, text: str) -> list[str]:
    """What an earlier output of this name holds that ``text`` would change. An outcome, once written, is never
    replaced; a part that said "open" may be filled in, and the rows per stage may grow. The readable report follows
    the two JSON outputs it is written from. An earlier output that cannot be read stops the run: the outcomes it
    holds could not be checked.
    """
    if path.suffix != ".json" or not path.exists():
        return []
    try:
        old = json.loads(path.read_text(encoding="utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as e:
        raise SystemExit(f"{path.name} cannot be read ({e}), so the outcomes it holds cannot be checked; nothing is written") from None
    old, new = outcome_parts(old), outcome_parts(json.loads(text))
    return [f"{path.name}: {x}" for k, v in old.items() for x in changes(v, new.get(k), k)]


def write_whole(path: Path, text: str) -> None:
    """Writes ``text`` to a temporary file in the same folder and moves it into place with one os.replace: a run that
    dies while writing leaves the earlier file as it was, and no file half written.
    """
    fd, tmp = tempfile.mkstemp(dir=path.parent, prefix=f".{path.name}.", suffix=".tmp")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as fh:
            fh.write(text)
            fh.flush()
            os.fsync(fh.fileno())
        os.replace(tmp, path)
    except BaseException:
        Path(tmp).unlink(missing_ok=True)
        raise


def write(outputs: dict[Path, str]) -> None:
    clash = [x for p, t in outputs.items() for x in overwrites(p, t)]
    if clash:
        listed = "; ".join(clash[:12]) + (f"; and {len(clash) - 12} more" if len(clash) > 12 else "")
        raise SystemExit("an outcome already written would change, so nothing is written (an amendment, --amended LABEL, writes beside): " + listed)
    RESULTS.mkdir(parents=True, exist_ok=True)
    for p, t in outputs.items():
        if not p.exists() or p.read_text(encoding="utf-8") != t:
            write_whole(p, t)


# ------------------------------------------------------------------------------------------------ the report


def md(head: list[str], rows: list[list]) -> list[str]:
    cell = lambda c: str(c).replace("|", "\\|")  # noqa: E731
    return ["| " + " | ".join(head) + " |", "| " + " | ".join("---" for _ in head) + " |", *("| " + " | ".join(cell(c) for c in r) + " |" for r in rows), ""]


def show(v) -> str:
    if isinstance(v, float):
        return f"{v:.6g}"
    if isinstance(v, list | tuple):
        return "[" + ", ".join(show(x) for x in v) + "]"
    return str(v)


def flat(d: dict, prefix: str = "") -> list[list[str]]:
    rows = []
    for k, v in d.items():
        rows += flat(v, f"{prefix}{k} / ") if isinstance(v, dict) and v else [[f"{prefix}{k}", show(v)]]
    return rows


def cells(res: dict | None) -> list[str]:
    """An interval under the two units, in points."""
    return [fmt_ci(tuple(res[u])) if res else "-" for u in an.UNITS]


def yes(b) -> str:
    return "yes" if b else "no"


def word(b: bool | None) -> str:
    return "not computable" if b is None else yes(b)


def p5(x: float) -> str:
    return f"{x:.5f}" if np.isfinite(x) else "not a number"


def one_place(x: float) -> str:
    return f"{x:.1f}" if np.isfinite(x) else "not a number"


def rows_cell(p: dict, stage: str) -> str:
    """Rows of one stage: the planned ids present of those planned, and the rows whose id is not planned, if any."""
    if stage not in p["rows"]:
        return ""
    have, planned = p["rows"][stage]
    extra = p.get("unplanned_rows", {}).get(stage)
    return f"{have} of {planned}" + (f" (+{extra} not planned)" if extra else "")


def sequence_table(fam: dict) -> list[str]:
    return md(["step", "statement", "criterion met", "reached", "licensed", "status"],
              [[k, fam[k]["sentence"], yes(fam[k]["criterion_met"]), yes(fam[k]["reached"]), yes(fam[k]["licensed"]), fam[k]["status"]] for k in fam["sequence"]])  # fmt: skip


def pair_rows(name: str, v: dict) -> list[list]:
    if "not_computed" in v:
        return [[name, "-", "-", "-", f"not computed: {v['not_computed']}"]]
    return [[name, f, *cells(r["difference_95"]), f"{100 * r['same_decision']:.1f}%"] for f, r in v.items()]


def same_way_row(name: str, s: dict) -> list:
    by, e = s["v1_correct_by_position"], s["errors_where_the_reference_is_insufficient"]
    return [name, *(f"{100 * by[p][0] / by[p][1]:.1f} ({by[p][0]} of {by[p][1]})" if p in by else "-" for p in "ABCDE"),
            yes(s["the_same_way"]) if "the_same_way" in s else "reference", e["errors"], e["to_intervention"], e["to_comparator"]]  # fmt: skip


def report(doc: dict, summaries: dict[str, dict]) -> str:
    """The readable report: every number of the JSON outputs, laid out in tables, in the order of the protocol."""
    a, fams, desc, lv = doc["analysis"], doc["families"], doc["descriptive"], doc["analysis"]["levels"]
    L = [f"# The extension's analysis, {doc['split']} split", ""]
    if a["amended"]:
        pj = a["plan_json"]
        L += [f"**AMENDED ANALYSIS, NOT THE REGISTERED ONE ({a['amended']}).**", ""]
        L += ["extension/plan.json is missing.", ""] if pj is None else [
            f"extension/plan.json records plan `{pj['sha256']}` and its body hashes to `{pj['sha256_of_its_body']}`; the registered plan is "
            f"`{a['registered_extension_plan_sha256']}`. extension/plan.json is the registered plan: {yes(pj['equals_the_registered_hash'] and pj['its_body_hashes_to_its_sha256'])}.", ""]  # fmt: skip
        L += (["Entries of the plan computed now that differ from extension/plan.json:", ""] + md(["entry"], [[x] for x in a["differences_from_plan_json"]])
              if a["differences_from_plan_json"] else ["No entry of the plan computed now differs from extension/plan.json.", ""])  # fmt: skip
    half = lambda level: f"{100 * (1 - level) / 2:g}"  # noqa: E731
    L += [f"Analysis file sha256 `{a['analysis_sha256']}`; extension plan sha256 `{a['extension_plan_sha256']}`; the protocol names `{a['registered_extension_plan_sha256']}`.", "",
          f"Every test is one-sided at {half(lv['test_level'])}%: the lower end of a {100 * lv['test_level']:g}% percentile interval ({lv['test_resamples']:,} resamples), "
          f"under both units of inference; except the two tests of Q2, H2 and H3, which keep the frozen functions' level: one-sided {half(lv['q2_level'])}% each "
          f"(the end of a {100 * lv['q2_level']:g}% interval, {lv['q2_resamples']:,} resamples). Holm's procedure at {100 * lv['holm_alpha']:g}% over the m models of X1. "
          f"Q3's margin {100 * lv['margin']:g} points of BSRA. X1 needs at least {lv['min_models']} models in each of its sets. A model closes after {lv['max_sessions']} "
          f"held-out sessions whose outputs are in. A step that is not reached is reported with its numbers and marked \"not tested\". A description has a "
          f"{100 * lv['description_level']:g}% interval ({lv['description_resamples']:,} resamples) unless it says otherwise. Intervals in the tables are in points "
          "(estimate, lower and upper end); p is a share of resamples. The output of a frozen function laid out entry by entry keeps its own form: an interval "
          "there is [estimate, lower end, upper end] as a fraction.", ""]  # fmt: skip
    if doc["sessions_whose_outputs_are_not_in"]:
        L += [f"Held-out sessions logged whose outputs are not in yet: {', '.join(doc['sessions_whose_outputs_are_not_in'])}. Nothing about outcomes is computed until they are.", ""]
    L += ["## Rows per stage", ""]
    L += md(["model", "family", *STAGES, "gate", "sessions", "closed"],
            [[t, s["family"], *(rows_cell(p, x) for x in STAGES), p["gate"], p["sessions"], p["closed"] or "no"] for t, s in summaries.items() for p in [s["progress"]]])  # fmt: skip
    L += ["A stage is complete when every planned request has a row; a row whose id is not planned is counted apart and enters nothing. While a model's family "
          "is open on the held-out split, the gate column says only whether a verdict exists.", ""]  # fmt: skip

    fb = fams["B"]
    L += ["## Family B: other models", ""]
    if is_open(fb):
        L += [f"Open, waiting for {', '.join(fb['waiting'])}: nothing about its outcomes is computed.", ""]
    else:
        x1, x2 = fb["X1"], fb["X2"]
        L += [f"X1's set (every answer at the revised version present; the test): {', '.join(x1['models']) or 'none'}. The pre-results set (the same and gate PASS): "
              f"{', '.join(x1['pre_results_set']) or 'none'}. Holm's procedure over m = {x2['m']} models. X1 is confirmed, and X2 reached, only if X1 holds on both sets.", ""]  # fmt: skip
        L += sequence_table(fb)
        L += md(["quantity (97.5%)", "models", "by cluster", "by review"],
                [["X1: v3m minus v1, mean over models", len(x1["models"]), *cells(x1["difference"])],
                 ["X1 on the pre-results set", len(x1["pre_results_set"]), *cells(x1["difference_on_the_pre_results_set"])],
                 ["X3a: v3m minus v1r, mean over models", len(x1["models"]), *cells(fb["X3a"]["difference"])],
                 ["X3b: v3m minus v3mn, mean over models", len(x1["models"]), *cells(fb["X3b"]["difference"])]])  # fmt: skip
        L += [f"X1, criterion on the test set: {yes(x1['criterion_met_on_the_test_set'])}; on the pre-results set: {yes(x1['criterion_met_on_the_pre_results_set'])}.", ""]
        L += md(["X2: model", "p by cluster", "p by review", "p (the larger)", "Holm rejects", "sentence licensed"],
                [[t, p5(x2["p_by_unit"][t]["cluster"]), p5(x2["p_by_unit"][t]["review"]), p5(x2["p"][t]), yes(x2["holm_rejects"][t]), yes(t in x2["licensed_models"])]
                 for t in x1["models"]])  # fmt: skip
        if "fallback_wording" in fb["X3a"]:
            L += [f"X3a not confirmed: format v3m is {fb['X3a']['fallback_wording']} (the upper end of the same interval, under both units).", ""]
        d = fb["description"]
        rows = []
        if "pre_results_set" in d:
            rows += [[f"pre-results set: {k}", len(d["pre_results_set"]["models"]), *cells(d["pre_results_set"][k])] for k in ("X1", "X3a", "X3b")]
        if "X1_without_the_largest_cluster" in d:
            c = d["X1_without_the_largest_cluster"]
            rows.append([f"X1 without the largest cluster ({c['cluster']}; {c['items']} items left)", len(x1["models"]), *cells(c["difference"])])
            rows += [[f"X1 leaving out {t}", len(x1["models"]) - 1, *cells(r)] for t, r in d["X1_leaving_one_model_out"].items()]
            r = d["X1_without_the_two_models_trained_to_reason"]
            rows.append([f"X1 without the models trained to reason (left out: {', '.join(r['left_out']) or 'none'})", len(r["models"]), *cells(r["difference"])])
        if rows:
            L += ["Description beside the tests (no test, no licence):", ""] + md(["quantity (97.5%)", "models", "by cluster", "by review"], rows)
        verdicts: dict[str, list[str]] = {}
        for t, s in summaries.items():
            if s["family"] == "B":
                verdicts.setdefault("open: the model is not closed" if is_open(s["outcome"]) else s["outcome"]["pattern"]["verdict"], []).append(t)
        L += ["Pattern verdicts of the models of family B, with the count of each verdict (a description, no error rate):", ""]
        L += md(["pattern verdict", "count", "models"], [[v, len(ts), ", ".join(ts)] for v, ts in verdicts.items()])

    fa = fams["A"]
    L += ["## Family A: precision", ""]
    if is_open(fa):
        L += [f"Open, waiting for {', '.join(fa['waiting'])}: nothing about its outcomes is computed.", ""]
    else:
        L += sequence_table(fa)
        L += md(["quantity (97.5%)", "by cluster", "by review"], [["Q1: v3m minus v1 at full precision", *cells(fa["Q1"].get("difference"))]])
        for h in ("H2", "H3"):
            if h in fa["Q2"]:
                L += [f"Q2, {h} on the sweep of arm A (the frozen function's output; its own level, one-sided {half(lv['q2_level'])}%):", ""] + md(["entry", "value"], flat(fa["Q2"][h]))
        rows = [[k, c, *cells(r["difference"]), f"{r['units']['cluster']} and {r['units']['review']}", r["units_needed"], yes(r["inside"]), r.get("how") or r.get("not_tested")]
                for k in ("Q3_v1", "Q3_v3m") for c in ("A_minus_frozen", "A_minus_A0") if (r := fa[k].get(c))]  # fmt: skip
        if rows:
            L += md(["Q3 step", "comparison", "97.5% by cluster", "by review", "units (clusters and reviews)", "units needed", "inside the margin", "how decided"], rows)
        d = fa["description"]
        if "Q1_without_the_largest_cluster" in d:
            c = d["Q1_without_the_largest_cluster"]
            L += md(["description (97.5%)", "by cluster", "by review"], [[f"Q1 without the largest cluster ({c['cluster']}; {c['items']} items left)", *cells(c["difference"])]])
        a0 = next((s["outcome"] for s in summaries.values() if s["family"] == "A0"), {})
        if "sweep_h2_h3" not in a0:
            L += ["H2 and H3 on the control's sweep (description): not computed; the control is not closed, its gate did not pass, or its sweep is not complete.", ""]
        for h in ("H2", "H3") if "sweep_h2_h3" in a0 else ():
            L += [f"{h} on the sweep of the control A0 (description beside Q2, from the control's summary):", ""] + md(["entry", "value"], flat(a0["sweep_h2_h3"][h]))
        r = fa["reading"]
        if is_open(r):
            L += [f"What the outcomes mean (section 5): open until arm A and the control A0 are closed; waiting for {', '.join(r['waiting'])}.", ""]
        else:
            i = r["inputs"]
            L += [f"What the outcomes mean (section 5, fixed before the results): **{r['reading']}**." + (f" Why: {r['why']}." if "why" in r else ""), ""]
            if r["sentence"]:
                L += [f"Q1 confirmed and arm A's verdict \"no conclusion\": {r['sentence']}.", ""]
            d0 = cells(i["A0_v3m_minus_v1_97.5"])
            L += md(["input of the reading", "value"],
                    [["Q1", i["Q1"]], ["pattern verdict of arm A (after the read-out check)", i["A_verdict"]], ["pattern verdict of the control A0", i["A0_verdict"]],
                     ["A0's own v3m minus v1, 97.5% by cluster", d0[0]], ["by review", d0[1]], ["A0: lower end above zero under both units", word(i["A0_lower_end_above_zero_97.5"])],
                     ["A0's conditions hold (its verdict is not \"applies the rule\", and that lower end above zero)", word(i["A0_conditions_hold"])]])  # fmt: skip

    L += ["## Two runs of the same items (description, no test)", ""]
    rows = []
    if not is_open(fa):
        rows += [r for k, v in fa["description"]["pairs"].items() for r in pair_rows(k, v)]
    for arm, beside in ARMS:
        if is_open(desc[arm]):
            L += [f"Arm {arm}: open, waiting for {', '.join(desc[arm]['waiting'])}.", ""]
        else:
            rows += pair_rows(f"{arm}_minus_{beside}", desc[arm][f"{arm}_minus_{beside}"])
    L += md(["pair (a minus b)", "format", "95% by cluster", "by review", "same decision"], rows) if rows else []
    g = desc["G"]
    if not is_open(g):
        c0 = cells(g["v3m_minus_v1_95"])
        L += [f"Arm G, the base model (section 5, fixed before the results): its own v3m minus v1, 95% interval {c0[0]} by cluster and {c0[1]} by review; lower end above "
              f"zero under both units: {yes(g['lower_end_above_zero_95'])}. The sentence: \"{g['sentence']}\".", ""]  # fmt: skip

    L += ["## Fails in the same way (A9; a description without a test)", ""]
    ref = doc["same_way_reference"]
    rule = next((s["outcome"]["same_way"]["rule"] for s in summaries.values() if "same_way" in s["outcome"]), None)
    if rule:
        L += [f"The same way: below 50% at {', '.join(rule['below_0.5_at'])} and at or above 90% at {', '.join(rule['at_or_above_0.9_at'])}, as the frozen study's default format.", ""]
    L += md(["model", "v1 at A", "B", "C", "D", "E", "the same way", "v1 errors where the reference is insufficient", "to intervention", "to comparator"],
            [same_way_row("frozen study (its stored rows)", ref), *(same_way_row(t, s["outcome"]["same_way"]) for t, s in summaries.items() if "same_way" in s["outcome"])])  # fmt: skip

    L += ["## Each model", ""]
    for t, s in summaries.items():
        o = s["outcome"]
        L += [f"### {s['name']} ({t}, family {s['family']})", ""]
        if is_open(o):
            L += [f"Open, waiting for {', '.join(o['waiting'])}.", ""]
            continue
        L += [f"Answers at the revised version: {o['status']}. Gate: {o['gate']}. Pattern verdict: {o['pattern']['verdict']}.", ""]
        if o.get("unplanned_rows"):
            L += ["Rows whose id is not planned, counted and left out: " + ", ".join(f"{k} {n}" for k, n in o["unplanned_rows"].items()) + ".", ""]
        if "formats" in o:
            it = o["items"]
            L += [f"{it['n']} items, {it['affected']} affected; {it['units']['cluster']} clusters and {it['units']['review']} reviews; unit minimum met: {yes(it['units_ok'])}.", ""]
            L += md(["format", "correct", "BSRA by cluster", "BSRA by review", "revision by cluster", "by review", "preservation by cluster", "by review",
                     "code on the model's numbers: correct", "its BSRA by cluster", "by review", "tokens per correct decision", "invalid", "cut at the token limit"],
                    [[FORMAT_NAME[n], f["correct"], *cells(f["bsra"]), *cells(f["revision"]), *cells(f["preservation"]), f["code_on_model_numbers"]["correct"],
                      *cells(f["code_on_model_numbers"]["bsra"]), one_place(f["tokens_per_correct_decision"]), o["invalid"][FORMAT_NAME[n]], o["cut_at_token_limit"][FORMAT_NAME[n]]]
                     for n, f in o["formats"].items()])  # fmt: skip
            L += md(["contrast", "97.5% by cluster", "by review", "95% by cluster", "by review", "p by cluster", "p by review", "description, not a test: lower end above zero at 97.5%", "at 95%"],
                    [[k, *cells(c["interval_97.5"]), *cells(c["interval_95"]), p5(c["p_one_sided"]["cluster"]), p5(c["p_one_sided"]["review"]),
                      *((yes(o["description_not_a_test"][k]["lower_end_above_zero_97.5"]), yes(o["description_not_a_test"][k]["lower_end_above_zero_95"]))
                        if k in o["description_not_a_test"] else ("the registered test Q1 (family A)", "-"))] for k, c in o["contrasts"].items()])  # fmt: skip
            if "earlier_version" in o:
                L += md(["earlier version", "answers", "valid", "correct"], [[f, e["answers"], e["valid"], e["correct"]] for f, e in o["earlier_version"].items()])
        if "free_form" in o:
            L += ["Free-form explanation on the subsample (exploratory, no test):", ""] + md(["entry", "value"], flat(o["free_form"]))
        if o["readout"]:
            L += md(["probe stage", "rows", "at or above 0.90", "share", "smallest mass", "meets the gate's criterion"],
                    [[k, r["rows"], r["at_or_above_0.90"], show(r["share"]), show(r["smallest"]), yes(r["meets_the_gate_criterion"])] for k, r in o["readout"].items()])  # fmt: skip
        for key, label in (("pattern", "Pattern verdict and its facts"), ("probes_v1_by_position", "Default-format probes by step and position (correct, n)"),
                           ("controlled_v1", "Second controlled set, the benchmark's wording")):  # fmt: skip
            if key in o and len(o[key]) > 1:
                L += [f"{label}:", ""] + md(["entry", "value"], flat(o[key]))
        if "same_way" in o:
            L += ["The default format's decisions by reference decision (reference / decision: answers):", ""] + md(["entry", "value"], flat(o["same_way"]["v1_decisions_by_reference"]))
        if "keys_equal_to_the_frozen_rows" in o:
            L += md(["stage", "rows", "of them not planned", "with a frozen row of the same id", "key equal to the frozen row's"],
                    [[k, r["rows"], r["unplanned_rows"], r["with_a_frozen_row"], r["key_equal"]] for k, r in o["keys_equal_to_the_frozen_rows"].items()])  # fmt: skip
    return "\n".join(L) + "\n"


def status_table(reg: dict, prog: dict, late: list[str]) -> str:
    """--status: for every model its rows per stage, whether a gate verdict exists (never the verdict), the sessions
    that count for it and whether it is closed; then the logged held-out sessions whose outputs are not in yet.
    Nothing about outcomes.
    """
    L = md(["model", "family", *STAGES, "gate", "sessions", "closed"],
           [[m["tag"], m["family"], *(rows_cell(p, x) for x in STAGES), gate_shown(p), p["sessions"], p["closed"] or "no"] for m in reg["models"] for p in [prog[m["tag"]]]])  # fmt: skip
    if late:
        L += [f"Held-out sessions logged whose outputs are not in yet: {', '.join(late)}.", ""]
    return "\n".join(L)


# ------------------------------------------------------------------------------------------------ main


def main(argv: list[str] | None = None) -> dict:
    ap = argparse.ArgumentParser(description="The extension's analysis (docs/EXTENSION_PROTOCOL.md). No model is called.")
    ap.add_argument("--split", choices=("dev", "heldout"), required=True)
    ap.add_argument("--status", action="store_true", help="rows per stage of every model, and nothing about outcomes")
    ap.add_argument("--amended", default="", metavar="LABEL", help="a recorded fix of the registered analysis (named in the ledger): writes beside its outputs, never over them")
    args = ap.parse_args(argv)
    if args.status and args.split == "dev" and common.registered_extension_hash() is None:
        raise SystemExit("--status on the dev split: docs/EXTENSION_PROTOCOL.md is a draft; before the freeze the rehearsal's rows are read by extension/dev_facts.py only")
    stamp = None if args.status else check_lock(args.split, args.amended)  # before any row is read
    reg = common.registry()
    plans = {fam: planned_ids(args.split, fam) for fam in reg["stages"]}
    log, closed = session_log(), closed_models()
    late = outputs_not_in(log) if args.split == "heldout" else []
    prog = {m["tag"]: progress(m, args.split, plans[m["family"]], log, closed) for m in reg["models"]}
    if args.status:
        print(status_table(reg, prog, late))
        return {}
    wait = waiting(reg, prog, args.split, late)
    topics = an.topic_table()
    giant = topics[topics.split == args.split].cluster.value_counts().idxmax()  # as the frozen main finds the largest cluster
    wf = an.item_table(an.read(frozen_path(args.split, "gen")), common.FMT, cf.CONTROL_FMT, topics)
    reference = same_way(wf)
    summaries: dict[str, dict] = {}
    own: dict[str, dict] = {}  # each model's own results, also while its own summary still says "open"
    ws: dict[str, pd.DataFrame] = {}
    for m in reg["models"]:
        tag, fam = m["tag"], "A" if m["family"] in ("A", "A0") else m["family"]
        if wait[fam]:
            outcome = {"status": "open", "waiting": wait[fam]}
        else:
            outcome, w = model_summary(m, args.split, topics, plans[m["family"]], reference)
            own[tag] = outcome
            if w is not None:
                ws[tag] = w
            if args.split == "heldout" and prog[tag]["closed"] is None:  # its own outcome is written once, when it is closed
                outcome = {"status": "open", "waiting": [tag]}
            elif m["family"] in ("A0", "A0R"):
                outcome["keys_equal_to_the_frozen_rows"] = keys_against_frozen(tag, args.split, plans[m["family"]])
        shown = prog[tag] if not wait[fam] else {**prog[tag], "gate": gate_shown(prog[tag])}  # while its family is open, not even the gate's verdict
        summaries[tag] = {"tag": tag, "name": m["name"], "family": m["family"], "split": args.split, "progress": shown, "outcome": outcome}

    one = {f: next((m["tag"] for m in reg["models"] if m["family"] == f), None) for f in ("A", "A0", *(arm for arm, _ in ARMS))}
    fams: dict = {}
    if wait["B"]:
        fams["B"] = {"status": "open", "waiting": wait["B"]}
    else:
        test_set = [m["tag"] for m in reg["models"] if m["family"] == "B" and m["tag"] in ws]
        fams["B"] = family_b(ws, test_set, [t for t in test_set if prog[t]["gate"] == "PASS"], giant)
    if wait["A"]:
        fams["A"] = {"status": "open", "waiting": wait["A"]}
    else:
        a, a0 = one["A"], one["A0"]
        keys = keys_against_frozen(a0, args.split, {"gen": plans["A0"]["gen"]})["gen"] if a0 in ws else None  # Q3 needs every answer of A0 asked as frozen
        frozen_requests = bool(keys and keys["key_equal"] == keys["rows"])
        fams["A"] = family_a(ws.get(a), ws.get(a0), wf, frozen_requests, sweep_for(a, args.split, prog, topics, plans["A"].get("sweep", set())), giant)
        # what the outcomes mean needs the pattern verdicts of arm A and of the control as they finally stand: both closed
        need = [t for t in (a, a0) if prog[t]["closed"] is None] if args.split == "heldout" else []
        fams["A"]["reading"] = {"status": "open", "waiting": need} if need else family_a_reading(fams["A"]["Q1"]["status"], own.get(a, {}), own.get(a0, {}))
    descriptive: dict = {}
    for arm, beside in ARMS:
        if wait[arm]:
            descriptive[arm] = {"status": "open", "waiting": wait[arm]}
        else:
            descriptive[arm] = {f"{arm}_minus_{beside}": describe_pair(ws.get(one[arm]), ws.get(one[beside]))}
            if arm == "G":
                descriptive[arm].update(arm_g_sentence(own.get(one[arm])))

    stamp["analysis_sha256"] = hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
    stamp["levels"] = {"test_level": TEST["level"], "test_resamples": TEST["n_boot"], "q2_level": an.KEY["level"], "q2_resamples": an.KEY["n_boot"], "holm_alpha": ALPHA,
                       "margin": MARGIN, "min_models": MIN_MODELS, "max_sessions": MAX_SESSIONS, "description_level": 0.95, "description_resamples": N_BOOT}  # fmt: skip
    doc = {"split": args.split, "analysis": stamp, "sessions_whose_outputs_are_not_in": late, "progress": {t: s["progress"] for t, s in summaries.items()},
           "families": fams, "descriptive": descriptive, "same_way_reference": reference}  # fmt: skip
    suffix = f"_amended-{args.amended}" if args.amended else ""
    outputs = {RESULTS / f"summary_{args.split}_{t}{suffix}.json": dumps(s) for t, s in summaries.items()}
    outputs[RESULTS / f"pooled_{args.split}{suffix}.json"] = dumps(doc)
    text = report(json.loads(dumps(doc)), {t: json.loads(dumps(s)) for t, s in summaries.items()})
    outputs[RESULTS / f"report_{args.split}{suffix}.md"] = text
    write(outputs)
    print(text)
    return doc


if __name__ == "__main__":
    main()
