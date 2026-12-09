"""Resumable execution of model calls and field-by-field scoring of structured derivations.

A ``Call`` is one conversation plus what is needed to score it. ``run_calls`` executes calls in an order that
keeps consecutive prompts as similar as possible (so the server's KV cache is reused), appends one JSON line per
finished call, and skips calls already present in the output file. Together with the exact-input cache in
``llm.py`` an interrupted run loses nothing and a repeated run costs nothing.

SCORING. The model answers with a structured derivation (``render.RESPONSE_SCHEMA``):

    lower, upper, required          the numbers it read
    lower_meets_required            predicate a = [lower >= required]
    upper_below_required            predicate b = [upper < required]
    decision                        intervention | comparator | insufficient

Each field is compared with the reference. Three further checks need no reference at all and locate where a
derivation breaks:

    a_consistent     the stated predicate a agrees with the model's OWN stated lower and required
    b_consistent     the stated predicate b agrees with the model's OWN stated upper and required
    rule_consistent  the stated decision is what the rule gives for the model's OWN stated predicates

and the stated interval is traced to its source: the current version's row for this patient, an EARLIER version's
row for this patient ("stale"), another baseline-risk row, or none of these.

One-token decisions are not scored: for this model they measure guessing (ledger run R0c).
"""

from __future__ import annotations

import json
import re
import time
from collections.abc import Callable, Iterable
from dataclasses import dataclass, field
from pathlib import Path

from . import lock
from .llm import LlamaServer, open_append

__all__ = ["Call", "Probe", "implied_decision", "load_results", "run_calls", "run_probes", "score_struct"]

_FIELDS = ("lower", "upper", "required", "lower_meets_required", "upper_below_required", "decision")
_DECISIONS = ("intervention", "comparator", "insufficient")
N_PROBS = 30  # alternatives requested per probe; part of the request, so part of its key
_CMP = re.compile(r"^(-?\d+(?:\.\d+)?)\s*(<|>=)\s*(-?\d+(?:\.\d+)?)$")
_FREE = re.compile(r"^[\s*#>\-\"'`]*DECISION:\s*[*\"'`]*\s*(intervention|comparator|insufficient)\b(.*)$", re.IGNORECASE | re.MULTILINE)
_DECISION_WORD = re.compile(r"intervention|comparator|insufficient", re.IGNORECASE)


def score_free(text: str, truth: dict) -> dict:
    """A free-form answer is scored on its last decision line only; without one it is invalid, and so wrong.

    A decision line starts with "DECISION:" and names one decision. A line that names more than one (an echo of the
    instruction) is not a decision line; words after the decision ("insufficient evidence") are ignored.
    """
    dec = None
    for m in _FREE.finditer(text or ""):
        if not _DECISION_WORD.search(m.group(2)):
            dec = m.group(1).lower()
    ok = dec is not None and dec == truth["decision"]
    return {"valid": dec is not None, "resp": None, "decision": dec, "decision_ok": ok, "correct": ok}


def implied_decision(a: bool, b: bool) -> str | None:
    """The decision the rule gives for predicates a and b; None for the impossible pair (both true)."""
    if a and b:
        return None
    return "intervention" if a else ("comparator" if b else "insufficient")


def _same(x, y) -> bool:
    return isinstance(x, int | float) and not isinstance(x, bool) and abs(float(x) - float(y)) < 1e-9


def _read_source(lower, upper, v: int, stratum: int, tables: list[list[list[float]]]) -> str:
    """Where the stated interval comes from. ``tables[version][stratum] = [arr_low, arr_high, arr_point]``."""

    def hit(row: list[float]) -> bool:
        return _same(lower, row[0]) and _same(upper, row[1])

    if hit(tables[v][stratum]):
        return "current"
    for u in range(v - 1, -1, -1):
        if hit(tables[u][stratum]):
            return f"stale_v{u}"
    for u in range(v, -1, -1):
        for s, row in enumerate(tables[u]):
            if s != stratum and hit(row):
                return "other_row" if u == v else f"other_row_v{u}"
    return "none"


