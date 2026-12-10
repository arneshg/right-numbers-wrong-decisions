"""Figure: what the first comparison depends on (controlled intervals, experiment R6).

The lower limit L, the point estimate P and the upper limit U of the interval are set by hand in the benchmark's own
wording and the patient's required benefit T is swept. The declared rule makes "lower limit >= requirement" true
only for T at or below L.

    A  probability of "true" against T for five point estimates (L = 1 and U = 13 fixed)
    B  the requirement at which the answer changes, against the quantity that was varied
    C  share of thresholds between L and P that are affirmed, against L (P = 6 and U = 12 fixed)

    python figures/fig_controlled.py [model tag]

Writes figures/out/fig_controlled_<tag>.png and .pdf, and the plotted numbers as tables (.csv).
"""

from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "figures"))

import matplotlib.pyplot as plt  # noqa: E402
import pandas as pd  # noqa: E402
import style  # noqa: E402

_spec = importlib.util.spec_from_file_location("r6_analysis", ROOT / "analysis" / "r6_controlled.py")
_an = importlib.util.module_from_spec(_spec)
_argv, sys.argv = sys.argv, sys.argv[:1]  # the analysis module reads its own arguments from argv at import
_spec.loader.exec_module(_an)
sys.argv = _argv

TAG = sys.argv[1] if len(sys.argv) > 1 else "medgemma2-e4b-q4km"
# one hue, light to dark, for an ordered quantity (validated as an ordinal ramp on the light surface)
RAMP = ("#86b6ef", "#5598e7", "#2a78d6", "#1c5cab", "#0d366b")


