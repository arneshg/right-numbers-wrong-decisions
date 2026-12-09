"""Client for the local llama.cpp server, with an exact-input result cache.

All experimental model outputs come through this module. Two calls are used:

* ``first_token`` renders the chat with the model's own template, asks for ONE token greedily and returns the
  probability the model assigns to every candidate first token. The probability of each answer option is read from
  this distribution, so a "direct" decision has no sampling noise at all.
* ``chat`` runs an ordinary chat completion (used for the thinking mode and for numeric probes).

Every result is cached under a key made of the checkpoint's SHA-256, the server build, the endpoint and the complete
request body, so an output can never be reused for a different model, prompt, precision or decoding configuration.
"""

from __future__ import annotations

import gzip
import hashlib
import json
import math
import time
from dataclasses import dataclass
from pathlib import Path

import requests

__all__ = ["KNOWN_MODELS", "Cache", "LlamaServer", "ModelIdentity", "open_append", "sha256_file"]

# Weight files used in this project: file name -> (SHA-256, tag). ``LlamaServer.connect`` refuses a hash or tag that
# contradicts this table, so results of one model cannot be stored under the identity of another by a default
# command-line argument.
KNOWN_MODELS: dict[str, tuple[str, str]] = {
    "medgemma-2-E4B-it-Q4_K_M.gguf": ("dd1faa93f7ad4c163101340870d38a33d16d1006701290d96fc515fe5341da6f", "medgemma2-e4b-q4km"),
    "gemma-4-E4B-it-UD-Q4_K_XL.gguf": ("3cf61de12daa015ee0f7b68e7b7c541405bf220e1e942bad8b47cab827d7df80", "gemma4-e4b-udq4kxl"),
    "medgemma-2-E4B-it-UD-Q4_K_XL.gguf": ("a197e29718b3195847f858c85063a519758ecaf4a1e4ecf549843c05c2b4e551", "medgemma2-e4b-udq4kxl"),
}


def open_append(path: str | Path):
    """Open a JSONL file for appending. If an interrupted write left it without a final newline, start a new line
    first, so that the next record is not glued onto the torn one."""
    p = Path(path)
    torn = False
    if p.exists() and p.stat().st_size > 0:
        with open(p, "rb") as fh:
            fh.seek(-1, 2)
            torn = fh.read(1) != b"\n"
    fh = open(p, "a", encoding="utf-8")  # noqa: SIM115 - the caller closes it
    if torn:
        fh.write("\n")
    return fh


def sha256_file(path: str | Path, chunk: int = 1 << 22) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        while block := fh.read(chunk):
            h.update(block)
    return h.hexdigest()


@dataclass(frozen=True)
class ModelIdentity:
    """What exactly produced an output. ``tag`` is a short human label; ``sha256`` identifies the weights file."""

    tag: str
    sha256: str
    path: str
    server_build: str
    n_ctx: int

    @property
    def key(self) -> str:
        return f"{self.sha256}|{self.server_build}"


class Cache:
    """Append-only JSONL cache: one line per (key, result). Safe to interrupt; reloads on start.

    Only the position of each record is held in memory; a result is read from the file when it is asked for. A run
    of tens of thousands of probes, each with thirty alternatives, would otherwise keep gigabytes of parsed JSON in
    the memory of a machine that has none to spare.
    """

    _HEAD = b'{"key": "'

    def __init__(self, path: str | Path):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self._idx: dict[str, tuple[int, int]] = {}
        self._mem: dict[str, dict] = {}  # used only for compressed snapshots, which cannot be read by position
        self._fh = None
        if not self.path.exists():
            return
        if self.path.suffix == ".gz":
            with gzip.open(self.path, "rt", encoding="utf-8") as fh:
                for line in fh:
                    try:
                        rec = json.loads(line)
                    except json.JSONDecodeError:
                        continue
                    self._mem[rec["key"]] = rec["result"]
            return
        pos = 0
        with open(self.path, "rb") as fh:
            for line in fh:
                n = len(line)
                # a complete record starts with the key and ends with "}" and a newline; a torn line is skipped
                end = line.find(b'"', 9)
                if line.startswith(self._HEAD) and line.endswith(b"}\n") and end > 9:
                    self._idx[line[9:end].decode("utf-8", "replace")] = (pos, n)
                pos += n

    def __len__(self) -> int:
        return len(self._idx) + len(self._mem)

    def __contains__(self, key: str) -> bool:
        return key in self._idx or key in self._mem

    def get(self, key: str) -> dict | None:
        if key in self._mem:
            return self._mem[key]
        loc = self._idx.get(key)
        if loc is None:
            return None
        if self._fh is None:
            self._fh = open(self.path, "rb")  # noqa: SIM115 - kept open for the life of the cache
        self._fh.seek(loc[0])
        try:
            rec = json.loads(self._fh.read(loc[1]))
        except json.JSONDecodeError:
            del self._idx[key]  # a damaged record is treated as absent and will be recomputed
            return None
        return rec["result"] if rec.get("key") == key else None

    def put(self, key: str, result: dict) -> None:
        if self.path.suffix == ".gz":
            raise RuntimeError("a compressed cache snapshot is read-only")
        data = (json.dumps({"key": key, "result": result}, ensure_ascii=False) + "\n").encode("utf-8")
        with open_append(self.path) as fh:
            fh.flush()
            pos = fh.tell()
            fh.buffer.write(data)
            fh.flush()
        self._idx[key] = (pos, len(data))


