"""Figure: what each way of answering does to decisions after an evidence change, and what it costs.

Drawn from the summary that analysis/confirm.py writes (results/confirm_<split>_summary_<tag>.json); nothing is
recomputed here.

    A  responsiveness against stability: correct revision of the decisions that should change against correct
       preservation of those that should not, for the default format, the chosen format and the control format,
       beside the answers that need no model
    B  decisions correct by where the patient's requirement lies relative to the interval
    C  decisions correct against new tokens per answer on the subsample, for every way of answering

    python figures/fig_results.py --split dev --fmt v3m [--tag medgemma2-e4b-q4km]

Writes figures/out/fig_results_<split>_<tag>.png and .pdf, and the plotted numbers as a table (.csv).
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "figures"))

import matplotlib.pyplot as plt  # noqa: E402
import pandas as pd  # noqa: E402
import style  # noqa: E402

UNIT = "cluster"  # intervals drawn for evidence clusters; the summary file also holds them for source reviews
POSITIONS = {
    "A": "between lower limit and estimate,\ninterval excludes zero",
    "B": "between lower limit and estimate,\ninterval includes zero",
    "C": "above the upper limit",
    "D": "between estimate and upper limit",
    "E": "at or below the lower limit",
}
SHOULD = {"A": "insufficient", "B": "insufficient", "C": "comparator", "D": "insufficient", "E": "intervention"}
LINE_NAMES = {"never change": "never change", "always comparator": 'always "comparator"', "always insufficient": 'always "insufficient"',
              "always intervention": 'always "intervention"'}  # fmt: skip


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--split", required=True, choices=["dev", "heldout"])
    ap.add_argument("--fmt", required=True)
    ap.add_argument("--tag", default="medgemma2-e4b-q4km")
    args = ap.parse_args()
    S = json.loads((ROOT / "results" / f"confirm_{args.split}_summary_{args.tag}.json").read_text())
    F = args.fmt
    style.apply()
    # three hues in the validated order; the fourth series takes neutral ink and its own marker, so that no two
    # series are told apart by hue alone
    ways = [("v1", "Default format", style.BLUE, "o"), ("F", "Each condition written", style.ORANGE, "o"), ("K", "Numbers side by side", style.AQUA, "o"),
            ("R", "Reasoning field first", style.INK_2, "D")]  # fmt: skip
    rows = []

    fig, axes = plt.subplots(1, 3, figsize=(12.4, 4.1), gridspec_kw={"width_ratios": [1.0, 1.05, 1.15], "wspace": 0.42})

    # ---------------------------------------------------------------- A: revision against preservation
    ax = axes[0]
    for name, v in S.get("reference_lines", {}).items():
        ax.plot([100 * v[1]], [100 * v[0]], marker="x", markersize=6, linestyle="none", color=style.MUTED, markeredgewidth=1.4, zorder=2)
        label = LINE_NAMES.get(name, name)
        ha, dx = ("right", -2.5) if v[1] > 0.8 else ("left", 2.5)
        ax.text(100 * v[1] + dx, 100 * v[0], label, fontsize=7.5, color=style.INK_2, ha=ha, va="center")
        rows.append({"panel": "A", "way": label, "preservation": 100 * v[1], "revision": 100 * v[0]})
    for key, label, color, marker in ways:
        if key not in S:
            continue
        rev, pres = S[key]["revision"][UNIT], S[key]["preservation"][UNIT]
        ax.plot([100 * pres[1], 100 * pres[2]], [100 * rev[0]] * 2, color=color, linewidth=1.2, alpha=0.6, zorder=3)
        ax.plot([100 * pres[0]] * 2, [100 * rev[1], 100 * rev[2]], color=color, linewidth=1.2, alpha=0.6, zorder=3)
        ax.plot([100 * pres[0]], [100 * rev[0]], marker=marker, markersize=8 if marker == "o" else 6.5, linestyle="none", markerfacecolor=color, markeredgecolor=style.SURFACE,
                markeredgewidth=1.6, zorder=4)  # fmt: skip
        ha, dx = ("right", -4) if pres[0] > 0.6 else ("left", 4)
        ax.text(100 * pres[0] + dx, 100 * rev[0] - 5.5, label, fontsize=8, color=style.INK, ha=ha, va="top")
        rows.append({"panel": "A", "way": label, "preservation": 100 * pres[0], "preservation_low": 100 * pres[1], "preservation_high": 100 * pres[2],
                     "revision": 100 * rev[0], "revision_low": 100 * rev[1], "revision_high": 100 * rev[2]})  # fmt: skip
    ax.set_xlim(-4, 104)
    ax.set_ylim(-4, 104)
    ax.set_xticks([0, 25, 50, 75, 100])
    ax.set_yticks([0, 25, 50, 75, 100])
    ax.grid(True, axis="both")
    ax.set_xlabel("Decisions that should stay: kept correct (%)")
    ax.set_ylabel("Decisions that should change: changed correctly (%)")
    ax.set_title("Revision against preservation")

    # ---------------------------------------------------------------- B: by position of the requirement
    ax = axes[1]
    pos = S.get("by_position", {})
    keys = [k for k in POSITIONS if k in pos]
    for i, k in enumerate(keys):
        y = len(keys) - 1 - i
        ax.hlines(y, 0, 100, color=style.GRID, linewidth=0.8, zorder=1)
        for key, label, color, marker in ways:
            if key not in pos[k]:
                continue
            n, c = pos[k]["n"], pos[k][key]
            ax.plot([100 * c / n], [y], marker=marker, markersize=8 if marker == "o" else 6.5, linestyle="none", markerfacecolor=color, markeredgecolor=style.SURFACE,
                    markeredgewidth=1.6, zorder=4, label=label if i == 0 else None)  # fmt: skip
            rows.append({"panel": "B", "position": k, "way": label, "correct": c, "n": n})
    ax.set_yticks(range(len(keys)))
    ax.set_yticklabels([f"{POSITIONS[k]}\nrule: {SHOULD[k]} (n = {pos[k]['n']})" for k in reversed(keys)], fontsize=7.5, linespacing=1.3)
    ax.set_xlim(-4, 104)
    ax.set_ylim(-0.6, len(keys) - 0.4)
    ax.set_xticks([0, 25, 50, 75, 100])
    ax.grid(False)
    ax.set_xlabel("Decision correct (%)")
    ax.set_title("By where the requirement lies", pad=38)
    ax.legend(loc="lower left", bbox_to_anchor=(-0.02, 1.0), ncol=2, fontsize=7.5, handlelength=0.8, columnspacing=1.0, borderaxespad=0.1, handletextpad=0.3)
    axes[0].set_title("Revision against preservation", pad=38)

    # ---------------------------------------------------------------- C: accuracy against tokens, subsample
    ax = axes[2]
    arms = S.get("reasoning", {})
    names = {"same items, v1": "default format", f"same items, {F}": "each condition written", "same items, v1r": "reasoning field first",
             "free-form explanation, reasoning off": "free-form answer", "unconstrained": "same object, no grammar", "reasoning": "reasoning mode, greedy",
             "reasoning, model card sampler": "reasoning mode, sampled"}  # fmt: skip
    pts = []
    for arm, label in names.items():
        r = arms.get(arm)
        if not r or "cost" not in r:
            continue
        pts.append((r["cost"]["generated_tokens_mean"], 100 * r["correct"][0], 100 * r["correct"][1], 100 * r["correct"][2], label, r["cost"]["answers"], r.get("unfinished", 0)))
    for x, y, lo, hi, label, n, unfinished in pts:
        ax.vlines(x, lo, hi, color=style.BLUE, linewidth=1.1, alpha=0.55, zorder=2)
        ax.plot([x], [y], marker="o", markersize=7.5, linestyle="none", markerfacecolor=style.BLUE, markeredgecolor=style.SURFACE, markeredgewidth=1.6, zorder=4)
        rows.append({"panel": "C", "way": label, "tokens": x, "correct_pct": y, "low": lo, "high": hi, "n": n, "unfinished": unfinished})
    ax.set_xscale("log")
    # direct labels, placed after the points so that they can be kept apart
    placed: list[tuple[float, float]] = []
    for x, y, _lo, _hi, label, _n, unfinished in sorted(pts, key=lambda q: (-q[1], q[0])):
        text = label + (f" ({unfinished} unfinished)" if unfinished else "")
        yy = y - 4.5
        while any(abs(yy - py) < 6.0 and abs(_log(x) - _log(px)) < 0.55 for px, py in placed):
            yy -= 6.0
        placed.append((x, yy))
        ax.text(x * 1.09, yy, text, fontsize=7.5, color=style.INK, ha="left", va="center")
    if pts:
        ax.set_xlim(min(p[0] for p in pts) * 0.7, max(p[0] for p in pts) * 3.2)
    ax.set_ylim(-4, 104)
    ax.set_yticks([0, 25, 50, 75, 100])
    ticks = [t for t in (25, 50, 100, 200, 400, 800, 1600, 3200) if ax.get_xlim()[0] <= t <= ax.get_xlim()[1]]
    ax.set_xticks(ticks)
    ax.set_xticklabels([str(t) for t in ticks])
    ax.minorticks_off()
    ax.set_xlabel("New tokens per answer (mean, log scale)")
    ax.set_ylabel("Decision correct (%)")
    n_sub = pts[0][5] if pts else 0
    ax.set_title(f"What a correct answer costs ({n_sub} items)", pad=38)

    kind = "held-out topics, protocol frozen before the run" if args.split == "heldout" else "development topics (not a confirmed result)"
    n_items = S.get("items", {}).get("n", "?")
    fig.text(
        0.045, -0.06,
        f"MedGemma 2 E4B (4-bit), {kind}. Left and middle: {n_items} patient decisions after one change to the evidence, free generation, one version of the evidence per prompt; "
        f"whiskers are 95% cluster-bootstrap intervals;\ncrosses are answers that need no model. Right: a subsample with equal numbers from the five positions; whiskers are 95% intervals. "
        "An unfinished or invalid answer counts as wrong.",
        color=style.MUTED, fontsize=7.5, linespacing=1.5, va="top",
    )  # fmt: skip
    out = ROOT / "figures" / "out"
    out.mkdir(exist_ok=True)
    stem = out / f"fig_results_{args.split}_{args.tag}"
    style.save(fig, stem)
    pd.DataFrame(rows).round(2).to_csv(f"{stem}.csv", index=False)
    print(pd.DataFrame(rows).round(1).to_string(index=False))


def _log(x: float) -> float:
    import math

    return math.log10(x)


if __name__ == "__main__":
    main()
