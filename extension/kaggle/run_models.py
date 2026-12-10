"""Runs the extension's stages for one or more models inside a free Kaggle GPU session (a private script kernel).

It is started by extension/kaggle/push.py, which fills in CONFIG. The session: takes the study's code from a private
dataset; makes a Python environment with the frozen study's versions; unpacks a llama.cpp server built at the pinned
commit by an earlier session (or builds it here with CUDA); computes the plan once, before any model is fetched;
puts the rows of earlier sessions that are attached to it into its own runs/ folder, so that every stage goes on
from them; then, for each model on its own GPU (a file marked "gpus": "all" alone on every GPU), fetches the
registered file, checks its SHA-256, serves it with the frozen study's server flags and runs extension/run.py.
The session stops its own runs at a time budget well inside the platform's limit; rows are written one by one, so
nothing is lost by that. Everything a run writes goes to /kaggle/working, from where push.py brings it back.

The lock is in the code it runs: extension/run.py refuses held-out material unless docs/EXTENSION_PROTOCOL.md in
the uploaded code is frozen under the extension's plan hash.
"""

import glob
import hashlib
import json
import os
import signal
import subprocess
import threading
import time
import urllib.request

CONFIG = {"name": "", "models": [], "split": "dev", "stages": ["check"], "stages_for": {}, "limit": None, "budget_hours": 10.5, "code": "", "note": ""}  # filled in by push.py

W = "/kaggle/working"
T = "/kaggle/temp" if os.path.isdir("/kaggle/temp") else "/tmp"
WORK = f"{T}/work"
REPO = f"{WORK}/clinrevise"
PY = f"{T}/venv/bin/python"
COMMIT = "171527522"
FLAGS = "-c 4096 -np 1 -ngl 99 -fa on --swa-full --cache-ram 0 --lazy-mode on --no-webui --jinja --reasoning-format deepseek"
# every sampler that could move a greedy choice is set to its neutral value at the server, whatever defaults a file carries
NEUTRAL = "--repeat-penalty 1.0 --presence-penalty 0 --frequency-penalty 0 --dry-multiplier 0 --typical 1.0 --xtc-probability 0 --dynatemp-range 0 --mirostat 0"
PINS = "numpy==2.5.5 pandas==3.1.2 scipy==1.18.1 requests==2.34.2"
LIBS = f"LD_LIBRARY_PATH={T}/llama/bin:/usr/local/nvidia/lib64:${{LD_LIBRARY_PATH}}"
START = time.time()
DEADLINE = START + 3600 * float(CONFIG.get("budget_hours") or 10.5)
MIN_LEFT = 15 * 60  # a model is not started with less than this left of the budget
summary = {"config": CONFIG, "started": time.strftime("%Y-%m-%d %H:%M:%S UTC", time.gmtime()), "models": {}}
lock = threading.Lock()


def sh(cmd: str, log: str | None = None) -> int:
    print("$", cmd[:300], flush=True)
    if log:
        with open(log, "a") as fh:
            return subprocess.run(cmd, shell=True, stdout=fh, stderr=subprocess.STDOUT, text=True).returncode
    return subprocess.run(cmd, shell=True, text=True).returncode


def out(cmd: str) -> str:
    return subprocess.run(cmd, shell=True, capture_output=True, text=True).stdout.strip()


def save() -> None:
    for _ in range(5):  # the other model's thread may be adding to its record at this moment
        try:
            with lock:
                text = json.dumps(summary, indent=1, default=str)
            break
        except RuntimeError:
            time.sleep(0.2)
    else:
        return
    with open(f"{W}/session_summary.json", "w") as fh:
        fh.write(text)


def stop(message: str) -> None:
    summary["stopped"] = message
    save()
    raise SystemExit(message)


def sha256(path: str) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 22), b""):
            h.update(chunk)
    return h.hexdigest()


def healthy(port: int) -> bool:
    try:
        with urllib.request.urlopen(f"http://127.0.0.1:{port}/health", timeout=10) as r:
            return json.loads(r.read()).get("status") == "ok"
    except Exception:  # noqa: BLE001 - not up yet
        return False


