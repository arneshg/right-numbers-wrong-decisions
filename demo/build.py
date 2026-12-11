"""Build the interactive demonstration from recorded outputs. No model is called and nothing is generated.

    python demo/build.py --split dev --fmt v3m
    python demo/build.py --split dev --fmt v2 --items runs/r1_dev_medgemma2-e4b-q4km.jsonl runs/r1_dev_v2_medgemma2-e4b-q4km.jsonl \
        --sweep runs/r2_sweep_medgemma2-e4b-q4km.jsonl

Reads the frozen benchmark files, the outputs of experiments/confirm.py for one split (or run files named on the
command line), the controlled intervals, and, if it exists, the summary written by analysis/confirm.py. Writes

    demo/index.html      a page that opens from disk
    demo/artifact.html   the same page without the document wrapper, for publishing as an artifact

Every model answer on the page is a stored row of a run file; the page states which files it was built from.
"""

from __future__ import annotations

import argparse
import importlib.util
import json
import math
import re
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PART2 = ROOT / "extension" / "results" / "pooled_heldout.json"
PART2_NOTE = ("The case shown is from Part I, the frozen study of MedGemma 2 E4B in one 4-bit file. Part II, the registered extension (full precision, "
              "other medical models, the base model), is not shown here; its results are in section 8 of the paper.")  # fmt: skip
WORD ={"FAVOUR_INTERVENTION": "intervention", "FAVOUR_COMPARATOR": "comparator", "INSUFFICIENT_EVIDENCE": "insufficient"}
SPELLING = {"pateints": "patients", "glucorticoid": "glucocorticoid", "UCDA": "UDCA"}  # misspellings in the source dataset's topic labels
KIND = {
    "withdraw_hi": "One study withdrawn (the most influential one)",
    "withdraw_lo": "One study withdrawn (the least influential one)",
    "add_new": "The newest study added",
    "uncertainty": "One study's standard error corrected",
    "correct": "One study's estimate corrected",
    "dedup": "A duplicate report removed",
    "criteria_rct": "Protocol restricted to randomised trials",
    "criteria_rob": "Studies at high risk of bias excluded",
    "irrelevant_admin": "A corrected affiliation (changes nothing)",
    "irrelevant_other": "A retraction in another topic (changes nothing)",
}
PROVENANCE = {
    "controlled": "A controlled perturbation of real evidence, made for the experiment. It is not a historical event and says nothing about the named study.",
    "chronological": "The earlier state leaves out the newest study of the real evidence base; it is a reconstruction from publication years.",
    "real_attribute": "A protocol restriction applied to the studies' real designs and risk-of-bias ratings.",
    "control": "A control notice: the evidence for this question is identical before and after.",
}


def clean(label: str) -> str:
    for wrong, right in SPELLING.items():
        label = label.replace(wrong, right)
    return label


def rows_of(path: Path):
    if not path.exists():
        return
    seen = set()
    for line in open(path, encoding="utf-8"):
        if not line.strip().endswith("}"):
            continue
        r = json.loads(line)
        if r["call_id"] in seen:
            continue
        seen.add(r["call_id"])
        yield r


def answer(r: dict) -> dict:
    sec = (r.get("prompt_ms", 0) + r.get("gen_ms", 0)) / 1000 if r.get("gen_ms") is not None else None
    return {"d": r.get("decision") if r.get("valid") else None, "ok": bool(r.get("valid") and r.get("decision_ok")), "c": (r.get("content") or "").strip(),
            "t": r.get("gen_tokens"), "pt": r.get("prompt_tokens"), "s": round(sec, 1) if sec else None, "truth": r["truth"]}  # fmt: skip


def update_text(sc: dict, names: dict) -> str:
    u = sc["updates"][0]
    who = ", ".join(names.get(s, s) for s in u["sids"])
    a, reason = u["action"], u.get("reason", "")
    if a == "withdraw":
        return f"{who} is withdrawn (a hypothetical retraction)."
    if a == "add":
        return f"{who} is added to the evidence."
    if a == "correct_se":
        return f"The standard error of {who} is corrected (a hypothetical erratum)."
    if a == "correct_estimate":
        return f"The estimate of {who} is corrected (a hypothetical erratum)."
    if a == "remove_duplicate":
        return f"{who} is removed as a duplicate report of {names.get(u['detail'].get('duplicate_of'), 'another study')} (hypothetical)."
    if a == "exclude_criteria":
        what = "non-randomised studies" if "rct" in reason else "studies at high risk of bias"
        return f"A protocol amendment excludes {what}: {len(u['sids'])} of the studies leave the synthesis."
    if reason == "affiliation_corrected":
        return f"A notice corrects an author affiliation of {who}. No estimate changes."
    if reason == "unrelated_retraction":
        return "A notice reports a hypothetical retraction of a study that belongs to another clinical question. No estimate here changes."
    return "An update notice."


