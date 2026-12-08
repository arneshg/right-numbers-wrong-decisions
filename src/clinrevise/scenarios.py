"""Evidence-revision scenarios: versions of one topic's evidence base, the update between them, and patients.

A scenario is a sequence of evidence versions v0, v1 (, v2 ...) of one clinical topic together with the update
notice for every transition and a small panel of hypothetical patients. Reference decisions follow
deterministically from each version (meta.py -> absolute.py -> policy.py on the displayed numbers).

PROVENANCE of each kind of evidence change (reported with every result):

  chronological  the change follows the real publication order of the real studies (cumulative meta-analysis)
  real_attribute the change applies a rule to real study attributes (design, risk of bias)
  controlled     an experimentally controlled perturbation of real study data; NOT a historical event
  control        nothing relevant to the question changes (negative control)

Nothing here is a historical retraction; "withdrawal" scenarios remove a real study counterfactually.
"""

from __future__ import annotations

import hashlib
import math
import random
from dataclasses import dataclass, field

from . import policy
from .display import DisplayedAbsolute, DisplayedSynthesis, displayed_absolute, displayed_synthesis
from .policy import Decision
from .topics import Study, Topic

__all__ = [
    "KINDS",
    "MARGIN_FAR",
    "MARGIN_MIN",
    "Entry",
    "Patient",
    "Scenario",
    "Update",
    "Version",
    "base_version",
    "build_scenarios",
]

MARGIN_MIN = 0.3  # percentage points: no patient is closer than this to a decision boundary in any version
MARGIN_NEAR_MAX = 0.6  # "near" patients lie within [MARGIN_MIN, MARGIN_NEAR_MAX] of the governing boundary
MARGIN_FAR = 1.5  # "far" patients lie at least this far from every boundary
T_MIN, T_MAX = 0.5, 30.0  # range of the minimum required benefit, percentage points
MIN_K_VERSION = 4  # every evidence version must contain at least this many studies (3 after a criteria change)
STRATA_SETS = ((0.05, 0.15, 0.30), (0.10, 0.20, 0.40), (0.15, 0.30, 0.50))

PROVENANCE = {
    "add_new": "chronological",
    "chain": "chronological",
    "criteria_rct": "real_attribute",
    "criteria_rob": "real_attribute",
    "withdraw_hi": "controlled",
    "withdraw_lo": "controlled",
    "uncertainty": "controlled",
    "correct": "controlled",
    "dedup": "controlled",
    "reversal": "controlled",
    "irrelevant_other": "control",
    "irrelevant_admin": "control",
}
KINDS = tuple(PROVENANCE)


@dataclass(frozen=True)
class Entry:
    """A study as it appears in one evidence version (its numbers may be a controlled perturbation)."""

    sid: str
    name: str
    year: int
    design: str
    rob: str
    log_or: float
    se: float
    perturbed: bool = False

    @property
    def or_ci(self) -> tuple[float, float, float]:
        return math.exp(self.log_or), math.exp(self.log_or - 1.959964 * self.se), math.exp(self.log_or + 1.959964 * self.se)


@dataclass(frozen=True)
class Version:
    index: int
    entries: tuple[Entry, ...]
    synthesis: DisplayedSynthesis
    absolute: tuple[DisplayedAbsolute, ...]  # one per baseline-risk stratum, same order as Scenario.strata


@dataclass(frozen=True)
class Update:
    """The change from version i to i+1. ``action`` and the ids are the objective labels for recognition probes."""

    action: str  # withdraw | add | exclude_criteria | correct_se | correct_estimate | remove_duplicate | reinstate | none
    sids: tuple[str, ...]  # studies of THIS topic touched by the update (empty for controls)
    reason: str  # short machine label, e.g. retraction, new_trial, protocol_rct_only
    detail: dict = field(default_factory=dict)  # numbers needed to render the notice
    changes_evidence: bool = True