def score_struct(text: str, truth: dict, v: int, stratum: int, tables: list[list[list[float]]]) -> dict:
    """Score one structured response against the reference ``truth`` (see module docstring)."""
    try:
        o = json.loads(text)
        if isinstance(o, dict) and "lower_at_or_above_required" in o:  # format v1b names the first predicate literally
            o.setdefault("lower_meets_required", o["lower_at_or_above_required"])
        if not isinstance(o, dict) or any(k not in o for k in _FIELDS):
            raise ValueError("missing field")
        # no coercion: a predicate written as a string or null, a number written as text, or a decision outside
        # the three states is an invalid output (FRAMEWORK section 5), not a wrong answer of a known kind
        if not all(isinstance(o[k], bool) for k in ("lower_meets_required", "upper_below_required")):
            raise ValueError("predicate is not a boolean")
        if not all(isinstance(o[k], int | float) and not isinstance(o[k], bool) for k in ("lower", "upper", "required")):
            raise ValueError("number field is not a number")
        if o["decision"] not in _DECISIONS:
            raise ValueError("decision outside the three states")
    except (json.JSONDecodeError, ValueError):
        return {"valid": False, "correct": False, "resp": None}
    a, b = o["lower_meets_required"], o["upper_below_required"]
    out = {
        "valid": True,
        "resp": o,
        "decision": o["decision"],
        "lower_ok": _same(o["lower"], truth["lower"]),
        "upper_ok": _same(o["upper"], truth["upper"]),
        "required_ok": _same(o["required"], truth["required"]),
        "a_ok": a == truth["lower_meets_required"],
        "b_ok": b == truth["upper_below_required"],
        "decision_ok": o["decision"] == truth["decision"],
        "a_consistent": a == (o["lower"] >= o["required"]),
        "b_consistent": b == (o["upper"] < o["required"]),
        "rule_consistent": implied_decision(a, b) == o["decision"],
        "read_source": _read_source(o["lower"], o["upper"], v, stratum, tables),
    }
    for side, limit in (("lower", "lower"), ("upper", "upper")):
        written = o.get(f"{side}_vs_required")
        if isinstance(written, str):
            m = _CMP.match(written.strip())
            good_numbers = bool(m) and _same(float(m.group(1)), truth[limit]) and _same(float(m.group(3)), truth["required"])
            out[f"cmp_{side}_numbers_ok"] = good_numbers
            # the written operator is right when it states the true order of the two reference numbers
            out[f"cmp_{side}_op_ok"] = bool(m) and ((m.group(2) == ">=") == (truth[limit] >= truth["required"]))
    for side, op in (("lower", ">="), ("upper", "<")):  # format v3: the rule's condition with the numbers filled in
        written = o.get(f"{side}_condition")
        if isinstance(written, str):
            m = _CMP.match(written.strip())
            out[f"cond_{side}_ok"] = bool(m) and m.group(2) == op and _same(float(m.group(1)), truth[side]) and _same(float(m.group(3)), truth["required"])
    out["read_ok"] = out["lower_ok"] and out["upper_ok"] and out["required_ok"]
    out["knowledge_ok"] = out["read_ok"] and out["a_ok"] and out["b_ok"]
    out["correct"] = out["decision_ok"]
    return out


@dataclass
class Call:
    call_id: str
    messages: list[dict]
    truth: dict  # reference structured response at the version asked about
    meta: dict = field(default_factory=dict)
    # struct: derivation under the format's grammar | think: reasoning on, free text, the last object is scored
    # plain: reasoning off and no grammar (the model's unconstrained answer), the last object is scored
    # free: reasoning off, no grammar, a prompt that asks for prose ending in a decision line (formats.FREE_BLOCK)
    mode: str = "struct"
    max_tokens: int = 160
    fmt: str = "v1"  # response format, see formats.py
    sampler: dict | None = None  # None = greedy; otherwise temperature, top_p, top_k and seed, as given

    def sort_key(self) -> str:
        return "\x1e".join(m["content"] for m in self.messages)


