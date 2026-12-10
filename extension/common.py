"""Shared pieces of the extension (docs/EXTENSION_PROTOCOL.md).

The frozen study's modules are loaded by path and used as they are; nothing here edits or copies them. This file
adds what a second study on other models needs and the frozen code does not have:

* the registry of models (extension/models.json) and the sets of requests, which are subsets of the frozen study's
  own requests, rebuilt by its own functions, for the stages registered for each family;
* four rules for a model with another tokenizer, chat template or file defaults, each applied by code and recorded:
  C1 (candidate tokens of a probe), S1 (a template without a system role), T1 (the token limit of an answer) and N1
  (the server's sampler defaults must leave a greedy choice alone); and two checks of the tokenizer (N8);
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
FROZEN_TOKENIZER = ("A", "A0", "A0R", "S", "G")  # the files of the MedGemma and Gemma 4 tokenizer
MIN_MASS, MIN_SHARE_PERCENT, MIN_PROBES = 0.90, 99, 100  # the frozen gate's criterion (scripts/control_gate.py)
# N1: the sampler values that can move a greedy choice, at the values that leave it alone
NEUTRAL_SAMPLER = {"repeat_penalty": 1.0, "presence_penalty": 0.0, "frequency_penalty": 0.0, "dry_multiplier": 0.0, "typical_p": 1.0,
                   "xtc_probability": 0.0, "dynatemp_range": 0.0, "mirostat": 0}  # fmt: skip
# the files whose content the extension's plan hashes, beside the frozen plan; while one is missing there is no plan
CODE_FILES = ("extension/common.py", "extension/run.py", "extension/analyse.py", "extension/solver.py", "extension/dev_facts.py",
              "extension/models.json", "extension/kaggle/run_models.py", "experiments/r1_dev.py")  # fmt: skip
# what Q3 compares against: the frozen study's stored answers, and its summary
FROZEN_OUTPUTS = ("runs/confirm_heldout_items_medgemma2-e4b-q4km.jsonl", "results/confirm_heldout_summary_medgemma2-e4b-q4km.json")

# ------------------------------------------------------------------------------------------------ models


def registry() -> dict:
    return json.loads((EXT / "models.json").read_text(encoding="utf-8"))


def model(tag: str) -> dict:
    found = [m for m in registry()["models"] if m["tag"] == tag]
    if len(found) != 1:
        raise SystemExit(f"{tag!r} is not a model of the extension (extension/models.json)")
    return found[0]


# ------------------------------------------------------------------------------------------------ requests


def stage_sets(split: str, stages) -> dict[str, list]:
    """The requests of the named stages, built by the frozen study's own functions. On the held-out split they are the
    frozen study's own requests: free generation at the revised version in the four formats and at the earlier
    version in v1 and v3m, the free-form answers of its subsample, the default-format probes of the 632 items, the
    second controlled set in the benchmark's wording, and the sweep. On the development split (a rehearsal) the same
    functions build the same kinds of request from development topics and from the first controlled set. The stages
    "check" and "gate" have no set here.
    """
    topics = eligible_topics()
    items = cf.sample_items(topics, split)
    if split == "heldout":
        cf.check_against_frozen_benchmark(items, "heldout")
    gen = cf.gen_calls(items, FMT)
    build = {
        "gen": lambda: [c for c in gen if c.meta["v"] == 1],
        "gen0": lambda: [c for c in gen if c.meta["v"] == 0],
        # exploratory: the frozen study's subsample (12 items a position), answered as a free-form explanation that
        # ends with a decision line, reasoning off and no grammar: the way of answering nearest to how a model was trained
        "free": lambda: [c for c in cf.think_calls(items) if c.mode == "free"],
        "probes": lambda: cf.probe_set(items, "v1"),
        "controlled": lambda: cf.controlled_probes(True) if split == "heldout" else cf.r6.build(["full"], "d1")[::5],
        "sweep": lambda: cf.r2.build([t for t in topics if t.split == split], ["clinical_full"], True, "stratum"),
    }
    return {s: build[s]() for s in stages if s in build}


def request_sets(split: str, family: str) -> dict[str, list]:
    """The requests of one model, by stage: those of the stages registered for its family (extension/models.json)."""
    return stage_sets(split, registry()["stages"][family])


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
    and for a probe the prefill and the number of alternatives, for a call the frozen request with its frozen token
    limit. The candidate tokens of a probe and the token limit of a model are set by rules C1 and T1 and are not
    in it.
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

# an error of the server that the rule reads as "this template refuses the system role"
TEMPLATE_OR_ROLE = re.compile(r"template|\brole", re.IGNORECASE)


def system_rule(server, messages: list[dict]) -> dict:
    """S1. This model's own template renders a development prompt. If the system text and the user text each occur in it
    exactly once, the messages are sent as they are ("as_is"). If the server's error names the template or the role,
    or the system text is not rendered, the system text and a blank line go in front of the user turn for every
    request of this model ("merged"), and the merged prompt is rendered again: both texts must then occur exactly
    once. Any other error stops the run (an error of the second rendering is not caught), and so does any other
    count. A text is found by a slice of 60 characters from its middle third. Decided once for a model, on one
    development prompt. Returns the outcome, its reason, the counts and the prompt as the server renders it for
    this model.
    """
    system = next(m["content"] for m in messages if m["role"] == "system")
    user = [m["content"] for m in messages if m["role"] == "user"][-1]
    marks = {"system": system[len(system) // 3 : len(system) // 3 + 60], "user": user[len(user) // 3 : len(user) // 3 + 60]}
    once = {"system": 1, "user": 1}
    try:
        text = server.render(messages)
    except requests.HTTPError as e:
        body = e.response.text if e.response is not None else ""
        if not TEMPLATE_OR_ROLE.search(body):
            raise SystemExit(f"rule S1: the server answered the development prompt with an error that names neither the template nor the role: {body[:300]!r}") from e
        reason = f"the server's error names the template or the role: {body[:300]}"
    else:
        counts = {k: text.count(v) for k, v in marks.items()}
        if counts == once:
            return {"outcome": "as_is", "reason": "the system text and the user text are rendered once each", "counts": counts, "rendered": text}
        if counts != {"system": 0, "user": 1}:
            raise SystemExit(f"rule S1: the rendered development prompt holds the system text {counts['system']} times and the user text {counts['user']} times")
        reason = "the system text is not rendered"
    text = server.render(merge_system(messages))
    counts = {k: text.count(v) for k, v in marks.items()}
    if counts != once:
        raise SystemExit(f"rule S1: after merging, the rendered prompt holds the system text {counts['system']} times and the user text {counts['user']} times")
    return {"outcome": "merged", "reason": reason, "counts": counts, "rendered": text}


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


def pieces(base_url: str, text: str, special: bool = False) -> list[str]:
    """The pieces of ``text`` in this model's tokenizer, from the server's /tokenize; a piece that is not whole UTF-8
    comes as a list of bytes and is decoded. With ``special`` the text is tokenized as /completion tokenizes a
    prompt: the beginning-of-sequence token is added as the file says, and the text of a special token is read as
    that token.
    """
    body = {"content": text, "add_special": special, "parse_special": special, "with_pieces": True}
    r = requests.post(base_url.rstrip("/") + "/tokenize", json=body, timeout=120)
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
    is listed by id: it will then hold little probability on its candidates, and the gate counts that. Also listed
    by id: the probes whose candidate tokens are no longer the frozen names.
    """
    memo: dict = {}
    maps: collections.Counter = collections.Counter()
    unusable, changed = [], []
    for p in probes:
        unknown = [tok for tok in p.candidates.values() if tok not in LABEL_TEXT]
        if unknown:
            raise SystemExit(f"probe {p.probe_id}: candidate tokens {unknown} are not ones rule C1 knows")
        new = {label: first_token_after(base_url, p.prefill, LABEL_TEXT[tok], memo) for label, tok in p.candidates.items()}
        if None in new.values() or len(set(new.values())) < len(new):
            unusable.append(p.probe_id)
            continue
        if new != p.candidates:
            changed.append(p.probe_id)
        p.candidates = new
        maps[json.dumps(new, sort_keys=True, ensure_ascii=False)] += 1
    return {"rule": "C1", "maps": dict(maps), "unusable": len(unusable), "unusable_ids": unusable, "changed": len(changed), "changed_ids": changed}