def build_scenarios(split: str, files: list[Path], fmt: str, control: str, sweep_file: Path | None) -> tuple[list[dict], dict]:
    topics = {t["topic_id"]: t for t in map(json.loads, open(ROOT / "benchmark" / "topics.jsonl", encoding="utf-8"))}
    scen = {s["scenario_id"]: s for s in map(json.loads, open(ROOT / "benchmark" / f"scenarios_{split}.jsonl", encoding="utf-8"))}
    ans: dict = {}
    order: list[str] = []
    for f in files:
        for r in rows_of(f):
            if r.get("condition") != "fresh" or r.get("mode") != "struct":
                continue
            if r["scenario_id"] not in ans:
                order.append(r["scenario_id"])
            ans.setdefault(r["scenario_id"], {})[(r["fmt"], r["pid"], r["v"])] = r
    sweep: dict = {}
    if sweep_file is not None:
        for r in rows_of(sweep_file):
            if r.get("frame", "clinical_full") != "clinical_full" or r["field"] not in ("a", "b"):
                continue
            row = sweep.setdefault(r["topic_id"], {}).setdefault(r["p0_pct"], {"p0": r["p0_pct"], "lo": r["lower"], "pt": r["point"], "hi": r["upper"],
                                                                               "order": [WORD[x] for x in r["rule_order"]], "pts": {}})  # fmt: skip
            row["pts"].setdefault(r["required"], {})[r["field"]] = round(r["p"]["true"], 4)
    out = []
    totals = {"items": 0, "v1": 0, "F": 0, "tok_v1": 0, "tok_F": 0}
    for sid in order:
        sc, a = scen[sid], ans[sid]
        if len(sc["versions"]) != 2:
            continue
        need = [(f, p["pid"], v) for f in ("v1", fmt) for p in sc["patients"] for v in (0, 1)]
        if any(k not in a for k in need):
            continue  # only scenarios with a recorded answer for every patient, version and format are shown
        t = topics[sc["topic_id"]]
        entries = {}
        for vi, v in enumerate(sc["versions"]):
            for e in v["entries"]:
                d = entries.setdefault(e["sid"], {"sid": e["sid"], "name": e["name"], "design": e["design"], "rob": e["rob"], "year": e["year"], "v": [None, None]})
                d["v"][vi] = {"or": round(math.exp(e["log_or"]), 3), "lo": round(math.exp(e["log_or"] - 1.96 * e["se"]), 3), "hi": round(math.exp(e["log_or"] + 1.96 * e["se"]), 3)}
        studies = sorted(entries.values(), key=lambda e: (e["year"] or 0, int(e["sid"][1:])))
        names = {e["sid"]: e["name"] for e in studies}
        for e in studies:
            e["changed"] = e["v"][0] != e["v"][1]
        patients = []
        for p in sc["patients"]:
            rec = {"pid": p["pid"], "p0": p["p0_pct"], "T": p["threshold_pp"], "role": p["role"], "ref": [WORD[d] for d in p["decisions"][:2]],
                   "a": {name: [answer(a[(f, p["pid"], v)]) for v in (0, 1)] for name, f in (("v1", "v1"), ("F", fmt))}}  # fmt: skip
            for name, f in (("K", control), ("R", "v1r")):  # the two controls are answered at the revised version only
                if (f, p["pid"], 1) in a:
                    rec["a"][name] = [None, answer(a[(f, p["pid"], 1)])]
            patients.append(rec)
            totals["items"] += 1
            totals["v1"] += rec["a"]["v1"][1]["ok"]
            totals["F"] += rec["a"]["F"][1]["ok"]
            totals["tok_v1"] += rec["a"]["v1"][1]["t"] or 0
            totals["tok_F"] += rec["a"]["F"][1]["t"] or 0
        sw = [{**row, "pts": sorted([k, v.get("a"), v.get("b")] for k, v in row["pts"].items())} for _, row in sorted(sweep.get(sc["topic_id"], {}).items())]
        out.append({
            "id": sid, "topic": sc["topic_id"], "title": clean(t["description"]), "review": t["source_ma"], "comparator": t["comparator"],
            "kind": sc["kind"], "kindText": KIND.get(sc["kind"], sc["kind"]), "provenance": PROVENANCE.get(sc["provenance"], sc["provenance"]),
            "update": update_text(sc, names), "changes": bool(sc["updates"][0]["changes_evidence"]),
            "order": [WORD.get(x, x) for x in a[need[0]].get("rule_order", [])] if a[need[0]].get("rule_order") else [],
            "studies": studies,
            "versions": [{"k": v["synthesis"]["k"], "or": v["synthesis"]["or_"], "lo": v["synthesis"]["or_low"], "hi": v["synthesis"]["or_high"], "i2": v["synthesis"]["i2"],
                          "abs": [{"p0": x["p0_pct"], "lo": x["arr_low_pp"], "pt": x["arr_pp"], "hi": x["arr_high_pp"]} for x in v["absolute"]]} for v in sc["versions"]],
            "patients": patients, "sweep": sw,
        })  # fmt: skip
    return out, totals


