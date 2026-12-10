"""Build the results-blind review package for human reviewers. No model output is read: everything comes from the
frozen benchmark, the frozen rendering code and the documents.

    python review/build_package.py

Writes, under review/:
    clinician/scenarios.md      20 scenarios as the model sees them, with the reference decisions
    statistician/syntheses.md   10 evidence sets to pool by the stated method (study-level log odds ratios and SEs)
    statistician/answers.md     the benchmark's values for those 10, to be opened after the reviewer has computed

The scenarios and evidence sets are chosen by a rule on identifiers only (a keyed hash), so that nobody picks them:
two scenarios of each of nine kinds with one update and no second topic, one chain and one reversal; eight evidence
sets by the same hash, and the two development evidence sets whose restricted likelihood has two local maxima
(a fresh-eyes check found them: verification/fresh_eyes/), which test the convention that matters most.
The forms (review/*/form.md) and review/README.md are written by hand and are not touched by this script.
"""

from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from clinrevise import conditions, render  # noqa: E402
from clinrevise.scenarios import build_scenarios  # noqa: E402
from clinrevise.topics import eligible_topics  # noqa: E402

SEED = "clinrevise-review-v1"
KINDS = ("add_new", "withdraw_hi", "withdraw_lo", "uncertainty", "correct", "dedup", "criteria_rct", "criteria_rob", "irrelevant_admin")
EXTRA = ("chain", "reversal")
TWO_MAXIMA = (("T38-uncertainty", 0), ("T24-dedup", 0))
NAME = {"FAVOUR_INTERVENTION": "intervention", "FAVOUR_COMPARATOR": "comparator", "INSUFFICIENT_EVIDENCE": "insufficient"}


def rank(key: str) -> str:
    return hashlib.sha256(f"{SEED}|{key}".encode()).hexdigest()


def stored() -> list[dict]:
    rows = []
    for name in ("scenarios_dev.jsonl", "scenarios_heldout.jsonl"):
        with open(ROOT / "benchmark" / name, encoding="utf-8") as fh:
            rows += [json.loads(line) for line in fh]
    return rows


def pick(rows: list[dict]) -> list[str]:
    ids = []
    for kind in KINDS:
        ids += sorted((r["scenario_id"] for r in rows if r["kind"] == kind), key=rank)[:2]
    for kind in EXTRA:
        ids += sorted((r["scenario_id"] for r in rows if r["kind"] == kind), key=rank)[:1]
    return ids


def clinician(rows: list[dict], ids: list[str]) -> str:
    topics = {t.topic_id: t for t in eligible_topics()}
    by_id = {r["scenario_id"]: r for r in rows}
    out = ["# Scenarios for the clinical reviewer\n",
           "Twenty scenarios of the benchmark, chosen by a rule on their identifiers and by nobody's judgement. Each shows the evidence as the model is shown it after the "
           "change, the notice that announced the change, and four hypothetical patients with the decision the stated rule gives before and after. No answer of any model "
           "is shown here or anywhere in this package.\n",
           "The rule, in the benchmark's words, is part of the first scenario's full prompt below. In short: favour the intervention if the lower limit of the 95% interval "
           "of the absolute risk reduction is at or above the patient's minimum required benefit; favour the comparator if the upper limit is below it; otherwise the "
           "evidence is insufficient.\n"]  # fmt: skip
    for n, sid in enumerate(ids, 1):
        r = by_id[sid]
        topic = topics[r["topic_id"]]
        sc = next(s for s in build_scenarios(topic, None, kinds=(r["kind"],)) if s.scenario_id == sid)
        last = len(sc.versions) - 1
        out.append(f"\n## Scenario {n} (`{sid}`; kind of change: {r['kind']}; provenance: {r['provenance']})\n")
        if n == 1:
            p = sc.patients[0]
            msgs = conditions.fresh(topic, sc, p, last)
            out.append("**The complete prompt for one patient, as the model receives it** (system text, then the user text):\n")
            out.append("```text\n" + msgs[0]["content"].strip() + "\n\n-----\n\n" + msgs[1]["content"].strip() + "\n```\n")
        for step in range(len(sc.updates)):
            out.append(f"**Notice {step + 1}, as shown to the model:**\n\n```text\n" + render.notice(sc, step, topic).strip() + "\n```\n")
        out.append("**Evidence after the change, as shown to the model:**\n\n```text\n" + render.dossier(topic, sc.versions[last]).strip() + "\n```\n")
        out.append("| Patient | Baseline risk | Minimum required benefit (points) | Rule's decision before | Rule's decision after | Should the decision change? |")
        out.append("| --- | --- | --- | --- | --- | --- |")
        for p in sc.patients:
            out.append(f"| {p.pid} | {p.p0_pct:g}% | {p.threshold_pp:g} | {NAME.get(p.decisions[0], p.decisions[0])} | {NAME.get(p.decisions[last], p.decisions[last])} | "
                       f"{'yes' if p.role == 'affected' else 'no'} |")  # fmt: skip
    return "\n".join(out) + "\n"


