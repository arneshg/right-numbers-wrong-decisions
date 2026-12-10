"""Runs the extension's stages for one model against a llama-server that serves it (docs/EXTENSION_PROTOCOL.md).

    python extension/run.py --stage plan [--split heldout] [--write]
    python extension/run.py --tag <tag> --model <file.gguf> --split dev|heldout --stage <stage> [...] [--port 8089] [--limit N]

Stages run in this order, whatever order is given, and a model runs only the stages registered for its family
(extension/models.json, "stages"):

    plan        asks nothing of a model and is given alone. Prints the frozen study's plan hash (recomputed) and the
                extension's plan hash beside the hash the protocol names. With --split heldout it ends with an error
                when the lock would refuse the held-out stages. With --write it stores extension/plan.json, unless the
                protocol names a plan hash and the plan computed now is another.
    check       rules S1 and C1 on development prompts, and two checks of the tokenizer: the beginning-of-sequence
                tokens of a rendered probe, and how its prefill splits after the generation prompt (N8). No answer is
                read. Writes extension/results/check_<split>_<tag>.json; the number of beginning-of-sequence tokens is
                also in the run-info. Two or more of them stop the run, once that number is written.
    gen, gen0   free generation: the revised version in the four formats; the earlier version in v1 and v3m (arms A and
                A0). They do not depend on the gate, which checks a property of the probes.
    free        exploratory: a free-form explanation ending in a decision line, on the frozen study's subsample. An
                error in it is recorded in its line of the run-info and the stages after it still run; the run then
                ends with an error. SIGTERM and the lock stop it as they stop any stage.
    gate        the frozen study's development gate, 1,001 probes, with this model's candidate tokens; the verdict is
                written to extension/results/gate_<tag>.json. A probe stage asked for without a verdict runs it first.
    probes, controlled, sweep
                teacher-forced probes, run after the gate's verdict PASS. After FAIL they are skipped, and each skip is
                printed and recorded. A verdict file that cannot be read is an error.

Rule C1 is applied to the probes of a stage, the gate's included, when that stage starts, so after the free generation
has run; the check stage applies it to the gate's development prompts as a record only. For a file of the MedGemma
tokenizer a stage whose probes do not all keep the frozen candidate tokens stops the run there, and not before.

On either split every stage refuses unless the server reports the registered build and context, has loaded the file
that was hashed, and reports sampler defaults that leave a greedy choice alone (rule N1). The development split is a
rehearsal and needs no freeze. On the held-out split nothing is asked of a model unless the frozen study's protocol
names the frozen plan as recomputed here and docs/EXTENSION_PROTOCOL.md is frozen under the extension's plan computed
here; the frozen run loops then check the frozen study's plan hash once more. Every stage resumes from the rows
already written. Each invocation that passes the locks appends two lines to extension/runs/runinfo_<tag>.jsonl: one
right after the locks (the command, the session, the code, both plan hashes, the file name), and one when it ends,
also when it is stopped, with what every check found, the outcome of each rule (C1 with the full lists of ids), the
start, end, rows and server requests of every stage, and the reason it stopped.
"""

from __future__ import annotations

import argparse
import dataclasses
import hashlib
import importlib.metadata
import json
import os
import platform
import signal
import subprocess
import sys
import time
from pathlib import Path

import common
from common import MIN_MASS, MIN_PROBES, MIN_SHARE_PERCENT, RESULTS, ROOT, RUNS, cf

from clinrevise.llm import Cache, LlamaServer, open_append, sha256_file
from clinrevise.runner import load_results, run_calls, run_probes

ORDER = ("check", "gen", "gen0", "free", "gate", "probes", "controlled", "sweep")
PROBE_STAGES = ("probes", "controlled", "sweep")
PACKAGES = ("numpy", "pandas", "scipy", "requests")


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


def stored_verdict(path: Path) -> str | None:
    """The gate's verdict on file, PASS or FAIL; None if there is no file. A file that cannot be read is an error."""
    if not path.exists():
        return None
    try:
        verdict = json.loads(path.read_text(encoding="utf-8"))["verdict"]
    except (OSError, ValueError, KeyError, TypeError) as e:
        raise SystemExit(f"the gate's verdict {path.name} cannot be read ({e!r}); nothing is run") from e
    if verdict not in ("PASS", "FAIL"):
        raise SystemExit(f"the gate's verdict {path.name} is {verdict!r}, neither PASS nor FAIL; nothing is run")
    return verdict