def main() -> None:
    style.apply()
    d = _an.load(TAG)
    a = d[d.field == "a"]
    full, interval = a[a.display == "full"], a[a.display == "interval"]

    fig, axes = plt.subplots(1, 3, figsize=(11.6, 3.7), gridspec_kw={"width_ratios": [1.45, 1, 1], "wspace": 0.3})

    # ---------------------------------------------------------------- A: curves for five point estimates
    ax = axes[0]
    pt = _an.in_series(full, "point", "full")
    ax.axvline(13, color=style.GRID, linewidth=0.8, zorder=1)
    ax.text(13.18, 52, "upper limit", rotation=90, color=style.INK_2, fontsize=7.5, va="center", ha="left")
    rule = ax.step([0, 1, 1, 15], [100, 100, 0, 0], where="post", color=style.MUTED, linewidth=1.4, zorder=2)[0]
    curves, handles = [], []
    for color, (p, g) in zip(RAMP, pt.groupby("point"), strict=True):
        m = g.groupby("required").p_true.agg(["mean", "min", "max"]).reset_index()
        m = m[m.required <= 14.5]
        ax.fill_between(m.required, 100 * m["min"], 100 * m["max"], color=color, alpha=0.18, linewidth=0, zorder=2)
        handles.append(ax.plot(m.required, 100 * m["mean"], color=color, zorder=3)[0])
        ax.plot(m.required, 100 * m["mean"], linestyle="none", marker="o", markersize=4.2, markerfacecolor=color,
                markeredgecolor=style.SURFACE, markeredgewidth=1.0, zorder=4)  # fmt: skip
        curves.append(m.assign(panel="A", point=p))
    ax.set_xlim(0, 15)
    ax.set_ylim(-6, 106)
    ax.set_yticks([0, 25, 50, 75, 100])
    ax.set_xticks([1, 3, 5, 7, 9, 11, 13])
    ax.set_xlabel("Patient's required benefit (points)")
    ax.set_ylabel('Probability of "true" (%)')
    ax.set_title("First set: the answer changes at the point estimate", pad=30)
    # two rows above the plot: nothing is drawn over the curves
    blank = plt.Line2D([], [], linestyle="none")
    top = ax.legend([rule], ["Declared rule (true up to the lower limit, 1)"], loc="lower left", bbox_to_anchor=(-0.01, 1.085),
                    handlelength=1.3, borderaxespad=0.1, fontsize=8)  # fmt: skip
    ax.add_artist(top)
    ax.legend([blank, *handles], ["Point estimate:", "3", "5", "7", "9", "11"], loc="lower left", bbox_to_anchor=(-0.085, 1.0), ncol=6,
              handlelength=1.3, columnspacing=0.8, handletextpad=0.45, borderaxespad=0.1, fontsize=8)  # fmt: skip

    # ---------------------------------------------------------------- B: where the answer changes
    ax = axes[1]
    rows = []
    for series, by, color, label in (("point", "point", style.BLUE, "Point estimate varied"), ("upper", "upper", style.ORANGE, "Upper limit varied")):
        cp = _an.change_points(_an.in_series(full, series, "full"), by)
        s = cp.groupby(by).t50.agg(["mean", "min", "max"]).reset_index()
        style.series(ax, s[by], s["mean"], s["min"], s["max"], color, label)
        rows.append(s.rename(columns={by: "value"}).assign(panel="B", series=series))
    ax.axhline(1, color=style.MUTED, linewidth=1.4, zorder=2, label="Declared rule (lower limit, 1)")
    ax.plot([1, 13.5], [1, 13.5], color=style.AXIS, linewidth=0.9, linestyle=(0, (3, 3)), zorder=1)
    ax.text(14.1, 13.2, "equal to the\nvaried value", color=style.INK_2, fontsize=7.5, ha="left", va="top")
    ax.set_xlim(0, 27)
    ax.set_ylim(0, 14)
    ax.set_xticks([5, 10, 15, 20, 25])
    ax.set_yticks([1, 5, 9, 13])
    ax.set_xlabel("Value of the limit that was varied (points)")
    ax.set_ylabel("Requirement at which the answer changes")
    ax.set_title("First set: it ignores the upper limit", pad=30)
    ax.legend(loc="lower left", bbox_to_anchor=(-0.01, 1.0), ncol=1, handlelength=1.3, borderaxespad=0.1, fontsize=8, labelspacing=0.2)
    ax.set_title("First set: it ignores the upper limit", pad=46)
    axes[0].set_title("First set: the answer changes at the point estimate", pad=46)

    # ---------------------------------------------------------------- C: the gate at zero
    ax = axes[2]
    gate = []
    for disp, frame in (("full", full), ("interval", interval)):
        g = _an.in_series(frame, "gate", disp)
        inside = g[(g.required > g.lower) & (g.required < 6.0)]
        s = (100 * inside.groupby(["lower", "order_index"]).says.mean()).groupby("lower").agg(["mean", "min", "max"]).reset_index()
        gate.append(s.rename(columns={"lower": "value"}).assign(panel="C", series=disp))
        if disp == "full":  # the interval-only display gives the same step and would hide this one; it is in the table and the note
            style.series(ax, s.lower, s["mean"], s["min"], s["max"], style.BLUE, "Model")
    rule_c = ax.axhline(0, color=style.MUTED, linewidth=1.4, zorder=2)
    ax.axvline(0, color=style.GRID, linewidth=0.8, zorder=1)
    ax.set_xlim(-4.6, 4.6)
    ax.set_ylim(-6, 106)
    ax.set_yticks([0, 25, 50, 75, 100])
    ax.set_xticks([-4, -2, 0, 2, 4])
    ax.set_xlabel("Lower limit of the interval (points)")
    ax.set_ylabel("Affirmed between lower limit and 6 (%)")
    ax.set_title("First set: only when the interval excludes zero", pad=46)
    ax.legend([rule_c], ["Declared rule (never)"], loc="lower left", bbox_to_anchor=(-0.01, 1.0), handlelength=1.3, borderaxespad=0.1, fontsize=8)

    iv = gate[1]
    at0 = iv[iv.value == 0.0]["mean"].iloc[0]
    fig.text(
        0.075,
        -0.2,
        'MedGemma 2 E4B (4-bit). Comparison asked: "lower limit ≥ requirement", true under the declared rule only up to the lower limit. Controlled intervals in the benchmark\'s\n'
        "wording at a baseline risk of 30%, correct numbers written into the answer. Lines are means over three orders of the rule's lines; bands and whiskers show their range.\n"
        "Left: lower limit 1, upper limit 13. Middle: lower limit 1; point estimate 5 where the upper limit varies. Right: point estimate 6, upper limit 12; with the point estimate\n"
        f"removed from the prompt the same step appears (0% below zero, {at0:.0f}% at zero, 100% above).",
        color=style.MUTED,
        fontsize=7.5,
        linespacing=1.5,
    )
    out = ROOT / "figures" / "out"
    out.mkdir(exist_ok=True)
    stem = out / f"fig_controlled_{TAG}"
    style.save(fig, stem)
    table = pd.concat([pd.concat(curves).rename(columns={"required": "x"}), *[r.rename(columns={"value": "x"}) for r in rows], *[g.rename(columns={"value": "x"}) for g in gate]])
    table.round(4).to_csv(f"{stem}.csv", index=False)
    print(pd.concat(rows + gate).round(2).to_string(index=False))


if __name__ == "__main__":
    main()
