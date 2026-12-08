"""Resumable execution of model calls and scoring of single-letter decisions.

A ``Call`` is one conversation plus what is needed to score it. ``run_calls`` executes calls in an order that
keeps consecutive prompts as similar as possible (so the server's KV cache is reused), appends one JSON line per
finished call, and skips calls already present in the output file. Together with the exact-input cache in
``llm.py`` an interrupted run loses nothing and a repeated run costs nothing.

SCORING of a direct (one-token) decision. The model's first-token distribution is collapsed onto the letters
A, B, C: the probability of a letter is the summed probability of all first tokens that are that letter with
optional surrounding whitespace or markup. The answer is the most probable letter. The output is INVALID when the
greedy first token is not one of the three letters; invalid outputs count as wrong and are reported separately.
"""

from __future__ import annotations

import json
import re
import time
from collections.abc import Callable, Iterable
from dataclasses import dataclass, field
from pathlib import Path

from .llm import LlamaServer

__all__ = ["Call", "letter_of_token", "load_results", "parse_letter", "run_calls", "score_first_token"]

LETTERS = ("A", "B", "C")
_WRAP = " \t\n\r*()[]\"'`.:_-#"


def letter_of_token(tok: str) -> str | None:
    """The answer letter a first token stands for, or None."""
    t = tok.strip(_WRAP)
    return t if t in LETTERS else None


def score_first_token(first: dict) -> dict:
    """Collapse a first-token distribution onto A/B/C. See the module docstring for the conventions."""
    mass = dict.fromkeys(LETTERS, 0.0)
    for tok, p in first["probs"].items():
        letter = letter_of_token(tok)
        if letter:
            mass[letter] += p
    greedy = letter_of_token(first["token"])
    total = sum(mass.values())
    best = max(LETTERS, key=lambda x: mass[x]) if total > 0 else None
    return {
        "letter": greedy,  # the answer actually given (None = invalid output)
        "valid": greedy is not None,
        "p": {k: round(v, 6) for k, v in mass.items()},
        "p_letters": round(total, 6),
        "argmax_letter": best,
        "top_token": first["token"],
    }


_ANSWER_PATTERNS = (
    re.compile(r"(?i)\b(?:answer|option)\s*(?:is|:)?\s*\**\(?([ABC])\)?\**(?![A-Za-z])"),
    re.compile(r"^\s*\**\(?([ABC])\)?\**[\s.:,)]*$"),
    re.compile(r"^\s*\**\(?([ABC])\)?\**[.:)\s]"),
)


def parse_letter(text: str) -> str | None:
    """Letter given in a free-text final answer: an explicit 'answer: X', else a reply that is or starts with X."""
    t = text.strip()
    for pat in _ANSWER_PATTERNS:
        m = pat.search(t)
        if m:
            return m.group(1).upper()
    return None


@dataclass
class Call:
    call_id: str
    messages: list[dict]
    ref_letter: str
    meta: dict = field(default_factory=dict)
    mode: str = "direct"  # direct | think | chat
    max_tokens: int = 1024

    def sort_key(self) -> str:
        return "\x1e".join(m["content"] for m in self.messages)


def load_results(path: str | Path) -> dict[str, dict]:
    out: dict[str, dict] = {}
    p = Path(path)
    if p.exists():
        with open(p, encoding="utf-8") as fh:
            for line in fh:
                line = line.strip()
                if line:
                    try:
                        r = json.loads(line)
                    except json.JSONDecodeError:
                        continue
                    out[r["call_id"]] = r
    return out


def _execute(server: LlamaServer, c: Call) -> dict:
    if c.mode == "direct":
        first = server.first_token(c.messages)
        s = score_first_token(first)
        t = first.get("timings") or {}
        return {
            **s, "prompt_tokens": first.get("prompt_tokens"), "gen_tokens": 1, "prompt_ms": t.get("prompt_ms"),
            "gen_ms": t.get("predicted_ms"), "prompt_n_evaluated": t.get("prompt_n"), "wall_s": first.get("wall_s"),
            "cached": first["cached"], "key": first["key"],
        }  # fmt: skip
    think = c.mode == "think"
    r = server.chat(c.messages, enable_thinking=think, max_tokens=c.max_tokens)
    letter = parse_letter(r["content"])
    t = r.get("timings") or {}
    u = r.get("usage") or {}
    return {
        "letter": letter, "valid": letter is not None, "content": r["content"], "reasoning": r["reasoning"],
        "finish_reason": r["finish_reason"], "prompt_tokens": u.get("prompt_tokens"),
        "gen_tokens": u.get("completion_tokens"), "prompt_ms": t.get("prompt_ms"), "gen_ms": t.get("predicted_ms"),
        "prompt_n_evaluated": t.get("prompt_n"), "wall_s": r.get("wall_s"), "cached": r["cached"], "key": r["key"],
    }  # fmt: skip


def run_calls(server: LlamaServer, calls: Iterable[Call], out_path: str | Path, *,
              progress: Callable[[str], None] | None = print, every: int = 50) -> dict[str, dict]:  # fmt: skip
    """Execute every call not yet in ``out_path``; return all results keyed by call id."""
    out_path = Path(out_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    done = load_results(out_path)
    todo = sorted((c for c in calls if c.call_id not in done), key=Call.sort_key)
    t0 = time.time()
    n_live = 0
    with open(out_path, "a", encoding="utf-8") as fh:
        for i, c in enumerate(todo, 1):
            res = _execute(server, c)
            row = {
                "call_id": c.call_id, "mode": c.mode, "model": server.identity.tag, "ref_letter": c.ref_letter,
                "correct": bool(res["valid"] and res["letter"] == c.ref_letter), **c.meta, **res,
            }  # fmt: skip
            fh.write(json.dumps(row, ensure_ascii=False) + "\n")
            fh.flush()
            done[c.call_id] = row
            n_live += 0 if res["cached"] else 1
            if progress and (i % every == 0 or i == len(todo)):
                el = time.time() - t0
                rate = el / max(n_live, 1)
                progress(f"  {i}/{len(todo)} calls ({n_live} live, {rate:.1f} s per live call, {el / 60:.1f} min elapsed)")
    return done