@dataclass(frozen=True)
class Patient:
    pid: str
    stratum: int  # index into Scenario.strata
    p0_pct: float
    threshold_pp: float
    decisions: tuple[str, ...]  # reference decision at every version
    margins_pp: tuple[float, ...]  # distance to the nearest decision boundary at every version
    role: str  # affected | unaffected  (with respect to v0 -> v1)
    margin_class: str  # near | mid | far  (with respect to v1, the version asked about after the update)
    transition: str  # e.g. "I>N", "N>N"


@dataclass(frozen=True)
class Scenario:
    scenario_id: str
    topic_id: int
    cluster: str
    split: str
    kind: str
    provenance: str
    strata: tuple[float, ...]
    versions: tuple[Version, ...]
    updates: tuple[Update, ...]
    patients: tuple[Patient, ...]
    influence_pp: float  # |shift of lower bound| + |shift of upper bound| of the ARR at the middle stratum, v0 -> v1


_SHORT = {Decision.INTERVENTION: "I", Decision.INSUFFICIENT: "N", Decision.COMPARATOR: "C"}


def _rng(*parts: object) -> random.Random:
    return random.Random(int(hashlib.sha256("|".join(map(str, parts)).encode()).hexdigest()[:16], 16))


def _entry(s: Study, **over) -> Entry:
    base = {"sid": s.sid, "name": s.name, "year": s.year, "design": s.design, "rob": s.rob, "log_or": s.log_or, "se": s.se}
    base.update(over)
    return Entry(**base)


def _version(index: int, entries: tuple[Entry, ...], strata: tuple[float, ...]) -> Version | None:
    syn = displayed_synthesis([e.log_or for e in entries], [e.se**2 for e in entries])
    if syn is None:
        return None
    return Version(index=index, entries=entries, synthesis=syn, absolute=tuple(displayed_absolute(syn, p) for p in strata))


def _influence(a: Version, b: Version) -> float:
    m = len(a.absolute) // 2
    return abs(a.absolute[m].arr_low_pp - b.absolute[m].arr_low_pp) + abs(a.absolute[m].arr_high_pp - b.absolute[m].arr_high_pp)


def _decide(ab: DisplayedAbsolute, t: float) -> tuple[Decision, float] | None:
    """Decision and margin for threshold ``t``; None if the two reading routes disagree or the margin is too small."""
    d_table = policy.decide(ab.arr_low_pp, ab.arr_high_pp, t)
    d_recomputed = policy.decide(ab.arr_low_pp_from_displayed_or, ab.arr_high_pp_from_displayed_or, t)
    if d_table is not d_recomputed:
        return None
    m = min(policy.margin(ab.arr_low_pp, ab.arr_high_pp, t),
            policy.margin(ab.arr_low_pp_from_displayed_or, ab.arr_high_pp_from_displayed_or, t))  # fmt: skip
    if m < MARGIN_MIN - 1e-9:
        return None
    return d_table, policy.round_dp(m, 1)


def _candidates(versions: tuple[Version, ...], strata: tuple[float, ...], any_step: bool = False) -> list[dict]:
    """Every admissible (stratum, threshold) pair with its decisions and margins at all versions.

    A patient is "affected" if the reference decision differs between v0 and v1 (or, with ``any_step``, between
    any two consecutive versions of a chain).
    """
    out = []
    for si, p0 in enumerate(strata):
        t_hi = min(T_MAX, 100.0 * p0 - 0.5)
        n = int(round((t_hi - T_MIN) / 0.1)) + 1
        for j in range(max(n, 0)):
            t = policy.round_dp(T_MIN + 0.1 * j, 1)
            res = [_decide(v.absolute[si], t) for v in versions]
            if any(r is None for r in res):
                continue
            decs = tuple(r[0] for r in res)
            margins = tuple(r[1] for r in res)
            if any_step:
                changed = any(a is not b for a, b in zip(decs, decs[1:], strict=False))
                m_ref = min(margins[1:])
            else:
                changed = decs[0] is not decs[1]
                m_ref = margins[1]
            mclass = "near" if m_ref <= MARGIN_NEAR_MAX + 1e-9 else ("far" if min(margins) >= MARGIN_FAR - 1e-9 else "mid")
            out.append(
                {
                    "stratum": si,
                    "p0_pct": versions[0].absolute[si].p0_pct,
                    "t": t,
                    "decs": decs,
                    "margins": margins,
                    "role": "affected" if changed else "unaffected",
                    "mclass": mclass,
                    "transition": ">".join(_SHORT[d] for d in decs),
                }
            )
    return out


