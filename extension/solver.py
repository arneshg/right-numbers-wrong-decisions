"""A deterministic reference for the extension: the stated rule applied by code. No model is called.

    python extension/solver.py            # the checks below, and extension/results/solver_frozen_study.json

1. ``from_prompt``: the rule applied to the three numbers parsed from the text of a prompt (the patient's line, and
   the row of absolute effects at the patient's baseline risk). It shows that the text the model is given determines
   the answer, and it has to agree with the reference on every item; anything less is a fault of the harness.
2. ``on_answer``: for a stored answer of a model, the decision the rule gives for the numbers that model itself
   wrote ("the model reads, code decides"). The distance between this and the model's own decisions is what asking
   the model to apply the rule costs, and it is the most a change of answer format can recover.

What this reference is for: the rule is three lines of code, so a model that follows it has shown rule-following on
numbers it read, and nothing about clinical judgement. Every model result of the extension is reported beside it.
"""

from __future__ import annotations

import json
import re
from collections import Counter

import common
from common import RESULTS, ROOT, cf

from clinrevise.runner import implied_decision
from clinrevise.topics import eligible_topics

PATIENT = re.compile(r"^PATIENT (P\d+): baseline risk ([\d.]+)%; minimum required benefit (-?[\d.]+) percentage points\.$", re.MULTILINE)
ROW = re.compile(r"^- baseline risk ([\d.]+)%: .*absolute risk reduction -?[\d.]+ points \(95% CI (-?[\d.]+) to (-?[\d.]+)\)$", re.MULTILINE)


def parse_prompt(user_text: str) -> tuple[float, float, float]:
    """(lower, upper, required) as the prompt shows them: the patient's requirement, and the limits of the row of
    absolute effects whose baseline risk is the patient's. Stops if the text does not have exactly one of each.
    """
    patients = PATIENT.findall(user_text)
    if len(patients) != 1:
        raise ValueError(f"{len(patients)} patient lines in the prompt")
    _, risk, required = patients[0]
    rows = [(lo, hi) for r, lo, hi in ROW.findall(user_text) if float(r) == float(risk)]
    if len(rows) != 1:
        raise ValueError(f"{len(rows)} rows of absolute effects at baseline risk {risk}%")
    return float(rows[0][0]), float(rows[0][1]), float(required)


def solve(lower: float, upper: float, required: float) -> dict:
    """The stated rule: intervention if the lower limit is at or above the requirement, comparator if the upper limit is
    below it, otherwise insufficient. ``decision`` is None for numbers no interval can have (lower above upper).
    """
    a, b = lower >= required, upper < required
    return {"lower": lower, "upper": upper, "required": required, "lower_meets_required": a, "upper_below_required": b, "decision": implied_decision(a, b)}


def from_prompt(call) -> dict:
    """The solver's answer to one free-generation request of the study, from the text of its prompt alone."""
    user = [m["content"] for m in call.messages if m["role"] == "user"][-1]
    return solve(*parse_prompt(user))


def on_answer(row: dict) -> str | None:
    """The decision the rule gives for the numbers a model wrote in a stored answer; None if the answer is not a valid
    object or its numbers are not an interval.
    """
    resp = row.get("resp")
    if not row.get("valid") or not isinstance(resp, dict):
        return None
    try:
        return solve(float(resp["lower"]), float(resp["upper"]), float(resp["required"]))["decision"]
    except (KeyError, TypeError, ValueError):
        return None


def check_prompts(split: str) -> dict:
    """The solver on every prompt of the split's sampled items, in every format and at both versions."""
    items = cf.sample_items(eligible_topics(), split)
    calls = cf.gen_calls(items, common.FMT)
    wrong = [c.call_id for c in calls if from_prompt(c) != {k: c.truth[k] for k in ("lower", "upper", "required", "lower_meets_required", "upper_below_required", "decision")}]
    return {"split": split, "prompts": len(calls), "agree_with_reference": len(calls) - len(wrong), "first_disagreements": wrong[:5]}


def frozen_study_answers() -> dict:
    """On the frozen study's stored held-out answers: how often the model's own decision is right, and how often the
    rule applied by code to the numbers the model wrote is right. A re-reading of stored outputs; no test.
    """
    path = ROOT / "runs" / "confirm_heldout_items_medgemma2-e4b-q4km.jsonl"
    seen, out = set(), {}
    for line in path.read_text(encoding="utf-8").splitlines():
        try:
            row = json.loads(line)
        except json.JSONDecodeError:
            continue
        if row.get("call_id") in seen or row.get("v") != 1:
            continue
        seen.add(row["call_id"])
        c = out.setdefault(row["fmt"], Counter())
        c["answers"] += 1
        c["valid"] += bool(row.get("valid"))
        c["model_decision_correct"] += bool(row.get("correct"))
        c["code_on_model_numbers_correct"] += on_answer(row) == row["truth"]["decision"]
        c["numbers_read_correctly"] += bool(row.get("read_ok"))
    return {fmt: dict(c) for fmt, c in sorted(out.items())}


def main() -> None:
    report = {"prompts": [check_prompts("dev"), check_prompts("heldout")], "frozen_study_revised_version": frozen_study_answers()}
    for p in report["prompts"]:
        print(f"{p['split']}: the rule applied by code to the numbers in the prompt agrees with the reference on {p['agree_with_reference']} of {p['prompts']} prompts")
        if p["agree_with_reference"] != p["prompts"]:
            raise SystemExit(f"the solver and the reference disagree: {p['first_disagreements']}")
    for fmt, c in report["frozen_study_revised_version"].items():
        print(f"frozen study, {fmt}: model's decision right {c['model_decision_correct']} of {c['answers']}; "
              f"code on the model's numbers right {c['code_on_model_numbers_correct']} of {c['answers']} (numbers read correctly in {c['numbers_read_correctly']})")  # fmt: skip
    RESULTS.mkdir(parents=True, exist_ok=True)
    (RESULTS / "solver_frozen_study.json").write_text(json.dumps(report, indent=1) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