def load_results(path: str | Path) -> dict[str, dict]:
    out: dict[str, dict] = {}
    p = Path(path)
    if p.exists():
        with open(p, encoding="utf-8", errors="replace") as fh:  # a write cut inside a character must not stop a resume
            for line in fh:
                line = line.strip()
                if line:
                    try:
                        r = json.loads(line)
                    except json.JSONDecodeError:
                        continue  # a torn line: the call is run again
                    if isinstance(r, dict) and "call_id" in r:
                        out.setdefault(r["call_id"], r)  # the first row of an id is kept, as in the analysis
    return out


def _chat_kwargs(c: Call) -> dict:
    """The request a call makes. One definition, used both to make the request and to recognise its stored result."""
    if c.mode == "struct":
        from .formats import FORMATS  # local import: formats depends on render only

        kw = {"enable_thinking": False, "max_tokens": c.max_tokens, "extra": {"grammar": FORMATS[c.fmt].grammar}}
    elif c.mode == "think":
        kw = {"enable_thinking": True, "max_tokens": c.max_tokens}
    elif c.mode in ("plain", "free"):
        kw = {"enable_thinking": False, "max_tokens": c.max_tokens}
    else:
        raise ValueError(f"unknown mode {c.mode!r}")
    if c.sampler:
        kw.update(c.sampler)  # the default (no sampler) leaves the request, and so its key, exactly as before
    return kw


def _refuse_stale(out_path: Path, stale: list[str]) -> None:
    if stale:
        raise RuntimeError(
            f"{len(stale)} rows of {out_path.name} were produced by a different request from the one now defined under "
            f"the same id (first: {stale[0]}). A result is never reused for another prompt, token limit or model, and "
            "nothing is overwritten: the stage stops here."
        )


def _execute(server: LlamaServer, c: Call) -> dict:
    r = server.chat(c.messages, **_chat_kwargs(c))
    text = r["content"].strip()
    if c.mode in ("think", "plain"):  # the object is the last {...} block of the answer
        i, j = text.rfind("{"), text.rfind("}")
        text = text[i : j + 1] if 0 <= i < j else text
    s = score_free(text, c.truth) if c.mode == "free" else score_struct(text, c.truth, c.meta["v"], c.meta["stratum"], c.meta["tables"])
    t = r.get("timings") or {}
    u = r.get("usage") or {}
    return {
        **s, "content": r["content"], "reasoning": r["reasoning"], "finish_reason": r["finish_reason"],
        "prompt_tokens": u.get("prompt_tokens"), "gen_tokens": u.get("completion_tokens"),
        "prompt_ms": t.get("prompt_ms"), "gen_ms": t.get("predicted_ms"), "prompt_n_evaluated": t.get("prompt_n"),
        "wall_s": r.get("wall_s"), "cached": r["cached"], "key": r["key"],
    }  # fmt: skip


