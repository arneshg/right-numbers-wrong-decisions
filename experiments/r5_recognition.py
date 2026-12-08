"""R5 (development topics only): update recognition and dependency inference (condition A of the protocol).

Given the evidence table of a clinical question and an update notice, the model states what kind of change it is,
which studies of THIS evidence base it touches, and whether the evidence for this question changes at all. That
last judgement is the dependency inference a selective-revision system needs before it decides what to recompute:
answering "no" for a real change leaves stale decisions in place; answering "yes" for a control wastes work.

Labels are objective (``scenarios.Update``):

    kind              remove   a study leaves the evidence base (retraction, protocol exclusion, duplicate removed)
                      add      a study enters it (new study, reinstatement)
                      correct  a study's numbers change
                      none     nothing about this evidence base changes (the two negative controls)
    studies           the identifiers touched, as a set
    changes_evidence  true unless the update is a negative control

Two wordings of the notice are run: with study identifiers ("Smith 2010 (S3)") and by name only ("Smith 2010"),
where the identifier has to be found in the table. In the name-only wording the unrelated-retraction control also
drops the sentence saying that the study is not part of this evidence base, so the model has to check the table;
and for an added study, which is not yet in the table and has no identifier it could know, the list of studies is
not scored.

Usage:  python experiments/r5_recognition.py --n-topics 36
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

import pandas as pd  # noqa: E402

from clinrevise import plans, render  # noqa: E402
from clinrevise.llm import Cache, LlamaServer  # noqa: E402
from clinrevise.stats import fmt_ci, rate_ci  # noqa: E402
from clinrevise.topics import eligible_topics  # noqa: E402

KIND = {"withdraw": "remove", "exclude_criteria": "remove", "remove_duplicate": "remove", "add": "add", "reinstate": "add",
        "correct_se": "correct", "correct_estimate": "correct", "none": "none"}  # fmt: skip

QUESTION = (
    "What does this update do to the evidence base shown above?\n"
    "Respond with a JSON object with these fields, in this order:\n"
    'kind: "remove" if a study leaves this evidence base, "add" if a study enters it, "correct" if a study\'s results '
    'change, "none" if nothing in this evidence base changes\n'
    "studies: the identifiers (such as S3) of the studies of this evidence base that are removed, added or corrected; "
    "an empty list if none\n"
    "changes_evidence: true if the evidence for this clinical question is different after the update, otherwise false"
)

GRAMMAR = r'''root ::= "{\"kind\": \"" kind "\", \"studies\": [" ids? "], \"changes_evidence\": " bool "}"
kind ::= "remove" | "add" | "correct" | "none"
ids ::= id (", " id)*
id ::= "\"S" [1-9] [0-9]? "\""
bool ::= "true" | "false"
'''


def strip_ids(text: str) -> str:
    """Remove ' (S3)' style identifiers and the sentences that only restate them."""
    text = re.sub(r" \(S\d+\)", "", text)
    text = re.sub(r" S\d+ is withdrawn from the evidence base\.", " It is withdrawn from the evidence base.", text)
    text = re.sub(r" The duplicate entry S\d+ is removed from the evidence base\.", " The duplicate entry is removed from the evidence base.", text)
    return text.replace(" It is not part of the evidence base for this clinical question.", "")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", type=int, default=8089)
    ap.add_argument("--model", default=str(ROOT.parent / "models" / "medgemma-2-E4B-it-Q4_K_M.gguf"))
    ap.add_argument("--model-sha256", default="dd1faa93f7ad4c163101340870d38a33d16d1006701290d96fc515fe5341da6f")
    ap.add_argument("--tag", default="medgemma2-e4b-q4km")
    ap.add_argument("--n-topics", type=int, default=36)
    ap.add_argument("--name", default="r5_recognition")
    args = ap.parse_args()

    topics = eligible_topics()
    dev = [t for t in topics if t.split == "dev"][: args.n_topics]
    keep = {t.topic_id for t in dev}
    kinds = [k for k in plans.KINDS if k not in ("chain", "reversal")]
    items = [(t, s) for t, s in plans.all_scenarios(topics, split="dev", kinds=kinds) if t.topic_id in keep]
    cache = Cache(ROOT / "runs" / "cache" / f"{args.tag}.jsonl")
    server = LlamaServer.connect(f"http://127.0.0.1:{args.port}", args.model, args.tag, cache, sha256=args.model_sha256)
    out_path = ROOT / "runs" / f"{args.name}_{args.tag}.jsonl"
    done = {}
    if out_path.exists():
        done = {r["call_id"]: r for r in (json.loads(x) for x in open(out_path) if x.strip().endswith("}"))}
    jobs = []
    for t, sc in items:
        u = sc.updates[0]
        table = render.dossier(t, sc.versions[0], "L3", True)  # question and study table only
        full = render.notice(sc, 0, t, True)
        if u.action == "exclude_criteria":
            variants = {"ids": full}  # a protocol change names no study; one wording only
        else:
            variants = {"ids": full, "names": strip_ids(full)}
        for wording, note in variants.items():
            cid = f"{sc.scenario_id}|recognition|{wording}"
            if cid in done:
                continue
            msgs = [{"role": "system", "content": render.SYSTEM_PROMPT},
                    {"role": "user", "content": f"{table}\n\n{note}\n\n{QUESTION}"}]  # fmt: skip
            jobs.append((cid, msgs, sc, u, wording))
    jobs.sort(key=lambda j: j[1][1]["content"])
    print(f"scenarios {len(items)}; calls to run {len(jobs)}; already done {len(done)}", flush=True)
    with open(out_path, "a", encoding="utf-8") as fh:
        for i, (cid, msgs, sc, u, wording) in enumerate(jobs, 1):
            r = server.chat(msgs, max_tokens=80, extra={"grammar": GRAMMAR})
            try:
                o = json.loads(r["content"])
            except json.JSONDecodeError:
                o = None
            truth = {"kind": KIND[u.action], "studies": sorted(u.sids) if u.changes_evidence else [], "changes_evidence": u.changes_evidence}
            row = {
                "call_id": cid, "scenario_id": sc.scenario_id, "topic_id": sc.topic_id, "cluster": sc.cluster, "kind": sc.kind,
                "provenance": sc.provenance, "wording": wording, "truth": truth, "resp": o, "valid": o is not None,
                "kind_ok": bool(o) and o["kind"] == truth["kind"],
                "studies_ok": bool(o) and (sorted(o["studies"]) == truth["studies"]
                                           or (not u.changes_evidence and sorted(o["studies"]) == sorted(u.sids))
                                           or (u.action == "add" and wording == "names")),
                "changes_ok": bool(o) and o["changes_evidence"] == truth["changes_evidence"],
                "gen_tokens": (r.get("usage") or {}).get("completion_tokens"), "wall_s": r.get("wall_s"), "cached": r["cached"],
            }  # fmt: skip
            row["all_ok"] = row["kind_ok"] and row["studies_ok"] and row["changes_ok"]
            fh.write(json.dumps(row, ensure_ascii=False) + "\n")
            fh.flush()
            done[cid] = row
            if i % 40 == 0 or i == len(jobs):
                print(f"  {i}/{len(jobs)}", flush=True)

    d = pd.DataFrame(done.values())
    print(f"\nrows {len(d)}; unreadable {int((~d.valid).sum())}")
    for wording, g in d.groupby("wording"):
        print(f"\nnotice wording: {wording} (percent correct, 95% cluster-bootstrap interval)")
        rows = [{"scenario kind": k, "n": len(s), "kind": fmt_ci(rate_ci(s, "kind_ok")), "studies": fmt_ci(rate_ci(s, "studies_ok")),
                 "changes_evidence": fmt_ci(rate_ci(s, "changes_ok")), "all three": fmt_ci(rate_ci(s, "all_ok"))} for k, s in g.groupby("kind")]  # fmt: skip
        rows.append({"scenario kind": "ALL", "n": len(g), "kind": fmt_ci(rate_ci(g, "kind_ok")), "studies": fmt_ci(rate_ci(g, "studies_ok")),
                     "changes_evidence": fmt_ci(rate_ci(g, "changes_ok")), "all three": fmt_ci(rate_ci(g, "all_ok"))})  # fmt: skip
        print(pd.DataFrame(rows).to_string(index=False))
        real = g[g.truth.apply(lambda t: t["changes_evidence"])]
        ctrl = g[~g.truth.apply(lambda t: t["changes_evidence"])]
        print(f"   dependency inference: real changes recognised as changes {fmt_ci(rate_ci(real, 'changes_ok'))} (n={len(real)}); "
              f"controls recognised as no change {fmt_ci(rate_ci(ctrl, 'changes_ok'))} (n={len(ctrl)})")  # fmt: skip


if __name__ == "__main__":
    main()