def without_config(text: str) -> str:
    return "\n".join(x.rstrip() for x in text.splitlines() if not x.startswith("CONFIG = ")).strip()


def take_code() -> None:
    """The code archive, as a file or as the folder the platform made of it; then two checks that tie this session to
    the code it was started for: the archive's stamp is the one named at the start, and this script is
    the archive's.
    """
    tars = [p for p in glob.glob("/kaggle/input/**/clinrevise_code.tar.gz", recursive=True) if os.path.isfile(p)]
    if tars:
        if sh(f"tar -xzf '{tars[0]}' -C {WORK}") != 0:
            stop("the code archive could not be unpacked")
    else:
        hits = sorted(glob.glob("/kaggle/input/**/clinrevise/extension/run.py", recursive=True))
        if not hits:
            stop("the code dataset is not attached")
        root = os.path.dirname(os.path.dirname(os.path.dirname(hits[0])))  # the folder that holds clinrevise/ and CODE_SHA256
        if sh(f"cp -r '{root}/.' {WORK}/ && chmod -R u+w {WORK}") != 0:
            stop("the code could not be copied")
    if not os.path.isfile(f"{REPO}/extension/run.py"):
        stop("the code is not where the session expects it")
    stamp = out(f"cat {WORK}/CODE_SHA256 2>/dev/null")
    summary["code_sha256"] = stamp
    held = CONFIG["split"] == "heldout"
    if CONFIG.get("code") and stamp.split(" ")[0] != CONFIG["code"]:
        summary["code_mismatch"] = f"the attached archive is {stamp.split(' ')[0][:16]}, this session was started for {CONFIG['code'][:16]}"
        if held:
            stop(summary["code_mismatch"])
    try:
        same = without_config(open(__file__, encoding="utf-8").read()) == without_config(open(f"{REPO}/extension/kaggle/run_models.py", encoding="utf-8").read())
    except OSError as e:
        same = None
        summary["script_check_error"] = str(e)
    summary["script_is_the_archives"] = same
    if held and same is not True:
        stop("this session's script is not the one in the code archive")


def take_server() -> None:
    built = [p for p in glob.glob("/kaggle/input/**/llama_bin.tar.gz", recursive=True) if os.path.isfile(p)]
    unpacked = [p for p in glob.glob("/kaggle/input/**/bin/llama-server", recursive=True) if os.path.isfile(p)]
    if built:
        if sh(f"mkdir -p {T}/llama && tar -xzf '{sorted(built)[0]}' -C {T}/llama") != 0:
            stop("the built server could not be unpacked")
        summary["server_from"] = sorted(built)[0]
    elif unpacked:
        src = os.path.dirname(sorted(unpacked)[0])
        if sh(f"mkdir -p {T}/llama/bin && cp -r '{src}/.' {T}/llama/bin/ && chmod -R u+rwx {T}/llama/bin") != 0:
            stop("the built server could not be copied")
        summary["server_from"] = src
    else:
        t0 = time.time()
        if sh(f"git clone -q https://github.com/ggml-org/llama.cpp {T}/llama.cpp && cd {T}/llama.cpp && git config core.abbrev 9 && git checkout -q {COMMIT}") != 0:
            stop("llama.cpp could not be cloned at the pinned commit")
        sh('LIBCUDA=$(ls /usr/local/cuda/lib64/stubs/libcuda.so /usr/local/cuda/targets/x86_64-linux/lib/stubs/libcuda.so /usr/lib/x86_64-linux-gnu/libcuda.so /usr/lib/x86_64-linux-gnu/libcuda.so.1 /usr/local/nvidia/lib64/libcuda.so.1 /usr/lib64/libcuda.so.1 2>/dev/null | head -n 1); echo libcuda=$LIBCUDA; mkdir -p /tmp/cudastub && ln -sf "$LIBCUDA" /tmp/cudastub/libcuda.so')
        if sh(f"cd {T}/llama.cpp && cmake -B build -DGGML_CUDA=ON -DLLAMA_CURL=OFF -DCMAKE_BUILD_TYPE=Release -DCUDA_cuda_driver_LIBRARY=/tmp/cudastub/libcuda.so > {W}/logs/cmake.log 2>&1 && "
              f"cmake --build build --config Release -j 4 --target llama-server > {W}/logs/build.log 2>&1") != 0:  # fmt: skip
            stop("the server did not build")
        sh(f"mkdir -p {T}/llama && cp -r {T}/llama.cpp/build/bin {T}/llama/ && tar -czf {W}/llama_bin.tar.gz -C {T}/llama bin")
        summary["server_from"] = f"built here in {round((time.time() - t0) / 60, 1)} min"
    summary["server_sha256"] = sha256(f"{T}/llama/bin/llama-server") if os.path.isfile(f"{T}/llama/bin/llama-server") else None
    summary["server_version"] = out(f"env {LIBS} {T}/llama/bin/llama-server --version 2>&1 | tail -n 3")
    summary["server_reports_the_commit"] = COMMIT in summary["server_version"]  # a record; extension/run.py refuses another build


