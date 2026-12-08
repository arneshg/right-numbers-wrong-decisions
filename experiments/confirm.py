"""The confirmatory pipeline (docs/PROTOCOL.md): one script, the same code for the rehearsal on development topics and
for the single run on held-out topics.

    python experiments/confirm.py --split dev --stage plan
    python experiments/confirm.py --split dev --stage items seq probes recognition think sweep controlled

Stages (each resumable; each writes runs/confirm_<split>_<stage>_<model tag>.jsonl)

    plan         print the sample and the number of calls; with --write, store the plan and its hash
    items        free generation, fresh, at the earlier and the revised version: default format and the chosen format
    seq          sequential revision with the model's own earlier response in context, both formats (needs `items`)
    probes       teacher-forced probes of both formats at the revised version
    recognition  what does the notice change? One call per scenario; the triage step of selective revision
    think        reasoning mode on a stratified subsample of the revised-version items
    sweep        threshold sweep on the full evidence of every topic, rule order varied within topic
    controlled   the second set of controlled intervals (no clinical topic; run once, with the held-out stages)

The sample: one scenario for every eligible topic of the split, of one of the ten kinds with a single update. Topics
are taken in the order of a keyed hash and each receives the kind that has been given least often so far among those
it has, so that kinds are as equally frequent as their availability allows. All four patients of the scenario are
used.

Held-out topics are refused unless docs/PROTOCOL.md is marked frozen and contains the hash of the plan this script
computes. Nothing in this file looks at a model output to decide what to run, with one exception stated in the
protocol: the sequential stage needs the model's own earlier response, and an item whose earlier response is invalid
has no sequential call (it is counted as wrong in the analysis).
"""

from __future__ import annotations

import argparse
import collections
import hashlib
import importlib.util
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from clinrevise import conditions, plans, render  # noqa: E402
from clinrevise.formats import CANDIDATES, FORMATS, with_format  # noqa: E402
from clinrevise.llm import KNOWN_MODELS, Cache, LlamaServer  # noqa: E402
from clinrevise.runner import Call, Probe, load_results, run_calls, run_probes  # noqa: E402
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
THINK_PER_STRATUM = 12
THINK_MAX_TOKENS = 2500
THINK_SEED = 20261210
STAGES = ("items", "seq", "probes", "recognition", "think", "sweep", "controlled")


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


def gen_calls(items, fmt: str) -> list[Call]:
    return plans.calls_fresh(items, (0, 1)) + plans.calls_fresh(items, (0, 1), fmt=fmt, max_tokens=220)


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
                     {"scenario_id": sc.scenario_id, "topic_id": sc.topic_id, "cluster": sc.cluster, "kind": sc.kind, "truth": truth}))  # fmt: skip
    return jobs


def own_earlier_turn(fresh: dict, suffix: str):
    """The model's own response at the earlier version, or None where it was invalid (no sequential call then)."""

    def own(sc, p):
        r = fresh.get(f"{sc.scenario_id}|{p.pid}|fresh|v0|L1|named|struct{suffix}")
        return [r["content"].strip()] if r and r["valid"] else None

    return own


def think_calls(items, per_stratum: int = THINK_PER_STRATUM) -> list[Call]:
    sample = plans.stratified_sample(items, per_stratum, v=1, seed=THINK_SEED, max_per_topic=2)
    out = []
    for k, t, sc, p in sample:
        c = next(c for c in plans.calls_fresh([(t, sc)], (1,), mode="think", max_tokens=THINK_MAX_TOKENS) if c.meta["pid"] == p.pid)
        c.meta["stratum_label"] = k
        out.append(c)
    return out


def plan(topics, split: str, fmt: str, think_per_stratum: int = THINK_PER_STRATUM) -> dict:
    items = sample_items(topics, split)
    ts = [t for t in topics if t.split == split]
    ids = {
        "items": sorted(c.call_id for c in gen_calls(items, fmt)),
        "probes": sorted(p.probe_id for f in ("v1", fmt) for p in probe_set(items, f)),
        "recognition": sorted(j[0] for j in recognition_jobs(items)),
        "think": sorted(c.call_id for c in think_calls(items, think_per_stratum)),
        "sweep": sorted(p.probe_id for p in r2.build(ts, ["clinical_full"], True, "stratum")),
        "controlled": sorted(p.probe_id for p in r6.build(["full", "interval"], "d2")),
    }
    patients = [(sc.scenario_id, p.pid, p.role, plans.stratum_of(sc, p, 1)) for _, sc in items for p in sc.patients]
    body = {
        "split": split, "format": fmt, "sample_seed": SAMPLE_SEED, "think": [think_per_stratum, THINK_MAX_TOKENS, THINK_SEED],
        "scenarios": sorted(sc.scenario_id for _, sc in items), "ids": ids,
    }  # fmt: skip
    digest = hashlib.sha256(json.dumps(body, sort_keys=True).encode()).hexdigest()
    return {
        "sha256": digest, "split": split, "format": fmt, "topics": len(ts), "clusters": len({t.cluster for t in ts}),
        "scenarios": len(items), "patients": len(patients),
        "kinds": dict(sorted(collections.Counter(sc.kind for _, sc in items).items())),
        "roles_at_revised_version": dict(collections.Counter(r for _, _, r, _ in patients)),
        "strata_at_revised_version": dict(sorted(collections.Counter(s for _, _, _, s in patients).items())),
        "calls": {k: len(v) for k, v in ids.items()} | {"seq (at most)": 2 * len(patients)},
        "body": body,
    }  # fmt: skip


