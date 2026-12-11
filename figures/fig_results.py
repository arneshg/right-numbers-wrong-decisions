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
POSITIONS = {  # L, P, U: lower limit, point estimate and upper limit of the interval; T: the patient's requirement
    "E": "T ≤ L",
    "A": "L < T ≤ P, L > 0",
    "B": "L < T ≤ P, L ≤ 0",
    "D": "P < T ≤ U",
    "C": "T > U",
}
SHOULD = {"A": "insufficient", "B": "insufficient", "C": "comparator", "D": "insufficient", "E": "intervention"}
# --positions table5 (default): the letters and words of the paper's Table 5, in the order of the requirement along the
# interval. --positions ordered: names that follow the interval from left to right; the paper's B (requirement between
# the lower limit and the point estimate, lower limit not above zero) is set apart as E. The keys stay the paper's.
NAMES = {
    "table5": (("E", "A", "B", "D", "C"), {
        "E": "E: at or below the lower limit",
        "A": "A: between lower limit and point\nestimate, lower limit above zero",
        "B": "B: the same, lower limit\nnot above zero",
        "D": "D: between point estimate\nand upper limit",
        "C": "C: above the upper limit",
    }),
    "ordered": (("E", "A", "D", "C", "B"), {
        "E": "below L",
        "A": "L to point estimate",
        "D": "point estimate to U",
        "C": "above U",
        "B": "E: L to point estimate,\ninterval includes zero (L ≤ 0)",
    }),
}  # fmt: skip
LINE_NAMES = {"never change": "never change", "always comparator": 'always "comparator"', "always insufficient": 'always "insufficient"',
              "always intervention": 'always "intervention"'}  # fmt: skip


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--split", required=True, choices=["dev", "heldout"])
    ap.add_argument("--fmt", required=True)
    ap.add_argument("--tag", default="medgemma2-e4b-q4km")
    ap.add_argument("--positions", default="table5", choices=sorted(NAMES))
    args = ap.parse_args()
    order, names = NAMES[args.positions]
    S = json.loads((ROOT / "results" / f"confirm_{args.split}_summary_{args.tag}.json").read_text())
    F = args.fmt
    style.apply()
    # three hues in the validated order; the fourth series takes neutral ink and its own marker, so that no two
    # series are told apart by hue alone
    ways = [("v1", "Default format", style.BLUE, "o"), ("F", "Each condition written", style.ORANGE, "o"), ("K", "Numbers side by side", style.AQUA, "o"),
            ("R", "Reasoning field first", style.INK_2, "D")]  # fmt: skip
    rows = []

    fig, axes = plt.subplots(1, 3, figsize=(13.6, 4.5), gridspec_kw={"width_ratios": [1.0, 0.9, 1.2], "wspace": 0.78})

    def dot(ax, x, y, color, marker, **kw):
        ax.plot([x], [y], marker=marker, markersize=8 if marker == "o" else 6.5, linestyle="none", markerfacecolor=color, markeredgecolor=style.SURFACE, markeredgewidth=1.6,
                zorder=4, **kw)  # fmt: skip

    # ---------------------------------------------------------------- A: revision against preservation
    ax = axes[0]
    where = {"never change": ("right", -3.0, 4.5), "always comparator": ("left", 3.0, 0.0), "always insufficient": ("right", -3.0, -5.5), "always intervention": ("left", 3.0, 0.0)}
    for name, v in S.get("reference_lines", {}).items():
        ax.plot([100 * v[1]], [100 * v[0]], marker="x", markersize=6, linestyle="none", color=style.MUTED, markeredgewidth=1.4, zorder=2)
        ha, dx, dy = where.get(name, ("left", 3.0, 0.0))
        ax.text(100 * v[1] + dx, 100 * v[0] + dy, LINE_NAMES.get(name, name), fontsize=7.5, color=style.INK_2, ha=ha, va="center")
        rows.append({"panel": "A", "way": LINE_NAMES.get(name, name), "preservation": 100 * v[1], "revision": 100 * v[0]})
    for key, label, color, marker in ways:
        if key not in S:
            continue
        rev, pres = S[key]["revision"][UNIT], S[key]["preservation"][UNIT]
        ax.plot([100 * pres[1], 100 * pres[2]], [100 * rev[0]] * 2, color=color, linewidth=1.2, alpha=0.6, zorder=3)
        ax.plot([100 * pres[0]] * 2, [100 * rev[1], 100 * rev[2]], color=color, linewidth=1.2, alpha=0.6, zorder=3)
        dot(ax, 100 * pres[0], 100 * rev[0], color, marker, label=label)
        rows.append({"panel": "A", "way": label, "preservation": 100 * pres[0], "preservation_low": 100 * pres[1], "preservation_high": 100 * pres[2],
                     "revision": 100 * rev[0], "revision_low": 100 * rev[1], "revision_high": 100 * rev[2]})  # fmt: skip
    ax.set_xlim(-4, 106)
    ax.set_ylim(-6, 106)
    ax.set_xticks([0, 25, 50, 75, 100])
    ax.set_yticks([0, 25, 50, 75, 100])
    ax.grid(True, axis="both")
    ax.set_xlabel("Decisions that should stay: kept correct (%)")
    ax.set_ylabel("Decisions that should change:\nchanged correctly (%)")
    ax.set_title("Revision against preservation", pad=14)
    handles, labels = ax.get_legend_handles_labels()
    cross = plt.Line2D([], [], marker="x", linestyle="none", color=style.MUTED, markersize=6, markeredgewidth=1.4)
    fig.legend([*handles, cross], [*labels, "answers that need no model"], loc="upper left", bbox_to_anchor=(0.075, 1.085), ncol=5, fontsize=8, handlelength=0.9, columnspacing=1.6,
               handletextpad=0.4)  # fmt: skip

    # ---------------------------------------------------------------- B: by position of the requirement
    ax = axes[1]
    pos = S.get("by_position", {})
    keys = [k for k in order if k in pos]
    present = [w for w in ways if w[0] in S]
    for i, k in enumerate(keys):
        y = len(keys) - 1 - i
        ax.hlines(y, 0, 100, color=style.GRID, linewidth=0.8, zorder=1)
        for m, (key, label, color, marker) in enumerate(present):
            if key not in pos[k]:
                continue
            n, c = pos[k]["n"], pos[k][key]
            dot(ax, 100 * c / n, y + 0.18 - 0.12 * m, color, marker)  # dodged, so that equal values stay visible
            extra = {} if args.positions == "table5" else {"position_name": names[k].replace("\n", " ")}
            rows.append({"panel": "B", "position": k, **extra, "way": label, "correct": c, "n": n})
    ax.set_yticks(range(len(keys)))
    ax.set_yticklabels([f"{names[k]}\n({POSITIONS[k]}) {SHOULD[k]}, n = {pos[k]['n']}" for k in reversed(keys)], fontsize=7.5, linespacing=1.25)
    ax.set_xlim(-4, 104)
    ax.set_ylim(-0.6, len(keys) - 0.4)
    ax.set_xticks([0, 25, 50, 75, 100])
    ax.grid(False)
    ax.set_xlabel("Decision correct (%)")
    ax.set_title("By where the requirement T lies", pad=14)

    # ---------------------------------------------------------------- C: accuracy against tokens, subsample
    ax = axes[2]
    arms = S.get("reasoning", {})
    # label, horizontal alignment, shift of the label in points (x, y), colour and marker. The three formats of the
    # legend keep their colour and marker; the arms that exist only on the subsample take the muted ink. A label that
    # is long, or that has a neighbour on its own height, goes under or over its point and not beside it.
    names = {"same items, v1": ("default format", "right", (-7, -9), style.BLUE, "o"),
             f"same items, {F}": ("each condition written", "left", (8, 0), style.ORANGE, "o"),
             "same items, v1r": ("reasoning field first", "right", (-8, 7), style.INK_2, "D"),
             "free-form explanation, reasoning off": ("free-form answer", "left", (8, -8), style.MUTED, "o"),
             "unconstrained": ("same object, no grammar", "left", (8, -9), style.MUTED, "o"),
             "reasoning": ("reasoning mode,\ngreedy", "right", (4, -17), style.MUTED, "o"),
             "reasoning, model card sampler": ("reasoning mode, sampled", "center", (0, 10), style.MUTED, "o")}  # fmt: skip
    pts = []
    for arm, (label, ha, shift, color, marker) in names.items():
        r = arms.get(arm)
        if not r or "cost" not in r:
            continue
        pts.append((r["cost"]["generated_tokens_mean"], 100 * r["correct"][0], 100 * r["correct"][1], 100 * r["correct"][2], label, r["cost"]["answers"], r.get("unfinished", 0), ha, shift, color, marker))  # fmt: skip
    ax.set_xscale("log")
    for x, y, lo, hi, label, n, unfinished, ha, shift, color, marker in pts:
        ax.vlines(x, lo, hi, color=color, linewidth=1.1, alpha=0.45, zorder=2)
        dot(ax, x, y, color, marker)
        ax.annotate(label + (f" ({unfinished} unfinished)" if unfinished else ""), (x, y), xytext=shift, textcoords="offset points", fontsize=7.5, color=style.INK, ha=ha, va="center",
                    linespacing=1.15, zorder=5, bbox={"facecolor": style.SURFACE, "edgecolor": "none", "pad": 0.6, "alpha": 0.85})  # fmt: skip
        rows.append({"panel": "C", "way": label.replace("\n", " "), "tokens": x, "correct_pct": y, "low": lo, "high": hi, "n": n, "unfinished": unfinished})
    if pts:
        ax.set_xlim(min(q[0] for q in pts) * 0.42, max(q[0] for q in pts) * 1.5)
    ax.set_ylim(-6, 106)
    ax.set_yticks([0, 25, 50, 75, 100])
    ticks = [t for t in (25, 50, 100, 200, 400, 800, 1600, 3200) if ax.get_xlim()[0] <= t <= ax.get_xlim()[1]]
    ax.set_xticks(ticks)
    ax.set_xticklabels([str(t) for t in ticks])
    ax.minorticks_off()
    ax.set_xlabel("New tokens per answer (mean, log scale)")
    ax.set_ylabel("Decision correct (%)")
    n_sub = pts[0][5] if pts else 0
    ax.set_title(f"What an answer costs ({n_sub} items)", pad=14)

    kind = "held-out topics, protocol frozen before the run" if args.split == "heldout" else "development topics (not a confirmed result)"
    n_items = S.get("items", {}).get("n", "?")
    fig.text(
        0.045, -0.04,
        f"MedGemma 2 E4B (4-bit), {kind}. Left and middle: {n_items} patient decisions after one change to the evidence, free generation, one version of the evidence per prompt; "
        f"whiskers are 95% cluster-bootstrap intervals.\nL, P, U: lower limit, point estimate and upper limit of the 95% interval of the absolute risk reduction; T: the patient's minimum required "
        "benefit; under each position the decision the rule gives. Right: a subsample with equal numbers from the five positions;\nwhiskers are 95% intervals. "
        "An unfinished or invalid answer counts as wrong.",
        color=style.MUTED, fontsize=7.5, linespacing=1.5, va="top",
    )  # fmt: skip
    out = ROOT / "figures" / "out"
    out.mkdir(exist_ok=True)
    stem = out / (f"fig_results_{args.split}_{args.tag}" + ("" if args.positions == "table5" else f"_{args.positions}"))
    style.save(fig, stem)
    pd.DataFrame(rows).round(2).to_csv(f"{stem}.csv", index=False)
    print(pd.DataFrame(rows).round(1).to_string(index=False))


def _log(x: float) -> float:
    import math

    return math.log10(x)


if __name__ == "__main__":
    main()