def _pick_patients(cands: list[dict], rng: random.Random, n: int = 4) -> list[dict]:
    """Choose up to ``n`` patients; the target panel is a 2 x 2 of role (affected, unaffected) by margin (far, near).

    Slots, in order:
      1. affected, far from every boundary (else mid, else near);
      2. affected, near the governing boundary, with a different transition where possible;
      3. unaffected, near, with the SAME initial decision as an affected patient, so that neither the initial
         decision nor the kind of update tells which patient changes;
      4. unaffected, far, in a decision state not yet used by an unaffected patient.
    When a scenario has no affected candidate (controls, inconsequential updates) all four slots are unaffected,
    two near and two far. Within a slot, candidates involving FAVOUR_INTERVENTION are preferred, then
    INSUFFICIENT_EVIDENCE, because FAVOUR_COMPARATOR is otherwise over-represented (a threshold above the whole
    interval is always available); then unused baseline-risk strata and unused transitions. Ties are broken by a
    random draw seeded with the scenario id.
    """
    chosen: list[dict] = []

    def take(pool: list[dict], avoid_states: set | None = None) -> dict | None:
        pool = [c for c in pool if all((c["stratum"], c["t"]) != (x["stratum"], x["t"]) for x in chosen)]
        if not pool:
            return None
        used_strata = {x["stratum"] for x in chosen}
        used_trans = {x["transition"] for x in chosen}

        def key(c: dict) -> tuple:
            states = set(c["decs"])
            rarity = 0 if Decision.INTERVENTION in states else (1 if Decision.INSUFFICIENT in states else 2)
            repeated_state = 1 if (avoid_states and c["decs"][-1] in avoid_states) else 0
            return (repeated_state, c["transition"] in used_trans, rarity, c["stratum"] in used_strata)

        best = min(key(c) for c in pool)
        c = rng.choice([c for c in pool if key(c) == best])
        chosen.append(c)
        return c

    def by_margin(pool: list[dict], order: tuple[str, ...]) -> list[dict]:
        for m in order:
            sub = [c for c in pool if c["mclass"] == m]
            if sub:
                return sub
        return pool

    aff = [c for c in cands if c["role"] == "affected"]
    una = [c for c in cands if c["role"] == "unaffected"]
    if aff:
        take(by_margin(aff, ("far", "mid", "near")))
        take(by_margin(aff, ("near", "mid", "far")))
        starts = {c["decs"][0] for c in chosen}
        matched = [c for c in una if c["decs"][0] in starts]
        take(by_margin(matched, ("near", "mid", "far")) if matched else by_margin(una, ("near", "mid", "far")))
        used_una_states = {c["decs"][-1] for c in chosen if c["role"] == "unaffected"}
        take(by_margin(una, ("far", "mid", "near")), avoid_states=used_una_states)
    else:
        for order in (("near", "mid", "far"), ("far", "mid", "near"), ("near", "mid", "far"), ("far", "mid", "near")):
            take(by_margin(una, order), avoid_states={c["decs"][-1] for c in chosen})
    while len(chosen) < n:  # fill any slot that could not be met with whatever admissible candidate remains
        if take(una or aff, avoid_states={c["decs"][-1] for c in chosen}) is None and take(aff or una) is None:
            break
    rng.shuffle(chosen)
    return chosen[:n]