def require_frozen(digest: str) -> None:
    text = (ROOT / "docs" / "PROTOCOL.md").read_text() if (ROOT / "docs" / "PROTOCOL.md").exists() else ""
    if "Status: **FROZEN**" not in text or digest not in text:
        raise SystemExit(
            "held-out topics are locked: docs/PROTOCOL.md must be marked 'Status: **FROZEN**' and contain the hash of this plan\n"
            f"(plan sha256 {digest}). Run the rehearsal with --split dev."
        )


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", type=int, default=8089)
    ap.add_argument("--model", default=str(ROOT.parent / "models" / "medgemma-2-E4B-it-Q4_K_M.gguf"))
    ap.add_argument("--tag", default="medgemma2-e4b-q4km")
    ap.add_argument("--split", required=True, choices=["dev", "heldout"])
    ap.add_argument("--stage", nargs="+", required=True, choices=["plan", *STAGES])
    ap.add_argument("--fmt", required=True, help="the format chosen by the rule in formats.py (the default format is always run beside it)")
    ap.add_argument("--write", action="store_true", help="with --stage plan: store benchmark/confirm_plan_<split>.json")
    ap.add_argument("--think-per-stratum", type=int, default=THINK_PER_STRATUM,
                    help="rehearsal only: a smaller reasoning subsample; the held-out run uses the value fixed in this file")  # fmt: skip
    args = ap.parse_args()
    if args.fmt == "v1" or args.fmt not in FORMATS:
        raise SystemExit("--fmt must name a format other than the default")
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
    if args.split == "heldout":
        require_frozen(pl["sha256"])
    if "controlled" in run and args.split != "heldout":
        raise SystemExit("the second set of controlled intervals has no development version: it is run once, with the "
                         "held-out stages, after the protocol is frozen")  # fmt: skip

    sha = KNOWN_MODELS[Path(args.model).name][0]
    cache = Cache(ROOT / "runs" / "cache" / f"{args.tag}.jsonl")
    server = LlamaServer.connect(f"http://127.0.0.1:{args.port}", args.model, args.tag, cache, sha256=sha)
    print("model:", json.dumps(server.identity.__dict__), "| plan", pl["sha256"][:16], flush=True)
    items = sample_items(topics, args.split)
    path = lambda stage: ROOT / "runs" / f"confirm_{args.split}_{stage}_{args.tag}.jsonl"  # noqa: E731

    for stage in run:
        print(f"=== stage {stage}", flush=True)
        if stage == "items":
            run_calls(server, gen_calls(items, args.fmt), path("items"))
        elif stage == "seq":
            fresh = load_results(path("items"))
            calls = []
            for fmt, mt, sfx in (("v1", 160, ""), (args.fmt, 220, f"|{args.fmt}")):
                calls += plans.calls_sequential(items, own_earlier_turn(fresh, sfx), condition="seq_own", fmt=fmt, max_tokens=mt)
            print(f"sequential calls {len(calls)} of at most {2 * pl['patients']}", flush=True)
            run_calls(server, calls, path("seq"))
        elif stage == "probes":
            run_probes(server, probe_set(items, "v1") + probe_set(items, args.fmt), path("probes"))
        elif stage == "recognition":
            out = path("recognition")
            done = load_results(out)
            jobs = sorted((j for j in recognition_jobs(items) if j[0] not in done), key=lambda j: j[1][1]["content"])
            with open(out, "a", encoding="utf-8") as fh:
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
        elif stage == "sweep":
            ts = [t for t in topics if t.split == args.split]
            run_probes(server, r2.build(ts, ["clinical_full"], True, "stratum"), path("sweep"))
        elif stage == "controlled":
            run_probes(server, r6.build(["full", "interval"], "d2"), ROOT / "runs" / f"confirm_controlled_{args.tag}.jsonl")
    print("done", flush=True)


if __name__ == "__main__":
    main()
