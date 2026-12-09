"""R7b: the sampled reasoning answers of the rehearsal, repeated with min-p set to zero.

The rehearsal's sampled arm sent temperature 1.0, top-p 0.95, top-k 64 and a seed, and left min-p to the server,
whose default in this build is 0.05. The model card's sampler has no min-p, so the confirmatory request sets it to
0 (experiments/confirm.py, SAMPLER). This script makes that request for the same ten development items and writes
the answers to a file of its own; the rehearsal's rows are not touched. Development topics only.

    python experiments/r7b_sampler_check.py            # needs the model server on port 8089
"""

from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from clinrevise.llm import KNOWN_MODELS, Cache, LlamaServer  # noqa: E402
from clinrevise.runner import load_results, run_calls  # noqa: E402
from clinrevise.topics import eligible_topics  # noqa: E402

_spec = importlib.util.spec_from_file_location("confirm_experiment", ROOT / "experiments" / "confirm.py")
cf = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(cf)


def main() -> None:
    tag = cf.MAIN_TAG
    model = ROOT.parent / "models" / cf.MAIN_MODEL
    items = cf.sample_items(eligible_topics(), "dev")
    calls = [c for c in cf.think_calls(items, 2) if c.call_id.endswith("|sampled")]  # the rehearsal's subsample: two per position
    assert len(calls) == 10 and all(c.meta["split"] == "dev" for c in calls)
    server = LlamaServer.connect("http://127.0.0.1:8089", model, tag, Cache(ROOT / "runs" / "cache" / f"{tag}_confirm_dev.jsonl"), sha256=KNOWN_MODELS[cf.MAIN_MODEL][0])
    out = ROOT / "runs" / f"r7b_sampler_minp0_{tag}.jsonl"
    new = run_calls(server, calls, out, every=1)
    old = load_results(ROOT / "runs" / f"confirm_dev_think_{tag}.jsonl")
    rows = []
    for c in calls:
        a, b = old.get(c.call_id), new[c.call_id]
        rows.append({"item": c.call_id.split("|fresh")[0], "position": c.meta["stratum_label"], "min_p_0.05": None if a is None else [bool(a["decision_ok"]), a["gen_tokens"]],
                     "min_p_0": [bool(b["decision_ok"]), b["gen_tokens"]], "same_text": a is not None and a["content"] == b["content"]})  # fmt: skip
    for r in rows:
        print(json.dumps(r))
    print(f"decisions correct with min-p 0: {sum(r['min_p_0'][0] for r in rows)} of {len(rows)}; in the rehearsal (server default 0.05): "
          f"{sum(bool(r['min_p_0.05'] and r['min_p_0.05'][0]) for r in rows)} of {len(rows)}; identical answers {sum(r['same_text'] for r in rows)}; "
          f"mean new tokens {sum(r['min_p_0'][1] for r in rows) / len(rows):.0f} against {sum(r['min_p_0.05'][1] for r in rows if r['min_p_0.05']) / max(1, sum(1 for r in rows if r['min_p_0.05'])):.0f}; "
          f"unfinished {sum(new[c.call_id]['finish_reason'] == 'length' for c in calls)}")  # fmt: skip


if __name__ == "__main__":
    main()
