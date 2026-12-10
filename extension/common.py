"""Shared pieces of the extension (docs/EXTENSION_PROTOCOL.md).

The frozen study's modules are loaded by path and used as they are; nothing here edits or copies them. This file
adds what a second study on other models needs and the frozen code does not have:

* the registry of models (extension/models.json) and the sets of requests, which are subsets of the frozen study's
  own requests, rebuilt by its own functions;
* three rules for a model with another tokenizer or chat template, each applied by code and recorded:
  C1 (candidate tokens of a probe), S1 (a template without a system role), T1 (the token limit of an answer);
* the extension's plan and its lock. A request on reserved material needs two things: the frozen study's plan hash,
  recomputed here and handed to the frozen run loops, and the extension's own plan hash in the status line of
  docs/EXTENSION_PROTOCOL.md.
"""

from __future__ import annotations

import collections
import hashlib
import importlib.util
import json
import re
import sys
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parents[1]
EXT = ROOT / "extension"
RUNS = EXT / "runs"
RESULTS = EXT / "results"
PROTOCOL = ROOT / "docs" / "EXTENSION_PROTOCOL.md"
sys.path.insert(0, str(ROOT / "src"))

from clinrevise import lock  # noqa: E402
from clinrevise.runner import N_PROBS, Call, Probe  # noqa: E402
from clinrevise.topics import eligible_topics  # noqa: E402


def frozen(name: str):
    """A script of experiments/ loaded by path, as the frozen analysis loads r6_controlled.py. Nothing is run."""
    spec = importlib.util.spec_from_file_location(f"{name}_frozen", ROOT / "experiments" / f"{name}.py")
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


cf = frozen("confirm")
FMT = "v3m"  # the format under test, as in the frozen study
FULL_FAMILIES = ("A", "A0")  # MedGemma itself: these also receive the earlier version and the sweep
# the files whose content the extension's plan hashes, beside the frozen plan
CODE_FILES = ("extension/common.py", "extension/run.py", "extension/analyse.py", "extension/solver.py", "extension/models.json",
              "extension/kaggle/run_models.py", "experiments/r1_dev.py")  # fmt: skip

# ------------------------------------------------------------------------------------------------ models


def registry() -> dict:
    return json.loads((EXT / "models.json").read_text(encoding="utf-8"))


def model(tag: str) -> dict:
    found = [m for m in registry()["models"] if m["tag"] == tag]
    if len(found) != 1:
        raise SystemExit(f"{tag!r} is not a model of the extension (extension/models.json)")
    return found[0]


# ------------------------------------------------------------------------------------------------ requests


def request_sets(split: str, family: str) -> dict[str, list]:
    """The requests of one model, by stage. On the held-out split they are the frozen study's own requests: the
    default-format probes of the 632 items, the second controlled set in the benchmark's wording, free generation at
    the revised version in the four formats, and for MedGemma itself also the earlier version (v1 and v3m) and the
    sweep. On the development split (a rehearsal) the same functions build the same kinds of request from
    development topics and from the first controlled set.
    """
    topics = eligible_topics()
    items = cf.sample_items(topics, split)
    if split == "heldout":
        cf.check_against_frozen_benchmark(items, "heldout")
    gen = cf.gen_calls(items, FMT)
    sets: dict[str, list] = {"probes": cf.probe_set(items, "v1"), "gen": [c for c in gen if c.meta["v"] == 1]}
    # exploratory: the frozen study's subsample (12 items a position), answered as a free-form explanation that ends
    # with a decision line, reasoning off and no grammar: the way of answering nearest to how a model was trained
    sets["free"] = [c for c in cf.think_calls(items) if c.mode == "free"]
    if split == "heldout":
        sets["controlled"] = cf.controlled_probes(True)
        if family in FULL_FAMILIES:
            sets["gen0"] = [c for c in gen if c.meta["v"] == 0]
            sets["sweep"] = cf.r2.build([t for t in topics if t.split == "heldout"], ["clinical_full"], True, "stratum")
    else:
        sets["controlled"] = cf.r6.build(["full"], "d1")[::5]
    return sets


