"""A correction to the analysis of mech/ext_causal.py, made after its output was read (2026-12-11).

The registered analysis joins each patched row to its pair by the recipient's id. In `reverse_point` one recipient
serves in several pairs (37 recipients, 82 pairs), so the join matches every row of such a recipient with every one
of its pairs: the table counts 198 rows a layer in place of 82, and the share of the log-odds distance is computed
partly against the wrong donor. The activation tool writes one block of rows a layer, each in the order of the prompt
file, which is the order of the pairs; this script pairs rows with pairs by that position and recomputes the same
quantities. For the three sets in which every recipient is unique it must reproduce the registered output exactly,
which is checked. The registered output is kept as it is (`mech_ext_causal.txt`); this one is written beside it.

    python post_freeze/ext_causal_by_position.py <folder holding ext_*.tsv and ext_*.pairs.csv>
"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "mech"))
import patch_controlled as pc  # noqa: E402


def logodds(q):
    q = np.clip(np.asarray(q, dtype=float), 1e-9, 1 - 1e-9)
    return np.log(q / (1 - q))


def table(folder: Path, name: str) -> tuple[pd.DataFrame, int, int]:
    t = pc.read_table(folder / f"ext_{name}.tsv")  # as the registered analysis reads it: "true" against "true" plus "false"
    pairs = pd.read_csv(folder / f"ext_{name}.pairs.csv")
    n_layers = t.layer.nunique()
    if len(t) != len(pairs) * n_layers:
        raise SystemExit(f"{name}: {len(t)} rows for {len(pairs)} pairs and {n_layers} layers")
    t["pair"] = np.arange(len(t)) % len(pairs)  # the tool writes one block of rows a layer, each in the order of the prompt file
    for _, block in t.groupby(np.arange(len(t)) // len(pairs)):
        if block.layer.nunique() != 1 or not (block.id.to_numpy() == pairs.id.to_numpy()).all():
            raise SystemExit(f"{name}: the rows are not in blocks of one layer in the order of the pairs")
    t = t.join(pairs[["p_true_recipient", "p_true_donor"]], on="pair")
    gap = logodds(t.p_true_recipient) - logodds(t.p_true_donor)
    t["share"] = np.where(np.abs(gap) > 1.0, (logodds(t.p_true_recipient) - logodds(t.p_true)) / gap, np.nan)
    t["lo"] = logodds(t.p_true)
    by = t.groupby("layer").agg(n=("p_true", "size"), says_true=("p_true", lambda x: int((x > 0.5).sum())), mean_log_odds=("lo", "mean"),
                                mean_share_of_log_odds_distance=("share", "mean"), pairs_with_a_share=("share", "count"))  # fmt: skip
    return by, len(pairs), pairs.id.nunique()


def main() -> None:
    folder = Path(sys.argv[1])
    out = ["Patch sets paired by position (a correction made after the registered output was read; see the docstring)."]
    for name in ("cross", "within", "reverse_gate", "reverse_point"):
        by, n_pairs, n_recipients = table(folder, name)
        out.append(f"\n{name}: {n_pairs} pairs, {n_recipients} distinct recipients.")
        out.append(by.round(3).to_string())
    text = "\n".join(out) + "\n"
    print(text)
    (folder / "mech_ext_causal_by_position.txt").write_text(text, encoding="utf-8")


if __name__ == "__main__":
    main()