def run_calls(server: LlamaServer, calls: Iterable[Call], out_path: str | Path, *,
              progress: Callable[[str], None] | None = print, every: int = 25, plan_hash: str | None = None) -> dict[str, dict]:  # fmt: skip
    """Execute every call not yet in ``out_path``; return all results keyed by call id.

    Reserved material (lock.py) is refused unless ``plan_hash`` is the hash named in the frozen protocol. A call that
    cannot be completed, or whose prompt and answer reach the context size, raises: no row is written for it and the
    stage stops there (FRAMEWORK.md section 5).
    """
    out_path = Path(out_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    calls = list(calls)
    if any(lock.reserved(c.meta) for c in calls):
        lock.require_frozen("a held-out or second-set call", plan_hash)
    done = load_results(out_path)
    _refuse_stale(out_path, [c.call_id for c in calls
                             if c.call_id in done and done[c.call_id].get("key") != server.chat_key(c.messages, **_chat_kwargs(c))])  # fmt: skip
    todo = sorted((c for c in calls if c.call_id not in done), key=Call.sort_key)
    t0 = time.time()
    n_live = 0
    with open_append(out_path) as fh:
        for i, c in enumerate(todo, 1):
            n_ctx = server.identity.n_ctx
            res = _execute(server, c)
            if n_ctx and (res.get("prompt_tokens") or 0) + (res.get("gen_tokens") or 0) >= n_ctx:
                raise RuntimeError(f"context window reached in {c.call_id}; no truncated prompt is scored")
            meta = {k: v for k, v in c.meta.items() if k != "tables"}
            row = {"call_id": c.call_id, "mode": c.mode, "fmt": c.fmt, "model": server.identity.tag, "truth": c.truth, **meta, **res}
            fh.write(json.dumps(row, ensure_ascii=False) + "\n")
            fh.flush()
            done[c.call_id] = row
            n_live += 0 if res["cached"] else 1
            if progress and (i % every == 0 or i == len(todo)):
                el = time.time() - t0
                rate = el / max(n_live, 1)
                eta = rate * (len(todo) - i) / 60
                progress(f"  {i}/{len(todo)} calls ({n_live} live, {rate:.1f} s per live call, {el / 60:.1f} min elapsed, about {eta:.0f} min left)")
    return done


# ------------------------------------------------------------------------------------------------------ probes
@dataclass
class Probe:
    """A teacher-forced read-out: the conversation, the beginning of the model's response, and the candidate next
    tokens whose probabilities are wanted (for example " true" and " false")."""

    probe_id: str
    messages: list[dict]
    prefill: str
    candidates: dict[str, str]  # label -> exact token text
    meta: dict = field(default_factory=dict)

    def sort_key(self) -> str:
        return "\x1e".join(m["content"] for m in self.messages) + "\x1e" + self.prefill


def run_probes(server: LlamaServer, probes: Iterable[Probe], out_path: str | Path, *,
               progress: Callable[[str], None] | None = print, every: int = 100, plan_hash: str | None = None) -> dict[str, dict]:  # fmt: skip
    """Next-token probabilities after a teacher-forced response prefix. One token is generated per probe.

    Reserved material is refused unless ``plan_hash`` is the hash named in the frozen protocol.
    """
    out_path = Path(out_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    probes = list(probes)
    if any(lock.reserved(p.meta) for p in probes):
        lock.require_frozen("a held-out or second-set probe", plan_hash)
    done = {r["call_id"]: r for r in load_results(out_path).values()}
    _refuse_stale(out_path, [p.probe_id for p in probes
                             if p.probe_id in done and done[p.probe_id].get("key") != server.first_token_key(p.messages, N_PROBS, p.prefill)])  # fmt: skip
    todo = sorted((p for p in probes if p.probe_id not in done), key=Probe.sort_key)
    t0 = time.time()
    with open_append(out_path) as fh:
        for i, pr in enumerate(todo, 1):
            f = server.first_token(pr.messages, n_probs=N_PROBS, prefill=pr.prefill)
            pm = {label: float(f["probs"].get(tok, 0.0)) for label, tok in pr.candidates.items()}
            total = sum(pm.values())
            row = {
                "call_id": pr.probe_id, "model": server.identity.tag, **pr.meta, "p": {k: round(v, 6) for k, v in pm.items()},
                "p_candidates": round(total, 6), "top_token": f["token"], "prompt_tokens": f.get("prompt_tokens"),
                "wall_s": f.get("wall_s"), "cached": f["cached"], "key": f["key"],
            }  # fmt: skip
            fh.write(json.dumps(row, ensure_ascii=False) + "\n")
            fh.flush()
            done[pr.probe_id] = row
            if progress and (i % every == 0 or i == len(todo)):
                el = time.time() - t0
                progress(f"  {i}/{len(todo)} probes ({el / max(i, 1):.2f} s each, {el / 60:.1f} min elapsed)")
    return done