def gate_probes() -> list[Probe]:
    """The two development sets of the frozen study's gate, built by the same functions: the probes of
    ``experiments/r1_dev.py --stages P --n-topics 6 --kinds withdraw_hi add_new`` and every fifth probe of the first
    set of controlled intervals in the full display (``r6_controlled.py --every 5``). 288 and 713 probes.
    """
    r1 = frozen("r1_dev")
    from clinrevise import plans

    topics = eligible_topics()
    keep = {t.topic_id for t in [t for t in topics if t.split == "dev"][:6]}
    items = [(t, s) for t, s in plans.all_scenarios(topics, split="dev", kinds=["withdraw_hi", "add_new"]) if t.topic_id in keep]
    return r1.fresh_probes(items, (0, 1), "L1", True) + cf.r6.build(["full"], "d1")[::5]


def common_digest(sets: dict[str, list]) -> dict:
    """For each stage the number of requests and one digest of what is the same for every model: the ids, the messages,
    and for a probe the prefill and the number of alternatives, for a call the frozen request. The candidate tokens
    of a probe and the token limit of a call are set for each model by rules C1 and T1 and are not in it.
    """
    out = {}
    for name, xs in sets.items():
        if xs and isinstance(xs[0], Probe):
            pairs = ((p.probe_id, {"messages": p.messages, "prefill": p.prefill, "n_probs": N_PROBS}) for p in xs)
        else:
            pairs = ((c.call_id, cf.call_body(c)) for c in xs)
        out[name] = {"n": len(xs), "digest": cf.digest(pairs)}
    return out


# ------------------------------------------------------------------------------------------------ rule S1