def carry_over() -> None:
    """Rows written by earlier sessions that are attached to this one go into this session's runs/ and results/ before
    anything runs, so that every stage goes on from them: a row is kept the first time its id is seen and never
    replaced, and the frozen run loops check every reused row against the request it answers. Only sessions of the
    same split are taken, and for held-out material only sessions that ran the same code archive.
    """
    carried: dict[str, int] = {}
    roots = []
    for p in sorted(glob.glob("/kaggle/input/**/session_summary.json", recursive=True)):
        try:
            cfg = json.load(open(p, encoding="utf-8")).get("config") or {}
        except (OSError, ValueError):
            continue
        if cfg.get("split") == CONFIG["split"] and (CONFIG["split"] != "heldout" or cfg.get("code") == CONFIG.get("code")):
            roots.append(os.path.dirname(p))
    summary["carried_from"] = roots
    for name in sorted({os.path.basename(p) for r in roots for p in glob.glob(f"{r}/runs/*.jsonl")}):
        dest = f"{W}/runs/{name}"
        if os.path.exists(dest):
            continue
        seen, lines = set(), []
        for src in (f"{r}/runs/{name}" for r in roots):
            if not os.path.isfile(src):
                continue
            with open(src, encoding="utf-8") as fh:
                for line in fh:
                    if not line.strip():
                        continue
                    try:
                        ident = json.loads(line).get("call_id")
                    except (ValueError, AttributeError):
                        continue  # a line cut off when a session ended
                    ident = ident if ident is not None else line.strip()  # a run-info line is its own id
                    if ident not in seen:
                        seen.add(ident)
                        lines.append(line if line.endswith("\n") else line + "\n")
        if lines:
            with open(dest, "w", encoding="utf-8") as fh:
                fh.writelines(lines)
            carried[f"runs/{name}"] = len(lines)
    for r in roots:
        for src in sorted(glob.glob(f"{r}/results/*.json")):
            dest = f"{W}/results/{os.path.basename(src)}"
            if not os.path.exists(dest):
                sh(f"cp '{src}' '{dest}'")
                carried[f"results/{os.path.basename(src)}"] = 1
    summary["carried_over"] = carried