# ------------------------------------------------------------------------------------------------ checks of the tokenizer (N8)


def token_checks(base_url: str, rendered: str, prefill: str, bos: str | None) -> dict:
    """N8, read off the tokenizer and not off an answer. The rendered prompt and a probe's prefill are tokenized as
    /completion tokenizes a probe; returned are the number of beginning-of-sequence tokens in it (``bos`` is the
    text of that token as /props reports it; None if the server reports none), and how the prefill's first tokens
    split after the generation prompt: the pieces on either side of the end of the generation prompt, whether that
    end is a token boundary, and the first pieces of the prefill tokenized alone.
    """
    prompt = pieces(base_url, rendered, special=True)
    whole = pieces(base_url, rendered + prefill, special=True)
    n = len(prompt)
    return {"bos_token": bos or None, "bos_count": whole.count(bos) if bos else None, "boundary_kept": whole[:n] == prompt,
            "around_the_boundary": whole[max(n - 3, 0) : n + 3], "prefill_alone": pieces(base_url, prefill)[:3]}  # fmt: skip


# ------------------------------------------------------------------------------------------------ rules T1 and N1


def apply_token_limit(calls: list[Call], factor: int, limit: int | None = None) -> None:
    """T1. The frozen token limits (160, 220, 280) were set for the MedGemma tokenizer. Under the grammar an answer ends
    by itself, so the limit only cuts an answer that another tokenizer writes in more tokens; for a model with
    another tokenizer every limit is multiplied by the factor registered for it (1 for MedGemma itself). A limit the
    registry gives for the free-form stage (``free_token_limit``) replaces that stage's limit instead.
    """
    for c in calls:
        c.max_tokens = limit if limit else c.max_tokens * factor


