"""The confirmatory pipeline (docs/PROTOCOL.md): one script, the same code for the rehearsal on development topics and
for the single run on held-out topics.

    python experiments/confirm.py --split dev --fmt v3m --stage plan
    python experiments/confirm.py --split dev --fmt v3m --stage items sweep probes seq recognition think

Stages (each resumable; each writes runs/confirm_<split>_<stage>_<model tag>.jsonl). The first three carry the
hypotheses and are run first; the analysis refuses to run until every planned call of theirs is present.

    items        free generation, fresh: the default format and the chosen format at the earlier and the revised
                 version; the control format and the generic reasoning-field format at the revised version
    sweep        threshold sweep on the full evidence of every topic, rule order varied within topic
    controlled   the second set of controlled intervals and its wording arms (no clinical topic; held-out run only)
    probes       teacher-forced probes at the revised version, the three formats
    seq          sequential revision with the model's own earlier answer in context, default and chosen format
    recognition  what does the notice change? One call per scenario
    think        on a stratified subsample at the revised version: reasoning mode (greedy), reasoning mode with the
                 model card's sampler, the unconstrained object (reasoning off, no grammar), and a free-form
                 explanation ending in a decision line (reasoning off, no grammar, no object)
    plan         print the sample and the number of calls; with --write, store the plan and its hash

The sample: one scenario for every eligible topic of the split, of one of the ten kinds with a single update. Topics
are taken in the order of a keyed hash and each receives the kind that has been given least often so far among those
it has. All four patients of the scenario are used.

What freezing binds. The plan hash covers, for every stage, every complete request that does not depend on a model
output (messages, text written into the response, grammar, token limit, decoding), the sequential requests built
with reference answers in place of the model's own, the SHA-256 of every source file that builds a prompt or
analyses a result, and the SHA-256 of the frozen benchmark file, against which the sampled scenarios are checked.
Held-out topics and the second set of controlled intervals are refused unless docs/PROTOCOL.md is marked frozen and
names this hash, and unless the server reports the build and the context size named in the plan. The held-out run
uses a cache file of its own.

Nothing here looks at a model output to decide what to run, with one exception stated in the protocol: the
sequential stage needs the model's own earlier answer, and an item whose earlier answer is invalid has no sequential
call (it counts as wrong).
"""

from __future__ import annotations

import argparse
import collections
import hashlib
import importlib.util
import json
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from clinrevise import conditions, lock, plans, render  # noqa: E402
from clinrevise.formats import CANDIDATES, FORMATS, free_form, with_format  # noqa: E402
from clinrevise.llm import KNOWN_MODELS, Cache, LlamaServer, open_append  # noqa: E402
from clinrevise.runner import N_PROBS, Call, Probe, _chat_kwargs, load_results, run_calls, run_probes  # noqa: E402
from clinrevise.topics import eligible_topics  # noqa: E402


