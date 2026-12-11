"""Figure: the difference in BSRA, format v3m minus the default format v1, for every run of Part I and Part II.

One row per answer file on the 632 held-out decisions, with the stored estimate and its 95% interval by evidence
cluster; nothing is recomputed here. Part I's run is read from the frozen analysis
(results/confirm_heldout_summary_<tag>.json, H1's difference); every Part II run from its registered summary
(extension/results/summary_heldout_<tag>.json, the contrast F_minus_v1 at 95% by cluster). The mean over the five
other medical models is the registered test X1 (extension/results/pooled_heldout.json), whose interval is at the
test's level, 97.5%, and is drawn as a diamond to keep it apart.

    python figures/fig_forest.py

Writes figures/out/fig_forest_part2.png and .pdf, and the plotted numbers as a table (.csv).
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "figures"))

import matplotlib.pyplot as plt  # noqa: E402
import pandas as pd  # noqa: E402
import style  # noqa: E402

UNIT = "cluster"
LINEAGE = [  # (file tag, label); Part I first, then the Part II families A0, A0R, A, S, G
    ("partI", "Part I: MedGemma 2 E4B, 4-bit, laptop"),
    ("medgemma2-e4b-q4km-t4", "A0: the same 4-bit file, notebook GPUs"),
    ("medgemma2-e4b-q4km-t4r", "A0R: the same, asked again"),
    ("medgemma2-e4b-bf16-t4", "A: MedGemma 2 E4B, full precision"),
    ("medgemma2-26b-q4km-t4", "S: MedGemma 2 26B mixture of experts, 4-bit"),
    ("gemma4-e4b-bf16-t4", "G: Gemma 4 E4B, general-purpose, full precision"),
]
OTHERS = [
    ("huatuogpt-o1-7b-q4km", "HuatuoGPT-o1-7B (Qwen 2.5), 4-bit"),
    ("llama3-med42-8b-q4km", "Llama3-Med42-8B (Llama 3), 4-bit"),
    ("meditron3-gemma2-9b-q4km", "Meditron3-Gemma2-9B (Gemma 2), 4-bit"),
    ("biomistral-7b-q4km", "BioMistral-7B (Mistral 7B), 4-bit"),
    ("ii-medical-8b-q4km", "II-Medical-8B (Qwen 3), 4-bit"),
]


def stored(tag: str) -> dict:
    """Estimate and 95% interval of v3m minus v1, and the two BSRAs, in points, as stored."""
    if tag == "partI":
        s = json.loads((ROOT / "results" / "confirm_heldout_summary_medgemma2-e4b-q4km.json").read_text())
        d, v1, f = s["H1"]["difference"][UNIT], s["v1"]["bsra"][UNIT][0], s["F"]["bsra"][UNIT][0]
        src = "results/confirm_heldout_summary_medgemma2-e4b-q4km.json: H1.difference.cluster"
    else:
        s = json.loads((ROOT / "extension" / "results" / f"summary_heldout_{tag}.json").read_text())["outcome"]
        d, v1, f = s["contrasts"]["F_minus_v1"]["interval_95"][UNIT], s["formats"]["v1"]["bsra"][UNIT][0], s["formats"]["F"]["bsra"][UNIT][0]
        src = f"extension/results/summary_heldout_{tag}.json: outcome.contrasts.F_minus_v1.interval_95.cluster"
    return {"estimate": 100 * d[0], "low": 100 * d[1], "high": 100 * d[2], "bsra_v1": 100 * v1, "bsra_v3m": 100 * f, "source": src}


def main() -> None:
    style.apply()
    rows, y = [], 0.0
    groups = (("MedGemma 2 and Gemma 4 E4B lineage", LINEAGE, style.BLUE), ("Other medical models", OTHERS, style.ORANGE))
    heads = []
    for gname, members, color in groups:
        heads.append((y, gname))
        y -= 0.85
        for tag, label in members:
            r = stored(tag)
            rows.append({"group": gname, "row": label, "file": tag, "y": y, "color": color, "marker": "o", "level": "95%", **r})
            y -= 1.0
        y -= 0.35
    X1 = json.loads((ROOT / "extension" / "results" / "pooled_heldout.json").read_text())["families"]["B"]["X1"]["difference"][UNIT]
    rows.append({"group": "Other medical models", "row": "Mean of the five (X1, 97.5% interval)", "file": "pooled", "y": y + 0.35 - 0.15,
                 "color": style.INK_2, "marker": "D", "level": "97.5%", "estimate": 100 * X1[0], "low": 100 * X1[1], "high": 100 * X1[2],
                 "bsra_v1": None, "bsra_v3m": None, "source": "extension/results/pooled_heldout.json: families.B.X1.difference.cluster"})  # fmt: skip

    fig, ax = plt.subplots(figsize=(9.4, 5.6))
    ax.axvline(0, color=style.INK_2, linewidth=1.0, zorder=1)
    for r in rows:
        ax.hlines(r["y"], r["low"], r["high"], color=r["color"], linewidth=1.6, zorder=2)
        ax.plot([r["estimate"]], [r["y"]], marker=r["marker"], markersize=7 if r["marker"] == "o" else 6.5, linestyle="none", markerfacecolor=r["color"],
                markeredgecolor=style.SURFACE, markeredgewidth=1.4, zorder=3)  # fmt: skip
        ax.text(-0.02, r["y"], r["row"], transform=ax.get_yaxis_transform(), ha="right", va="center", fontsize=8.5, color=style.INK)
        ax.text(1.02, r["y"], f'{r["estimate"]:.1f} ({r["low"]:.1f} to {r["high"]:.1f})', transform=ax.get_yaxis_transform(), ha="left", va="center", fontsize=8,
                color=style.INK_2)  # fmt: skip
        if r["bsra_v1"] is not None:
            ax.text(1.30, r["y"], f'{r["bsra_v1"]:.1f} → {r["bsra_v3m"]:.1f}', transform=ax.get_yaxis_transform(), ha="left", va="center", fontsize=8, color=style.INK_2)
    for hy, name in heads:
        ax.text(-0.02, hy, name, transform=ax.get_yaxis_transform(), ha="right", va="center", fontsize=8.5, fontweight="bold", color=style.INK)
    top = heads[0][0] + 0.9
    ax.text(1.02, top, "Difference (95%)", transform=ax.get_yaxis_transform(), ha="left", va="center", fontsize=8, fontweight="bold", color=style.INK)
    ax.text(1.30, top, "BSRA: v1 → v3m", transform=ax.get_yaxis_transform(), ha="left", va="center", fontsize=8, fontweight="bold", color=style.INK)
    ax.set_ylim(min(r["y"] for r in rows) - 0.7, top + 0.5)
    ax.set_yticks([])
    ax.spines["left"].set_visible(False)
    ax.grid(True, axis="x")
    ax.grid(False, axis="y")
    ax.set_xlim(-20, 47)
    ax.set_xticks([-20, -10, 0, 10, 20, 30, 40])
    ax.set_xlabel("BSRA, format v3m minus the default format v1 (points)")
    ax.set_title("Writing each condition with its numbers, against the default format", pad=12, x=-0.62)
    lines = json.loads((ROOT / "results" / "confirm_heldout_summary_medgemma2-e4b-q4km.json").read_text())["reference_lines"]
    best_name, best = max(((k, 50 * (v[0] + v[1])) for k, v in lines.items()), key=lambda kv: kv[1])
    ax.text(
        -0.62, -0.15,
        "632 held-out decisions per row, greedy decoding under each format's grammar. Whiskers: 95% intervals by evidence cluster, as stored by the frozen\n"
        "analyses (Part I: H1; Part II: each model's summary); the diamond is the registered test X1, at its own level (97.5%). The line at zero is no difference;\n"
        f'an answer that needs no model scores the same in both formats. The best such answer, {best_name.replace("always ", "always “") + "”" if best_name.startswith("always") else best_name}, scores {best:.1f} BSRA.',
        transform=ax.transAxes, color=style.MUTED, fontsize=7.5, linespacing=1.5, va="top",
    )  # fmt: skip
    out = ROOT / "figures" / "out"
    out.mkdir(exist_ok=True)
    stem = out / "fig_forest_part2"
    style.save(fig, stem)
    table = pd.DataFrame(rows).drop(columns=["y", "color", "marker"])
    table.round(2).to_csv(f"{stem}.csv", index=False)
    print(table.round(1).drop(columns=["source"]).to_string(index=False))


if __name__ == "__main__":
    main()
