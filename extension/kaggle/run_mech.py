"""Runs the exploratory causal experiments of docs/EXTENSION_PROTOCOL.md, section 8, inside a free Kaggle GPU session.

Started by extension/kaggle/push.py (``mech`` command). The session builds the activation tool (tools/actx.cpp)
against the pinned llama.cpp, fetches the frozen study's 4-bit MedGemma file, writes the factorial grid of
controlled prompts (mech/prepare_controlled.py, which needs the server for the chat template only), records the
residual stream on it, and runs mech/ext_causal.py: prepare, the tool's passes, analyse. Only controlled prompts
with no clinical topic are shown to the model here; no held-out item is used.
"""

import glob
import hashlib
import json
import os
import subprocess
import time
import urllib.request

CONFIG = {"smoke": False}  # filled in by push.py; a smoke session builds the tool and runs it on two made-up prompts only

W = "/kaggle/working"
T = "/kaggle/temp" if os.path.isdir("/kaggle/temp") else "/tmp"
WORK = f"{T}/work"
REPO = f"{WORK}/clinrevise"
PY = f"{T}/venv/bin/python"
COMMIT = "171527522"
FLAGS = "-c 4096 -np 1 -ngl 99 -fa on --swa-full --cache-ram 0 --lazy-mode on --no-webui --jinja --reasoning-format deepseek"
PINS = "numpy==2.5.5 pandas==3.1.2 scipy==1.18.1 requests==2.34.2"
MODEL = {"repo": "ggml-org/medgemma-2-E4B-it-GGUF", "revision": "4f44cb925ca052cb7152d759c0edfcfea68a6116", "file": "medgemma-2-E4B-it-Q4_K_M.gguf",
         "sha256": "dd1faa93f7ad4c163101340870d38a33d16d1006701290d96fc515fe5341da6f"}  # fmt: skip
STUB = ("LIBCUDA=$(ls /usr/local/cuda/lib64/stubs/libcuda.so /usr/local/cuda/targets/x86_64-linux/lib/stubs/libcuda.so /usr/lib/x86_64-linux-gnu/libcuda.so "
        "/usr/lib/x86_64-linux-gnu/libcuda.so.1 /usr/local/nvidia/lib64/libcuda.so.1 /usr/lib64/libcuda.so.1 2>/dev/null | head -n 1); echo libcuda=$LIBCUDA; "
        'mkdir -p /tmp/cudastub && ln -sf "$LIBCUDA" /tmp/cudastub/libcuda.so')  # fmt: skip
summary = {"started": time.strftime("%Y-%m-%d %H:%M:%S UTC", time.gmtime()), "steps": {}}


def sh(cmd: str, log: str | None = None) -> int:
    print("$", cmd[:300], flush=True)
    if log:
        with open(log, "a") as fh:
            return subprocess.run(cmd, shell=True, stdout=fh, stderr=subprocess.STDOUT, text=True).returncode
    return subprocess.run(cmd, shell=True, text=True).returncode


def out(cmd: str) -> str:
    return subprocess.run(cmd, shell=True, capture_output=True, text=True).stdout.strip()


def step(name: str, cmd: str, log: str | None = None) -> bool:
    t0 = time.time()
    rc = sh(cmd, log)
    summary["steps"][name] = {"exit_code": rc, "minutes": round((time.time() - t0) / 60, 1)}
    with open(f"{W}/mech_summary.json", "w") as fh:
        json.dump(summary, fh, indent=1)
    return rc == 0


def healthy() -> bool:
    try:
        with urllib.request.urlopen("http://127.0.0.1:8089/health", timeout=10) as r:
            return json.loads(r.read()).get("status") == "ok"
    except Exception:  # noqa: BLE001 - not up yet
        return False


