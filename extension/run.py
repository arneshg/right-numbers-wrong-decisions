"""Runs the extension's stages for one model against a llama-server that serves it (docs/EXTENSION_PROTOCOL.md).

    python extension/run.py --stage plan [--write]
    python extension/run.py --tag <tag> --model <file.gguf> --split dev --stage check gate probes controlled gen
    python extension/run.py --tag <tag> --model <file.gguf> --split heldout --stage check gate probes controlled gen [gen0 sweep]

Stages run in this order, whatever order is given:

    plan        prints the extension's plan and its hash; with --write stores extension/plan.json. No model.
    check       the server serves the registered file under the registered build and context; rules S1 (system role)
                and C1 (candidate tokens) are worked out on development prompts and recorded. No answer is read.
    gate        the frozen study's development gate, 1,001 probes, with this model's candidate tokens; the verdict
                is written to extension/results/gate_<tag>.json.
    probes, controlled, sweep
                teacher-forced probes. On the held-out split they run only after the gate's verdict PASS.
    gen, gen0   free generation: the revised version in the four formats; the earlier version in v1 and v3m (MedGemma
                only). They do not depend on the gate, which checks a property of the probes.
    free        exploratory: a free-form explanation ending in a decision line, on the frozen study's subsample.

The development split is a rehearsal and needs no freeze. On the held-out split every stage refuses unless the
frozen study is reported and docs/EXTENSION_PROTOCOL.md is frozen under the plan hash computed here; the frozen run
loops then check the frozen study's own plan hash once more. Every stage resumes from the rows already written.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import subprocess
import time
from pathlib import Path

import common
from common import RESULTS, ROOT, RUNS, cf

from clinrevise.llm import Cache, LlamaServer, open_append, sha256_file
from clinrevise.runner import Probe, load_results, run_calls, run_probes

ORDER = ("check", "gate", "probes", "controlled", "sweep", "gen", "gen0", "free")
PROBE_STAGES = ("probes", "controlled", "sweep")
MIN_MASS, MIN_SHARE_PERCENT, MIN_PROBES = 0.90, 99, 100  # the frozen gate's criterion (scripts/control_gate.py)


def gate_verdict(rows: list[dict]) -> dict:
    """PASS if there are at least 100 probes and at least 99% of them hold at least 0.90 of the next-token probability
    on their candidate tokens: the rule of scripts/control_gate.py, on rows of this model.
    """
    n = len(rows)
    ok = sum(1 for r in rows if isinstance(r.get("p_candidates"), (int, float)) and r["p_candidates"] >= MIN_MASS)
    passed = n >= MIN_PROBES and ok * 100 >= MIN_SHARE_PERCENT * n
    return {"verdict": "PASS" if passed else "FAIL", "n_probes": n, "n_meeting": ok, "share": round(ok / n, 4) if n else None,
            "smallest_p_candidates": min((r.get("p_candidates") or 0.0 for r in rows), default=None),
            "thresholds": {"p_candidates_at_least": MIN_MASS, "share_at_least": MIN_SHARE_PERCENT / 100, "probes_at_least": MIN_PROBES}}  # fmt: skip


def git_head() -> str:
    try:
        return subprocess.run(["git", "-C", str(ROOT), "rev-parse", "HEAD"], capture_output=True, text=True, timeout=20).stdout.strip() or "unknown"
    except Exception:  # noqa: BLE001 - a convenience in the log, not a condition of the run
        return "unknown"


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--stage", nargs="+", required=True, choices=("plan", *ORDER))
    ap.add_argument("--tag")
    ap.add_argument("--model", help="the GGUF file the server serves")
    ap.add_argument("--split", choices=("dev", "heldout"), default="dev")
    ap.add_argument("--port", type=int, default=8089)
    ap.add_argument("--write", action="store_true", help="with --stage plan: store extension/plan.json")
    ap.add_argument("--limit", type=int, help="development only: about N requests of each stage, spread evenly over its list (a smoke run)")
    args = ap.parse_args()

    if "plan" in args.stage:
        plan = common.extension_plan()
        print(json.dumps({k: v for k, v in plan["body"].items() if k != "models"}, indent=1)[:4000])
        print(f"extension plan sha256 {plan['sha256']}; the protocol names {common.registered_extension_hash()}")
        if args.write:
            (common.EXT / "plan.json").write_text(json.dumps(plan, indent=1) + "\n", encoding="utf-8")
        return
    if not args.tag or not args.model:
        raise SystemExit("--tag and --model are needed for every stage but plan")
    if args.limit and args.split != "dev":
        raise SystemExit("--limit is for development smoke runs only")

    reg, m = common.registry(), common.model(args.tag)
    name = Path(args.model).name
    if name != (m.get("save_as") or m["file"]):
        raise SystemExit(f"{name} is not the file registered for {args.tag} ({m.get('save_as') or m['file']})")
    sha = sha256_file(args.model)
    if m["sha256"] is not None and sha != m["sha256"]:
        raise SystemExit(f"{name}: SHA-256 {sha[:16]}… is not the registered {m['sha256'][:16]}…")

    plan_hash = None
    ext_hash = None
    if args.split == "heldout":
        ext = common.extension_plan()
        ext_hash = ext["sha256"]
        common.require_extension_frozen("the extension's held-out stages", ext_hash)
        plan_hash = ext["body"]["frozen_plan_sha256"]

    url = f"http://127.0.0.1:{args.port}"
    cache = Cache(RUNS / "cache" / f"{args.tag}_{args.split}.jsonl")
    server = LlamaServer.connect(url, args.model, args.tag, cache, sha256=sha)
    if server.identity.server_build != reg["server_build"] or server.identity.n_ctx != reg["n_ctx"]:
        raise SystemExit(f"the server reports build {server.identity.server_build!r} and context {server.identity.n_ctx}; registered are {reg['server_build']!r} and {reg['n_ctx']}")

    sets = common.request_sets(args.split, m["family"])
    gate = common.gate_probes()
    wanted = [s for s in ORDER if s in args.stage]
    for s in wanted:
        if s not in ("check", "gate") and s not in sets:
            raise SystemExit(f"stage {s} is not part of this model's requests on the {args.split} split")
    if args.limit:
        sets = {k: v[:: max(1, len(v) // args.limit)][: args.limit] for k, v in sets.items()}

    # S1, on a development prompt, then on every request of this model
    s1 = common.system_rule(server, gate[0].messages)
    if s1 == "merged":
        for x in [*gate, *[x for xs in sets.values() for x in xs]]:
            x.messages = common.merge_system(x.messages)
    # C1, for the gate and for the probe stages that were asked for; T1 for the calls
    c1 = {"gate": common.apply_candidates(url, gate)}
    for s in PROBE_STAGES:
        if s in wanted:
            c1[s] = common.apply_candidates(url, sets[s])
    for s in ("gen", "gen0", "free"):
        if s in sets:
            common.apply_token_limit(sets[s], m["token_limit_factor"])

    settings = cf.server_settings(server)
    info = {"tag": args.tag, "split": args.split, "stages": wanted, "started": time.strftime("%Y-%m-%d %H:%M:%S"), "git_head": git_head(),
            "model_file": name, "model_file_sha256": sha, "extension_plan_sha256": ext_hash, "frozen_plan_sha256": plan_hash,
            "server": settings, "identity": server.identity.__dict__, "system_role": s1, "candidates": c1,
            "token_limit_factor": m["token_limit_factor"], "site": reg["site"]}  # fmt: skip
    RUNS.mkdir(parents=True, exist_ok=True)
    RESULTS.mkdir(parents=True, exist_ok=True)
    with open_append(RUNS / f"runinfo_{args.tag}.jsonl") as fh:
        fh.write(json.dumps(info, ensure_ascii=False) + "\n")
    print(f"model {args.tag}: file {name} ({sha[:12]}…), build {server.identity.server_build}, system role {s1}, "
          f"candidate maps of the gate {c1['gate']['maps']}, unusable {c1['gate']['unusable']}", flush=True)  # fmt: skip

    gate_file = RESULTS / f"gate_{args.tag}.json"
    for s in wanted:
        print(f"=== stage {s}", flush=True)
        if s == "check":
            rendered = server.render(gate[0].messages)
            check = {**info, "rendered_prompt_sha256": hashlib.sha256(rendered.encode()).hexdigest(), "rendered_prompt_head": rendered[:500],
                     "rendered_prompt_tail": rendered[-300:], "prefill_example": gate[0].prefill[-80:],
                     "requests": {k: len(v) for k, v in sets.items()}, "gate_probes": len(gate)}  # fmt: skip
            (RESULTS / f"check_{args.tag}.json").write_text(json.dumps(check, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
        elif s == "gate":
            rows = list(run_probes(server, gate, RUNS / f"gate_{args.tag}.jsonl").values())
            verdict = {"tag": args.tag, **gate_verdict(rows), "candidates": c1["gate"], "system_role": s1, "time": time.strftime("%Y-%m-%d %H:%M:%S")}
            gate_file.write_text(json.dumps(verdict, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
            print(f"gate {args.tag}: {verdict['verdict']} ({verdict['n_meeting']} of {verdict['n_probes']} probes hold at least {MIN_MASS} on the candidate tokens)", flush=True)
        elif s in PROBE_STAGES:
            if args.split == "heldout":
                verdict = json.loads(gate_file.read_text(encoding="utf-8"))["verdict"] if gate_file.exists() else "missing"
                if verdict != "PASS":
                    print(f"stage {s} not run: the gate's verdict for {args.tag} is {verdict}", flush=True)
                    continue
            assert all(isinstance(x, Probe) for x in sets[s])
            run_probes(server, sets[s], RUNS / f"{args.split}_{s}_{args.tag}.jsonl", plan_hash=plan_hash)
        else:
            out = RUNS / f"{args.split}_{s}_{args.tag}.jsonl"
            run_calls(server, sets[s], out, plan_hash=plan_hash)
            rows = [r for r in load_results(out).values()]
            cut = sum(1 for r in rows if r.get("finish_reason") == "length")
            print(f"stage {s}: {len(rows)} answers, {sum(1 for r in rows if r.get('valid'))} valid, {cut} cut at the token limit", flush=True)
    print("done", flush=True)


if __name__ == "__main__":
    main()
