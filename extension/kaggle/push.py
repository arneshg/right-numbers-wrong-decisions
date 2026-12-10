"""Sends the extension's code to a private Kaggle dataset, starts a private GPU session on it, and brings the outputs back.

    python extension/kaggle/push.py code                       # archive the tracked code and data; create or update the dataset
    python extension/kaggle/push.py run --name k2-dev --models <tag> [<tag> ...] --split dev --stages check gen free gate probes controlled
                                        [--stages-for <tag>=check,gen ...] [--limit N] [--budget-hours H]
                                        (--stages registered [--only gen gen0 free] gives each model its registered stages)
                                        [--server-from <session> ...] [--resume-from <session> ...]
    python extension/kaggle/push.py mech --name m1 --server-from k0-feasibility     # the causal experiments (controlled prompts only)
    python extension/kaggle/push.py status --name k2-dev
    python extension/kaggle/push.py fetch --name k2-dev        # the session's files, untouched, into extension/kaggle/sessions/<name>/;
                                                               # a held-out session's rows are then merged into extension/runs by id and
                                                               # its results into extension/results; a rehearsal is merged nowhere

Everything stays private to the account whose token is in ~/.kaggle/ (the dataset and every kernel are created
private). The archive holds tracked files only: the frozen code and benchmark, the source table, the two protocols,
the frozen study's summary (the lock reads it) and extension/. No model output of the frozen study, no cache, no
credentials.

A session on the held-out split is refused here unless the tree is committed and the archive on Kaggle was made from
that commit, so that the code a registered run used is a commit; every such session is written to
extension/kaggle/sessions/log.jsonl when it starts (the analysis counts a model's sessions from that file).
A fetch never replaces a stored row: a row is added only if its id is not there yet, and what a session wrote stays
as it came under sessions/<name>/.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import shutil
import subprocess
import sys
import tarfile
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]  # clinrevise/
BUILD = HERE / "_build"
SESSIONS = HERE / "sessions"
LOG = SESSIONS / "log.jsonl"
KAGGLE = str(Path.home() / ".local" / "bin" / "kaggle")
PATHS = ("src", "experiments", "analysis", "scripts", "benchmark", "sources/impact_hta/study_level_data.csv", "extension", "mech", "tools/actx.cpp",
         "docs/PROTOCOL.md", "docs/EXTENSION_PROTOCOL.md", "results/confirm_heldout_summary_medgemma2-e4b-q4km.json",
         "runs/confirm_heldout_items_medgemma2-e4b-q4km.jsonl")  # fmt: skip
# the two outputs of the frozen study that the extension's plan hashes (Q3 compares with the first); nothing else of runs/ or results/ is packed
FROZEN_OUTPUTS = ("results/confirm_heldout_summary_medgemma2-e4b-q4km.json", "runs/confirm_heldout_items_medgemma2-e4b-q4km.jsonl")
SKIP = ("extension/runs/", "extension/results/", "extension/kaggle/_build/", "extension/kaggle/sessions/", "extension/HARNESS_MAP.md")
DATASET = "clinrevise-ext-code"
STAGES = ("check", "gen", "gen0", "free", "gate", "probes", "controlled", "sweep")


def sh(*cmd: str, check: bool = True) -> str:
    done = subprocess.run(cmd, capture_output=True, text=True)
    if check and done.returncode != 0:
        sys.exit(f"{' '.join(cmd[:4])} …: {done.stdout[-600:]}{done.stderr[-600:]}")
    return (done.stdout + done.stderr).strip()


def user() -> str:
    m = re.search(r"username: (\S+)", sh(KAGGLE, "config", "view"))
    if not m:
        sys.exit("no Kaggle user: is a token in ~/.kaggle/?")
    return m.group(1)


def tracked() -> list[str]:
    files = sh("git", "-C", str(ROOT), "ls-files", "--", *PATHS).split("\n")
    return sorted(f for f in files if f and not f.startswith(SKIP))


def dirty() -> list[str]:
    """Uncommitted changes in what is uploaded (outputs that came back from sessions are not uploaded and do not count).
    """
    lines = [x for x in sh("git", "-C", str(ROOT), "status", "--porcelain", "--", *PATHS).split("\n") if x.strip()]
    return [x for x in lines if not any(s in x for s in SKIP)]


def content_hash(files: list[str]) -> str:
    h = hashlib.sha256()
    for f in files:
        h.update(f.encode() + b"\0" + hashlib.sha256((ROOT / f).read_bytes()).digest())
    return h.hexdigest()


def head() -> str:
    return sh("git", "-C", str(ROOT), "rev-parse", "HEAD")


def code() -> None:
    files = tracked()
    out = BUILD / "dataset"
    shutil.rmtree(out, ignore_errors=True)
    out.mkdir(parents=True)
    stamp = f"{content_hash(files)} files={len(files)} git_head={head()} dirty={len(dirty())}\n"
    (BUILD / "CODE_SHA256").write_text(stamp, encoding="utf-8")
    with tarfile.open(out / "clinrevise_code.tar.gz", "w:gz") as tar:
        for f in files:
            tar.add(ROOT / f, arcname=f"clinrevise/{f}")
        tar.add(BUILD / "CODE_SHA256", arcname="CODE_SHA256")
    meta = {"title": DATASET, "id": f"{user()}/{DATASET}", "licenses": [{"name": "unknown"}]}
    (out / "dataset-metadata.json").write_text(json.dumps(meta, indent=1), encoding="utf-8")
    exists = DATASET in sh(KAGGLE, "datasets", "list", "--mine", "--search", DATASET, check=False)
    print(sh(KAGGLE, "datasets", "version", "-p", str(out), "-m", stamp.strip()[:120]) if exists else sh(KAGGLE, "datasets", "create", "-p", str(out)))
    print(f"code: {len(files)} files, {(out / 'clinrevise_code.tar.gz').stat().st_size // 1024} KB, {stamp.strip()}")
    for _ in range(40):  # wait until the new version can be attached
        if "ready" in sh(KAGGLE, "datasets", "status", f"{user()}/{DATASET}", check=False).lower():
            print("dataset ready")
            return
        time.sleep(6)
    print("dataset not reported ready yet; check before starting a session")


def stamp_or_stop(heldout: bool) -> str:
    """The uploaded archive's stamp. For a held-out session the archive has to have been made from a clean tree and hold
    exactly the tracked files as they are now, with no uncommitted change; a later commit that touches nothing that
    is uploaded (the ledger, fetched outputs, the paper) does not require a new upload.
    """
    if not (BUILD / "CODE_SHA256").exists():
        sys.exit("no code was uploaded from this machine: run 'push.py code' first")
    stamp = (BUILD / "CODE_SHA256").read_text(encoding="utf-8").strip()
    problems = []
    if stamp.split(" ")[0] != content_hash(tracked()):
        problems.append("the tracked files differ from the uploaded archive")
    if "dirty=0" not in stamp or dirty():
        problems.append("uncommitted changes in the uploaded paths")
    if problems and heldout:
        sys.exit("held-out session refused: " + "; ".join(problems) + ". Commit, run 'push.py code', then start it.")
    for x in problems:
        print(f"note (development session): {x}")
    if f"git_head={head()}" not in stamp:
        print("note: the archive was made at an earlier commit with the same uploaded content")
    return stamp


def frozen_protocol() -> bool:
    for para in (ROOT / "docs" / "EXTENSION_PROTOCOL.md").read_text(encoding="utf-8").split("\n\n"):
        text = " ".join(para.split())
        if text.startswith("Status:"):
            return text.startswith("Status: **FROZEN**")
    return False


def exists(u: str, name: str) -> bool:
    return "has status" in sh(KAGGLE, "kernels", "status", f"{u}/clinrevise-ext-{name}", check=False)


def push_kernel(u: str, name: str, script: str, sources: list[str]) -> None:
    kdir = BUILD / "kernels" / name
    shutil.rmtree(kdir, ignore_errors=True)
    kdir.mkdir(parents=True)
    (kdir / "script.py").write_text(script, encoding="utf-8")
    meta = {"id": f"{u}/clinrevise-ext-{name}", "title": f"clinrevise-ext-{name}", "code_file": "script.py", "language": "python",
            "kernel_type": "script", "is_private": "true", "enable_gpu": "true", "enable_internet": "true", "machine_shape": "NvidiaTeslaT4",
            "dataset_sources": [f"{u}/{DATASET}"], "competition_sources": [], "kernel_sources": [f"{u}/clinrevise-ext-{s}" for s in sources],
            "model_sources": []}  # fmt: skip
    (kdir / "kernel-metadata.json").write_text(json.dumps(meta, indent=1), encoding="utf-8")
    print(sh(KAGGLE, "kernels", "push", "-p", str(kdir)))


def log_session(entry: dict) -> None:
    SESSIONS.mkdir(parents=True, exist_ok=True)
    with open(LOG, "a", encoding="utf-8") as fh:
        fh.write(json.dumps(entry, ensure_ascii=False) + "\n")


def run(args: argparse.Namespace) -> None:
    held = args.split == "heldout"
    reg = json.loads((ROOT / "extension" / "models.json").read_text(encoding="utf-8"))
    known = {m["tag"] for m in reg["models"]}
    stages_for = {t: s.split(",") for t, s in (x.split("=") for x in args.stages_for)}
    limit = {t: int(n) for t, n in (x.split("=") for x in args.limits)} or args.limit
    for t in [*args.models, *stages_for, *(limit if isinstance(limit, dict) else [])]:
        if t not in known:
            sys.exit(f"{t!r} is not a model of extension/models.json")
    for s in [*(x for x in args.stages if args.stages != ["registered"]), *args.only, *[s for ss in stages_for.values() for s in ss]]:
        if s not in STAGES:
            sys.exit(f"{s!r} is not a stage ({', '.join(STAGES)})")
    if held and limit:
        sys.exit("--limit is for development sessions only")
    if held and (args.stages != ["registered"] or args.only or stages_for):
        sys.exit("a held-out session takes each model's registered stages: use '--stages registered' without --only or --stages-for")
    if args.stages == ["registered"]:  # each model's own stages from the registry, in its order; --only keeps some of them
        family = {m["tag"]: m["family"] for m in reg["models"]}
        for t in args.models:
            if t in family and t not in stages_for:
                stages_for[t] = [x for x in reg["stages"][family[t]] if not args.only or x in args.only or x == "check"]
        args.stages = ["check"]
    if held and not frozen_protocol():
        sys.exit("docs/EXTENSION_PROTOCOL.md is a draft: no held-out session")
    stamp = stamp_or_stop(held)
    u = user()
    if exists(u, args.name) and not args.again:
        sys.exit(f"a session named {args.name} exists; a new version would hide its output. Choose another name (or --again for a session that never wrote rows).")
    config = {"name": args.name, "models": args.models, "split": args.split, "stages": args.stages, "stages_for": stages_for, "limit": limit,
              "budget_hours": args.budget_hours, "code": stamp.split(" ")[0], "note": f"code {stamp}"}  # fmt: skip
    src = (HERE / "run_models.py").read_text(encoding="utf-8")
    line = next(x for x in src.split("\n") if x.startswith("CONFIG = "))
    push_kernel(u, args.name, src.replace(line, f"CONFIG = {config!r}  # filled in by push.py"), [*args.server_from, *args.resume_from])
    log_session({"name": args.name, "time": time.strftime("%Y-%m-%d %H:%M:%S"), "kind": "models", "split": args.split, "models": args.models,
                 "stages": args.stages, "stages_for": stages_for, "limit": limit, "budget_hours": args.budget_hours, "server_from": args.server_from,
                 "resume_from": args.resume_from, "code": stamp.split(" ")[0], "git_head": head()})  # fmt: skip
    print(f"session {args.name}: {config}")


def mech(args: argparse.Namespace) -> None:
    stamp = stamp_or_stop(False)
    u = user()
    if exists(u, args.name) and not args.again:
        sys.exit(f"a session named {args.name} exists; choose another name (or --again)")
    src = (HERE / "run_mech.py").read_text(encoding="utf-8")
    line = next(x for x in src.split("\n") if x.startswith("CONFIG = "))
    push_kernel(u, args.name, src.replace(line, f"CONFIG = {{'smoke': {bool(args.smoke)}}}  # filled in by push.py"), args.server_from)
    log_session({"name": args.name, "time": time.strftime("%Y-%m-%d %H:%M:%S"), "kind": "mech", "split": "controlled prompts only",
                 "server_from": args.server_from, "code": stamp.split(" ")[0], "git_head": head()})  # fmt: skip
    print(f"session {args.name}: the causal experiments")


def status(args: argparse.Namespace) -> None:
    print(sh(KAGGLE, "kernels", "status", f"{user()}/clinrevise-ext-{args.name}", check=False))


def row_id(line: str) -> str | None:
    """The id of a stored row; a line without one (run-info) is its own id; None for a line that is not a record."""
    try:
        rec = json.loads(line)
    except ValueError:
        return None
    if not isinstance(rec, dict):
        return None
    return str(rec["call_id"]) if "call_id" in rec else line.strip()


def merge_rows(src: Path, dest: Path) -> tuple[int, int]:
    """Appends to dest the rows of src whose id dest does not hold yet. Returns (added, already there)."""
    have = set()
    if dest.exists():
        with open(dest, encoding="utf-8") as fh:
            have = {i for i in (row_id(x) for x in fh if x.strip()) if i is not None}
    new = []
    with open(src, encoding="utf-8") as fh:
        for line in fh:
            i = row_id(line) if line.strip() else None
            if i is not None and i not in have:
                have.add(i)
                new.append(line if line.endswith("\n") else line + "\n")
    if new:
        dest.parent.mkdir(parents=True, exist_ok=True)
        torn = dest.exists() and dest.stat().st_size > 0 and not dest.read_bytes().endswith(b"\n")
        with open(dest, "a", encoding="utf-8") as fh:
            fh.write(("\n" if torn else "") + "".join(new))
    with open(src, encoding="utf-8") as fh:
        n = sum(1 for x in fh if x.strip() and row_id(x) is not None)
    return len(new), n - len(new)


def fetch(args: argparse.Namespace) -> None:
    session = SESSIONS / args.name
    if session.exists() and any(session.iterdir()) and not args.again:
        sys.exit(f"{session.relative_to(ROOT)} holds a fetch already; --again downloads the session once more beside nothing: it replaces only that folder")
    tmp = BUILD / "outputs" / args.name
    shutil.rmtree(tmp, ignore_errors=True)
    tmp.mkdir(parents=True)
    done = subprocess.run([KAGGLE, "kernels", "output", f"{user()}/clinrevise-ext-{args.name}", "-p", str(tmp), "-o"], capture_output=True, text=True)
    if done.returncode != 0:
        sys.exit(f"the download did not finish (exit code {done.returncode}): {(done.stdout + done.stderr)[-500:]}; nothing was merged")
    for p in tmp.rglob("llama_bin.tar.gz"):
        if not args.keep_server:
            p.unlink()
    # what the session says it wrote, against what arrived; checked before anything is put in place
    status = sh(KAGGLE, "kernels", "status", f"{user()}/clinrevise-ext-{args.name}", check=False)
    if not any(w in status for w in ("COMPLETE", "ERROR", "CANCEL")):
        sys.exit(f"the session has not ended ({status[-120:]}); nothing was put in place")
    if not (tmp / "session_summary.json").exists() and not (tmp / "mech_summary.json").exists():
        # a session that ended before it wrote its summary (it died in set-up): recorded as such, so that it counts and closes
        (tmp / "session_summary.json").write_text(json.dumps({"config": {"name": args.name}, "models": {}, "stopped": f"the session wrote no summary; platform status: {status[-200:]}"}, indent=1), encoding="utf-8")
    summary = json.loads((tmp / "session_summary.json").read_text(encoding="utf-8")) if (tmp / "session_summary.json").exists() else {}
    short = []
    for rec in (summary.get("models") or {}).values():
        for name, n in (rec.get("rows") or {}).items():
            p = tmp / "runs" / name
            got = sum(1 for x in open(p, encoding="utf-8") if x.strip()) if p.exists() else 0
            if got < n:
                short.append(f"{name}: {got} of {n} rows")
    if short:
        sys.exit(f"the download is incomplete ({'; '.join(short)}); nothing was put in place or merged. Fetch again.")
    shutil.rmtree(session, ignore_errors=True)
    shutil.copytree(tmp, session)
    shutil.rmtree(tmp, ignore_errors=True)
    outcomes = {t: r.get("outcome") for t, r in (summary.get("models") or {}).items()}
    if (summary.get("config") or {}).get("split") != "heldout":  # a rehearsal is read from its own folder (extension/dev_facts.py) and merged nowhere
        print(f"fetched {args.name} (development): kept under {session.relative_to(ROOT)}, merged nowhere\noutcomes: {json.dumps(outcomes, indent=1)}\n"
              f"stopped: {summary.get('stopped')}; hours {summary.get('hours')}")  # fmt: skip
        return
    report = {"rows_added": {}, "rows_already_there": {}, "results_new": [], "results_differ": []}
    for p in sorted((session / "runs").glob("*.jsonl")) if (session / "runs").exists() else []:
        added, there = merge_rows(p, ROOT / "extension" / "runs" / p.name)
        if added:
            report["rows_added"][p.name] = added
        if there:
            report["rows_already_there"][p.name] = there
    for p in sorted((session / "results").glob("*.json")) if (session / "results").exists() else []:
        dest = ROOT / "extension" / "results" / p.name
        dest.parent.mkdir(parents=True, exist_ok=True)
        if not dest.exists():
            shutil.copy2(p, dest)
            report["results_new"].append(p.name)
        elif dest.read_bytes() != p.read_bytes():  # the first file stays; the later one is kept beside it under the session's name
            shutil.copy2(p, dest.with_name(f"{p.stem}.{args.name}.json"))
            report["results_differ"].append(p.name)
    print(f"fetched {args.name}: {json.dumps(report, indent=1)}\noutcomes: {json.dumps(outcomes, indent=1)}\nstopped: {summary.get('stopped')}; hours {summary.get('hours')}")


def main() -> None:
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("code")
    r = sub.add_parser("run")
    r.add_argument("--name", required=True)
    r.add_argument("--models", nargs="+", required=True)
    r.add_argument("--split", choices=("dev", "heldout"), required=True)
    r.add_argument("--stages", nargs="+", required=True)
    r.add_argument("--stages-for", nargs="*", default=[], help="tag=stage,stage for single models; the others take --stages")
    r.add_argument("--only", nargs="*", default=[], help="with '--stages registered': keep only these of a model's registered stages (check always runs)")
    r.add_argument("--limit", type=int)
    r.add_argument("--limits", nargs="*", default=[], help="development only: tag=N for single models; the others run in full")
    r.add_argument("--budget-hours", type=float, default=10.5, help="the session stops its own runs after this time (the platform's limit is 12 hours)")
    r.add_argument("--server-from", nargs="*", default=[], help="names of earlier sessions whose built server is reused")
    r.add_argument("--resume-from", nargs="*", default=[], help="names of earlier sessions whose rows this session goes on from")
    r.add_argument("--again", action="store_true", help="reuse a session name (its earlier output can then no longer be fetched)")
    m = sub.add_parser("mech")
    m.add_argument("--name", required=True)
    m.add_argument("--server-from", nargs="*", default=[])
    m.add_argument("--again", action="store_true")
    m.add_argument("--smoke", action="store_true", help="build the activation tool and run it on two made-up prompts only")
    sub.add_parser("status").add_argument("--name", required=True)
    f = sub.add_parser("fetch")
    f.add_argument("--name", required=True)
    f.add_argument("--again", action="store_true", help="download a session again; its folder under sessions/ is replaced, stored rows are never replaced")
    f.add_argument("--keep-server", action="store_true", help="keep llama_bin.tar.gz of a session that built the server")
    args = ap.parse_args()
    {"code": lambda a: code(), "run": run, "mech": mech, "status": status, "fetch": fetch}[args.cmd](args)


if __name__ == "__main__":
    main()