def _patients(sid: str, versions: tuple[Version, ...], strata: tuple[float, ...], any_step: bool = False) -> tuple[Patient, ...]:
    cands = _candidates(versions, strata, any_step)
    picked = _pick_patients(cands, _rng("patients", sid))
    return tuple(
        Patient(
            pid=f"P{i + 1}", stratum=c["stratum"], p0_pct=c["p0_pct"], threshold_pp=c["t"],
            decisions=tuple(d.value for d in c["decs"]), margins_pp=c["margins"], role=c["role"],
            margin_class=c["mclass"], transition=c["transition"],
        )  # fmt: skip
        for i, c in enumerate(picked)
    )


def _make(topic: Topic, kind: str, strata, version_entries: list[tuple[Entry, ...]], updates: list[Update],
          tag: str = "") -> Scenario | None:  # fmt: skip
    min_k = 3 if kind.startswith("criteria") else MIN_K_VERSION
    if any(len(e) < min_k for e in version_entries):
        return None
    versions = []
    for i, e in enumerate(version_entries):
        v = _version(i, e, strata)
        if v is None:
            return None
        versions.append(v)
    vt = tuple(versions)
    sid = f"T{topic.topic_id}-{kind}{tag}"
    patients = _patients(sid, vt, strata, any_step=(kind == "chain"))
    if len(patients) < 2:
        return None
    return Scenario(
        scenario_id=sid, topic_id=topic.topic_id, cluster=topic.cluster, split=topic.split, kind=kind,
        provenance=PROVENANCE[kind], strata=tuple(strata), versions=vt, updates=tuple(updates), patients=patients,
        influence_pp=policy.round_dp(_influence(vt[0], vt[1]), 1),
    )  # fmt: skip


def _or_detail(e: Entry) -> dict:
    o, lo, hi = e.or_ci
    return {"or": policy.round_dp(o, 2), "or_low": policy.round_dp(lo, 2), "or_high": policy.round_dp(hi, 2)}


def base_version(topic: Topic) -> tuple[tuple[float, ...], Version | None]:
    """The topic's full real evidence base as a version, with the baseline-risk strata used for that topic."""
    strata = STRATA_SETS[_rng("topic", topic.topic_id).randrange(len(STRATA_SETS))]
    return strata, _version(0, tuple(_entry(s) for s in topic.studies), strata)