def system_rule(server, messages: list[dict]) -> str:
    """S1. "as_is" if this model's own template renders a development prompt with its system text and its user text;
    "merged" if the server refuses the system role or the system text is not in what it renders. Decided once for a
    model, on one development prompt, and applied to every request of that model.
    """
    system = next(m["content"] for m in messages if m["role"] == "system")
    user = [m["content"] for m in messages if m["role"] == "user"][-1]
    try:
        text = server.render(messages)
    except requests.HTTPError:
        return "merged"

    def has(s: str) -> bool:
        return s[len(s) // 3 : len(s) // 3 + 60] in text

    return "as_is" if has(system) and has(user) else "merged"


def merge_system(messages: list[dict]) -> list[dict]:
    """The system text and a blank line in front of the first user turn; no system message is left."""
    system = "\n\n".join(m["content"] for m in messages if m["role"] == "system")
    rest = [dict(m) for m in messages if m["role"] != "system"]
    first = next(i for i, m in enumerate(rest) if m["role"] == "user")
    rest[first]["content"] = system + "\n\n" + rest[first]["content"]
    return rest


# ------------------------------------------------------------------------------------------------ rule C1

# what each of the frozen study's candidate tokens (named for the MedGemma tokenizer) begins: the text of the label
LABEL_TEXT = {" true": " true", " false": " false", "intervention": "intervention", "comparator": "comparator", "ins": "insufficient"}


def pieces(base_url: str, text: str) -> list[str]:
    r = requests.post(base_url.rstrip("/") + "/tokenize", json={"content": text, "add_special": False, "parse_special": False, "with_pieces": True}, timeout=120)
    r.raise_for_status()
    out = []
    for t in r.json()["tokens"]:
        piece = t["piece"]
        out.append(bytes(piece).decode("utf-8", "replace") if isinstance(piece, list) else str(piece))
    return out


def first_token_after(base_url: str, prefill: str, text: str, memo: dict) -> str | None:
    """The first token of ``text`` when it follows ``prefill`` in this model's tokenizer; None if appending the text
    changes how the end of the prefill itself is split (the boundary the probe relies on is then not a
    token boundary).
    """
    tail = prefill[-64:]
    if (tail, text) not in memo:
        a, b = pieces(base_url, tail), pieces(base_url, tail + text)
        memo[(tail, text)] = b[len(a)] if len(b) > len(a) and b[: len(a)] == a else None
    return memo[(tail, text)]


def apply_candidates(base_url: str, probes: list[Probe]) -> dict:
    """C1. In every probe each label's candidate token becomes the first token of the label's text as this model's
    tokenizer splits it after the probe's prefill. The labels (the keys) stay as the frozen analysis reads them. A
    probe in which the rule names no token for a label, or the same token for two labels, keeps the frozen names and
    is listed: it will then hold little probability on its candidates, and the gate counts that.
    """
    memo: dict = {}
    maps: collections.Counter = collections.Counter()
    unusable = []
    for p in probes:
        unknown = [tok for tok in p.candidates.values() if tok not in LABEL_TEXT]
        if unknown:
            raise SystemExit(f"probe {p.probe_id}: candidate tokens {unknown} are not ones rule C1 knows")
        new = {label: first_token_after(base_url, p.prefill, LABEL_TEXT[tok], memo) for label, tok in p.candidates.items()}
        if None in new.values() or len(set(new.values())) < len(new):
            unusable.append(p.probe_id)
            continue
        p.candidates = new
        maps[json.dumps(new, sort_keys=True, ensure_ascii=False)] += 1
    return {"rule": "C1", "maps": dict(maps), "unusable": len(unusable), "unusable_first": unusable[:5]}


# ------------------------------------------------------------------------------------------------ rule T1


def apply_token_limit(calls: list[Call], factor: int) -> None:
    """T1. The frozen token limits (160, 220, 280) were set for the MedGemma tokenizer. Under the grammar an answer ends
    by itself, so the limit only cuts an answer that another tokenizer writes in more tokens; for a model with
    another tokenizer every limit is multiplied by the factor registered for it (1 for MedGemma itself).
    """
    for c in calls:
        c.max_tokens = c.max_tokens * factor


# ------------------------------------------------------------------------------------------------ plan and lock


def sha_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def frozen_plan_hash() -> str:
    """The frozen study's plan hash, recomputed from its code, inputs and requests as they are now."""
    return cf.plan(eligible_topics(), "heldout", FMT)["sha256"]


def extension_plan() -> dict:
    """Everything the extension registers, and one hash of it."""
    reg = registry()
    body = {
        "frozen_plan_sha256": frozen_plan_hash(),
        "format": FMT,
        "server_build": reg["server_build"],
        "n_ctx": reg["n_ctx"],
        "site": reg["site"],
        "models": reg["models"],
        "requests": {fam: common_digest(request_sets("heldout", fam)) for fam in ("B", "A")},
        "gate": {"n": len(gate_probes()), "min_mass": 0.90, "min_share_percent": 99, "min_probes": 100},
        "rules": {"candidates": "C1", "system_role": "S1", "token_limit": "T1"},
        "code_sha256": {f: sha_file(ROOT / f) for f in CODE_FILES if (ROOT / f).exists()},
        "code_missing": [f for f in CODE_FILES if not (ROOT / f).exists()],
    }
    return {"body": body, "sha256": hashlib.sha256(json.dumps(body, sort_keys=True).encode()).hexdigest()}


def registered_extension_hash() -> str | None:
    """The extension plan hash named in the status paragraph of docs/EXTENSION_PROTOCOL.md, if that paragraph says the
    protocol is frozen; None for a draft.
    """
    for para in PROTOCOL.read_text(encoding="utf-8").split("\n\n"):
        text = " ".join(para.split())
        if text.startswith("Status:"):
            m = re.search(r"extension plan sha256 `([0-9a-f]{64})`", text)
            return m.group(1) if text.startswith("Status: **FROZEN**") and m else None
    return None


def require_extension_frozen(what: str, plan_hash: str) -> None:
    """Refuses unless the frozen study is reported and the extension's protocol is frozen under this plan hash."""
    lock.require_reported(what)
    named = registered_extension_hash()
    if named is None:
        raise SystemExit(f"{what}: docs/EXTENSION_PROTOCOL.md is a draft; nothing of the extension is asked of a model on reserved material")
    if named != plan_hash:
        raise SystemExit(f"{what}: the extension's plan is {plan_hash[:16]}…, the protocol names {named[:16]}…: code, models or requests changed after the freeze")
