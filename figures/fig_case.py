"""Figure: one real evidence base, one controlled change, four patients, and what the model answered.

    A  the studies of one topic (odds ratios with 95% intervals) and the pooled estimate before and after the change
    B  the 95% interval of the absolute risk reduction at each baseline risk, before and after, with each patient's
       required benefit
    C  a table: what the rule says for each patient before and after, and what the model answered in the default
       format and in the format that writes each condition of the rule

Every model answer shown is a recorded output (free generation, greedy); nothing is generated for the figure. The
change is a controlled perturbation of real evidence, not a historical event.

    python figures/fig_case.py SCENARIO_ID FMT RUN_FILE [RUN_FILE ...]

    python figures/fig_case.py T20-withdraw_hi v3m runs/r1_dev_medgemma2-e4b-q4km.jsonl runs/r1_dev_v3m_medgemma2-e4b-q4km.jsonl

Writes figures/out/fig_case_<scenario>.png and .pdf, and the plotted numbers and answers as a table (.csv).
"""

from __future__ import annotations

import json
import math
import sys
import textwrap
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "figures"))

import matplotlib.pyplot as plt  # noqa: E402
import pandas as pd  # noqa: E402
import style  # noqa: E402

BEFORE, AFTER = style.MUTED, style.BLUE  # the earlier version in neutral ink, the revised version in the first hue
GOOD, BAD = "#006300", "#d03b3b"  # marks only, always beside a word
WORD = {"FAVOUR_INTERVENTION": "intervention", "FAVOUR_COMPARATOR": "comparator", "INSUFFICIENT_EVIDENCE": "insufficient"}
ACTION = {"withdraw": "withdrawn", "add": "added", "correct": "corrected", "reinstate": "reinstated"}
SPELLING = {"pateints": "patients", "glucorticoid": "glucocorticoid", "UCDA": "UDCA", "pernatal": "perinatal"}  # misspellings in the source dataset's topic labels


def load_scenario(sid: str) -> tuple[dict, dict]:
    for split in ("dev", "heldout"):
        for line in open(ROOT / "benchmark" / f"scenarios_{split}.jsonl", encoding="utf-8"):
            s = json.loads(line)
            if s["scenario_id"] == sid:
                topic = next(t for t in map(json.loads, open(ROOT / "benchmark" / "topics.jsonl", encoding="utf-8")) if t["topic_id"] == s["topic_id"])
                return s, topic
    raise SystemExit(f"no scenario {sid}")


def load_answers(sid: str, files: list[str]) -> dict:
    out = {}
    for f in files:
        for line in open(f, encoding="utf-8"):
            r = json.loads(line)
            if r.get("scenario_id") == sid and r.get("condition") == "fresh" and r.get("mode") == "struct":
                out.setdefault((r["fmt"], r["pid"], r["v"]), r)
    return out


def wrote(r: dict, fmt: str) -> str:
    """The fields of a recorded answer at the comparison that decides the item, in the answer's own names."""
    if not r["valid"]:
        return "no valid answer"
    o, t = r["resp"], r["truth"]
    which = "upper" if "comparator" in (t["decision"], o["decision"]) else "lower"
    name = "lower_meets_required" if which == "lower" else "upper_below_required"
    if fmt == "v1":
        return f'{which} {o[which]}, required {o["required"]}, "{name}": {str(o[name]).lower()}'
    cond = o.get(f"{which}_condition") or o.get(f"{which}_vs_required") or ""
    return f'"{cond}", "{name}": {str(o[name]).lower()}'


def right_of(fig, ax, artist, pad: float) -> float:
    fig.canvas.draw()
    return artist.get_window_extent().transformed(ax.transAxes.inverted()).x1 + pad


