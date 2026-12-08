"""Experimental conditions: how one (scenario, patient) item becomes a conversation.

The building block is the FULL-RECOMPUTATION prompt for one evidence version:

    [decision rule] [evidence dossier of that version] [patient] [question and response format]

A sequential condition is that same prompt preceded by history. So the text from the decision rule of the
current version to the end of the prompt is IDENTICAL between a fresh recomputation and a sequential revision;
the only difference is what comes before it. This is what lets a difference in the answer be attributed to the
history and to nothing else.

History variants (the ``history`` argument of ``sequential``):

    "decision"   the earlier turn asked the same question on the earlier evidence, and the model's turn holds a
                 structured response. Which response is controlled by the caller: the model's own earlier
                 response verbatim (the ecological condition) or a planted one.
    "read"       the earlier turn showed the earlier evidence and the patient but asked only for an
                 acknowledgement, so the old evidence is in context but no earlier decision is.

Messages use the roles system / user / assistant; the server applies the checkpoint's own chat template.
"""

from __future__ import annotations

import hashlib

from . import render
from .render import RuleOrder
from .scenarios import Patient, Scenario
from .topics import Topic

__all__ = ["ACK", "fresh", "recompute_block", "rule_order_for", "sequential"]

ACK = "READY"


def rule_order_for(sc: Scenario) -> RuleOrder:
    """Order of the rule's three lines for a scenario: fixed for all its patients and versions, counterbalanced across
    scenarios.
    """
    return RuleOrder.for_index(int(hashlib.sha256(f"options|{sc.scenario_id}".encode()).hexdigest()[:8], 16))


def recompute_block(topic: Topic, sc: Scenario, p: Patient, v: int, level: str, named: bool, order: RuleOrder) -> str:
    """The self-contained full-recomputation prompt for version ``v``."""
    return "\n\n".join(
        [
            render.rule_text(order, level),
            render.dossier(topic, sc.versions[v], level, named),
            render.patient_line(p) + "\n" + render.decision_question(p, v),
        ]
    )


def _read_block(topic: Topic, sc: Scenario, p: Patient, v: int, level: str, named: bool, order: RuleOrder) -> str:
    return "\n\n".join(
        [
            render.rule_text(order, level),
            render.dossier(topic, sc.versions[v], level, named),
            render.patient_line(p) + f"\nReply {ACK} when you have read the evidence for patient {p.pid}.",
        ]
    )


def fresh(topic: Topic, sc: Scenario, p: Patient, v: int, *, level: str = "L1", named: bool = True,
          order: RuleOrder | None = None) -> list[dict]:  # fmt: skip
    """Full recomputation: the current evidence only, no history."""
    order = order or rule_order_for(sc)
    return [
        {"role": "system", "content": render.SYSTEM_PROMPT},
        {"role": "user", "content": recompute_block(topic, sc, p, v, level, named, order)},
    ]


def sequential(topic: Topic, sc: Scenario, p: Patient, v: int, prior: list[str], *, history: str = "decision",
               level: str = "L1", named: bool = True, order: RuleOrder | None = None,
               instruction: str = "") -> list[dict]:  # fmt: skip
    """Revision at version ``v`` after the conversation has gone through versions 0 .. v-1.

    ``prior[i]`` is the text of the model's turn at version i (ignored for history="read"). ``instruction`` is an
    optional sentence appended to the update notice (used by instruction baselines).
    """
    if v < 1 or len(prior) != v:
        raise ValueError("need one earlier turn per earlier version")
    order = order or rule_order_for(sc)
    msgs: list[dict] = [{"role": "system", "content": render.SYSTEM_PROMPT}]
    for i in range(v):
        head = "" if i == 0 else render.notice(sc, i - 1, topic, named) + "\n\n"
        if history == "decision":
            msgs.append({"role": "user", "content": head + recompute_block(topic, sc, p, i, level, named, order)})
            msgs.append({"role": "assistant", "content": prior[i]})
        elif history == "read":
            msgs.append({"role": "user", "content": head + _read_block(topic, sc, p, i, level, named, order)})
            msgs.append({"role": "assistant", "content": ACK})
        else:
            raise ValueError(f"unknown history {history!r}")
    head = render.notice(sc, v - 1, topic, named) + ("\n" + instruction if instruction else "") + "\n\n"
    msgs.append({"role": "user", "content": head + recompute_block(topic, sc, p, v, level, named, order)})
    return msgs
