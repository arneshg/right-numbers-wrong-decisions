"""Feasibility check on a free Kaggle GPU session (private kernel). It asks no question of the study: it builds the
pinned llama.cpp server with CUDA, serves one 4-bit model file with the frozen study's server flags, and records
what the server reports and how fast it is. Nothing here uses a held-out item."""

import hashlib
import json
import subprocess
import time
import urllib.request

W = "/kaggle/working"
REV = "5b481e71fa41e2ccffdd863dc01f27be48075bd1"
URL = f"https://huggingface.co/bartowski/HuatuoGPT-o1-7B-GGUF/resolve/{REV}/HuatuoGPT-o1-7B-Q4_K_M.gguf"
SHA = "4643521a184cb26df0f7c57da9aead0c632b286a9aff103c9f9dca4dc059abd7"
COMMIT = "171527522"
out = {}


def sh(cmd: str) -> int:
    print("$", cmd, flush=True)
    return subprocess.run(cmd, shell=True, text=True).returncode


def post(path: str, body: dict, timeout: int = 300) -> dict:
    req = urllib.request.Request("http://127.0.0.1:8089" + path, data=json.dumps(body).encode(), headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read())


def get(path: str) -> dict:
    with urllib.request.urlopen("http://127.0.0.1:8089" + path, timeout=30) as r:
        return json.loads(r.read())


sh("nvidia-smi --query-gpu=index,name,memory.total,memory.used --format=csv")
sh("nproc; free -g | head -n 2; df -h /kaggle/working /tmp | cat; cmake --version | head -n 1; gcc --version | head -n 1; nvcc --version | tail -n 2")

t0 = time.time()
sh("git clone -q https://github.com/ggml-org/llama.cpp /tmp/llama.cpp")
sh(f"cd /tmp/llama.cpp && git checkout -q {COMMIT} && echo commits=$(git rev-list --count HEAD) head=$(git rev-parse HEAD)")
sh('LIBCUDA=$(ls /usr/local/cuda/lib64/stubs/libcuda.so /usr/local/cuda/targets/x86_64-linux/lib/stubs/libcuda.so /usr/lib/x86_64-linux-gnu/libcuda.so /usr/lib/x86_64-linux-gnu/libcuda.so.1 /usr/local/nvidia/lib64/libcuda.so.1 /usr/lib64/libcuda.so.1 2>/dev/null | head -n 1); echo libcuda=$LIBCUDA; mkdir -p /tmp/cudastub && ln -sf "$LIBCUDA" /tmp/cudastub/libcuda.so')
rc = sh(f"cd /tmp/llama.cpp && cmake -B build -DGGML_CUDA=ON -DLLAMA_CURL=OFF -DCMAKE_BUILD_TYPE=Release -DCUDA_cuda_driver_LIBRARY=/tmp/cudastub/libcuda.so > {W}/cmake.log 2>&1 && "
        f"cmake --build build --config Release -j 4 --target llama-server > {W}/build.log 2>&1")
out["build_rc"], out["build_minutes"] = rc, round((time.time() - t0) / 60, 1)
sh(f"tail -n 5 {W}/build.log; ls -l /tmp/llama.cpp/build/bin/ | head -n 12")
if rc == 0:
    sh(f"mkdir -p /tmp/llama && cp -r /tmp/llama.cpp/build/bin /tmp/llama/ && tar -czf {W}/llama_bin.tar.gz -C /tmp/llama bin && ls -l {W}/llama_bin.tar.gz")
else:
    sh(f"tail -n 30 {W}/cmake.log; tail -n 30 {W}/build.log")
    raise SystemExit("the server did not build")

t0 = time.time()
sh(f"curl -L --fail --retry 10 -sS -o /tmp/m.gguf '{URL}'")
h = hashlib.sha256()
with open("/tmp/m.gguf", "rb") as fh:
    for chunk in iter(lambda: fh.read(1 << 22), b""):
        h.update(chunk)
out["sha256_ok"], out["download_minutes"] = h.hexdigest() == SHA, round((time.time() - t0) / 60, 1)

flags = "--host 127.0.0.1 --port 8089 -c 4096 -np 1 -ngl 99 -fa on --swa-full --cache-ram 0 --lazy-mode on --no-webui --jinja --reasoning-format deepseek"
for devices in ("0", "0,1"):
    srv = subprocess.Popen(f"CUDA_VISIBLE_DEVICES={devices} /tmp/llama.cpp/build/bin/llama-server -m /tmp/m.gguf {flags} --log-file {W}/server_{devices.replace(',', '_')}.log > {W}/serve_{devices.replace(',', '_')}.out 2>&1", shell=True)
    ready = False
    for _ in range(120):
        time.sleep(3)
        if srv.poll() is not None:
            break
        try:
            if get("/health").get("status") == "ok":
                ready = True
                break
        except Exception:
            pass
    rec = {"ready": ready}
    if ready:
        props = get("/props")
        tpl = props.get("chat_template") or ""
        rec.update(build_info=props.get("build_info"), n_ctx=(props.get("default_generation_settings") or {}).get("n_ctx"), total_slots=props.get("total_slots"),
                   model_path=props.get("model_path"), chat_template_sha256=hashlib.sha256(tpl.encode()).hexdigest(), chat_template_head=tpl[:900])
        filler = " ".join(f"Study {i}: odds ratio 0.{70 + i % 25} (0.5{i % 9} to 1.1{i % 7})." for i in range(60))
        msgs = [{"role": "system", "content": "You answer with one JSON object and nothing else."},
                {"role": "user", "content": filler + " Is 8.0 at or above 9.5? Answer as {\"answer\": true} or {\"answer\": false}."}]
        grammar = 'root ::= "{\\"answer\\": " ("true" | "false") "}"'
        for name, body in (("system_and_grammar", {"messages": msgs, "temperature": 0, "max_tokens": 16, "grammar": grammar}),
                           ("free_text_80", {"messages": msgs[1:], "temperature": 0, "max_tokens": 80})):
            try:
                t1 = time.time()
                r = post("/v1/chat/completions", body)
                rec[name] = {"content": r["choices"][0]["message"].get("content"), "reasoning": (r["choices"][0]["message"].get("reasoning_content") or "")[:200],
                             "finish": r["choices"][0].get("finish_reason"), "usage": r.get("usage"), "timings": r.get("timings"), "wall_s": round(time.time() - t1, 2)}
            except Exception as e:  # the body of an HTTP error says what the template refused
                rec[name] = {"error": repr(e), "body": getattr(e, "read", lambda: b"")()[:600].decode("utf-8", "replace") if hasattr(e, "read") else ""}
    out[f"gpus_{devices}"] = rec
    sh("nvidia-smi --query-gpu=index,memory.used --format=csv,noheader")
    srv.terminate()
    time.sleep(5)
    sh("pkill -f llama-server; sleep 2")

with open(f"{W}/k0_result.json", "w") as fh:
    json.dump(out, fh, indent=1)
print(json.dumps(out, indent=1)[:6000])