def main() -> None:
    if len(sys.argv) < 4:
        raise SystemExit(__doc__)
    sid, fmt, files = sys.argv[1], sys.argv[2], sys.argv[3:]
    sc, topic = load_scenario(sid)
    ans = load_answers(sid, files)
    v0, v1 = sc["versions"][0], sc["versions"][1]
    upd = sc["updates"][0]
    done = ACTION.get(upd["action"], upd["action"])
    style.apply()

    fig = plt.figure(figsize=(11.6, 6.5))
    gs = fig.add_gridspec(2, 2, height_ratios=[1.0, 0.7], width_ratios=[0.82, 1.25], hspace=0.38, wspace=0.26, left=0.2, right=0.9, top=0.9, bottom=0.11)

    # ---------------------------------------------------------------- A: the studies
    ax_a = ax = fig.add_subplot(gs[0, 0])
    entries = {e["sid"]: e for v in (v0, v1) for e in v["entries"]}
    order = sorted(entries.values(), key=lambda e: (e["year"] or 0, e["sid"]))
    in0, in1 = {e["sid"] for e in v0["entries"]}, {e["sid"] for e in v1["entries"]}
    n = len(order)
    rows = []
    left = lambda y, s, **kw: ax.text(-0.03, y, s, transform=ax.get_yaxis_transform(), ha="right", va="center", fontsize=8, color=style.INK, **kw)  # noqa: E731
    for i, e in enumerate(order):
        y = n - i + 2
        lo, hi = math.exp(e["log_or"] - 1.96 * e["se"]), math.exp(e["log_or"] + 1.96 * e["se"])
        changed = (e["sid"] in in0) != (e["sid"] in in1) or e["sid"] in upd["sids"]
        ax.hlines(y, lo, hi, color=style.INK_2, linewidth=1.1, zorder=2)
        ax.plot([math.exp(e["log_or"])], [y], marker="s", markersize=5.5, linestyle="none", zorder=3, markeredgewidth=1.2,
                markerfacecolor=style.SURFACE if changed else style.INK_2, markeredgecolor=style.INK_2)  # fmt: skip
        left(y, e["name"] + (f" (hypothetically {done})" if changed else ""), fontweight="bold" if changed else "normal")
        rows.append({"panel": "A", "row": e["name"], "x": math.exp(e["log_or"]), "low": lo, "high": hi, "changed": changed})
    for y, v, color in ((1.4, v0, BEFORE), (0.4, v1, AFTER)):
        s = v["synthesis"]
        ax.hlines(y, s["or_low"], s["or_high"], color=color, linewidth=3.2, zorder=2, capstyle="round")
        ax.plot([s["or_"]], [y], marker="D", markersize=7, linestyle="none", markerfacecolor=color, markeredgecolor=style.SURFACE, markeredgewidth=1.4, zorder=3)
        label = f'Pooled, {s["k"]} studies: {s["or_"]:.2f} ({s["or_low"]:.2f} to {s["or_high"]:.2f})'
        left(y, label)
        rows.append({"panel": "A", "row": label, "x": s["or_"], "low": s["or_low"], "high": s["or_high"], "changed": False})
    ax.axvline(1, color=style.AXIS, linewidth=1.0, zorder=1)
    ax.axhline(2.15, color=style.GRID, linewidth=0.8, zorder=1)
    ax.set_xscale("log")
    # the axis holds every interval up to a limit of 0.01 to 20, and always every point estimate; an interval that runs
    # past the edge ends in an arrowhead there
    x_lo = min(max(min(r["low"] for r in rows) * 0.8, 0.01), min(r["x"] for r in rows) / 1.5)
    x_hi = max(min(max(r["high"] for r in rows) * 1.25, 20), max(r["x"] for r in rows) * 1.5)
    ax.set_xlim(x_lo, x_hi)
    for i, e in enumerate(order):
        y = n - i + 2
        lo, hi = math.exp(e["log_or"] - 1.96 * e["se"]), math.exp(e["log_or"] + 1.96 * e["se"])
        for edge, past, mark in ((x_hi, hi > x_hi, ">"), (x_lo, lo < x_lo, "<")):
            if past:
                ax.plot([edge], [y], marker=mark, markersize=4.5, color=style.INK_2, linestyle="none", clip_on=False, zorder=3)
    steps = (0.01, 0.02, 0.05, 0.1, 0.2, 0.5, 1, 2, 5, 10, 20, 50, 100) if x_hi / x_lo < 500 else (0.01, 0.05, 0.2, 1, 5, 20, 100)
    ticks = [t for t in steps if ax.get_xlim()[0] <= t <= ax.get_xlim()[1]]
    ax.set_xticks(ticks)
    ax.set_xticklabels([f"{t:g}" for t in ticks])
    ax.minorticks_off()
    ax.set_ylim(-0.3, n + 2.8)
    ax.set_yticks([])
    ax.grid(False)
    ax.spines["left"].set_visible(False)
    ax.set_xlabel("Odds ratio (below 1 favours the intervention)")

    # ---------------------------------------------------------------- B: what it means for a patient
    ax_b = ax = fig.add_subplot(gs[0, 1])
    risks = [a["p0_pct"] for a in v0["absolute"]]
    ymap = {p0: len(risks) - 1 - i for i, p0 in enumerate(risks)}
    for v, color, dy, lab in ((v0, BEFORE, 0.17, "before the change"), (v1, AFTER, -0.17, "after the change")):
        for a in v["absolute"]:
            y = ymap[a["p0_pct"]] + dy
            ax.hlines(y, a["arr_low_pp"], a["arr_high_pp"], color=color, linewidth=3.2, zorder=2, capstyle="round", label=lab if a is v["absolute"][0] else None)
            ax.plot([a["arr_pp"]], [y], marker="o", markersize=6.5, linestyle="none", markerfacecolor=color, markeredgecolor=style.SURFACE, markeredgewidth=1.5, zorder=3)
            ax.text(1.015, y, f'{a["arr_low_pp"]:.1f} to {a["arr_high_pp"]:.1f}', transform=ax.get_yaxis_transform(), ha="left", va="center", fontsize=8, color=style.INK_2)
            rows.append({"panel": "B", "row": f'baseline risk {a["p0_pct"]:g}%, {lab}', "x": a["arr_pp"], "low": a["arr_low_pp"], "high": a["arr_high_pp"], "changed": False})
    ax.text(1.015, len(risks) - 0.42, "95% interval", transform=ax.get_yaxis_transform(), ha="left", va="center", fontsize=8, color=style.INK, fontweight="bold")
    for p in sc["patients"]:
        y, t = ymap[p["p0_pct"]], p["threshold_pp"]
        ax.vlines(t, y - 0.36, y + 0.36, color=style.ORANGE, linewidth=2.0, zorder=4)
        rows.append({"panel": "B", "row": f'{p["pid"]} requirement', "x": t, "low": None, "high": None, "changed": False})
    # one label for each baseline risk: two patients at the same risk have requirements too close for a label each
    for p0, y in ymap.items():
        here = sorted((p for p in sc["patients"] if p["p0_pct"] == p0), key=lambda p: p["threshold_pp"])
        if len(here) == 1:
            ax.text(here[0]["threshold_pp"], y + 0.41, f'{here[0]["pid"]} requires {here[0]["threshold_pp"]:g}', ha="center", va="bottom", fontsize=7.5, color=style.INK)  # fmt: skip
        elif here:
            label = "  ·  ".join(f'{p["pid"]} requires {p["threshold_pp"]:g}' for p in here)
            ax.text(here[-1]["threshold_pp"] + 0.4, y + 0.41, label, ha="right", va="bottom", fontsize=7.5, color=style.INK)
    ax.axvline(0, color=style.AXIS, linewidth=1.0, zorder=1)
    ax.set_yticks(list(ymap.values()))
    ax.set_yticklabels([f"Baseline\nrisk {p0:g}%" for p0 in ymap], linespacing=1.25)
    ax.set_ylim(-0.6, len(risks) - 0.2)
    ax.grid(False)
    ax.spines["left"].set_visible(False)
    hi = max(max(a["arr_high_pp"] for v in (v0, v1) for a in v["absolute"]), max(p["threshold_pp"] for p in sc["patients"]))  # every requirement on the axis
    lo = min(0, min(a["arr_low_pp"] for v in (v0, v1) for a in v["absolute"]))
    ax.set_xlim(lo - 1.5, hi * 1.03)
    ax.set_xlabel("Absolute risk reduction (percentage points)")
    handles, labels = ax.get_legend_handles_labels()
    need = plt.Line2D([], [], color=style.ORANGE, linewidth=2.0)
    ax.legend([*handles, need], [*labels, "patient's minimum required benefit"], loc="lower left", bbox_to_anchor=(-0.01, 1.0), ncol=3, fontsize=8,
              handlelength=1.4, columnspacing=1.2, borderaxespad=0.1)  # fmt: skip
    ax_b.set_title("For each patient: the interval against what the patient requires", pad=26)
    ax_a.set_title(f"The evidence, with one study hypothetically {done}", pad=26, x=-0.66)

    # ---------------------------------------------------------------- C: the table
    ax = fig.add_subplot(gs[1, :])
    ax.set_axis_off()
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    x0 = -0.215  # the table starts under the study names
    cols = [x0, 0.035, 0.255, 0.635]
    heads = ["Patient", "The rule: before → after", "Default format: before → after", "Each condition written: before → after"]
    for x, h in zip(cols, heads, strict=True):
        ax.text(x, 1.0, h, transform=ax.transAxes, fontsize=8.5, fontweight="bold", color=style.INK, va="bottom")
    ax.plot([x0, 1.09], [0.965, 0.965], transform=ax.transAxes, color=style.AXIS, linewidth=0.8, clip_on=False)
    table = []
    patients = sorted(sc["patients"], key=lambda p: (p["role"] != "unaffected", p["pid"]))
    step = 0.245
    for i, p in enumerate(patients):
        y = 0.865 - i * step
        ref = [WORD[d] for d in p["decisions"][:2]]
        line2 = lambda x, s, y=y: ax.text(x, y - 0.088, s, transform=ax.transAxes, fontsize=7.5, color=style.INK_2, va="center")  # noqa: E731
        ax.text(cols[0], y, f'{p["pid"]}, baseline risk {p["p0_pct"]:g}%', transform=ax.transAxes, fontsize=8.5, color=style.INK, va="center")
        line2(cols[0], f'requires at least {p["threshold_pp"]:g} points')
        ax.text(cols[1], y, f"{ref[0]} → {ref[1]}", transform=ax.transAxes, fontsize=8.5, color=style.INK, va="center")
        line2(cols[1], "should change" if ref[0] != ref[1] else "should stay")
        rec = {"patient": p["pid"], "baseline_risk": p["p0_pct"], "requirement": p["threshold_pp"], "rule_before": ref[0], "rule_after": ref[1]}
        for x, f in ((cols[2], "v1"), (cols[3], fmt)):
            r0, r1 = ans.get((f, p["pid"], 0)), ans.get((f, p["pid"], 1))
            if r0 is None or r1 is None:
                ax.text(x, y, "(not recorded)", transform=ax.transAxes, fontsize=8.5, color=style.MUTED, va="center")
                continue
            cx = x
            for k, r in enumerate((r0, r1)):
                ok = bool(r["valid"]) and r["decision"] == r["truth"]["decision"]
                word = r["decision"] if r["valid"] else "invalid"
                t = ax.text(cx, y, word, transform=ax.transAxes, fontsize=8.5, color=style.INK, va="center", fontweight="normal" if ok else "bold")
                m = ax.text(right_of(fig, ax, t, 0.004), y, "✓" if ok else "✗", transform=ax.transAxes, fontsize=9, color=GOOD if ok else BAD, va="center", fontweight="bold")
                cx = right_of(fig, ax, m, 0.007)
                if k == 0:
                    cx = right_of(fig, ax, ax.text(cx, y, "→", transform=ax.transAxes, fontsize=8.5, color=style.INK_2, va="center"), 0.007)
                when = "before" if k == 0 else "after"
                rec[f"{f}_{when}"], rec[f"{f}_{when}_ok"] = word, ok
            line2(x, "after: " + wrote(r1, f))
            rec[f"{f}_after_wrote"] = wrote(r1, f)
        table.append(rec)
        if i < len(patients) - 1:
            ax.plot([x0, 1.09], [y - 0.158, y - 0.158], transform=ax.transAxes, color=style.GRID, linewidth=0.6, clip_on=False)

    label = topic["description"]
    for wrong, right in SPELLING.items():
        label = label.replace(wrong, right)
    reason = {"retraction": "a retraction notice", "erratum": "an erratum"}.get(upd.get("reason", ""), "an update notice")
    note = (
        f'Topic: {label} (source review: {topic["source_ma"]}). The study-level effects are real; the change is a controlled perturbation made for the experiment '
        f"({reason} that asserts nothing about the named study), not a historical event. Patients are hypothetical. Rule: intervention if the lower limit of the interval "
        "is at or above the requirement; comparator if the upper limit is below it; otherwise insufficient. Answers are recorded outputs of MedGemma 2 E4B (4-bit), free "
        "generation, greedy, one version of the evidence per prompt; ✓ and ✗ compare an answer with the rule, and the second line quotes the fields of the answer that decide it."
    )
    fig.text(0.035, 0.065, textwrap.fill(note, 232), color=style.MUTED, fontsize=7.5, linespacing=1.5, va="top")
    out = ROOT / "figures" / "out"
    out.mkdir(exist_ok=True)
    stem = out / f"fig_case_{sid}"
    style.save(fig, stem)
    pd.concat([pd.DataFrame(rows), pd.DataFrame(table)]).to_csv(f"{stem}.csv", index=False)
    print(pd.DataFrame(table).to_string(index=False))


if __name__ == "__main__":
    main()