class LlamaServer:
    # One read may take long: a reasoning answer at its token limit needs minutes at normal speed and has needed over
    # an hour when the machine was under memory pressure. The governor of the queue stops a server that stays paused,
    # so a long limit costs nothing.
    def __init__(self, base_url: str, identity: ModelIdentity, cache: Cache | None = None, timeout: float = 14400.0):
        self.base = base_url.rstrip("/")
        self.identity = identity
        self.cache = cache
        self.timeout = timeout
        self.session = requests.Session()
        self.calls = 0
        self.cache_hits = 0

    # ------------------------------------------------------------------------------------------------ plumbing
    @staticmethod
    def connect(base_url: str, model_path: str | Path, tag: str, cache: Cache | None = None,
                sha256: str | None = None) -> LlamaServer:  # fmt: skip
        """Check that the server at ``base_url`` serves ``model_path`` and build the identity from it."""
        props = requests.get(base_url.rstrip("/") + "/props", timeout=30).json()
        served = props.get("model_path", "")
        if Path(served).name != Path(model_path).name:
            raise RuntimeError(f"server serves {served!r}, expected {Path(model_path).name!r}")
        known = KNOWN_MODELS.get(Path(model_path).name)
        if known is not None:
            if sha256 is not None and sha256 != known[0]:
                raise RuntimeError(f"hash given for {Path(model_path).name} is not the registered one ({known[0][:12]}...)")
            if tag != known[1]:
                raise RuntimeError(f"tag {tag!r} given for {Path(model_path).name}, registered tag is {known[1]!r}")
            sha256 = known[0]
        ident = ModelIdentity(
            tag=tag, sha256=sha256 or sha256_file(model_path), path=str(model_path),
            server_build=str(props.get("build_info", "")),
            n_ctx=int(props.get("default_generation_settings", {}).get("n_ctx", 0)),
        )  # fmt: skip
        return LlamaServer(base_url, ident, cache)

    def request_key(self, endpoint: str, body: dict) -> str:
        """The cache key of a request: model identity, endpoint and the complete body."""
        return hashlib.sha256(
            json.dumps([self.identity.key, endpoint, body], sort_keys=True, ensure_ascii=False).encode()
        ).hexdigest()

    def _post(self, endpoint: str, body: dict, use_cache: bool = True) -> dict:
        key = self.request_key(endpoint, body)
        if use_cache and self.cache is not None and (hit := self.cache.get(key)) is not None:
            self.cache_hits += 1
            return {**hit, "_cached": True, "_key": key}
        t0 = time.time()
        r = self.session.post(self.base + endpoint, json=body, timeout=self.timeout)
        r.raise_for_status()
        out = r.json()
        out["_wall_s"] = round(time.time() - t0, 3)
        self.calls += 1
        if use_cache and self.cache is not None:
            self.cache.put(key, out)
        return {**out, "_cached": False, "_key": key}

    # ---------------------------------------------------------------------------------------------- templates
    def render(self, messages: list[dict], enable_thinking: bool = False) -> str:
        """The exact prompt string the model's chat template produces (generation prompt included)."""
        body = {"messages": messages, "chat_template_kwargs": {"enable_thinking": enable_thinking}}
        return self._post("/apply-template", body)["prompt"]

    def tokenize(self, text: str) -> list[int]:
        return self._post("/tokenize", {"content": text, "add_special": False, "parse_special": True})["tokens"]

    # ------------------------------------------------------------------------------------------------- direct
    def _first_token_body(self, messages: list[dict], n_probs: int, prefill: str) -> dict:
        prompt = self.render(messages, enable_thinking=False) + prefill
        return {
            "prompt": prompt, "n_predict": 1, "temperature": 0.0, "top_k": 0, "top_p": 1.0, "min_p": 0.0,
            "n_probs": n_probs, "post_sampling_probs": False, "cache_prompt": True, "seed": 0,
            "samplers": ["temperature"], "return_tokens": True,
        }  # fmt: skip

    def first_token_key(self, messages: list[dict], n_probs: int = 40, prefill: str = "") -> str:
        """The key ``first_token`` would use for this request (no generation; the template call is itself cached)."""
        return self.request_key("/completion", self._first_token_body(messages, n_probs, prefill))

    def first_token(self, messages: list[dict], n_probs: int = 40, prefill: str = "") -> dict:
        """Greedy single-token continuation of the rendered chat and the distribution over the first token.

        Returns ``{"token": str, "probs": {token_text: probability}, "prompt_tokens": int, "timings": {...}}``.
        ``prefill`` is appended to the rendered prompt (start of the model's turn) and is empty in all main runs.
        """
        out = self._post("/completion", self._first_token_body(messages, n_probs, prefill))
        probs: dict[str, float] = {}
        cp = out.get("completion_probabilities") or []
        if cp:
            for alt in cp[0].get("top_logprobs", []):
                probs[alt["token"]] = probs.get(alt["token"], 0.0) + math.exp(alt["logprob"])
        return {
            "token": out.get("content", ""), "probs": probs, "prompt_tokens": out.get("tokens_evaluated"),
            "timings": out.get("timings", {}), "wall_s": out.get("_wall_s"), "cached": out["_cached"], "key": out["_key"],
        }  # fmt: skip

    # --------------------------------------------------------------------------------------------------- chat
    @staticmethod
    def _chat_body(messages: list[dict], enable_thinking: bool, max_tokens: int, temperature: float, seed: int,
                   top_p: float, top_k: int, extra: dict | None) -> dict:  # fmt: skip
        body = {
            "messages": messages, "max_tokens": max_tokens, "temperature": temperature, "seed": seed, "top_p": top_p,
            "top_k": top_k, "cache_prompt": True, "chat_template_kwargs": {"enable_thinking": enable_thinking},
        }  # fmt: skip
        if extra:
            body.update(extra)
        return body

    def chat_key(self, messages: list[dict], *, enable_thinking: bool = False, max_tokens: int = 256,
                 temperature: float = 0.0, seed: int = 0, top_p: float = 1.0, top_k: int = 0,
                 extra: dict | None = None) -> str:  # fmt: skip
        """The key ``chat`` would use for this request, without making it."""
        body = self._chat_body(messages, enable_thinking, max_tokens, temperature, seed, top_p, top_k, extra)
        return self.request_key("/v1/chat/completions", body)

    def chat(self, messages: list[dict], *, enable_thinking: bool = False, max_tokens: int = 256,
             temperature: float = 0.0, seed: int = 0, top_p: float = 1.0, top_k: int = 0,
             extra: dict | None = None) -> dict:  # fmt: skip
        """Chat completion. With ``temperature=0`` decoding is greedy; otherwise the given sampler settings apply."""
        body = self._chat_body(messages, enable_thinking, max_tokens, temperature, seed, top_p, top_k, extra)
        out = self._post("/v1/chat/completions", body)
        msg = out["choices"][0]["message"]
        return {
            "content": msg.get("content") or "", "reasoning": msg.get("reasoning_content") or "",
            "finish_reason": out["choices"][0].get("finish_reason"), "usage": out.get("usage", {}),
            "timings": out.get("timings", {}), "wall_s": out.get("_wall_s"), "cached": out["_cached"], "key": out["_key"],
        }  # fmt: skip