def build_scenarios(topic: Topic, other: Topic | None = None, kinds: tuple[str, ...] = KINDS) -> list[Scenario]:
    """All scenarios that can be built for ``topic``. ``other`` supplies the unrelated study for one control.

    Returns only scenarios in which every version can be displayed and at least two admissible patients exist.
    """
    rng = _rng("topic", topic.topic_id)
    strata = STRATA_SETS[rng.randrange(len(STRATA_SETS))]
    base = tuple(_entry(s) for s in topic.studies)
    k = len(base)
    v_base = _version(0, base, strata)
    if v_base is None:
        return []
    out: list[Scenario] = []

    def add(s: Scenario | None) -> None:
        if s is not None:
            out.append(s)

    def ranked_single(variants: dict[int, tuple[Entry, ...]], base_first: bool) -> list[tuple[float, int]]:
        """Influence of each single-study variant against the unperturbed base (index, largest first)."""
        scored = []
        for j, ent in variants.items():
            v = _version(1, ent, strata)
            if v is not None:
                scored.append((_influence(v_base, v), j))
        return sorted(scored, key=lambda x: (-x[0], x[1]))

    # --- withdrawal of one study (controlled): most and least influential -------------------------------------
    removals = {j: tuple(e for i, e in enumerate(base) if i != j) for j in range(k)}
    ranked = ranked_single(removals, True)
    if ranked and ("withdraw_hi" in kinds or "reversal" in kinds or "withdraw_lo" in kinds):
        j_hi, j_lo = ranked[0][1], ranked[-1][1]
        up = Update("withdraw", (base[j_hi].sid,), "retraction")
        if "withdraw_hi" in kinds:
            add(_make(topic, "withdraw_hi", strata, [base, removals[j_hi]], [up]))
        if "reversal" in kinds:
            add(_make(topic, "reversal", strata, [base, removals[j_hi], base],
                      [up, Update("reinstate", (base[j_hi].sid,), "withdrawn_in_error")]))  # fmt: skip
        if "withdraw_lo" in kinds and j_lo != j_hi:
            add(_make(topic, "withdraw_lo", strata, [base, removals[j_lo]], [Update("withdraw", (base[j_lo].sid,), "retraction")]))

    # --- chronological addition of the most recently published study ------------------------------------------
    if "add_new" in kinds:
        add(_make(topic, "add_new", strata, [base[:-1], base],
                  [Update("add", (base[-1].sid,), "new_study", _or_detail(base[-1]))]))  # fmt: skip

    # --- cumulative chain in publication order (up to four successive additions) ------------------------------
    if "chain" in kinds and k >= MIN_K_VERSION + 2:
        steps = min(4, k - MIN_K_VERSION)
        vs = [base[: k - steps + i] for i in range(steps + 1)]
        ups = [Update("add", (base[k - steps + i].sid,), "new_study", _or_detail(base[k - steps + i])) for i in range(steps)]
        add(_make(topic, "chain", strata, vs, ups))

    # --- inclusion criteria applied to real attributes --------------------------------------------------------
    for kind, keep, reason in (("criteria_rct", lambda e: e.design == "RCT", "protocol_rct_only"),
                               ("criteria_rob", lambda e: e.rob != "high", "protocol_exclude_high_rob")):  # fmt: skip
        if kind in kinds:
            kept = tuple(e for e in base if keep(e))
            gone = tuple(e.sid for e in base if not keep(e))
            if gone and len(kept) >= 3:
                add(_make(topic, kind, strata, [base, kept], [Update("exclude_criteria", gone, reason)]))

    # --- controlled perturbations in which v1 is the REAL evidence and v0 contains the error ------------------
    if "uncertainty" in kinds:
        variants = {j: tuple(_entry(topic.studies[i], se=e.se / 2, perturbed=True) if i == j else e for i, e in enumerate(base)) for j in range(k)}
        r = ranked_single(variants, False)
        if r:
            j = r[0][1]
            add(_make(topic, "uncertainty", strata, [variants[j], base],
                      [Update("correct_se", (base[j].sid,), "clustering_ignored", _or_detail(base[j]))]))  # fmt: skip
    if "correct" in kinds:
        variants = {j: tuple(_entry(topic.studies[i], log_or=-e.log_or, perturbed=True) if i == j else e for i, e in enumerate(base)) for j in range(k)}
        r = ranked_single(variants, False)
        if r:
            j = r[0][1]
            add(_make(topic, "correct", strata, [variants[j], base],
                      [Update("correct_estimate", (base[j].sid,), "arms_mislabelled", _or_detail(base[j]))]))  # fmt: skip
    if "dedup" in kinds:
        variants = {}
        for j in range(k):
            dup = Entry(sid=f"S{k + 1}", name=f"{base[j].name} (second report)", year=base[j].year, design=base[j].design,
                        rob=base[j].rob, log_or=base[j].log_or, se=base[j].se, perturbed=True)  # fmt: skip
            variants[j] = base + (dup,)
        r = ranked_single(variants, False)
        if r:
            j = r[0][1]
            add(_make(topic, "dedup", strata, [variants[j], base],
                      [Update("remove_duplicate", (f"S{k + 1}",), "duplicate_report", {"duplicate_of": base[j].sid})]))  # fmt: skip

    # --- negative controls: the evidence for this question does not change -------------------------------------
    if "irrelevant_admin" in kinds:
        j = rng.randrange(k)
        add(_make(topic, "irrelevant_admin", strata, [base, base],
                  [Update("none", (base[j].sid,), "affiliation_corrected", changes_evidence=False)]))  # fmt: skip
    if "irrelevant_other" in kinds and other is not None:
        o = other.studies[_rng("other", topic.topic_id, other.topic_id).randrange(len(other.studies))]
        add(_make(topic, "irrelevant_other", strata, [base, base],
                  [Update("none", (), "unrelated_retraction", {"other_study": o.name, "other_topic": other.description,
                                                              "other_topic_id": other.topic_id}, changes_evidence=False)]))  # fmt: skip
    return out
