"""Builders of call lists for the standard conditions. Call ids are stable, so runs resume and results join.

Condition names used in result files:

    fresh          full recomputation from the current evidence version, no history
    seq_own        sequential revision; the earlier turn holds the model's OWN earlier response, verbatim
    seq_read       sequential; the earlier evidence was shown but no decision was made (acknowledgement only)
    seq_ref        sequential; the earlier turn holds the CORRECT response for the earlier version
"""

from __future__ import annotations

from collections.abc import Callable, Iterable

from . import conditions, render
from .runner import Call
from .scenarios import KINDS, Patient, Scenario, build_scenarios
from .topics import Topic

__all__ = ["all_scenarios", "calls_fresh", "calls_sequential", "item_meta", "stratified_sample", "stratum_of"]


def all_scenarios(topics: list[Topic], split: str | None = None, kinds: Iterable[str] | None = None) -> list[tuple[Topic, Scenario]]:
    """(topic, scenario) pairs. The unrelated study of a control comes from the next topic of another cluster in the
    same split.
    """
    wanted = tuple(kinds) if kinds is not None else KINDS
    out = []
    for i, t in enumerate(topics):
        if split is not None and t.split != split:
            continue
        other = next(o for o in topics[i + 1 :] + topics[:i] if o.cluster != t.cluster and o.split == t.split)
        out += [(t, s) for s in build_scenarios(t, other, wanted)]
    return out


def item_meta(sc: Scenario, p: Patient, v: int, **extra) -> dict:
    """Everything needed to analyse one call without rebuilding the benchmark."""
    order = conditions.rule_order_for(sc)
    return {
        "scenario_id": sc.scenario_id, "topic_id": sc.topic_id, "cluster": sc.cluster, "split": sc.split,
        "kind": sc.kind, "provenance": sc.provenance, "pid": p.pid, "v": v, "stratum": p.stratum, "role": p.role,
        # role at THIS update (FRAMEWORK section 2): the reference decision at v differs from the one at v - 1.
        # ``role`` is the scenario-level label (changes at some update), which differs from this in chains.
        "role_step": None if v == 0 else ("affected" if p.decisions[v] != p.decisions[v - 1] else "unaffected"),
        "margin_class": p.margin_class, "transition": p.transition, "margin_pp": p.margins_pp[v],
        "ref_decision": render.DECISION_NAME[render.Decision(p.decisions[v])],
        "prev_ref_decision": render.DECISION_NAME[render.Decision(p.decisions[v - 1])] if v > 0 else None,
        "rule_order": [render.DECISION_NAME[d] for d in order.order], "k": len(sc.versions[v].entries),
        "arr_point": sc.versions[v].absolute[p.stratum].arr_pp,
        "tables": [[[a.arr_low_pp, a.arr_high_pp, a.arr_pp] for a in ver.absolute] for ver in sc.versions],
        **extra,
    }  # fmt: skip


def calls_fresh(items: list[tuple[Topic, Scenario]], versions: Iterable[int] = (0, 1), *, level: str = "L1",
                named: bool = True, mode: str = "struct", max_tokens: int = 160, fmt: str = "v1") -> list[Call]:  # fmt: skip
    """Fresh calls. ``fmt`` selects the response format (formats.py); ids of the default format are unchanged."""
    from .formats import FORMATS, with_format

    out = []
    rep = "named" if named else "anon"
    suffix = "" if fmt == "v1" else f"|{fmt}"
    for t, sc in items:
        order = conditions.rule_order_for(sc)
        for v in versions:
            if v >= len(sc.versions):
                continue
            for p in sc.patients:
                msgs = conditions.fresh(t, sc, p, v, level=level, named=named, order=order)
                out.append(
                    Call(
                        call_id=f"{sc.scenario_id}|{p.pid}|fresh|v{v}|{level}|{rep}|{mode}{suffix}",
                        messages=msgs if fmt == "v1" else with_format(msgs, FORMATS[fmt]),
                        truth=render.reference_response(sc, p, v),
                        meta=item_meta(sc, p, v, condition="fresh", level=level, representation=rep),
                        mode=mode, max_tokens=max_tokens, fmt=fmt,
                    )  # fmt: skip
                )
    return out


