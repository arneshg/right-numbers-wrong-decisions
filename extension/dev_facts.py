"""What a rehearsal on development material showed, read for technical facts only.

    python extension/dev_facts.py --session k3-b5 [k2-mg ...]

A rehearsal runs the registered models on development items before the extension's protocol is frozen. Its answers
would tell the author which models show the effect, so they are not looked at: this script is the only reader of
those rows before the freeze, and it reads none of the fields that say what a model answered or whether it was
right (``correct``, ``resp``, ``decision``, ``content``, ``p``, ``truth`` and the fields derived from them). It
reads what a rehearsal is for: that the registered file was served under the registered build, what rules S1 and C1
decided, the server's sampler, the gate's verdict (a property of the read-out), how many answers were valid objects
and how many were cut at the token limit, whether the reasoning field stayed empty, and how long a request takes.

It writes extension/results/dev_facts_<session>.json and prints a table.
"""

from __future__ import annotations

import argparse
import json
import statistics
from collections import defaultdict
from pathlib import Path

EXT = Path(__file__).resolve().parent
SESSIONS = EXT / "kaggle" / "sessions"
READ = {"call_id", "fmt", "mode", "valid", "finish_reason", "reasoning", "prompt_tokens", "gen_tokens", "prompt_ms", "gen_ms", "prompt_n_evaluated",
        "wall_s", "cached", "p_candidates", "field", "key"}  # fmt: skip
# the frozen study's own rehearsal rows of the same file, by stage: a row of the control must carry the same request key
FROZEN_SHA = "dd1faa93f7ad4c163101340870d38a33d16d1006701290d96fc515fe5341da6f"
FROZEN_DEV = {"dev_gen": "confirm_dev_items", "dev_gen0": "confirm_dev_items", "dev_probes": "confirm_dev_probes", "dev_free": "confirm_dev_think",
              "dev_sweep": "confirm_dev_sweep"}  # fmt: skip


def rows(path: Path) -> list[dict]:
    """The rows of a run file, reduced on reading to the technical fields; the first row of an id is kept."""
    out, seen = [], set()
    if not path.exists():
        return out
    with open(path, encoding="utf-8") as fh:
        for line in fh:
            try:
                r = json.loads(line)
            except ValueError:
                continue
            if isinstance(r, dict) and r.get("call_id") not in seen:
                seen.add(r.get("call_id"))
                r["reasoning"] = bool(str(r.get("reasoning") or "").strip())  # only whether the field is empty
                out.append({k: v for k, v in r.items() if k in READ})
    return out


def keys_against_frozen(stage: str, rs: list[dict]) -> dict | None:
    """For the frozen study's own file: how many rows of this stage have the id of a row of the frozen study's
    rehearsal, and how many of those carry the same key (file hash, server build and the whole request)."""
    path = EXT.parent / "runs" / f"{FROZEN_DEV.get(stage)}_medgemma2-e4b-q4km.jsonl"
    if stage not in FROZEN_DEV or not path.exists():
        return None
    frozen = {r["call_id"]: r.get("key") for r in rows(path)}
    both = [r for r in rs if r.get("call_id") in frozen]
    return {"ids_also_in_the_frozen_rehearsal": len(both), "with_the_same_request_key": sum(1 for r in both if r.get("key") == frozen[r["call_id"]])}


def mean(xs: list[float]) -> float | None:
    xs = [x for x in xs if isinstance(x, (int, float))]
    return round(statistics.fmean(xs), 3) if xs else None


def rate(tokens: list, ms: list) -> float | None:
    pairs = [(t, m) for t, m in zip(tokens, ms, strict=True) if isinstance(t, (int, float)) and isinstance(m, (int, float)) and m > 0]
    total = sum(m for _, m in pairs)
    return round(1000 * sum(t for t, _ in pairs) / total, 1) if total else None