def setup() -> None:
    os.makedirs(f"{W}/logs", exist_ok=True)
    os.makedirs(WORK, exist_ok=True)
    summary["gpus"] = out("nvidia-smi --query-gpu=index,name,memory.total --format=csv,noheader").split("\n")
    summary["disk"] = out(f"df -h {W} {T} | tail -n 2")
    summary["inputs"] = out("find /kaggle/input -maxdepth 5 -not -name '*.py' | head -n 80").split("\n")
    take_code()
    os.makedirs(f"{WORK}/models", exist_ok=True)
    for name in ("runs", "results"):
        os.makedirs(f"{W}/{name}", exist_ok=True)
        if sh(f"rm -rf {REPO}/extension/{name} && ln -s {W}/{name} {REPO}/extension/{name}") != 0:
            stop(f"extension/{name} could not be linked to the session's output")
    carry_over()
    # the Python environment of the frozen study
    if sh(f"pip install -q uv > {W}/logs/uv.log 2>&1 && uv venv -q {T}/venv --python 3.12 >> {W}/logs/uv.log 2>&1 && "
          f"uv pip install -q --python {PY} {PINS} >> {W}/logs/uv.log 2>&1") != 0:  # fmt: skip
        stop("the Python environment could not be made")
    summary["python"] = out(f"{PY} -c \"import sys, numpy, pandas, scipy, requests; print(sys.version.split()[0], numpy.__version__, pandas.__version__, scipy.__version__, requests.__version__)\"")
    save()
    # the plan, once, before any model is fetched: on this machine the held-out requests must rebuild to the registered hashes
    rc = sh(f"cd {REPO} && {PY} -B extension/run.py --stage plan --split {CONFIG['split']}", f"{W}/logs/plan.log")
    summary["plan"] = {"exit_code": rc, "tail": out(f"tail -n 4 {W}/logs/plan.log")[-1500:]}
    save()
    if rc != 0 and CONFIG["split"] == "heldout":
        stop("the plan check failed on this machine: nothing is asked of a model (logs/plan.log)")
    take_server()
    save()


def left() -> float:
    return DEADLINE - time.time()


def start_server(tag: str, path: str, port: int, devices: str, wide: bool) -> subprocess.Popen | None:
    cmd = (f"exec env CUDA_VISIBLE_DEVICES={devices} {LIBS} {T}/llama/bin/llama-server -m '{path}' --host 127.0.0.1 --port {port} {FLAGS} {NEUTRAL} "
           f"--log-file {W}/logs/server_{tag}.log")  # fmt: skip
    summary["models"][tag]["server_command"] = cmd
    server = subprocess.Popen(cmd + f" >> {W}/logs/serve_{tag}.out 2>&1", shell=True)
    for _ in range(600 if wide else 240):  # a file of 15 GB over two GPUs takes minutes to load
        if healthy(port) or server.poll() is not None:
            break
        time.sleep(3)
    if healthy(port):
        return server
    end_server(server, port)
    return None


def end_server(server: subprocess.Popen | None, port: int) -> None:
    if server is not None and server.poll() is None:
        server.terminate()
        try:
            server.wait(timeout=30)
        except subprocess.TimeoutExpired:
            server.kill()
    sh(f"pkill -f -- '--port {port} ' ; true")
    time.sleep(3)


