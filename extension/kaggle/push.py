"""Sends the extension's code to a private Kaggle dataset, starts a private GPU session on it, and brings the outputs back.

    python extension/kaggle/push.py code                       # archive the tracked code and data; create or update the dataset
    python extension/kaggle/push.py run --name k1-dev --models <tag> [<tag> ...] --split dev --stages check gate probes controlled gen [--limit N]
    python extension/kaggle/push.py status --name k1-dev
    python extension/kaggle/push.py fetch --name k1-dev        # outputs into extension/runs, extension/results and extension/kaggle/sessions/<name>/

Everything stays private to the account whose token is in ~/.kaggle/ (the dataset and every kernel are created
private). The archive holds tracked files only: the frozen code and benchmark, the source table, the two protocols,
the frozen study's summary (the lock reads it) and extension/. No model output of the frozen study, no cache, no
credentials. A session on the held-out split is refused here unless the tree is committed, so that the code a
registered run used is a commit.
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
KAGGLE = str(Path.home() / ".local" / "bin" / "kaggle")
PATHS = ("src", "experiments", "analysis", "scripts", "benchmark", "sources/impact_hta/study_level_data.csv", "extension", "docs/PROTOCOL.md",
         "docs/EXTENSION_PROTOCOL.md", "results/confirm_heldout_summary_medgemma2-e4b-q4km.json")  # fmt: skip
SKIP = ("extension/runs/", "extension/results/", "extension/kaggle/_build/", "extension/kaggle/sessions/", "extension/HARNESS_MAP.md")
DATASET = "clinrevise-ext-code"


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
    return [x for x in sh("git", "-C", str(ROOT), "status", "--porcelain", "--", *PATHS).split("\n") if x.strip()]


def code() -> None:
    files = tracked()
    out = BUILD / "dataset"
    shutil.rmtree(out, ignore_errors=True)
    out.mkdir(parents=True)
    h = hashlib.sha256()
    for f in files:
        h.update(f.encode() + b"\0" + hashlib.sha256((ROOT / f).read_bytes()).digest())
    head = sh("git", "-C", str(ROOT), "rev-parse", "HEAD")
    stamp = f"{h.hexdigest()} files={len(files)} git_head={head} dirty={len(dirty())}\n"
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


def run(args: argparse.Namespace) -> None:
    if args.split == "heldout" and dirty():
        sys.exit("the tree has uncommitted changes in the uploaded paths: commit, run 'push.py code', then start a held-out session")
    stamp = (BUILD / "CODE_SHA256").read_text(encoding="utf-8").strip() if (BUILD / "CODE_SHA256").exists() else "no code uploaded from this machine"
    kdir = BUILD / "kernels" / args.name
    shutil.rmtree(kdir, ignore_errors=True)
    kdir.mkdir(parents=True)
    limit = {t: int(n) for t, n in (x.split("=") for x in args.limits)} or args.limit
    config = {"models": args.models, "split": args.split, "stages": args.stages, "limit": limit, "note": f"code {stamp}"}
    src = (HERE / "run_models.py").read_text(encoding="utf-8")
    line = next(x for x in src.split("\n") if x.startswith("CONFIG = "))
    (kdir / "run_models.py").write_text(src.replace(line, f"CONFIG = {config!r}  # filled in by push.py"), encoding="utf-8")
    u = user()
    meta = {"id": f"{u}/clinrevise-ext-{args.name}", "title": f"clinrevise-ext-{args.name}", "code_file": "run_models.py", "language": "python",
            "kernel_type": "script", "is_private": "true", "enable_gpu": "true", "enable_internet": "true", "machine_shape": "NvidiaTeslaT4",
            "dataset_sources": [f"{u}/{DATASET}"], "competition_sources": [], "kernel_sources": [f"{u}/clinrevise-ext-{s}" for s in args.server_from],
            "model_sources": []}  # fmt: skip
    (kdir / "kernel-metadata.json").write_text(json.dumps(meta, indent=1), encoding="utf-8")
    print(sh(KAGGLE, "kernels", "push", "-p", str(kdir)))
    print(f"session {args.name}: {config}")


def status(args: argparse.Namespace) -> None:
    print(sh(KAGGLE, "kernels", "status", f"{user()}/clinrevise-ext-{args.name}", check=False))


def fetch(args: argparse.Namespace) -> None:
    raw = BUILD / "outputs" / args.name
    shutil.rmtree(raw, ignore_errors=True)
    raw.mkdir(parents=True)
    print(sh(KAGGLE, "kernels", "output", f"{user()}/clinrevise-ext-{args.name}", "-p", str(raw), "-o", check=False)[-400:])
    session = HERE / "sessions" / args.name
    session.mkdir(parents=True, exist_ok=True)
    moved = {"runs": 0, "results": 0, "session": 0, "refused": []}
    for p in sorted(x for x in raw.rglob("*") if x.is_file()):
        rel = p.relative_to(raw)
        if rel.parts[0] in ("runs", "results"):
            dest = ROOT / "extension" / rel
            if dest.exists() and dest.read_bytes() != p.read_bytes() and rel.parts[0] == "runs" and dest.stat().st_size > p.stat().st_size:
                moved["refused"].append(str(rel))  # never replace a longer run file by a shorter one
                continue
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(p, dest)
            moved[rel.parts[0]] += 1
        elif p.name != "llama_bin.tar.gz":
            dest = session / rel
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(p, dest)
            moved["session"] += 1
    print(f"fetched {args.name}: {moved}")


def main() -> None:
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("code")
    r = sub.add_parser("run")
    r.add_argument("--name", required=True)
    r.add_argument("--models", nargs="+", required=True)
    r.add_argument("--split", choices=("dev", "heldout"), required=True)
    r.add_argument("--stages", nargs="+", required=True)
    r.add_argument("--limit", type=int)
    r.add_argument("--limits", nargs="*", default=[], help="development only: tag=N for single models; the others run in full")
    r.add_argument("--server-from", nargs="*", default=[], help="names of earlier sessions whose built server is reused")
    for name in ("status", "fetch"):
        sub.add_parser(name).add_argument("--name", required=True)
    args = ap.parse_args()
    {"code": lambda a: code(), "run": run, "status": status, "fetch": fetch}[args.cmd](args)


if __name__ == "__main__":
    main()