def calls_facts(rs: list[dict]) -> dict:
    by: dict[str, list[dict]] = defaultdict(list)
    for r in rs:
        by[str(r.get("fmt") or r.get("mode"))].append(r)
    fresh = [r for r in rs if not r.get("cached")]
    out = {"rows": len(rs), "valid": sum(1 for r in rs if r.get("valid")), "cut_at_the_token_limit": sum(1 for r in rs if r.get("finish_reason") == "length"),
           "reasoning_field_not_empty": sum(1 for r in rs if r.get("reasoning")), "seconds_per_request": mean([r.get("wall_s") for r in fresh]),
           "generated_tokens_per_second": rate([r.get("gen_tokens") for r in fresh], [r.get("gen_ms") for r in fresh]),
           "prompt_tokens_per_second": rate([r.get("prompt_n_evaluated") for r in fresh], [r.get("prompt_ms") for r in fresh]),
           "prompt_tokens_longest": max((r.get("prompt_tokens") or 0 for r in rs), default=None), "by_format": {}}  # fmt: skip
    for fmt, xs in sorted(by.items()):
        out["by_format"][fmt] = {"rows": len(xs), "valid": sum(1 for r in xs if r.get("valid")), "cut": sum(1 for r in xs if r.get("finish_reason") == "length"),
                                 "reasoning_field_not_empty": sum(1 for r in xs if r.get("reasoning")), "generated_tokens_mean": mean([r.get("gen_tokens") for r in xs]),
                                 "generated_tokens_most": max((r.get("gen_tokens") or 0 for r in xs), default=None), "seconds_per_request": mean([r.get("wall_s") for r in xs if not r.get("cached")])}  # fmt: skip
    return out


def probes_facts(rs: list[dict]) -> dict:
    mass = [r.get("p_candidates") for r in rs if isinstance(r.get("p_candidates"), (int, float))]
    fresh = [r for r in rs if not r.get("cached")]
    return {"rows": len(rs), "with_at_least_0.90_on_the_candidates": sum(1 for m in mass if m >= 0.90), "smallest_mass": round(min(mass), 4) if mass else None,
            "seconds_per_request": mean([r.get("wall_s") for r in fresh]), "prompt_tokens_longest": max((r.get("prompt_tokens") or 0 for r in rs), default=None)}  # fmt: skip


def session_facts(name: str) -> dict:
    base = SESSIONS / name
    summary = json.loads((base / "session_summary.json").read_text(encoding="utf-8")) if (base / "session_summary.json").exists() else {}
    out = {"session": name, "code": summary.get("code_sha256"), "gpus": summary.get("gpus"), "server_from": summary.get("server_from"),
           "server_version": summary.get("server_version"), "plan": summary.get("plan"), "stopped": summary.get("stopped"), "hours": summary.get("hours"),
           "script_is_the_archives": summary.get("script_is_the_archives"), "models": {}}  # fmt: skip
    for tag, rec in (summary.get("models") or {}).items():
        m = {k: rec.get(k) for k in ("outcome", "stages", "gpu", "fetch_minutes", "load_seconds", "gpu_memory", "run_minutes", "run_exit_code", "attempts", "rows")}
        info = [json.loads(x) for x in (base / "runs" / f"runinfo_{tag}.jsonl").read_text(encoding="utf-8").splitlines() if x.strip()] if (base / "runs" / f"runinfo_{tag}.jsonl").exists() else []
        if info:
            last = info[-1]
            server = last.get("server") or {}
            m["run_info"] = {"file": last.get("model_file"), "file_sha256": last.get("model_file_sha256"), "build": (last.get("identity") or {}).get("server_build"),
                             "n_ctx": (last.get("identity") or {}).get("n_ctx"), "system_role": last.get("system_role"), "chat_template_sha256": server.get("chat_template_sha256"),
                             "default_sampler": server.get("default_sampler"), "token_limit_factor": last.get("token_limit_factor"),
                             "candidates": {k: {"maps": v.get("maps"), "unusable": v.get("unusable")} for k, v in (last.get("candidates") or {}).items()}}  # fmt: skip
        for p in sorted((base / "results").glob(f"gate_{tag}.json")) if (base / "results").exists() else []:
            g = json.loads(p.read_text(encoding="utf-8"))
            m["gate"] = {k: g.get(k) for k in ("verdict", "n_probes", "n_meeting", "share", "smallest_p_candidates")}
        for p in sorted((base / "results").glob(f"check*_{tag}.json")) if (base / "results").exists() else []:
            c = json.loads(p.read_text(encoding="utf-8"))
            m["check"] = {"rendered_prompt_head": str(c.get("rendered_prompt_head") or c.get("rendered_prompt") or "")[:700],
                          "rendered_prompt_tail": str(c.get("rendered_prompt_tail") or c.get("rendered_prompt") or "")[-300:], "prefill_example": c.get("prefill_example")}  # fmt: skip
        m["stages"] = {}
        for p in sorted((base / "runs").glob(f"*_{tag}.jsonl")) if (base / "runs").exists() else []:
            stage = p.name[: -len(f"_{tag}.jsonl")]
            if stage == "runinfo":
                continue
            rs = rows(p)
            m["stages"][stage] = probes_facts(rs) if rs and "p_candidates" in rs[0] else calls_facts(rs)
            if (m.get("run_info") or {}).get("file_sha256") == FROZEN_SHA and keys_against_frozen(stage, rs):
                m["stages"][stage]["against_the_frozen_rehearsal"] = keys_against_frozen(stage, rs)
        out["models"][tag] = m
    return out


