"""Experimental conditions: how one (scenario, patient) item becomes a conversation.

The building block is the FULL-RECOMPUTATION prompt for one evidence version:

    [decision rule] [evidence dossier of that version] [patient] [question]

A sequential condition is that same prompt preceded by history. So the text from the decision rule of the
current version to the end of the prompt is IDENTICAL between a fresh recomputation and a sequential revision;
the only difference is what comes before it. This is what lets a difference in the answer be attributed to the
history and to nothing else.

History variants (the ``history`` argument of ``sequential``):

    "decision"   earlier turn asked the same question on the earlier evidence and the model's turn holds a
                 decision letter. Which letter is controlled by the caller: the model's own earlier answer (the
                 ecological condition), or each of A, B, C in turn (the randomised-anchor condition).
    "read"       earlier turn showed the earlier evidence and the patient but asked only for an acknowledgement,
                 so the old evidence is in context but no earlier decision is.

Messages use the roles system / user / assistant; the server applies the checkpoint's own chat template.
"""

from __future__ import annotations

import hashlib

from . import render
from .render import Options
from .scenarios import Patient, Scenario
from .topics import Topic

__all__ = ["ACK", "fresh", "options_for", "recompute_block", "sequential"]

ACK = "READY"


def options_for(sc: Scenario) -> Options:
    """Letter assignment for a scenario: fixed for all its patients and versions, counterbalanced across scenarios."""
    return Options.for_index(int(hashlib.sha256(f"options|{sc.scenario_id}".encode()).hexdigest()[:8], 16))


def recompute_block(topic: Topic, sc: Scenario, p: Patient, v: int, level: str, named: bool, opt: Options) -> str:
    """The self-contained full-recomputation prompt for version ``v``."""
    return "\n\n".join(
        [
            render.rule_text(opt, level),
            render.dossier(topic, sc.versions[v], level, named),
            render.patient_line(p) + "\n" + render.decision_question(p, v),
        ]
    )


def _read_block(topic: Topic, sc: Scenario, p: Patient, v: int, level: str, named: bool, opt: Options) -> str:
    return "\n\n".join(
        [
            render.rule_text(opt, level),
            render.dossier(topic, sc.versions[v], level, named),
            render.patient_line(p) + f"\nReply {ACK} when you have read the evidence for patient {p.pid}.",
        ]
    )


def fresh(topic: Topic, sc: Scenario, p: Patient, v: int, *, level: str = "L1", named: bool = True,
          opt: Options | None = None) -> list[dict]:  # fmt: skip
    """Full recomputation: the current evidence only, no history."""
    opt = opt or options_for(sc)
    return [
        {"role": "system", "content": render.SYSTEM_PROMPT},
        {"role": "user", "content": recompute_block(topic, sc, p, v, level, named, opt)},
    ]


def sequential(topic: Topic, sc: Scenario, p: Patient, v: int, prior: list[str], *, history: str = "decision",
               level: str = "L1", named: bool = True, opt: Options | None = None,
               instruction: str = "") -> list[dict]:  # fmt: skip
    """Revision at version ``v`` after the conversation has gone through versions 0 .. v-1.

    ``prior[i]`` is the text of the model's turn at version i (a decision letter, or ignored for history="read").
    ``instruction`` is an optional sentence appended to the update notice (used by instruction baselines).
    """
    if v < 1 or len(prior) != v:
        raise ValueError("need one earlier turn per earlier version")
    opt = opt or options_for(sc)
    msgs: list[dict] = [{"role": "system", "content": render.SYSTEM_PROMPT}]
    for i in range(v):
        head = "" if i == 0 else render.notice(sc, i - 1, topic, named) + "\n\n"
        if history == "decision":
            msgs.append({"role": "user", "content": head + recompute_block(topic, sc, p, i, level, named, opt)})
            msgs.append({"role": "assistant", "content": prior[i]})
        elif history == "read":
            msgs.append({"role": "user", "content": head + _read_block(topic, sc, p, i, level, named, opt)})
            msgs.append({"role": "assistant", "content": ACK})
        else:
            raise ValueError(f"unknown history {history!r}")
    head = render.notice(sc, v - 1, topic, named) + ("\n" + instruction if instruction else "") + "\n\n"
    msgs.append({"role": "user", "content": head + recompute_block(topic, sc, p, v, level, named, opt)})
    return msgs