def _load(name: str):
    spec = importlib.util.spec_from_file_location(f"{name}_experiment", ROOT / "experiments" / f"{name}.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


r2 = _load("r2_sweep")
r5 = _load("r5_recognition")
r6 = _load("r6_controlled")

SAMPLE_SEED = "clinrevise-confirm-v1"
KINDS10 = tuple(k for k in plans.KINDS if k not in ("chain", "reversal"))
CONTROL_FMT = "v3mn"  # the chosen format's text and adjacency of numbers, without the written condition
GENERIC_FMT = "v1r"  # the generic remedy of the literature on structured output: a free-text reasoning field first
WORDING_ARMS = ("v1b", "v1c", "v1s", "neutral")
THINK_PER_STRATUM = 12
THINK_MAX_TOKENS = 2400  # leaves room for the longest prompt under the over-estimate below
PLAIN_MAX_TOKENS = 400
FREE_MAX_TOKENS = 500
REASONING_FIELD_MAX_TOKENS = 280
THINK_SEED = 20261210
SAMPLER = {"temperature": 1.0, "top_p": 0.95, "top_k": 64, "seed": 20261210}  # the model card's recommended sampler
SERVER_BUILD = "b12774-171527522"
N_CTX = 4096
CHARS_PER_TOKEN = 2.6  # the smallest ratio among 288 development prompts is 2.79 (median 3.08): 2.6 over-estimates every length
CONFIRMATORY = ("items", "sweep", "controlled")
STAGES = (*CONFIRMATORY, "probes", "seq", "recognition", "think")
CODE_FILES = (
    *sorted(str(p.relative_to(ROOT)) for p in (ROOT / "src" / "clinrevise").glob("*.py")),
    "experiments/confirm.py", "experiments/r2_sweep.py", "experiments/r5_recognition.py", "experiments/r6_controlled.py",
    "analysis/confirm.py", "analysis/r6_controlled.py",
)  # fmt: skip


def sha_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def sample_items(topics, split: str) -> list:
    """One (topic, scenario) per eligible topic of the split; see the module docstring."""
    by: dict[int, dict] = collections.defaultdict(dict)
    for t, sc in plans.all_scenarios(topics, split=split, kinds=KINDS10):
        by[t.topic_id][sc.kind] = (t, sc)
    order = sorted((t for t in topics if t.split == split), key=lambda t: hashlib.sha256(f"{SAMPLE_SEED}|{t.topic_id}".encode()).hexdigest())
    counts: collections.Counter = collections.Counter()
    out = []
    for t in order:
        have = [k for k in KINDS10 if k in by[t.topic_id]]
        if not have:
            continue
        k = min(have, key=lambda k: (counts[k], KINDS10.index(k)))
        counts[k] += 1
        out.append(by[t.topic_id][k])
    return out


def check_against_frozen_benchmark(items, split: str) -> str:
    """The scenarios this script rebuilds must be the ones in the frozen file. Returns that file's SHA-256."""
    path = ROOT / "benchmark" / f"scenarios_{split}.jsonl"
    frozen = {}
    for line in open(path, encoding="utf-8"):
        s = json.loads(line)
        frozen[s["scenario_id"]] = s
    for _, sc in items:
        f = frozen[sc.scenario_id]
        mine = [(p.pid, p.stratum, p.threshold_pp, list(p.decisions)) for p in sc.patients]
        theirs = [(p["pid"], p["stratum"], p["threshold_pp"], p["decisions"]) for p in f["patients"]]
        rows = [[(a.arr_low_pp, a.arr_pp, a.arr_high_pp) for a in v.absolute] for v in sc.versions]
        frows = [[(a["arr_low_pp"], a["arr_pp"], a["arr_high_pp"]) for a in v["absolute"]] for v in f["versions"]]
        if mine != theirs or rows != frows:
            raise SystemExit(f"scenario {sc.scenario_id} rebuilt from the source differs from the frozen benchmark file")
    return sha_file(path)


def gen_calls(items, fmt: str) -> list[Call]:
    return (plans.calls_fresh(items, (0, 1)) + plans.calls_fresh(items, (0, 1), fmt=fmt, max_tokens=220)
            + plans.calls_fresh(items, (1,), fmt=CONTROL_FMT, max_tokens=220)
            + plans.calls_fresh(items, (1,), fmt=GENERIC_FMT, max_tokens=REASONING_FIELD_MAX_TOKENS))  # fmt: skip


def probe_set(items, fmt: str, versions=(1,)) -> list[Probe]:
    """Teacher-forced probes of one format. Ids follow the development runs (R1 for v1, R4 for the others)."""
    f = FORMATS[fmt]
    out = []
    for t, sc in items:
        order = conditions.rule_order_for(sc)
        for v in versions:
            for p in sc.patients:
                ref = render.reference_response(sc, p, v)
                msgs = conditions.fresh(t, sc, p, v, order=order)
                msgs = msgs if fmt == "v1" else with_format(msgs, f)
                base = plans.item_meta(sc, p, v, condition="fresh", level="L1", representation="named")
                base.pop("tables")
                base.update(truth=ref, fmt=fmt, stratum_label=plans.stratum_of(sc, p, v))
                for point in f.points:
                    pid = f"{sc.scenario_id}|{p.pid}|fresh|v{v}|L1|named|" + ("" if fmt == "v1" else f"{fmt}|") + f"probe:{point}"
                    out.append(Probe(pid, msgs, f.prefix(ref, point), CANDIDATES[point], {**base, "field": point}))
    return out


def all_probes(items, fmt: str, v1_only: bool = False) -> list[Probe]:
    return probe_set(items, "v1") + ([] if v1_only else probe_set(items, fmt) + probe_set(items, CONTROL_FMT))


def seq_calls(items, fmt: str, earlier) -> list[Call]:
    """``earlier(format name, sc, p)`` gives the earlier turns as a list of texts, or None for no call."""
    calls = []
    for f, mt in (("v1", 160), (fmt, 220)):
        calls += plans.calls_sequential(items, lambda sc, p, f=f: earlier(f, sc, p), condition="seq_own", fmt=f, max_tokens=mt)
    return calls


def recognition_jobs(items) -> list[tuple[str, list[dict], dict]]:
    """(id, messages, row without the answer): the notice as the sequential prompts show it, with study identifiers."""
    jobs = []
    for t, sc in items:
        u = sc.updates[0]
        table = render.dossier(t, sc.versions[0], "L3", True)
        note = render.notice(sc, 0, t, True)
        msgs = [{"role": "system", "content": render.SYSTEM_PROMPT}, {"role": "user", "content": f"{table}\n\n{note}\n\n{r5.QUESTION}"}]
        truth = {"kind": r5.KIND[u.action], "studies": sorted(u.sids) if u.changes_evidence else [], "changes_evidence": u.changes_evidence}
        jobs.append((f"{sc.scenario_id}|recognition|ids", msgs,
                     {"scenario_id": sc.scenario_id, "topic_id": sc.topic_id, "cluster": sc.cluster, "split": sc.split, "kind": sc.kind, "truth": truth}))  # fmt: skip
    return jobs


def _one(t, sc, p, stratum: str, mode: str, max_tokens: int, arm: str, fmt: str = "v1") -> Call:
    c = next(c for c in plans.calls_fresh([(t, sc)], (1,), mode=mode, max_tokens=max_tokens, fmt=fmt) if c.meta["pid"] == p.pid)
    c.meta["stratum_label"] = stratum
    c.meta["arm"] = arm
    return c


def think_calls(items, per_stratum: int = THINK_PER_STRATUM) -> list[Call]:
    """Four answers to each sampled item: reasoning (greedy), reasoning (sampler), the same object without a grammar,
    and a free-form explanation that ends with a decision line (reasoning off). The structured formats, the one
    with a generic reasoning field among them, are answered for every item in the items stage.
    """
    out = []
    for k, t, sc, p in plans.stratified_sample(items, per_stratum, v=1, seed=THINK_SEED, max_per_topic=2):
        greedy = _one(t, sc, p, k, "think", THINK_MAX_TOKENS, "reasoning")
        sampled = _one(t, sc, p, k, "think", THINK_MAX_TOKENS, "reasoning, model card sampler")
        sampled.call_id += "|sampled"
        sampled.sampler = dict(SAMPLER)
        plain = _one(t, sc, p, k, "plain", PLAIN_MAX_TOKENS, "unconstrained")
        free = _one(t, sc, p, k, "free", FREE_MAX_TOKENS, "free-form explanation, reasoning off")
        free.messages = free_form(free.messages)
        out += [greedy, sampled, plain, free]
    return out


def controlled_probes(v1_only: bool = False) -> list[Probe]:
    """The second set of controlled intervals.

    Main model: the benchmark's wording with and without the point estimate (all three steps), and the four wording
    arms (the two comparisons; the decision step is not probed in the arms). Control models: the benchmark's wording
    with the point estimate only.
    """
    if v1_only:
        return r6.build(["full"], "d2")
    out = r6.build(["full", "interval"], "d2")
    for w in WORDING_ARMS:
        out += [p for p in r6.build_wording(w, "d2") if p.meta["field"] != "decision"]
    return out


def digest(pairs) -> str:
    """One hash over (id, complete request) pairs, in the order of the ids."""
    h = hashlib.sha256()
    for key, body in sorted(pairs, key=lambda x: x[0]):
        h.update(json.dumps([key, body], sort_keys=True, ensure_ascii=False).encode("utf-8"))
    return h.hexdigest()


def call_body(c: Call) -> dict:
    return {"messages": c.messages, "request": _chat_kwargs(c)}


def probe_body(p: Probe) -> dict:
    return {"messages": p.messages, "prefill": p.prefill, "candidates": p.candidates, "n_probs": N_PROBS}


def n_chars(messages: list[dict]) -> int:
    return sum(len(m["content"]) for m in messages)


def est_tokens(messages: list[dict]) -> int:
    """An upper estimate of the prompt length without a tokenizer."""
    return int(n_chars(messages) / CHARS_PER_TOKEN) + 1


def reference_earlier(f: str, sc, p) -> list[str]:
    return [FORMATS[f].text(render.reference_response(sc, p, 0))]


def plan(topics, split: str, fmt: str, think_per_stratum: int = THINK_PER_STRATUM) -> dict:
    items = sample_items(topics, split)
    bench_sha = check_against_frozen_benchmark(items, split)
    ts = [t for t in topics if t.split == split]
    gen = gen_calls(items, fmt)
    probes = all_probes(items, fmt)
    rec = recognition_jobs(items)
    think = think_calls(items, think_per_stratum)
    sweep = r2.build(ts, ["clinical_full"], True, "stratum")
    seq_ref = seq_calls(items, fmt, reference_earlier)
    stages = {
        "items": {"n": len(gen), "requests": digest((c.call_id, call_body(c)) for c in gen)},
        "sweep": {"n": len(sweep), "requests": digest((p.probe_id, probe_body(p)) for p in sweep)},
        "probes": {"n": len(probes), "requests": digest((p.probe_id, probe_body(p)) for p in probes)},
        "seq": {"n_at_most": len(seq_ref), "requests_with_reference_earlier_answers": digest((c.call_id, call_body(c)) for c in seq_ref)},
        "recognition": {"n": len(rec), "requests": digest((j[0], {"messages": j[1], "max_tokens": 80, "grammar": r5.GRAMMAR}) for j in rec)},
        "think": {"n": len(think), "requests": digest((c.call_id, call_body(c)) for c in think)},
    }
    if split == "heldout":
        ctl = controlled_probes()
        stages["controlled"] = {"n": len(ctl), "requests": digest((p.probe_id, probe_body(p)) for p in ctl)}
    # length check without a tokenizer: characters over a ratio lower than any development prompt's
    longest = {
        "fresh": max(est_tokens(c.messages) for c in gen), "sequential": max(est_tokens(c.messages) for c in seq_ref),
        "reasoning": max((est_tokens(c.messages) for c in think), default=0), "recognition": max(est_tokens(j[1]) for j in rec),
    }  # fmt: skip
    room = {"fresh": N_CTX - REASONING_FIELD_MAX_TOKENS - 20, "sequential": N_CTX - 240, "reasoning": N_CTX - THINK_MAX_TOKENS - 20, "recognition": N_CTX - 100}
    too_long = {k: v for k, v in longest.items() if v > room[k]}
    patients = [(sc.scenario_id, p.pid, p.role, plans.stratum_of(sc, p, 1), p.decisions[1]) for _, sc in items for p in sc.patients]
    body = {
        "split": split, "format": fmt, "control_format": CONTROL_FMT, "generic_format": GENERIC_FMT, "sample_seed": SAMPLE_SEED,
        "think": [think_per_stratum, THINK_MAX_TOKENS, PLAIN_MAX_TOKENS, FREE_MAX_TOKENS, REASONING_FIELD_MAX_TOKENS, THINK_SEED, SAMPLER],
        "scenarios": sorted(sc.scenario_id for _, sc in items), "stages": stages, "benchmark_sha256": bench_sha,
        "code_sha256": {f: sha_file(ROOT / f) for f in CODE_FILES},
        "model": {"file": "medgemma-2-E4B-it-Q4_K_M.gguf", "sha256": KNOWN_MODELS["medgemma-2-E4B-it-Q4_K_M.gguf"][0],
                  "server_build": SERVER_BUILD, "n_ctx": N_CTX},  # fmt: skip
    }
    short = lambda d: str(d).replace("Decision.", "").replace("FAVOUR_", "").replace("_EVIDENCE", "").lower()  # noqa: E731
    return {
        "sha256": hashlib.sha256(json.dumps(body, sort_keys=True).encode()).hexdigest(),
        "split": split, "format": fmt, "topics": len(ts), "clusters": len({t.cluster for t in ts}),
        "scenarios": len(items), "patients": len(patients),
        "topics_without_a_single_update_scenario": sorted({t.topic_id for t in ts} - {t.topic_id for t, _ in items}),
        "kinds": dict(sorted(collections.Counter(sc.kind for _, sc in items).items())),
        "roles_at_revised_version": dict(collections.Counter(r for _, _, r, _, _ in patients)),
        "strata_at_revised_version": dict(sorted(collections.Counter(s for _, _, _, s, _ in patients).items())),
        "reference_decisions_at_revised_version": dict(collections.Counter(short(d) for *_, d in patients)),
        "calls": {k: v.get("n", v.get("n_at_most")) for k, v in stages.items()},
        "longest_prompt_estimated_tokens": longest, "room": room, "too_long": too_long,
        "body": body,
    }  # fmt: skip


def log_start(split: str, tag: str, stage: str, digest_: str) -> None:
    try:
        head = subprocess.run(["git", "-C", str(ROOT), "rev-parse", "HEAD"], capture_output=True, text=True, timeout=20).stdout.strip()
    except Exception:  # noqa: BLE001 - the commit is a convenience in this log, not a condition of the run
        head = "unknown"
    with open_append(ROOT / "runs" / f"confirm_{split}_runinfo_{tag}.jsonl") as fh:
        fh.write(json.dumps({"stage": stage, "plan_sha256": digest_, "git_head": head, "started": time.strftime("%Y-%m-%d %H:%M:%S")}) + "\n")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", type=int, default=8089)
    ap.add_argument("--model", default=str(ROOT.parent / "models" / "medgemma-2-E4B-it-Q4_K_M.gguf"))
    ap.add_argument("--tag", default="medgemma2-e4b-q4km")
    ap.add_argument("--split", required=True, choices=["dev", "heldout"])
    ap.add_argument("--stage", nargs="+", required=True, choices=["plan", *STAGES])
    ap.add_argument("--fmt", required=True, help="the format chosen by the rule in formats.py (the default and the control format are always run beside it)")
    ap.add_argument("--write", action="store_true", help="with --stage plan: store benchmark/confirm_plan_<split>.json")
    ap.add_argument("--v1-only", action="store_true",
                    help="for the control models: probes of the default format only, controlled intervals in the benchmark's wording with the point estimate only")  # fmt: skip
    ap.add_argument("--think-per-stratum", type=int, default=THINK_PER_STRATUM,
                    help="rehearsal only: a smaller reasoning subsample; the held-out run uses the value fixed in this file")  # fmt: skip
    args = ap.parse_args()
    if args.fmt in ("v1", GENERIC_FMT, CONTROL_FMT) or args.fmt not in FORMATS:
        raise SystemExit("--fmt must name a candidate format (not the default, not the control)")
    if args.split == "heldout" and args.think_per_stratum != THINK_PER_STRATUM:
        raise SystemExit("the size of the reasoning subsample is fixed for the held-out run")

    topics = eligible_topics()
    pl = plan(topics, args.split, args.fmt, args.think_per_stratum)
    if "plan" in args.stage:
        print(json.dumps({k: v for k, v in pl.items() if k != "body"}, indent=1))
        if args.write:
            out = ROOT / "benchmark" / f"confirm_plan_{args.split}.json"
            out.write_text(json.dumps(pl, indent=1, sort_keys=True) + "\n")
            print(f"written {out}")
    run = [s for s in args.stage if s != "plan"]
    if not run:
        return
    if pl["too_long"]:
        raise SystemExit(f"prompts that may not fit the context: {pl['too_long']} (room {pl['room']}). Nothing is run.")
    if "controlled" in run and args.split != "heldout":
        raise SystemExit("the second set of controlled intervals has no development version: it is run once, with the "
                         "held-out stages, after the protocol is frozen")  # fmt: skip
    if args.split == "heldout":
        lock.require_frozen("the held-out stages", pl["sha256"])

    name = Path(args.model).name
    cache = Cache(ROOT / "runs" / "cache" / f"{args.tag}_confirm_{args.split}.jsonl")
    server = LlamaServer.connect(f"http://127.0.0.1:{args.port}", args.model, args.tag, cache, sha256=KNOWN_MODELS[name][0])
    if server.identity.server_build != SERVER_BUILD or server.identity.n_ctx != N_CTX:
        raise SystemExit(f"the server reports build {server.identity.server_build!r} and context {server.identity.n_ctx}; "
                         f"the plan names {SERVER_BUILD!r} and {N_CTX}")  # fmt: skip
    print("model:", json.dumps(server.identity.__dict__), "| plan", pl["sha256"][:16], flush=True)
    items = sample_items(topics, args.split)
    path = lambda stage: ROOT / "runs" / f"confirm_{args.split}_{stage}_{args.tag}.jsonl"  # noqa: E731

    for stage in [s for s in STAGES if s in run]:  # always in the fixed order, the confirmatory stages first
        print(f"=== stage {stage}", flush=True)
        log_start(args.split, args.tag, stage, pl["sha256"])
        if stage == "items":
            run_calls(server, gen_calls(items, args.fmt), path("items"))
        elif stage == "sweep":
            run_probes(server, r2.build([t for t in topics if t.split == args.split], ["clinical_full"], True, "stratum"), path("sweep"))
        elif stage == "controlled":
            run_probes(server, controlled_probes(args.v1_only), ROOT / "runs" / f"confirm_controlled_{args.tag}.jsonl")
        elif stage == "probes":
            run_probes(server, all_probes(items, args.fmt, args.v1_only), path("probes"))
        elif stage == "seq":
            fresh = load_results(path("items"))

            def own(f: str, sc, p, fresh=fresh) -> list[str] | None:
                r = fresh.get(f"{sc.scenario_id}|{p.pid}|fresh|v0|L1|named|struct" + ("" if f == "v1" else f"|{f}"))
                return [r["content"].strip()] if r and r["valid"] else None

            calls = seq_calls(items, args.fmt, own)
            print(f"sequential calls {len(calls)} of at most {2 * pl['patients']}", flush=True)
            run_calls(server, calls, path("seq"))
        elif stage == "recognition":
            out = path("recognition")
            done = load_results(out)
            jobs = sorted((j for j in recognition_jobs(items) if j[0] not in done), key=lambda j: j[1][1]["content"])
            with open_append(out) as fh:
                for cid, msgs, row in jobs:
                    r = server.chat(msgs, max_tokens=80, extra={"grammar": r5.GRAMMAR})
                    try:
                        o = json.loads(r["content"])
                    except json.JSONDecodeError:
                        o = None
                    row = {"call_id": cid, **row, "resp": o, "valid": o is not None, "content": r["content"],
                           "changes_ok": bool(o) and o["changes_evidence"] == row["truth"]["changes_evidence"],
                           "kind_ok": bool(o) and o["kind"] == row["truth"]["kind"],
                           "prompt_tokens": (r.get("usage") or {}).get("prompt_tokens"), "gen_tokens": (r.get("usage") or {}).get("completion_tokens"),
                           "wall_s": r.get("wall_s"), "cached": r["cached"], "key": r["key"]}  # fmt: skip
                    fh.write(json.dumps(row, ensure_ascii=False) + "\n")
                    fh.flush()
            print(f"recognition calls run {len(jobs)}", flush=True)
        elif stage == "think":
            run_calls(server, think_calls(items, args.think_per_stratum), path("think"), every=5)
    print("done", flush=True)


if __name__ == "__main__":
    main()
