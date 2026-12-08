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

__all__ = ["Cache", "LlamaServer", "ModelIdentity", "sha256_file"]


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
    """Append-only JSONL cache: one line per (key, result). Safe to interrupt; reloads on start."""

    def __init__(self, path: str | Path):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self._mem: dict[str, dict] = {}
        if self.path.exists():
            opener = gzip.open if self.path.suffix == ".gz" else open
            with opener(self.path, "rt", encoding="utf-8") as fh:
                for line in fh:
                    line = line.strip()
                    if not line:
                        continue
                    try:
                        rec = json.loads(line)
                    except json.JSONDecodeError:
                        continue  # a torn final line from an interrupted run
                    self._mem[rec["key"]] = rec["result"]

    def __len__(self) -> int:
        return len(self._mem)

    def get(self, key: str) -> dict | None:
        return self._mem.get(key)

    def put(self, key: str, result: dict) -> None:
        self._mem[key] = result
        with open(self.path, "a", encoding="utf-8") as fh:
            fh.write(json.dumps({"key": key, "result": result}, ensure_ascii=False) + "\n")
            fh.flush()


class LlamaServer:
    def __init__(self, base_url: str, identity: ModelIdentity, cache: Cache | None = None, timeout: float = 1800.0):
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
        ident = ModelIdentity(
            tag=tag, sha256=sha256 or sha256_file(model_path), path=str(model_path),
            server_build=str(props.get("build_info", "")),
            n_ctx=int(props.get("default_generation_settings", {}).get("n_ctx", 0)),
        )  # fmt: skip
        return LlamaServer(base_url, ident, cache)

    def _post(self, endpoint: str, body: dict, use_cache: bool = True) -> dict:
        key = hashlib.sha256(
            json.dumps([self.identity.key, endpoint, body], sort_keys=True, ensure_ascii=False).encode()
        ).hexdigest()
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
    def first_token(self, messages: list[dict], n_probs: int = 40, prefill: str = "") -> dict:
        """Greedy single-token continuation of the rendered chat and the distribution over the first token.

        Returns ``{"token": str, "probs": {token_text: probability}, "prompt_tokens": int, "timings": {...}}``.
        ``prefill`` is appended to the rendered prompt (start of the model's turn) and is empty in all main runs.
        """
        prompt = self.render(messages, enable_thinking=False) + prefill
        body = {
            "prompt": prompt, "n_predict": 1, "temperature": 0.0, "top_k": 0, "top_p": 1.0, "min_p": 0.0,
            "n_probs": n_probs, "post_sampling_probs": False, "cache_prompt": True, "seed": 0,
            "samplers": ["temperature"], "return_tokens": True,
        }  # fmt: skip
        out = self._post("/completion", body)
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
    def chat(self, messages: list[dict], *, enable_thinking: bool = False, max_tokens: int = 256,
             temperature: float = 0.0, seed: int = 0, top_p: float = 1.0, top_k: int = 0,
             extra: dict | None = None) -> dict:  # fmt: skip
        """Chat completion. With ``temperature=0`` decoding is greedy; otherwise the given sampler settings apply."""
        body = {
            "messages": messages, "max_tokens": max_tokens, "temperature": temperature, "seed": seed, "top_p": top_p,
            "top_k": top_k, "cache_prompt": True, "chat_template_kwargs": {"enable_thinking": enable_thinking},
        }  # fmt: skip
        if extra:
            body.update(extra)
        out = self._post("/v1/chat/completions", body)
        msg = out["choices"][0]["message"]
        return {
            "content": msg.get("content") or "", "reasoning": msg.get("reasoning_content") or "",
            "finish_reason": out["choices"][0].get("finish_reason"), "usage": out.get("usage", {}),
            "timings": out.get("timings", {}), "wall_s": out.get("_wall_s"), "cached": out["_cached"], "key": out["_key"],
        }  # fmt: skip
