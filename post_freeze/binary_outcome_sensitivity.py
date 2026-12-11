"""Binary-outcome sensitivity of the main comparison (descriptive; written after the results, 2026-12-11).

Question: does v3m minus v1 hold on the items whose topic has a binary outcome, where an odds ratio and a baseline risk
describe the outcome actually measured (for a continuous outcome the source converted a standardised mean difference
into an odds ratio, so the "risk" is a hypothetical dichotomisation)?

What can be determined. The source (sources/impact_hta/, sheet "Study level data" and its data dictionary) has no
field that says whether an outcome was binary or continuous; its only outcome field, "Outcome Type", codes
1 mortality, 2 objective, 3 subjective. The article says that continuous outcomes were converted (docs/DATA.md) but the
dataset does not flag which topics. Mortality is binary by nature, so the topics whose outcome type is mortality are
the only set that is binary for certain. Objective and subjective topics are a mixture of binary and converted
continuous outcomes that cannot be separated reliably from the source. This script therefore restricts to mortality
topics: a subset of the binary-outcome items, not all of them. It also prints the complement and all items (the last
reproduces post_freeze/recompute_from_rows.txt).

It reads the stored rows only (runs/confirm_heldout_items_medgemma2-e4b-q4km.jsonl, extension/runs/heldout_gen_<tag>.jsonl)
and benchmark/topics.jsonl (the outcome type, copied from the source). No interval is computed: with 30 topics in 18
evidence clusters an interval would rest on few units, and this analysis was not registered.

    python post_freeze/binary_outcome_sensitivity.py
"""

from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RUNS = ROOT / "extension" / "runs"
FROZEN = ROOT / "runs" / "confirm_heldout_items_medgemma2-e4b-q4km.jsonl"
FILES = [  # (label, tag); Part I first
    ("Part I (4-bit, laptop)", None),
    ("A0 (same 4-bit file, notebook)", "medgemma2-e4b-q4km-t4"),
    ("A0R (A0 asked again)", "medgemma2-e4b-q4km-t4r"),
    ("A (full precision)", "medgemma2-e4b-bf16-t4"),
    ("S (26B mixture of experts)", "medgemma2-26b-q4km-t4"),
    ("G (Gemma 4 E4B)", "gemma4-e4b-bf16-t4"),
    ("HuatuoGPT-o1-7B", "huatuogpt-o1-7b-q4km"),
    ("Llama3-Med42-8B", "llama3-med42-8b-q4km"),
    ("Meditron3-Gemma2-9B", "meditron3-gemma2-9b-q4km"),
    ("BioMistral-7B", "biomistral-7b-q4km"),
    ("II-Medical-8B", "ii-medical-8b-q4km"),
]
OTHER_FIVE = ["huatuogpt-o1-7b-q4km", "llama3-med42-8b-q4km", "meditron3-gemma2-9b-q4km", "biomistral-7b-q4km", "ii-medical-8b-q4km"]
OUTCOME = {t["topic_id"]: t["outcome_type"] for t in map(json.loads, (ROOT / "benchmark" / "topics.jsonl").read_text(encoding="utf-8").splitlines())}
SUBSETS = {"mortality topics (binary for certain)": {"mortality"}, "objective or subjective topics (binary or converted, not separable)": {"objective", "subjective"},
           "all items": {"mortality", "objective", "subjective"}}  # fmt: skip


def rows(path: Path) -> dict[str, dict]:
    out: dict[str, dict] = {}
    with open(path, encoding="utf-8") as fh:
        for line in fh:
            r = json.loads(line)
            out.setdefault(r["call_id"], r)  # the first row of an id, as the frozen loops keep it
    return out


def fmt_rows(rs: dict[str, dict], fmt: str, keep: set[str]) -> list[dict]:
    return [r for r in rs.values() if r.get("v", 1) == 1 and r["fmt"] == fmt and r.get("condition", "fresh") == "fresh" and OUTCOME[r["topic_id"]] in keep]


def score(rs: list[dict]) -> dict:
    aff = [bool(r["correct"]) for r in rs if r["role"] == "affected"]
    una = [bool(r["correct"]) for r in rs if r["role"] == "unaffected"]
    rev, pres = 100 * sum(aff) / len(aff), 100 * sum(una) / len(una)
    return {"n": len(rs), "affected": len(aff), "unaffected": len(una), "correct": sum(aff) + sum(una), "revision": rev, "preservation": pres,
            "bsra": (rev + pres) / 2, "topics": len({r["topic_id"] for r in rs}), "clusters": len({r["cluster"] for r in rs})}  # fmt: skip


def main() -> None:
    data = {label: rows(FROZEN if tag is None else RUNS / f"heldout_gen_{tag}.jsonl") for label, tag in FILES}
    lines = [__doc__.split("\n\n")[0].strip(), ""]
    for name, keep in SUBSETS.items():
        lines.append(f"== {name}")
        diffs = {}
        for label, tag in FILES:
            a, b = score(fmt_rows(data[label], "v1", keep)), score(fmt_rows(data[label], "v3m", keep))
            assert a["n"] == b["n"], (label, name)
            diffs[tag] = b["bsra"] - a["bsra"]
            if label == FILES[0][0]:
                lines.append(f"items {a['n']} ({a['affected']} should change, {a['unaffected']} should stay) in {a['topics']} topics and {a['clusters']} evidence clusters")
                lines.append("file | v1: correct, revision, preservation, BSRA | v3m: correct, revision, preservation, BSRA | v3m minus v1 (BSRA points)")
            lines.append(f"{label} | {a['correct']}/{a['n']}, {a['revision']:.1f}, {a['preservation']:.1f}, {a['bsra']:.1f} | "
                         f"{b['correct']}/{b['n']}, {b['revision']:.1f}, {b['preservation']:.1f}, {b['bsra']:.1f} | {diffs[tag]:+.1f}")  # fmt: skip
        lines.append(f"mean of v3m minus v1 over the five other medical models (as X1): {sum(diffs[t] for t in OTHER_FIVE) / 5:+.1f}")
        lines.append("")
    text = "\n".join(lines)
    print(text)
    (ROOT / "post_freeze" / "binary_outcome_sensitivity.txt").write_text(text + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