def git_head() -> str:
    try:
        return subprocess.run(["git", "-C", str(ROOT), "rev-parse", "HEAD"], capture_output=True, text=True, timeout=20).stdout.strip() or "unknown"
    except Exception:  # noqa: BLE001 - a convenience in the log, not a condition of the run
        return "unknown"


def now() -> str:
    return time.strftime("%Y-%m-%d %H:%M:%S")


class Stopped(SystemExit):
    """The session's time budget ended (SIGTERM). A SystemExit of its own, so that what records an error and goes on
    (the plan of a rehearsal, the free-form stage) lets it through.
    """


def stop_at_sigterm(_signum, _frame) -> None:
    # a session stops run.py with SIGTERM at its time budget; as an exception it lets the last run-info line be written
    raise Stopped("stopped by SIGTERM (the session's time budget); the rows written so far are kept")


def plan_stage(args: argparse.Namespace) -> None:
    plan = common.extension_plan()
    named = common.registered_extension_hash()
    print(f"frozen plan sha256 {plan['body']['frozen_plan_sha256']}")
    print(f"extension plan sha256 {plan['sha256']}; the protocol names {named}", flush=True)
    if args.write:
        if named is not None and plan["sha256"] != named:
            raise SystemExit(f"the protocol names the plan {named[:16]}…, and the plan computed now is {plan['sha256'][:16]}…: extension/plan.json is not written")
        (common.EXT / "plan.json").write_text(json.dumps(plan, indent=1) + "\n", encoding="utf-8")
    if args.split == "heldout":
        common.require_locks("the extension's held-out stages", plan)
        print("the lock lets the held-out stages run under this plan", flush=True)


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
        if len(args.stage) > 1:
            raise SystemExit("--stage plan is given alone: it asks nothing of a model, and other stages are not ignored silently")
        plan_stage(args)
        return
    if not args.tag or not args.model:
        raise SystemExit("--tag and --model are needed for every stage but plan")
    if args.limit and args.split != "dev":
        raise SystemExit("--limit is for development smoke runs only")

    reg, m = common.registry(), common.model(args.tag)
    registered = reg["stages"][m["family"]]
    if not set(args.stage) <= set(registered):
        raise SystemExit(f"stages {sorted(set(args.stage) - set(registered))} are not registered for family {m['family']}, whose stages are {registered}")
    name = Path(args.model).name
    if name != (m.get("save_as") or m["file"]):
        raise SystemExit(f"{name} is not the file registered for {args.tag} ({m.get('save_as') or m['file']})")
    # the gate's verdict, which the probe stages need: a probe stage asked for without one runs the gate first
    probing = any(s in PROBE_STAGES for s in args.stage)
    verdict = stored_verdict(RESULTS / f"gate_{args.tag}.json") if probing else None
    wanted = [s for s in ORDER if s in args.stage or (s == "gate" and probing and verdict is None)]

    # from here on SIGTERM is an exception: the plan, which takes a minute, is left cleanly, and once the first line of
    # the run-info is written the last one is written too
    previous = signal.signal(signal.SIGTERM, stop_at_sigterm)
    try:
        invocation(args, reg, m, wanted, verdict)
    finally:
        signal.signal(signal.SIGTERM, previous or signal.SIG_DFL)
    print("done", flush=True)


def invocation(args: argparse.Namespace, reg: dict, m: dict, wanted: list[str], verdict: str | None) -> None:
    """The plan and, on the held-out split, both locks; then the first line of the run-info; then everything from the
    file's hash to the last stage, whose findings go into the last line however the run ends.
    """
    # both plans ask nothing of a model; on the held-out split both locks hold before anything is written or a server
    # is contacted
    try:
        plan = common.extension_plan()
        plans = {"extension_plan_sha256": plan["sha256"], "frozen_plan_sha256": plan["body"]["frozen_plan_sha256"]}
    except Stopped:
        raise
    except SystemExit as e:
        if args.split == "heldout":
            raise
        plans = {"extension_plan_sha256": None, "frozen_plan_sha256": None, "plan_error": str(e)}  # a rehearsal records it and goes on
    plan_hash = None
    if args.split == "heldout":
        common.require_locks("the extension's held-out stages", plan)
        plan_hash = plans["frozen_plan_sha256"]  # what the frozen run loops are handed

    info = {"tag": args.tag, "split": args.split, "stages": wanted, "argv": sys.argv, "session": os.environ.get("CLINREVISE_SESSION"),
            "code": os.environ.get("CLINREVISE_CODE"), "python": platform.python_version(),
            "packages": {p: importlib.metadata.version(p) for p in PACKAGES}, "started": now(), "git_head": git_head(),
            "model_file": Path(args.model).name, **plans, "token_limit_factor": m["token_limit_factor"], "free_token_limit": m.get("free_token_limit"),
            "site": reg["site"]}  # fmt: skip
    RUNS.mkdir(parents=True, exist_ok=True)
    RESULTS.mkdir(parents=True, exist_ok=True)
    runinfo = RUNS / f"runinfo_{args.tag}.jsonl"
    with open_append(runinfo) as fh:
        fh.write(json.dumps({"event": "start", **info}, ensure_ascii=False) + "\n")
    stages_run: list[dict] = []
    stopped = None
    try:
        run_stages(args, reg, m, wanted, verdict, plan_hash, info, stages_run)
    except BaseException as e:
        stopped = f"{type(e).__name__}: {e}"
        raise
    finally:
        with open_append(runinfo) as fh:
            fh.write(json.dumps({"event": "end", **info, "ended": now(), "stages_run": stages_run, "stopped": stopped}, ensure_ascii=False) + "\n")
    errors = {r["stage"]: r["error"] for r in stages_run if "error" in r}
    if errors:
        raise SystemExit(f"the run went on after an error in a stage, and ends with it: {errors}")