def build_controlled(path: Path) -> dict | None:
    if not path.exists():
        return None
    spec = importlib.util.spec_from_file_location("r6_experiment", ROOT / "experiments" / "r6_controlled.py")
    r6 = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(r6)
    curves: dict = {}
    design = None
    for r in rows_of(path):
        if r.get("display") != "full" or r["field"] != "a" or r.get("wording") not in (None, "v1"):
            continue
        design = design or ("d2" if r["call_id"].startswith("ctl-d2") else "d1")
        curves.setdefault((r["lower"], r["point"], r["upper"]), {}).setdefault(r["required"], []).append(r["p"]["true"])
    if not curves:
        return None
    series = r6.DESIGNS[design]["series"]
    out = {"design": design, "p0": r6.DESIGNS[design]["p0"], "series": []}
    for name, vary, label in (("point", 1, "the point estimate"), ("upper", 2, "the upper limit"), ("gate", 0, "the lower limit")):
        items = []
        for key in sorted(series[name], key=lambda k: k[vary]):
            if key not in curves:
                continue
            pts = [[t, round(sum(v) / len(v), 4), round(min(v), 4), round(max(v), 4)] for t, v in sorted(curves[key].items())]
            items.append({"L": key[0], "P": key[1], "U": key[2], "value": key[vary], "pts": pts})
        out["series"].append({"name": name, "label": label, "items": items})
    return out


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--split", default="dev", choices=["dev", "heldout"])
    ap.add_argument("--fmt", default="v3m")
    ap.add_argument("--control-fmt", default="v3mn")
    ap.add_argument("--tag", default="medgemma2-e4b-q4km")
    ap.add_argument("--items", nargs="*", help="run files with fresh structured answers (default: the confirmatory items file of the split)")
    ap.add_argument("--sweep", help="a sweep file (default: the confirmatory sweep file of the split)")
    ap.add_argument("--controlled", help="a controlled-intervals file (default: the second set if it exists, else the first)")
    ap.add_argument("--first", help="scenario shown when the page opens (default: the first in the run file)")
    args = ap.parse_args()
    if args.split == "heldout":
        sys.path.insert(0, str(ROOT / "src"))
        from clinrevise import lock

        lock.require_reported("a page built from held-out outputs")  # not before the analysis of a complete run
    runs = ROOT / "runs"
    items = [Path(p) for p in args.items] if args.items else [runs / f"confirm_{args.split}_items_{args.tag}.jsonl"]
    sweep = Path(args.sweep) if args.sweep else runs / f"confirm_{args.split}_sweep_{args.tag}.jsonl"
    # the second set of controlled intervals is a held-out output: a development page shows the first set only
    candidates = (runs / f"confirm_controlled_{args.tag}.jsonl", runs / f"r6_controlled_{args.tag}.jsonl") if args.split == "heldout" else (runs / f"r6_controlled_{args.tag}.jsonl",)
    ctl = Path(args.controlled) if args.controlled else next((p for p in candidates if p.exists()), runs / "none")
    scenarios, totals = build_scenarios(args.split, items, args.fmt, args.control_fmt, sweep if sweep.exists() else None)
    if not scenarios:
        raise SystemExit("no scenario has a complete set of recorded answers in the files given")
    if args.first:
        scenarios.sort(key=lambda s: s["id"] != args.first)
    summary_path = ROOT / "results" / f"confirm_{args.split}_summary_{args.tag}.json"
    summary = json.loads(summary_path.read_text()) if summary_path.exists() and not args.items else None
    data = {
        "meta": {"model": "MedGemma 2 E4B, 4-bit conversion (Q4_K_M), run locally with llama.cpp", "split": args.split, "fmt": args.fmt, "built": time.strftime("%Y-%m-%d"),
                 "files": [str(p.relative_to(ROOT)) if p.is_absolute() else str(p) for p in [*items, *( [sweep] if sweep.exists() else []), *([ctl] if ctl.exists() else [])]],
                 "confirmed": bool(args.split == "heldout"),
                 # one line, and no Part II data: the page shows Part I's recorded answers only
                 **({"part2": PART2_NOTE} if args.split == "heldout" and PART2.exists() else {})},
        "totals": totals, "summary": summary, "scenarios": scenarios, "controlled": build_controlled(ctl),
    }  # fmt: skip
    template = (ROOT / "demo" / "template.html").read_text(encoding="utf-8")
    slot = re.compile(r"/\*__DATA__\*/\s*null")  # a formatter may put a space inside the placeholder
    assert len(slot.findall(template)) == 1
    payload = json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
    page = slot.sub(lambda _: payload, template)
    (ROOT / "demo" / "artifact.html").write_text(page, encoding="utf-8")
    head, body = page.split("<!--BODY-->", 1)
    (ROOT / "demo" / "index.html").write_text(
        '<!doctype html>\n<html lang="en">\n<head>\n<meta charset="utf-8">\n<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">\n'
        + head + "</head>\n<body>\n" + body + "\n</body>\n</html>\n", encoding="utf-8")  # fmt: skip
    print(f"scenarios {len(scenarios)}; patient decisions at the revised version {totals['items']}: default correct {totals['v1']}, format {args.fmt} correct {totals['F']}; "
          f"page {len(page) / 1e6:.2f} MB; controlled {'yes' if data['controlled'] else 'no'}; summary {'yes' if summary else 'no'}")  # fmt: skip


if __name__ == "__main__":
    main()
