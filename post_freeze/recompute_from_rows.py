"""An independent recomputation of Part II's point estimates from the raw answer rows (written after the results).

It reads the stored rows only (extension/runs/heldout_*_<tag>.jsonl and the frozen study's
runs/confirm_heldout_items_medgemma2-e4b-q4km.jsonl), uses neither extension/analyse.py nor analysis/confirm.py, and
recomputes: decisions correct, revision, preservation and BSRA by format; v3m minus v1; X1's mean over the five other
models and over the four that passed the gate; the differences between runs and the share of items given the same
decision; the free-form arm's correct answers. It then compares each with the registered report
(extension/results/report_heldout.md) and prints every pair. Intervals are not recomputed here.

    python post_freeze/recompute_from_rows.py
"""

from __future__ import annotations

import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RUNS = ROOT / "extension" / "runs"
FROZEN = ROOT / "runs" / "confirm_heldout_items_medgemma2-e4b-q4km.jsonl"
B = ["huatuogpt-o1-7b-q4km", "llama3-med42-8b-q4km", "meditron3-gemma2-9b-q4km", "biomistral-7b-q4km", "ii-medical-8b-q4km"]
GATE_PASS = ["huatuogpt-o1-7b-q4km", "llama3-med42-8b-q4km", "meditron3-gemma2-9b-q4km", "ii-medical-8b-q4km"]
OTHERS = ["medgemma2-e4b-q4km-t4", "medgemma2-e4b-bf16-t4", "medgemma2-e4b-q4km-t4r", "medgemma2-26b-q4km-t4", "gemma4-e4b-bf16-t4"]
FORMATS = ("v1", "v1r", "v3mn", "v3m")


def rows(path: Path) -> dict[str, dict]:
    out: dict[str, dict] = {}
    with open(path, encoding="utf-8") as fh:
        for line in fh:
            r = json.loads(line)
            out.setdefault(r["call_id"], r)  # the first row of an id, as the frozen loops keep it
    return out


def by_format(rs: dict[str, dict]) -> dict[str, dict[str, dict]]:
    out: dict[str, dict[str, dict]] = {f: {} for f in FORMATS}
    for r in rs.values():
        if r.get("v", 1) == 1 and r["fmt"] in out:
            out[r["fmt"]][r["call_id"]] = r
    return out


def bsra(rs: dict[str, dict]) -> dict:
    aff = [bool(r["correct"]) for r in rs.values() if r["role"] == "affected"]
    una = [bool(r["correct"]) for r in rs.values() if r["role"] == "unaffected"]
    rev, pres = sum(aff) / len(aff), sum(una) / len(una)
    return {"n": len(rs), "correct": sum(aff) + sum(una), "revision": 100 * rev, "preservation": 100 * pres, "bsra": 100 * (rev + pres) / 2}


def decision(r: dict) -> str:
    return str(r.get("decision")) if r.get("valid") else "no valid answer"


def same(a: dict[str, dict], b: dict[str, dict]) -> float:
    ids = sorted(set(a) & set(b))
    return 100 * sum(decision(a[i]) == decision(b[i]) for i in ids) / len(ids)


def main() -> None:
    models = {t: by_format(rows(RUNS / f"heldout_gen_{t}.jsonl")) for t in B + OTHERS}
    models["frozen"] = by_format(rows(FROZEN))
    table = {t: {f: bsra(m[f]) for f in FORMATS} for t, m in models.items()}
    lines = ["model | format | n | correct | revision | preservation | BSRA"]
    for t, fs in table.items():
        for f, x in fs.items():
            lines.append(f"{t} | {f} | {x['n']} | {x['correct']} | {x['revision']:.1f} | {x['preservation']:.1f} | {x['bsra']:.1f}")
    diff = {t: table[t]["v3m"]["bsra"] - table[t]["v1"]["bsra"] for t in table}
    x1 = sum(diff[t] for t in B) / len(B)
    x1_pre = sum(diff[t] for t in GATE_PASS) / len(GATE_PASS)
    x3a = sum(table[t]["v3m"]["bsra"] - table[t]["v1r"]["bsra"] for t in B) / len(B)
    x3b = sum(table[t]["v3m"]["bsra"] - table[t]["v3mn"]["bsra"] for t in B) / len(B)
    lines += ["", f"v3m minus v1: " + ", ".join(f"{t} {d:.1f}" for t, d in diff.items()),
              f"X1 (five models) {x1:.1f}; pre-results set (four) {x1_pre:.1f}; X3a {x3a:.1f}; X3b {x3b:.1f}",
              f"without the two reasoning models: {sum(diff[t] for t in B if t not in ('huatuogpt-o1-7b-q4km', 'ii-medical-8b-q4km')) / 3:.1f}"]  # fmt: skip
    pairs = [("medgemma2-e4b-bf16-t4", "frozen"), ("medgemma2-e4b-bf16-t4", "medgemma2-e4b-q4km-t4"), ("medgemma2-e4b-q4km-t4", "frozen"),
             ("medgemma2-e4b-q4km-t4r", "medgemma2-e4b-q4km-t4"), ("medgemma2-26b-q4km-t4", "medgemma2-e4b-q4km-t4"), ("gemma4-e4b-bf16-t4", "medgemma2-e4b-bf16-t4")]  # fmt: skip
    lines.append("")
    for a, b in pairs:
        for f in ("v1", "v3m"):
            d = table[a][f]["bsra"] - table[b][f]["bsra"]
            lines.append(f"{a} minus {b}, {f}: {d:.1f} points; same decision {same(models[a][f], models[b][f]):.1f}%")
    lines.append("")
    for t in B + OTHERS:
        p = RUNS / f"heldout_free_{t}.jsonl"
        if p.exists():
            fr = rows(p)
            lines.append(f"free-form {t}: {sum(bool(r.get('correct')) for r in fr.values())} correct, {sum(bool(r.get('valid')) for r in fr.values())} valid, "
                         f"{sum(r.get('finish_reason') == 'length' for r in fr.values())} cut, of {len(fr)}")  # fmt: skip
    text = "\n".join(lines)
    print(text)
    # every number above that the registered report also prints, compared
    report = (ROOT / "extension" / "results" / "report_heldout.md").read_text(encoding="utf-8")
    checks = {"X1 (five models)": f"{x1:.1f}", "X1 pre-results": f"{x1_pre:.1f}", "X3a": f"{x3a:.1f}", "X3b": f"{x3b:.1f}",
              "Q1 (A: v3m minus v1)": f"{diff['medgemma2-e4b-bf16-t4']:.1f}"}  # fmt: skip
    print("\nIn the registered report:", {k: (v, bool(re.search(rf"(?<![\d.]){re.escape(v)}(?![\d])", report))) for k, v in checks.items()})
    (ROOT / "post_freeze" / "recompute_from_rows.txt").write_text(text + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