def calls_sequential(items: list[tuple[Topic, Scenario]], prior_of: Callable[[Scenario, Patient], list[str] | None], *,
                     condition: str, v: int = 1, history: str = "decision", level: str = "L1", named: bool = True,
                     mode: str = "struct", instruction: str = "", max_tokens: int = 160, fmt: str = "v1") -> list[Call]:  # fmt: skip
    """Sequential calls at version ``v``. ``prior_of(sc, p)`` returns the earlier model turns, or None to skip the item.

    ``fmt`` selects the response format asked for in every turn; the earlier turns passed in must be in that format.
    Ids of the default format are unchanged.
    """
    from .formats import FORMATS, with_format

    out = []
    rep = "named" if named else "anon"
    suffix = "" if fmt == "v1" else f"|{fmt}"
    for t, sc in items:
        if v >= len(sc.versions):
            continue
        order = conditions.rule_order_for(sc)
        for p in sc.patients:
            prior = prior_of(sc, p)
            if prior is None:
                continue
            msgs = conditions.sequential(t, sc, p, v, prior, history=history, level=level, named=named, order=order,
                                         instruction=instruction)  # fmt: skip
            out.append(
                Call(
                    call_id=f"{sc.scenario_id}|{p.pid}|{condition}|v{v}|{level}|{rep}|{mode}{suffix}",
                    messages=msgs if fmt == "v1" else with_format(msgs, FORMATS[fmt]),
                    truth=render.reference_response(sc, p, v),
                    meta=item_meta(sc, p, v, condition=condition, level=level, representation=rep, history=history),
                    mode=mode, max_tokens=max_tokens, fmt=fmt,
                )  # fmt: skip
            )
    return out


STRATA = {
    "A": "requirement between the lower limit and the point estimate, lower limit above zero (insufficient)",
    "B": "requirement between the lower limit and the point estimate, lower limit not above zero (insufficient)",
    "C": "requirement above the upper limit (comparator)",
    "D": "requirement between the point estimate and the upper limit (insufficient)",
    "E": "requirement at or below the lower limit (intervention)",
}


def stratum_of(sc: Scenario, p: Patient, v: int) -> str:
    """Where the patient's requirement lies relative to the interval at version ``v`` (keys of ``STRATA``)."""
    ab = sc.versions[v].absolute[p.stratum]
    t = p.threshold_pp
    if t <= ab.arr_low_pp:
        return "E"
    if t > ab.arr_high_pp:
        return "C"
    if t <= ab.arr_pp:
        return "A" if ab.arr_low_pp > 0 else "B"
    return "D"


def stratified_sample(items: list[tuple[Topic, Scenario]], per_stratum: int, *, v: int = 0, seed: int = 20261209,
                      max_per_topic: int = 2) -> list[tuple[str, Topic, Scenario, Patient]]:  # fmt: skip
    """A sample stratified on the REFERENCE position of the requirement (never on model output).

    Items are shuffled with a fixed seed within each stratum and taken in that order, at most ``max_per_topic`` per
    topic and stratum, so a larger sample always contains a smaller one drawn with the same seed.
    """
    import random

    pool: dict[str, list] = {k: [] for k in STRATA}
    for t, sc in items:
        for p in sc.patients:
            pool[stratum_of(sc, p, v)].append((t, sc, p))
    rng = random.Random(seed)
    out = []
    for k in STRATA:
        rng.shuffle(pool[k])
        per_topic: dict[int, int] = {}
        n = 0
        for t, sc, p in pool[k]:
            if per_topic.get(t.topic_id, 0) >= max_per_topic:
                continue
            per_topic[t.topic_id] = per_topic.get(t.topic_id, 0) + 1
            out.append((k, t, sc, p))
            n += 1
            if n == per_stratum:
                break
    return out