def run_stages(args: argparse.Namespace, reg: dict, m: dict, wanted: list[str], verdict: str | None, plan_hash: str | None, info: dict,
               stages_run: list[dict]) -> None:  # fmt: skip
    """The checks from the file's hash to rule T1, then the stages. What each finds is put into ``info`` and
    ``stages_run`` when it is found, so that the last line of the run-info holds it, also when a check stops
    the run.
    """
    name = Path(args.model).name
    sha = info["model_file_sha256"] = sha256_file(args.model)
    if sha != m["sha256"]:
        raise SystemExit(f"{name}: SHA-256 {sha[:16]}… is not the registered {m['sha256'][:16]}…")
    url = f"http://127.0.0.1:{args.port}"
    cache = Cache(RUNS / "cache" / f"{args.tag}_{args.split}.jsonl")
    server = LlamaServer.connect(url, args.model, args.tag, cache, sha256=sha)
    info["identity"] = server.identity.__dict__
    if server.identity.server_build != reg["server_build"] or server.identity.n_ctx != reg["n_ctx"]:
        raise SystemExit(f"the server reports build {server.identity.server_build!r} and context {server.identity.n_ctx}; registered are {reg['server_build']!r} and {reg['n_ctx']}")
    settings = info["server"] = cf.server_settings(server)
    if Path(str(settings.get("model_path", ""))).resolve() != Path(args.model).resolve():
        # the file that was hashed must be the file the server has loaded, not one of the same name elsewhere
        raise SystemExit(f"the server has loaded {settings.get('model_path')!r}, not the file that was hashed ({args.model}); nothing is asked of it")
    common.require_neutral_sampler(settings)  # N1
    if m.get("chat_template_sha256") not in (None, settings.get("chat_template_sha256")):
        raise SystemExit(f"the server's chat template has SHA-256 {settings.get('chat_template_sha256')}, the registry names {m['chat_template_sha256']}")

    sets = common.request_sets(args.split, m["family"])
    gate = common.gate_probes()
    if args.limit:
        sets = {k: v[:: max(1, len(v) // args.limit)][: args.limit] for k, v in sets.items()}

    # S1, on a development prompt, then on every request of this model
    s1 = common.system_rule(server, gate[0].messages)
    info.update(system_role=s1["outcome"], system_rule={k: v for k, v in s1.items() if k != "rendered"})
    if m.get("system_role") not in (None, s1["outcome"]):
        raise SystemExit(f"rule S1 gives {s1['outcome']!r} ({s1['reason']}); the registry names {m['system_role']!r}")
    if s1["outcome"] == "merged":
        for x in [*gate, *[x for xs in sets.values() for x in xs]]:
            x.messages = common.merge_system(x.messages)
    # T1, for the calls; a registered limit of the free-form stage replaces that stage's limit
    for s in ("gen", "gen0", "free"):
        if s in sets:
            common.apply_token_limit(sets[s], m["token_limit_factor"], m.get("free_token_limit") if s == "free" else None)
    info["candidates"] = {}  # C1, by stage: filled in when a stage with probes starts
    print(f"model {args.tag}: file {name} ({sha[:12]}…), build {server.identity.server_build}, system role {s1['outcome']} ({s1['reason'][:120]})", flush=True)

    def path(s: str) -> Path | None:
        return None if s == "check" else RUNS / (f"gate_{args.tag}.jsonl" if s == "gate" else f"{args.split}_{s}_{args.tag}.jsonl")

    def rows(s: str) -> int | None:
        return None if path(s) is None else len(load_results(path(s)))

    def answers(s: str) -> None:
        run_calls(server, sets[s], path(s), plan_hash=plan_hash)
        done = list(load_results(path(s)).values())
        cut = sum(1 for r in done if r.get("finish_reason") == "length")
        print(f"stage {s}: {len(done)} answers, {sum(1 for r in done if r.get('valid'))} valid, {cut} cut at the token limit", flush=True)

    for s in wanted:
        print(f"=== stage {s}", flush=True)
        if s in PROBE_STAGES and verdict != "PASS":
            print(f"stage {s} not run: the gate's verdict for {args.tag} is {verdict}", flush=True)
            stages_run.append({"stage": s, "skipped": f"the gate's verdict is {verdict}"})
            continue
        rec = {"stage": s, "started": now(), "rows_before": rows(s)}
        stages_run.append(rec)
        before = server.calls
        try:
            if s == "check":
                props = server.session.get(server.base + "/props", timeout=30).json()
                template = str(props.get("chat_template", ""))
                tokens = rec["tokens"] = common.token_checks(url, s1["rendered"], gate[0].prefill, props.get("bos_token"))
                # C1 on the gate's development prompts, as a record; each stage with probes applies it, and its stop, when it starts
                info["candidates"]["check"] = common.apply_candidates(url, [dataclasses.replace(p) for p in gate])
                check = {**info, "time": now(), "rendered_prompt": s1["rendered"], "rendered_prompt_sha256": hashlib.sha256(s1["rendered"].encode()).hexdigest(),
                         "chat_template": template, "chat_template_sha256": hashlib.sha256(template.encode()).hexdigest(), "prefill_example": gate[0].prefill,
                         "tokens": tokens, "requests": {k: len(v) for k, v in sets.items()}, "gate_probes": len(gate)}  # fmt: skip
                (RESULTS / f"check_{args.split}_{args.tag}.json").write_text(json.dumps(check, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
                print(f"check {args.tag}: system role {s1['outcome']}; beginning-of-sequence tokens {tokens['bos_count']} ({tokens['bos_token']!r}); "
                      f"the generation prompt ends on a token boundary: {tokens['boundary_kept']}; around it {tokens['around_the_boundary']}", flush=True)  # fmt: skip
                if (tokens["bos_count"] or 0) > 1:
                    raise SystemExit(f"a rendered probe of {args.tag} holds {tokens['bos_count']} beginning-of-sequence tokens; nothing more is asked of it")
            elif s == "gate" or s in PROBE_STAGES:
                probes = gate if s == "gate" else sets[s]
                # C1, now that the stages without probes have run; a file of the frozen study's tokenizer must keep the frozen names
                c1 = info["candidates"][s] = common.apply_candidates(url, probes)
                print(f"stage {s}: candidate maps {c1['maps']}, unusable {c1['unusable']}, changed {c1['changed']}", flush=True)
                if m["family"] in common.FROZEN_TOKENIZER and (c1["unusable"] or c1["changed"]):
                    raise SystemExit(f"rule C1 does not give back the frozen candidate tokens on every probe of stage {s} of {args.tag}, a file of the MedGemma "
                                     f"tokenizer: {c1['changed']} changed, {c1['unusable']} unusable (their ids are in the run-info); nothing of the stage is asked")  # fmt: skip
                if s == "gate":
                    result = gate_verdict(list(run_probes(server, gate, path(s)).values()))
                    verdict = result["verdict"]
                    record = {"tag": args.tag, **result, "candidates": c1, "system_role": s1["outcome"], "time": now()}
                    (RESULTS / f"gate_{args.tag}.json").write_text(json.dumps(record, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
                    print(f"gate {args.tag}: {verdict} ({result['n_meeting']} of {result['n_probes']} probes hold at least {MIN_MASS} on the candidate tokens)", flush=True)
                else:
                    run_probes(server, probes, path(s), plan_hash=plan_hash)
            elif s == "free":
                # exploratory: an error here must not cost the gate, on which statements rest; SIGTERM and the lock are not
                # an Exception and stop the run as anywhere
                try:
                    answers(s)
                except Exception as e:  # noqa: BLE001
                    rec["error"] = f"{type(e).__name__}: {e}"
                    print(f"stage free ended with an error ({rec['error']}); the stages after it still run", flush=True)
            else:
                answers(s)
        finally:
            rec.update(ended=now(), rows_after=rows(s), server_requests=server.calls - before)


if __name__ == "__main__":
    main()
