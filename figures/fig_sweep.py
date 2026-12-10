"""Figure: what the model's threshold comparison tracks (threshold sweep, experiment R2).

For fixed evidence, the patient's required benefit is moved across the 95% interval of the absolute risk
reduction. The declared rule makes each comparison a step: "lower limit >= requirement" is true only while the
requirement is at or below the lower limit; "upper limit < requirement" only once it exceeds the upper limit.
The figure shows how often the model affirms each comparison at each position, with the correct numbers already
written into its answer.

    python figures/fig_sweep.py [model tag] [split label] [run name]

The run name is the first part of the file in runs/ (default r2_sweep, the development sweep; the sweep of the
confirmatory run is confirm_heldout_sweep). Writes figures/out/fig_sweep_<tag>.png and .pdf, or
fig_sweep_<run name>_<tag> for another run, and the plotted numbers as a table (.csv).
"""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "analysis"))
sys.path.insert(0, str(ROOT / "figures"))

import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
import style  # noqa: E402
from r2_sweep import U_LABELS, load  # noqa: E402

from clinrevise.stats import rate_ci  # noqa: E402

TAG = sys.argv[1] if len(sys.argv) > 1 else "medgemma2-e4b-q4km"
LABEL = sys.argv[2] if len(sys.argv) > 2 else "development topics"
NAME = sys.argv[3] if len(sys.argv) > 3 else "r2_sweep"
FRAME = "clinical_full"
CENTRES = np.array([-0.75, -0.25, 0.25, 0.75, 1.25, 1.75, 2.25, 2.75])


def curve(df: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for lab, x in zip(U_LABELS, CENTRES, strict=True):
        s = df[df.u_bin == lab]
        if len(s) >= 5:
            est, lo, hi = rate_ci(s, "says")
            rows.append({"position": lab, "x": x, "pct": 100 * est, "lo": 100 * (lo if lo == lo else est), "hi": 100 * (hi if hi == hi else est), "n": len(s)})
    return pd.DataFrame(rows)


def main() -> None:
    style.apply()
    d = load(TAG, NAME)
    d = d[d.frame == FRAME].copy()
    d["says"] = d["p"].apply(lambda q: q.get("true", 0.0) > 0.5)
    a, b = d[d.field == "a"], d[d.field == "b"]
    a_pos, a_neg, b_all = curve(a[a.lower_pos]), curve(a[~a.lower_pos]), curve(b)

    fig, axes = plt.subplots(1, 2, figsize=(9.6, 3.9), sharey=True, gridspec_kw={"wspace": 0.09})
    for ax in axes:
        ax.set_ylim(-6, 106)
        ax.set_xlim(-1.08, 3.08)
        ax.set_yticks([0, 25, 50, 75, 100])
        ax.set_xticks([0, 1, 2])
        ax.set_xticklabels(["lower limit", "point estimate", "upper limit"])
        for xv in (0, 1, 2):
            ax.axvline(xv, color=style.GRID, linewidth=0.8, zorder=1)
        ax.set_xlabel("Patient's required benefit, relative to the 95% interval of the absolute risk reduction")
    axes[1].set_xlabel("")
    axes[0].xaxis.set_label_coords(1.04, -0.14)

    ax = axes[0]
    ax.step([-1.08, 0, 0, 3.08], [100, 100, 0, 0], where="post", color=style.MUTED, linewidth=1.4, zorder=2, label="Declared rule")
    style.series(ax, a_pos.x, a_pos.pct, a_pos.lo, a_pos.hi, style.BLUE, "Model, lower limit > 0")
    style.series(ax, a_neg.x, a_neg.pct, a_neg.lo, a_neg.hi, style.ORANGE, "Model, lower limit ≤ 0")
    ax.set_title('"Lower limit ≥ requirement" affirmed')
    ax.set_ylabel("Thresholds at which the model says true (%)")
    ax.legend(loc="upper right", bbox_to_anchor=(1.0, 1.0), handlelength=1.6, borderaxespad=0.2)
    mid = a_pos[a_pos.position == "L to P (upper half)"]
    if len(mid):
        ax.annotate(f"{mid.pct.iloc[0]:.0f}% in this bin,\nwhere the rule says false", xy=(mid.x.iloc[0], mid.pct.iloc[0]), xytext=(1.42, 52),
                    color=style.INK_2, fontsize=8, ha="left", va="center",
                    arrowprops={"arrowstyle": "-", "color": style.MUTED, "linewidth": 0.7, "shrinkB": 5})  # fmt: skip

    ax = axes[1]
    ax.step([-1.08, 2, 2, 3.08], [0, 0, 100, 100], where="post", color=style.MUTED, linewidth=1.4, zorder=2, label="Declared rule")
    style.series(ax, b_all.x, b_all.pct, b_all.lo, b_all.hi, style.BLUE, "Model, all intervals")
    ax.set_title('"Upper limit < requirement" affirmed')
    ax.legend(loc="upper left", bbox_to_anchor=(0.0, 1.0), handlelength=1.6, borderaxespad=0.2)
    far = b_all[b_all.position == "above U (far)"]
    if len(far):
        ax.annotate(f"{far.pct.iloc[0]:.0f}% in this bin,\nwhere the rule says true", xy=(far.x.iloc[0], far.pct.iloc[0]), xytext=(3.04, 52),
                    color=style.INK_2, fontsize=8, ha="right", va="center",
                    arrowprops={"arrowstyle": "-", "color": style.MUTED, "linewidth": 0.7, "shrinkB": 5})  # fmt: skip

    n_topics, n_clusters = a.topic_id.nunique(), a.cluster.nunique()
    pos, neg = a[a.lower_pos], a[~a.lower_pos]
    orders = a.groupby("topic_id").rule_order.agg(lambda x: len({tuple(z) for z in x})).max()
    order_note = "One order of the rule's lines per topic." if orders == 1 else "The order of the rule's lines varies within each topic."
    few = ", approximate with so few clusters" if n_clusters < 40 else ""
    fig.text(
        0.125,
        -0.185,
        f"MedGemma 2 E4B (4-bit), {LABEL}: {len(a)} thresholds on {n_topics} clinical topics in {n_clusters} evidence clusters. "
        "Correct numbers written into the answer.\n"
        f"Lower limit > 0 (the interval excludes no effect): {len(pos)} thresholds from {pos.topic_id.nunique()} topics in {pos.cluster.nunique()} clusters; "
        f"lower limit ≤ 0: {len(neg)} thresholds from {neg.topic_id.nunique()} topics.\n"
        f"Whiskers are 95% cluster-bootstrap intervals{few}. {order_note}",
        color=style.MUTED,
        fontsize=7.5,
        linespacing=1.5,
    )
    out = ROOT / "figures" / "out"
    out.mkdir(exist_ok=True)
    stem = out / (f"fig_sweep_{TAG}" if NAME == "r2_sweep" else f"fig_sweep_{NAME}_{TAG}")
    style.save(fig, stem)
    table = pd.concat([a_pos.assign(panel="a", series="lower limit > 0"), a_neg.assign(panel="a", series="lower limit <= 0"), b_all.assign(panel="b", series="all")])
    table.round(2).to_csv(f"{stem}.csv", index=False)
    print(table.round(1).to_string(index=False))


if __name__ == "__main__":
    main()