def statistician(rows: list[dict]) -> tuple[str, str]:
    by_id = {r["scenario_id"]: r for r in rows}
    cands = sorted(((r["scenario_id"], v["index"]) for r in rows for v in r["versions"] if (r["scenario_id"], v["index"]) not in TWO_MAXIMA),
                   key=lambda k: rank(f"{k[0]}#{k[1]}"))[:8]  # fmt: skip
    chosen = sorted(list(cands) + list(TWO_MAXIMA), key=lambda k: rank(f"order|{k[0]}#{k[1]}"))
    task = ["# Ten evidence sets to pool\n",
            "For each set: study-level log odds ratios and their standard errors, as the benchmark holds them. Please compute, by the method stated in `docs/DATA.md` "
            "(\"Exact definitions of the reference\") or by the method you consider right, the pooled odds ratio with its 95% interval, and the absolute risk reduction "
            "with its interval at the three baseline risks given. Then open `answers.md` and compare. Where you differ, the difference is what we want to hear about.\n"]  # fmt: skip
    key = ["# The benchmark's values for the ten evidence sets\n", "Open after computing. Odds ratios to two decimals; absolute risk reductions in percentage points to one.\n"]
    for n, (sid, vi) in enumerate(chosen, 1):
        r = by_id[sid]
        v = r["versions"][vi]
        task.append(f"\n## Set {n}\n")
        task.append("| Study | log odds ratio | standard error |")
        task.append("| --- | --- | --- |")
        task += [f"| {e['sid']} | {e['log_or']:.6f} | {e['se']:.6f} |" for e in v["entries"]]
        task.append("\nBaseline risks: " + ", ".join(f"{a['p0_pct']:g}%" for a in v["absolute"]) + ".")
        s = v["synthesis"]
        key.append(f"\n## Set {n} (`{sid}`, version {vi})\n")
        key.append(f"Pooled odds ratio {s['or_']:.2f} (95% interval {s['or_low']:.2f} to {s['or_high']:.2f}); tau squared {s['tau2']:.4f}; I squared {s['i2']}%; {s['k']} studies.\n")
        key.append("| Baseline risk | Absolute risk reduction | Lower limit | Upper limit |")
        key.append("| --- | --- | --- | --- |")
        key += [f"| {a['p0_pct']:g}% | {a['arr_pp']:.1f} | {a['arr_low_pp']:.1f} | {a['arr_high_pp']:.1f} |" for a in v["absolute"]]
        if (sid, vi) in TWO_MAXIMA:
            key.append("\nThis set was included on purpose: its restricted likelihood has two local maxima, and the benchmark takes the global one. An iteration from a "
                       "single start can end at the other and give a different interval.")  # fmt: skip
    return "\n".join(task) + "\n", "\n".join(key) + "\n"


def main() -> None:
    rows = stored()
    ids = pick(rows)
    (ROOT / "review" / "clinician").mkdir(parents=True, exist_ok=True)
    (ROOT / "review" / "statistician").mkdir(parents=True, exist_ok=True)
    (ROOT / "review" / "clinician" / "scenarios.md").write_text(clinician(rows, ids), encoding="utf-8")
    task, key = statistician(rows)
    (ROOT / "review" / "statistician" / "syntheses.md").write_text(task, encoding="utf-8")
    (ROOT / "review" / "statistician" / "answers.md").write_text(key, encoding="utf-8")
    print(f"scenarios: {', '.join(ids)}")
    print("written review/clinician/scenarios.md, review/statistician/syntheses.md, review/statistician/answers.md")


if __name__ == "__main__":
    main()
