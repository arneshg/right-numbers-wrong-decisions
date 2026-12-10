"""Runs the extension's stages for one or more models inside a free Kaggle GPU session (a private script kernel).

It is started by extension/kaggle/push.py, which fills in CONFIG. The session: unpacks the study's code from a
private dataset; makes a Python environment with the frozen study's versions; builds llama.cpp at the pinned commit
with CUDA (or unpacks a build made by an earlier session); then, for each model on its own GPU, fetches the
registered file, checks its SHA-256, serves it with the frozen study's server flags and runs extension/run.py.
Everything a run writes goes to /kaggle/working, from where push.py's companion command downloads it.

The lock is in the code it runs: extension/run.py refuses held-out material unless docs/EXTENSION_PROTOCOL.md in
the uploaded code is frozen under the extension's plan hash.
"""

import glob
import hashlib
import json
import os
import subprocess
import threading
import time
import urllib.request

CONFIG = {"models": [], "split": "dev", "stages": ["check"], "limit": None, "note": ""}  # filled in by push.py

W = "/kaggle/working"
T = "/kaggle/temp" if os.path.isdir("/kaggle/temp") else "/tmp"
WORK = f"{T}/work"
REPO = f"{WORK}/clinrevise"
PY = f"{T}/venv/bin/python"
COMMIT = "171527522"
FLAGS = "-c 4096 -np 1 -ngl 99 -fa on --swa-full --cache-ram 0 --lazy-mode on --no-webui --jinja --reasoning-format deepseek"
PINS = "numpy==2.5.5 pandas==3.1.2 scipy==1.18.1 requests==2.34.2"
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
    with lock, open(f"{W}/session_summary.json", "w") as fh:
        json.dump(summary, fh, indent=1)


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


def setup() -> None:
    os.makedirs(f"{W}/logs", exist_ok=True)
    os.makedirs(WORK, exist_ok=True)
    summary["gpus"] = out("nvidia-smi --query-gpu=index,name,memory.total --format=csv,noheader").split("\n")
    summary["disk"] = out(f"df -h {W} {T} | tail -n 2")
    # the code
    tars = glob.glob("/kaggle/input/**/clinrevise_code.tar.gz", recursive=True)
    if tars:
        assert sh(f"tar -xzf {tars[0]} -C {WORK}") == 0
    else:  # the platform may have unpacked the archive
        roots = [os.path.dirname(os.path.dirname(p)) for p in glob.glob("/kaggle/input/**/clinrevise/extension/run.py", recursive=True)]
        assert roots, "the code dataset is not attached"
        assert sh(f"cp -r {roots[0]}/. {WORK}/") == 0
    summary["code_sha256"] = out(f"cat {WORK}/CODE_SHA256 2>/dev/null")
    os.makedirs(f"{WORK}/models", exist_ok=True)
    for name in ("runs", "results"):
        os.makedirs(f"{W}/{name}", exist_ok=True)
        sh(f"rm -rf {REPO}/extension/{name} && ln -s {W}/{name} {REPO}/extension/{name}")
    # the Python environment of the frozen study
    assert sh(f"pip install -q uv > {W}/logs/uv.log 2>&1 && uv venv -q {T}/venv --python 3.12 >> {W}/logs/uv.log 2>&1 && "
              f"uv pip install -q --python {PY} {PINS} >> {W}/logs/uv.log 2>&1") == 0, "the Python environment could not be made"  # fmt: skip
    summary["python"] = out(f"{PY} -c \"import sys, numpy, pandas, scipy, requests; print(sys.version.split()[0], numpy.__version__, pandas.__version__, scipy.__version__, requests.__version__)\"")
    # the server
    built = glob.glob("/kaggle/input/**/llama_bin.tar.gz", recursive=True)
    if built:
        assert sh(f"mkdir -p {T}/llama && tar -xzf {built[0]} -C {T}/llama") == 0
        summary["server_from"] = built[0]
    else:
        t0 = time.time()
        assert sh(f"git clone -q https://github.com/ggml-org/llama.cpp {T}/llama.cpp && cd {T}/llama.cpp && git checkout -q {COMMIT}") == 0
        sh('LIBCUDA=$(ls /usr/local/cuda/lib64/stubs/libcuda.so /usr/local/cuda/targets/x86_64-linux/lib/stubs/libcuda.so /usr/lib/x86_64-linux-gnu/libcuda.so /usr/lib/x86_64-linux-gnu/libcuda.so.1 /usr/local/nvidia/lib64/libcuda.so.1 /usr/lib64/libcuda.so.1 2>/dev/null | head -n 1); echo libcuda=$LIBCUDA; mkdir -p /tmp/cudastub && ln -sf "$LIBCUDA" /tmp/cudastub/libcuda.so')
        assert sh(f"cd {T}/llama.cpp && cmake -B build -DGGML_CUDA=ON -DLLAMA_CURL=OFF -DCMAKE_BUILD_TYPE=Release -DCUDA_cuda_driver_LIBRARY=/tmp/cudastub/libcuda.so > {W}/logs/cmake.log 2>&1 && "
                  f"cmake --build build --config Release -j 4 --target llama-server > {W}/logs/build.log 2>&1") == 0, "the server did not build"  # fmt: skip
        sh(f"mkdir -p {T}/llama && cp -r {T}/llama.cpp/build/bin {T}/llama/ && tar -czf {W}/llama_bin.tar.gz -C {T}/llama bin")
        summary["server_from"] = f"built here in {round((time.time() - t0) / 60, 1)} min"
    summary["server_version"] = out(f"LD_LIBRARY_PATH={T}/llama/bin {T}/llama/bin/llama-server --version 2>&1 | tail -n 3")
    save()