def run_model(tag: str, gpu: int) -> None:
    rec = {"gpu": gpu, "started": time.strftime("%H:%M:%S", time.gmtime())}
    with lock:
        summary["models"][tag] = rec
    reg = json.load(open(f"{REPO}/extension/models.json"))
    m = next(x for x in reg["models"] if x["tag"] == tag)
    path = f"{WORK}/models/{m.get('save_as') or m['file']}"
    log = f"{W}/logs/run_{tag}.log"
    port = 8089 + gpu
    wide = m.get("gpus") == "all"
    stages = (CONFIG.get("stages_for") or {}).get(tag) or CONFIG["stages"]
    rec["stages"] = stages
    server = None
    try:
        if left() < MIN_LEFT:
            rec["outcome"] = "not started: the session's time budget was nearly used"
            return
        t0 = time.time()
        url = f"https://huggingface.co/{m['repo']}/resolve/{m['revision']}/{m['file']}"
        if sh(f"curl -L --fail --retry 10 --retry-all-errors -sS -o '{path}' '{url}'", log) != 0:
            rec["outcome"] = "the file could not be fetched"
            return
        rec["file_sha256"], rec["fetch_minutes"] = sha256(path), round((time.time() - t0) / 60, 1)
        if rec["file_sha256"] != m["sha256"]:
            rec["outcome"] = "the file's SHA-256 is not the registered one"
            return
        devices = ",".join(str(i) for i in range(len(summary["gpus"]))) if wide else str(gpu)
        n = CONFIG.get("limit")
        n = n.get(tag) if isinstance(n, dict) else n
        limit = f" --limit {n}" if n else ""
        env = f"CLINREVISE_SESSION='{CONFIG.get('name', '')}' CLINREVISE_CODE='{summary.get('code_sha256', '').split(' ')[0]}'"
        run_cmd = f"cd {REPO} && exec env {env} {PY} -B extension/run.py --tag {tag} --model '{path}' --split {CONFIG['split']} --stage {' '.join(stages)} --port {port}{limit}"
        rec["run_command"] = run_cmd
        t1 = time.time()
        for attempt in (1, 2):  # a server that dies in the middle of a stage is started once more; the run goes on from its rows
            t_load = time.time()
            server = start_server(tag, path, port, devices, wide)
            if server is None:
                rec["outcome"] = "the server did not come up (hardware or file)"
                rec["server_tail"] = out(f"tail -n 12 {W}/logs/serve_{tag}.out")
                return
            rec["load_seconds"] = round(time.time() - t_load)
            rec["gpu_memory"] = out("nvidia-smi --query-gpu=index,memory.used --format=csv,noheader").split("\n")
            save()
            with open(log, "a") as fh:
                run = subprocess.Popen(run_cmd, shell=True, stdout=fh, stderr=subprocess.STDOUT, text=True)
                stopped = False
                while run.poll() is None:
                    if left() <= 0:
                        stopped = True
                        run.send_signal(signal.SIGTERM)
                        try:
                            run.wait(timeout=60)
                        except subprocess.TimeoutExpired:
                            run.kill()
                        break
                    time.sleep(10)
            rc = run.returncode
            rec["run_exit_code"], rec["run_minutes"], rec["attempts"] = rc, round((time.time() - t1) / 60, 1), attempt
            died = server.poll() is not None
            end_server(server, port)
            server = None
            if stopped:
                rec["outcome"] = "stopped at the session's time budget; its rows are kept and a later session goes on from them"
                break
            if rc == 0:
                rec["outcome"] = "complete"
                break
            rec["outcome"] = "the run stopped (see its log)"
            if not died or left() < MIN_LEFT:
                break
        rec["log_tail"] = out(f"tail -n 8 {log}")[-2000:]
    except Exception as e:  # noqa: BLE001 - one model's failure must not stop the other
        rec["outcome"] = f"error: {e!r}"
    finally:
        end_server(server, port)
        sh(f"rm -f '{path}'")
        rec["rows"] = {os.path.basename(p): sum(1 for _ in open(p)) for p in glob.glob(f"{W}/runs/*_{tag}.jsonl")}
        rec["ended"] = time.strftime("%H:%M:%S", time.gmtime())
        save()


def main() -> None:
    setup()
    n_gpu = max(len(summary["gpus"]), 1)
    reg = json.load(open(f"{REPO}/extension/models.json"))
    needs_all = {x["tag"]: x.get("gpus") == "all" for x in reg["models"]}
    unknown = [t for t in CONFIG["models"] if t not in needs_all]
    if unknown:
        stop(f"not models of the extension: {unknown}")
    queue = list(CONFIG["models"])
    wide = [t for t in queue if needs_all[t]]  # a file that takes every GPU runs alone
    narrow = [t for t in queue if not needs_all[t]]
    slots = threading.Semaphore(n_gpu)
    free = list(range(n_gpu))

    def worker(tag: str) -> None:
        with slots:
            with lock:
                gpu = free.pop(0)
            try:
                run_model(tag, gpu)
            finally:
                with lock:
                    free.append(gpu)

    threads = [threading.Thread(target=worker, args=(t,)) for t in narrow]
    for th in threads:
        th.start()
    for th in threads:
        th.join()
    for tag in wide:
        run_model(tag, 0)
    sh(f"gzip -f {W}/runs/cache/*.jsonl 2>/dev/null; true")  # the raw responses of this session, kept small
    summary["ended"] = time.strftime("%Y-%m-%d %H:%M:%S UTC", time.gmtime())
    summary["hours"] = round((time.time() - START) / 3600, 2)
    save()
    print(json.dumps(summary, indent=1, default=str)[:12000])


if __name__ == "__main__":
    main()
