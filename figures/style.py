"""Shared figure style for the manuscript.

One light surface, three categorical hues used in a fixed order (blue, orange, aqua), neutral inks for all text,
hairline solid grid, 2-point lines, markers with a surface-coloured ring. The three hues were checked with the
dataviz validator for colour-vision-deficiency separation in all pairs (worst pair 9.2); aqua has less than 3:1
contrast with the surface, so wherever it is used the series is also labelled directly and the plotted numbers
are saved as a table beside the figure.

Colour means identity only. Reference lines (what the declared rule says) are drawn in neutral ink, never in a
series colour, and no text takes a series colour.
"""

from __future__ import annotations

import matplotlib as mpl
import matplotlib.pyplot as plt

SURFACE = "#fcfcfb"
INK = "#0b0b0b"
INK_2 = "#52514e"
MUTED = "#898781"
GRID = "#e1e0d9"
AXIS = "#c3c2b7"
BLUE, ORANGE, AQUA = "#2a78d6", "#eb6834", "#1baf7a"
SERIES = (BLUE, ORANGE, AQUA)


def apply() -> None:
    mpl.rcParams.update(
        {
            "figure.facecolor": SURFACE,
            "axes.facecolor": SURFACE,
            "savefig.facecolor": SURFACE,
            # concrete names, in order: matplotlib falls back along this list for glyphs the first font lacks (arrows, marks)
            "font.family": ["Helvetica Neue", "Arial", "DejaVu Sans"],
            "font.size": 9,
            "text.color": INK,
            "axes.labelcolor": INK_2,
            "axes.titlesize": 10,
            "axes.titleweight": "bold",
            "axes.titlelocation": "left",
            "axes.titlepad": 10,
            "axes.edgecolor": AXIS,
            "axes.linewidth": 0.8,
            "axes.spines.top": False,
            "axes.spines.right": False,
            "axes.grid": True,
            "axes.grid.axis": "y",
            "axes.axisbelow": True,
            "grid.color": GRID,
            "grid.linewidth": 0.6,
            "grid.linestyle": "-",
            "xtick.color": MUTED,
            "ytick.color": MUTED,
            "xtick.labelcolor": INK_2,
            "ytick.labelcolor": INK_2,
            "xtick.major.size": 0,
            "ytick.major.size": 0,
            "lines.linewidth": 2.0,
            "lines.solid_capstyle": "round",
            "lines.solid_joinstyle": "round",
            "legend.frameon": False,
            "legend.fontsize": 8.5,
            "pdf.fonttype": 42,
            "svg.fonttype": "none",
        }
    )


def series(ax, x, y, lo, hi, color, label, marker="o"):
    """A line with interval whiskers and ringed markers."""
    import numpy as np

    x, y, lo, hi = (np.asarray(v, dtype=float) for v in (x, y, lo, hi))
    ax.vlines(x, lo, hi, color=color, linewidth=1.1, alpha=0.55, zorder=2)
    ax.plot(x, y, color=color, zorder=3, label=label)
    ax.plot(x, y, linestyle="none", marker=marker, markersize=6.5, markerfacecolor=color, markeredgecolor=SURFACE,
            markeredgewidth=1.6, zorder=4)  # fmt: skip


def save(fig, stem) -> None:
    fig.savefig(f"{stem}.png", dpi=220, bbox_inches="tight")
    fig.savefig(f"{stem}.pdf", bbox_inches="tight")
    plt.close(fig)