def run_model(tag: str, gpu: int) -> None:
    rec = {"gpu": gpu, "started": time.strftime("%H:%M:%S", time.gmtime())}
    summary["models"][tag] = rec
    reg = json.load(open(f"{REPO}/extension/models.json"))
    m = next(x for x in reg["models"] if x["tag"] == tag)
    path = f"{WORK}/models/{m.get('save_as') or m['file']}"
    log = f"{W}/logs/run_{tag}.log"
    port = 8089 + gpu
    try:
        t0 = time.time()
        url = f"https://huggingface.co/{m['repo']}/resolve/{m['revision']}/{m['file']}"
        if sh(f"curl -L --fail --retry 10 --retry-all-errors -sS -o '{path}' '{url}'", log) != 0:
            rec["outcome"] = "the file could not be fetched"
            return
        rec["file_sha256"], rec["fetch_minutes"] = sha256(path), round((time.time() - t0) / 60, 1)
        if m["sha256"] and rec["file_sha256"] != m["sha256"]:
            rec["outcome"] = "the file's SHA-256 is not the registered one"
            return
        devices = str(gpu) if m["family"] != "A" else ",".join(str(i) for i in range(len(summary["gpus"])))
        cmd = f"CUDA_VISIBLE_DEVICES={devices} LD_LIBRARY_PATH={T}/llama/bin {T}/llama/bin/llama-server -m '{path}' --host 127.0.0.1 --port {port} {FLAGS} --log-file {W}/logs/server_{tag}.log"
        rec["server_command"] = cmd
        server = subprocess.Popen(cmd + f" > {W}/logs/serve_{tag}.out 2>&1", shell=True)
        for _ in range(200):
            if healthy(port) or server.poll() is not None:
                break
            time.sleep(3)
        if not healthy(port):
            rec["outcome"] = "the server did not come up (hardware or file)"
            rec["server_tail"] = out(f"tail -n 12 {W}/logs/serve_{tag}.out")
            server.terminate()
            return
        rec["load_seconds"] = round(time.time() - t0 - rec["fetch_minutes"] * 60)
        rec["gpu_memory"] = out("nvidia-smi --query-gpu=index,memory.used --format=csv,noheader").split("\n")
        save()
        n = CONFIG.get("limit")
        n = n.get(tag) if isinstance(n, dict) else n
        limit = f" --limit {n}" if n else ""
        t1 = time.time()
        rc = sh(f"cd {REPO} && {PY} -B extension/run.py --tag {tag} --model '{path}' --split {CONFIG['split']} --stage {' '.join(CONFIG['stages'])} --port {port}{limit}", log)
        rec["run_exit_code"], rec["run_minutes"] = rc, round((time.time() - t1) / 60, 1)
        rec["outcome"] = "complete" if rc == 0 else "the run stopped (see its log)"
        rec["log_tail"] = out(f"tail -n 6 {log}")
        server.terminate()
        time.sleep(5)
        sh(f"pkill -f -- '--port {port} ' ; true")
    except Exception as e:  # noqa: BLE001 - one model's failure must not stop the other
        rec["outcome"] = f"error: {e!r}"
    finally:
        sh(f"rm -f '{path}'")
        rec["rows"] = {os.path.basename(p): sum(1 for _ in open(p)) for p in glob.glob(f"{W}/runs/*_{tag}.jsonl")}
        rec["ended"] = time.strftime("%H:%M:%S", time.gmtime())
        save()


def main() -> None:
    setup()
    n_gpu = max(len(summary["gpus"]), 1)
    reg = json.load(open(f"{REPO}/extension/models.json"))
    family = {x["tag"]: x["family"] for x in reg["models"]}
    queue = list(CONFIG["models"])
    wide = [t for t in queue if family[t] == "A"]  # full precision takes every GPU, so it runs alone
    narrow = [t for t in queue if family[t] != "A"]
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
    summary["ended"] = time.strftime("%Y-%m-%d %H:%M:%S UTC", time.gmtime())
    save()
    print(json.dumps(summary, indent=1)[:8000])


if __name__ == "__main__":
    main()