def main() -> None:
    os.makedirs(f"{W}/logs", exist_ok=True)
    os.makedirs(f"{W}/mech", exist_ok=True)
    os.makedirs(WORK, exist_ok=True)
    summary["gpus"] = out("nvidia-smi --query-gpu=index,name,memory.total --format=csv,noheader").split("\n")
    tars = [p for p in glob.glob("/kaggle/input/**/clinrevise_code.tar.gz", recursive=True) if os.path.isfile(p)]
    if tars:
        assert sh(f"tar -xzf '{tars[0]}' -C {WORK}") == 0, "the code archive could not be unpacked"
    else:  # the platform unpacks an uploaded archive: copy the folder that holds clinrevise/
        hits = sorted(glob.glob("/kaggle/input/**/clinrevise/extension/run.py", recursive=True))
        assert hits, "the code dataset is not attached"
        root = os.path.dirname(os.path.dirname(os.path.dirname(hits[0])))
        assert sh(f"cp -r '{root}/.' {WORK}/ && chmod -R u+w {WORK}") == 0, "the code could not be copied"
    assert os.path.isfile(f"{REPO}/tools/actx.cpp") and os.path.isfile(f"{REPO}/mech/ext_causal.py"), "the archive lacks the activation tool or the experiments"
    summary["code_sha256"] = out(f"cat {WORK}/CODE_SHA256 2>/dev/null")
    os.makedirs(f"{WORK}/models", exist_ok=True)
    os.makedirs(f"{T}/acts", exist_ok=True)
    sh(f"mkdir -p {REPO}/runs && rm -rf {REPO}/runs/acts && ln -s {T}/acts {REPO}/runs/acts")
    assert step("python", f"pip install -q uv > {W}/logs/uv.log 2>&1 && uv venv -q {T}/venv --python 3.12 >> {W}/logs/uv.log 2>&1 && "
                          f"uv pip install -q --python {PY} {PINS} >> {W}/logs/uv.log 2>&1")  # fmt: skip
    # llama.cpp at the pinned commit: the headers always, the libraries from an earlier session's build if one is attached
    assert step("clone", f"git clone -q https://github.com/ggml-org/llama.cpp {T}/llama.cpp && cd {T}/llama.cpp && git checkout -q {COMMIT}")
    built = sorted(p for p in glob.glob("/kaggle/input/**/llama_bin.tar.gz", recursive=True) if os.path.isfile(p))
    unpacked = sorted(p for p in glob.glob("/kaggle/input/**/bin/llama-server", recursive=True) if os.path.isfile(p))
    if built:
        assert step("unpack server", f"mkdir -p {T}/llama && tar -xzf '{built[0]}' -C {T}/llama")
    elif unpacked:
        assert step("copy server", f"mkdir -p {T}/llama/bin && cp -r '{os.path.dirname(unpacked[0])}/.' {T}/llama/bin/ && chmod -R u+rwx {T}/llama/bin")
    else:
        sh(STUB)
        assert step("build server", f"cd {T}/llama.cpp && cmake -B build -DGGML_CUDA=ON -DLLAMA_CURL=OFF -DCMAKE_BUILD_TYPE=Release "
                                    f"-DCUDA_cuda_driver_LIBRARY=/tmp/cudastub/libcuda.so > {W}/logs/cmake.log 2>&1 && cmake --build build --config Release -j 4 "
                                    f"--target llama-server > {W}/logs/build.log 2>&1 && mkdir -p {T}/llama && cp -r build/bin {T}/llama/")  # fmt: skip
    ok = step("build tool", f"g++ -std=c++17 -O2 -Wno-deprecated-declarations {REPO}/tools/actx.cpp -I{T}/llama.cpp/include -I{T}/llama.cpp/ggml/include "
                            f"-L{T}/llama/bin -lllama -lggml -lggml-base -Wl,-rpath,{T}/llama/bin -o {T}/actx > {W}/logs/actx_build.log 2>&1")  # fmt: skip
    if not ok:
        sh(f"tail -n 30 {W}/logs/actx_build.log; ls {T}/llama/bin | head -n 40")
        raise SystemExit("the activation tool did not build")
    path = f"{WORK}/models/{MODEL['file']}"
    assert step("fetch model", f"curl -L --fail --retry 10 --retry-all-errors -sS -o '{path}' 'https://huggingface.co/{MODEL['repo']}/resolve/{MODEL['revision']}/{MODEL['file']}'")
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 22), b""):
            h.update(chunk)
    assert h.hexdigest() == MODEL["sha256"], "the model file's SHA-256 is not the registered one"

    env = f"CUDA_VISIBLE_DEVICES=0 LD_LIBRARY_PATH={T}/llama/bin:/usr/local/nvidia/lib64:${{LD_LIBRARY_PATH}}"
    tok = '--tokens " true| false"'
    if CONFIG.get("smoke"):
        with open(f"{T}/smoke.prompts", "wb") as fh:
            for pid, text in (("s1", "Is 2.0 at or above 1.5? Answer:"), ("s2", "Is 2.0 at or above 3.5? Answer:")):
                data = text.encode("utf-8")
                fh.write(f"### {pid} {len(data)}\n".encode() + data + b"\n")
        step("smoke pass", f"cd {T} && {env} {T}/actx --model '{path}' --prompts {T}/smoke.prompts --out {T}/smoke {tok}", f"{W}/logs/smoke_pass.log")
        summary["smoke_files"] = out(f"ls -l {T}/smoke* | cut -c1-160").split("\n")
        summary["smoke_tail"] = out(f"tail -n 15 {W}/logs/smoke_pass.log")[-2500:]
        summary["ended"] = time.strftime("%Y-%m-%d %H:%M:%S UTC", time.gmtime())
        with open(f"{W}/mech_summary.json", "w") as fh:
            json.dump(summary, fh, indent=1)
        print(json.dumps(summary, indent=1))
        return
    server = subprocess.Popen(f"exec env {env} {T}/llama/bin/llama-server -m '{path}' --host 127.0.0.1 --port 8089 {FLAGS} > {W}/logs/serve.out 2>&1", shell=True)
    for _ in range(200):
        if healthy() or server.poll() is not None:
            break
        time.sleep(3)
    assert healthy(), "the server did not come up"
    ok = step("grid prompts", f"cd {REPO} && {PY} -B mech/prepare_controlled.py --model '{path}'", f"{W}/logs/prepare_controlled.log")
    server.terminate()
    time.sleep(8)
    sh("pkill -f llama-server; true")
    assert ok, "the grid prompts were not written"

    assert step("plain pass", f"cd {REPO} && {env} {T}/actx --model '{path}' --prompts runs/acts/controlled_a.prompts --out runs/acts/controlled_a {tok}", f"{W}/logs/plain_pass.log")
    assert step("prepare", f"cd {REPO} && {PY} -B mech/ext_causal.py prepare", f"{W}/logs/ext_prepare.log")
    step("passes", f"cd {REPO} && {env} ACTX={T}/actx MODEL='{path}' bash runs/acts/ext_commands.sh", f"{W}/logs/ext_passes.log")
    step("analyse", f"cd {REPO} && {PY} -B mech/ext_causal.py analyse", f"{W}/logs/ext_analyse.log")
    sh(f"cd {REPO} && cp runs/acts/*.tsv runs/acts/*.csv runs/acts/*.shape runs/acts/ext_commands.sh {W}/mech/ 2>/dev/null; cp results/mech_ext_causal.txt {W}/mech/ 2>/dev/null; true")
    summary["ended"] = time.strftime("%Y-%m-%d %H:%M:%S UTC", time.gmtime())
    with open(f"{W}/mech_summary.json", "w") as fh:
        json.dump(summary, fh, indent=1)
    print(json.dumps(summary, indent=1))
    sh(f"tail -n 60 {W}/logs/ext_analyse.log")


if __name__ == "__main__":
    main()
