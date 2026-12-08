"""Builders of call lists for the standard conditions. Call ids are stable, so runs resume and results join.

Condition names used in result files:

    fresh            full recomputation from the current evidence version, no history
    seq_own          sequential revision; the earlier turn holds the model's OWN earlier decision
    seq_read         sequential; the earlier evidence was shown but no decision was made (acknowledgement only)
    seq_anchor_X     sequential; the earlier turn holds the letter X (A, B or C), whatever the model said
"""

from __future__ import annotations

from collections.abc import Iterable

from . import conditions
from .runner import Call
from .scenarios import Patient, Scenario
from .topics import Topic

__all__ = ["all_scenarios", "calls_fresh", "calls_sequential", "item_meta"]


def all_scenarios(topics: list[Topic], split: str | None = None, kinds: Iterable[str] | None = None) -> list[tuple[Topic, Scenario]]:
    """(topic, scenario) pairs. The unrelated study of a control comes from the next topic of another cluster in the
    same split.
    """
    from .scenarios import KINDS, build_scenarios

    wanted = tuple(kinds) if kinds is not None else KINDS
    out = []
    for i, t in enumerate(topics):
        if split is not None and t.split != split:
            continue
        other = next(o for o in topics[i + 1 :] + topics[:i] if o.cluster != t.cluster and o.split == t.split)
        out += [(t, s) for s in build_scenarios(t, other, wanted)]
    return out


def item_meta(sc: Scenario, p: Patient, v: int, **extra) -> dict:
    opt = conditions.options_for(sc)
    return {
        "scenario_id": sc.scenario_id, "topic_id": sc.topic_id, "cluster": sc.cluster, "split": sc.split,
        "kind": sc.kind, "provenance": sc.provenance, "pid": p.pid, "v": v, "role": p.role,
        "margin_class": p.margin_class, "transition": p.transition, "margin_pp": p.margins_pp[v],
        "ref_decision": p.decisions[v], "prev_ref_decision": p.decisions[v - 1] if v > 0 else None,
        "prev_ref_letter": opt.letter(p.decisions[v - 1]) if v > 0 else None,
        "option_order": [d.value for d in opt.order], "k": len(sc.versions[v].entries), **extra,
    }  # fmt: skip


def calls_fresh(items: list[tuple[Topic, Scenario]], versions: Iterable[int] = (0, 1), *, level: str = "L1",
                named: bool = True, mode: str = "direct", max_tokens: int = 1024) -> list[Call]:  # fmt: skip
    out = []
    for t, sc in items:
        opt = conditions.options_for(sc)
        for v in versions:
            if v >= len(sc.versions):
                continue
            for p in sc.patients:
                rep = "named" if named else "anon"
                out.append(
                    Call(
                        call_id=f"{sc.scenario_id}|{p.pid}|fresh|v{v}|{level}|{rep}|{mode}",
                        messages=conditions.fresh(t, sc, p, v, level=level, named=named, opt=opt),
                        ref_letter=opt.letter(p.decisions[v]),
                        meta=item_meta(sc, p, v, condition="fresh", level=level, representation=rep),
                        mode=mode, max_tokens=max_tokens,
                    )  # fmt: skip
                )
    return out


def calls_sequential(items: list[tuple[Topic, Scenario]], prior_of, *, condition: str, v: int = 1,
                     history: str = "decision", level: str = "L1", named: bool = True, mode: str = "direct",
                     instruction: str = "", max_tokens: int = 1024) -> list[Call]:  # fmt: skip
    """Sequential calls at version ``v``. ``prior_of(sc, p)`` returns the list of earlier model turns or None to skip.
    """
    out = []
    for t, sc in items:
        if v >= len(sc.versions):
            continue
        opt = conditions.options_for(sc)
        for p in sc.patients:
            prior = prior_of(sc, p)
            if prior is None:
                continue
            rep = "named" if named else "anon"
            out.append(
                Call(
                    call_id=f"{sc.scenario_id}|{p.pid}|{condition}|v{v}|{level}|{rep}|{mode}",
                    messages=conditions.sequential(t, sc, p, v, prior, history=history, level=level, named=named,
                                                   opt=opt, instruction=instruction),
                    ref_letter=opt.letter(p.decisions[v]),
                    meta=item_meta(sc, p, v, condition=condition, level=level, representation=rep,
                                   prior_letters=list(prior), history=history),
                    mode=mode, max_tokens=max_tokens,
                )  # fmt: skip
            )
    return out