def show(facts: dict) -> None:
    print(f"session {facts['session']}: {facts['hours']} h; stopped: {facts['stopped']}; script is the archive's: {facts['script_is_the_archives']}")
    print(f"  plan check: {json.dumps(facts['plan'])[:400]}")
    for tag, m in facts["models"].items():
        ri = m.get("run_info") or {}
        print(f"\n{tag}: {m.get('outcome')}; load {m.get('load_seconds')} s; GPU memory {m.get('gpu_memory')}; run {m.get('run_minutes')} min")
        print(f"  build {ri.get('build')}, context {ri.get('n_ctx')}, system role {ri.get('system_role')}, template {str(ri.get('chat_template_sha256'))[:12]}, sampler {ri.get('default_sampler')}")
        for k, v in (ri.get("candidates") or {}).items():
            print(f"  candidates of {k}: unusable {v['unusable']}; maps {v['maps']}")
        print(f"  gate: {m.get('gate')}")
        for stage, f in m["stages"].items():
            if "valid" in f:
                print(f"  {stage}: {f['rows']} answers, {f['valid']} valid, {f['cut_at_the_token_limit']} cut, reasoning field not empty in {f['reasoning_field_not_empty']}; "
                      f"{f['seconds_per_request']} s a request, {f['generated_tokens_per_second']} generated and {f['prompt_tokens_per_second']} prompt tokens a second")  # fmt: skip
                for fmt, x in f["by_format"].items():
                    print(f"      {fmt}: {x['rows']} rows, {x['valid']} valid, {x['cut']} cut, tokens mean {x['generated_tokens_mean']} most {x['generated_tokens_most']}, {x['seconds_per_request']} s")
            else:
                print(f"  {stage}: {f['rows']} probes, {f['with_at_least_0.90_on_the_candidates']} with at least 0.90 on the candidates (smallest {f['smallest_mass']}); {f['seconds_per_request']} s a request")
            if "against_the_frozen_rehearsal" in f:
                print(f"      against the frozen study's rehearsal: {f['against_the_frozen_rehearsal']}")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--session", nargs="+", required=True)
    args = ap.parse_args()
    for name in args.session:
        facts = session_facts(name)
        (EXT / "results").mkdir(exist_ok=True)
        (EXT / "results" / f"dev_facts_{name}.json").write_text(json.dumps(facts, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
        show(facts)


if __name__ == "__main__":
    main()