def require_neutral_sampler(settings: dict) -> None:
    """N1. A request of the frozen study sets temperature, seed, top-k and top-p and leaves the rest to the server,
    which takes defaults from the model file. Refuses unless the server reports every value that could move a greedy
    choice at its neutral value (``settings`` as experiments/confirm.py's server_settings returns them).
    """
    found = settings.get("default_sampler") or {}
    off = {k: found.get(k) for k, v in NEUTRAL_SAMPLER.items() if not (isinstance(found.get(k), (int, float)) and float(found[k]) == v)}
    if off:
        neutral = {k: NEUTRAL_SAMPLER[k] for k in off}
        raise SystemExit(f"rule N1: the server reports {off} where greedy decoding needs {neutral}; nothing is asked of this model")


# ------------------------------------------------------------------------------------------------ plan and lock


def sha_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def frozen_plan_hash() -> str:
    """The frozen study's plan hash, recomputed from its code, inputs and requests as they are now."""
    return cf.plan(eligible_topics(), "heldout", FMT)["sha256"]


def protocol_parts() -> tuple[str | None, str]:
    """The status paragraph of docs/EXTENSION_PROTOCOL.md, white space collapsed (None if there is none), and the text
    after it, exactly as written. The status paragraph is the first that begins "Status:". Paragraphs end at a blank
    line, and a line of spaces or tabs only is a blank line, as the frozen study's lock reads its protocol: so no
    paragraph can be joined to the status paragraph and left out of the plan. The plan hashes the text after it, so
    that writing the plan's hash into the status paragraph does not change the plan.
    """
    # paragraphs at the even places, the blank lines between them at the odd places
    parts = re.split(r"(\n[ \t]*\n)", PROTOCOL.read_text(encoding="utf-8"))
    for i in range(0, len(parts), 2):
        status = " ".join(parts[i].split())
        if status.startswith("Status:"):
            return status, "".join(parts[i + 2 :])
    return None, ""


def extension_plan() -> dict:
    """Everything the extension registers, and one hash of it. A plan with a file it covers missing has no hash."""
    missing = [f for f in (*CODE_FILES, *FROZEN_OUTPUTS) if not (ROOT / f).exists()]
    if missing:
        raise SystemExit(f"the extension's plan has no hash while files it covers are missing: {missing}")
    status, text = protocol_parts()
    if status is None:
        raise SystemExit("docs/EXTENSION_PROTOCOL.md has no status paragraph")
    reg = registry()
    digests = common_digest(stage_sets("heldout", {s for stages in reg["stages"].values() for s in stages}))
    body = {
        "frozen_plan_sha256": frozen_plan_hash(),
        "protocol_sha256": hashlib.sha256(text.encode("utf-8")).hexdigest(),  # the text after the status paragraph
        "format": FMT,
        "registry": reg,
        "requests": {family: {s: digests[s] for s in stages if s in digests} for family, stages in reg["stages"].items()},
        "gate": {**common_digest({"gate": gate_probes()})["gate"], "min_mass": MIN_MASS, "min_share_percent": MIN_SHARE_PERCENT, "min_probes": MIN_PROBES},
        "rules": {"candidates": "C1", "system_role": "S1", "token_limit": "T1", "greedy_decoding": "N1"},
        "frozen_outputs_sha256": {f: sha_file(ROOT / f) for f in FROZEN_OUTPUTS},
        "code_sha256": {f: sha_file(ROOT / f) for f in CODE_FILES},
    }
    return {"body": body, "sha256": hashlib.sha256(json.dumps(body, sort_keys=True).encode()).hexdigest()}


def registered_extension_hash() -> str | None:
    """The extension plan hash named in the status paragraph of docs/EXTENSION_PROTOCOL.md, if that paragraph says the
    protocol is frozen; None for a draft.
    """
    status, _ = protocol_parts()
    m = re.search(r"extension plan sha256 `([0-9a-f]{64})`", status or "")
    return m.group(1) if m and status.startswith("Status: **FROZEN**") else None


def require_extension_frozen(what: str, plan_hash: str) -> None:
    """Refuses unless the frozen study is reported and the extension's protocol is frozen under this plan hash."""
    lock.require_reported(what)
    named = registered_extension_hash()
    if named is None:
        raise SystemExit(f"{what}: docs/EXTENSION_PROTOCOL.md is a draft; nothing of the extension is asked of a model on reserved material")
    if named != plan_hash:
        raise SystemExit(f"{what}: the extension's plan is {plan_hash[:16]}…, the protocol names {named[:16]}…: code, models or requests changed after the freeze")


def require_locks(what: str, plan: dict) -> None:
    """Both locks on reserved material, checked before a server is contacted: the frozen study's protocol names the
    frozen plan as recomputed here (the frozen run loops check this again for every request), and the extension's
    protocol is frozen under the extension's plan computed here.
    """
    lock.require_frozen(what, plan["body"]["frozen_plan_sha256"])
    require_extension_frozen(what, plan["sha256"])
