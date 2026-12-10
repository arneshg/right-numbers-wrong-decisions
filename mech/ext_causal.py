"""The three causal experiments that docs/EXTENSION_PROTOCOL.md (section 8) registers as exploratory.

All of them act on the residual stream at one position, the last token of the teacher-forced prefix that ends where
the first comparison ("lower limit at or above the requirement") is answered, after one layer, through
tools/actx.cpp, on the factorial grid of mech/prepare_controlled.py. They need the plain pass over that grid first.

    python mech/ext_causal.py prepare     # prompt files, vector files and runs/acts/ext_commands.sh
    bash runs/acts/ext_commands.sh        # one model process at a time (ACTX and MODEL are read from the environment)
    python mech/ext_causal.py analyse     # prints, and writes results/mech_ext_causal.txt

Recipients are prompts the model answers "true" although the rule says "false": a lower limit L above zero and a
requirement T between L and the point estimate P.

  cross    the donor is the SAME prompt with the lower limit moved to the next value of the grid at or above T, so
           that the rule's own comparison becomes true and nothing else changes; both prompts are answered "true",
           and the outcome is the share of the log-odds distance between them that a patch covers, after each layer
           from 18 to 30 (and after the last layer, where a patch must return the donor's own answer).
  within   the control of `cross`: the donor's lower limit moves to another value of the grid WITHOUT crossing T
           (the rule stays false, the answer stays "true").
  reverse  recipient and donor of the earlier patch sets exchanged: a prompt the model answers "false" correctly
           (the lower limit mirrored below zero, or a point estimate below the requirement) receives the state of
           the wrongly affirmed prompt. Does the wrong "true" travel with the state?
  steer    a direction is added after one layer: the mean state of prompts that are "true" by the rule minus the
           mean state of wrongly affirmed ones, taken within cells matched on the order of the rule's lines, the
           point estimate and the requirement, and estimated without the recipient's own cell. Doses in both
           directions; controls are random directions of the same norm.

Nothing here carries an error rate. A statement of cause is made only for an intervention together with its control
and only for this family of prompts; a null result is reported as one.
"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import patch_controlled as pc  # noqa: E402

ROOT, ACTS = pc.ROOT, pc.ACTS
CROSS_LAYERS = [*range(18, 31), 41]
REVERSE_LAYERS = pc.LAYERS
STEER_LAYERS = (18, 24, 30)
DOSES = (-4.0, -2.0, -1.0, -0.5, 0.5, 1.0, 2.0, 4.0)
N_RANDOM = 10
SEED = 20261211


def logodds(q):
    q = np.clip(np.asarray(q, dtype=float), 1e-9, 1 - 1e-9)
    return np.log(q / (1 - q))


def save_set(name: str, pairs: list[tuple[int, int]], layers: list[int], idx, acts, texts) -> None:
    """One patch set: the recipients' prompts, the donors' states after each layer, and the list of pairs."""
    ids = [idx.id.iloc[i] for i, _ in pairs]
    pc.write_prompts(ACTS / f"ext_{name}.prompts", ids, texts)
    np.stack([np.stack([acts[d, layer] for _, d in pairs]) for layer in layers]).astype(np.float32).tofile(ACTS / f"ext_{name}.vec.f32")
    pd.DataFrame({"id": ids, "donor": [idx.id.iloc[d] for _, d in pairs], "p_true_recipient": [idx.p_true.iloc[i] for i, _ in pairs],
                  "p_true_donor": [idx.p_true.iloc[d] for _, d in pairs]}).to_csv(ACTS / f"ext_{name}.pairs.csv", index=False)  # fmt: skip
    print(f"  {name}: {len(pairs)} pairs; layers {','.join(map(str, layers))}")


def prepare() -> None:
    idx, acts, texts = pc.load()
    row = {pc.key(r): i for i, r in enumerate(idx.itertuples())}
    lowers = sorted(float(x) for x in idx.lower.unique())
    yes = idx.p_true > 0.5
    wrong = yes & (idx.lower > 0) & (idx.required > idx.lower) & (idx.required < idx.point)
    rec = idx[wrong]
    print(f"wrongly affirmed prompts (recipients): {len(rec)}")

    cross, within, rev_gate, rev_point = [], [], [], []
    for r in rec.itertuples():
        o, low, p, t = pc.key(r)
        above = [x for x in lowers if x >= t]
        d = row.get((o, above[0], p, t)) if above else None
        if d is not None and yes.iloc[d]:
            cross.append((r.Index, d))
        others = sorted((x for x in lowers if 0 < x < t and x != low), key=lambda x: (abs(x - low), x))
        d = row.get((o, others[0], p, t)) if others else None
        if d is not None and yes.iloc[d]:
            within.append((r.Index, d))
        g = row.get((o, -low, p, t))
        if g is not None and not yes.iloc[g]:
            rev_gate.append((g, r.Index))  # the correctly "false" prompt receives the wrongly affirmed state
        below = sorted(float(q) for q in idx.point.unique() if q < t)
        q = row.get((o, low, below[-1], t)) if below else None
        if q is not None and not yes.iloc[q]:
            rev_point.append((q, r.Index))
    save_set("cross", cross, CROSS_LAYERS, idx, acts, texts)
    save_set("within", within, CROSS_LAYERS, idx, acts, texts)
    save_set("reverse_gate", rev_gate, REVERSE_LAYERS, idx, acts, texts)
    save_set("reverse_point", rev_point, REVERSE_LAYERS, idx, acts, texts)

    # steering: within cells matched on (order, point estimate, requirement), true by the rule minus wrongly affirmed
    right = yes & (idx.required <= idx.lower)
    cell = list(zip(idx.order_index.astype(int), idx.point.astype(float), idx.required.astype(float), strict=True))
    cells = sorted({c for c, a, b in zip(cell, right, wrong, strict=True) if a} & {c for c, a, b in zip(cell, right, wrong, strict=True) if b})
    cell_arr = np.array([cells.index(c) if c in cells else -1 for c in cell])
    steer_rec = [i for i in rec.index if cell_arr[i] >= 0]
    names = ["declared"] + [f"random{k}" for k in range(N_RANDOM)]
    rng = np.random.default_rng(SEED)
    rows = []
    ids, body = [], {}
    for i in steer_rec:
        for name in names:
            for dose in DOSES:
                pid = f"{idx.id.iloc[i]}@{name}@{dose:g}"
                ids.append(pid)
                body[pid] = texts[idx.id.iloc[i]]
                rows.append({"id": pid, "recipient": idx.id.iloc[i], "direction": name, "dose": dose, "p_true_recipient": idx.p_true.iloc[i]})
    pc.write_prompts(ACTS / "ext_steer.prompts", ids, body)
    pd.DataFrame(rows).to_csv(ACTS / "ext_steer.index.csv", index=False)
    norms = {}
    for layer in STEER_LAYERS:
        a = np.asarray(acts[:, layer], dtype=np.float64)
        diff = np.stack([a[(cell_arr == k) & right.to_numpy()].mean(0) - a[(cell_arr == k) & wrong.to_numpy()].mean(0) for k in range(len(cells))])
        total = diff.sum(0)
        blocks = []
        for i in steer_rec:  # the direction for a recipient leaves its own cell out
            v = (total - diff[cell_arr[i]]) / (len(cells) - 1)
            norm = np.linalg.norm(v)
            for name in names:
                if name == "declared":
                    u = v
                else:
                    g = rng.normal(size=v.shape)
                    u = g / np.linalg.norm(g) * norm
                blocks.extend(dose * u for dose in DOSES)
        np.stack(blocks).astype(np.float32).tofile(ACTS / f"ext_steer_L{layer}.vec.f32")
        norms[layer] = (float(np.mean([np.linalg.norm((total - diff[cell_arr[i]]) / (len(cells) - 1)) for i in steer_rec])), float(np.linalg.norm(a[steer_rec], axis=1).mean()))
    print(f"  steer: {len(steer_rec)} recipients in {len(cells)} matched cells; {len(names)} directions x {len(DOSES)} doses = {len(ids)} passes a layer; "
          f"layer: (norm of the direction, norm of the residual) {{{', '.join(f'{k}: ({a:.1f}, {b:.1f})' for k, (a, b) in norms.items())}}}")  # fmt: skip

    tok = '--tokens " true| false"'
    lines = ["#!/bin/bash", "# written by mech/ext_causal.py prepare; ACTX is the tool, MODEL the GGUF file", "set -euo pipefail", 'cd "$(dirname "$0")/../.."']
    for name, layers in (("cross", CROSS_LAYERS), ("within", CROSS_LAYERS), ("reverse_gate", REVERSE_LAYERS), ("reverse_point", REVERSE_LAYERS)):
        lines.append(f'"$ACTX" --model "$MODEL" --prompts runs/acts/ext_{name}.prompts --out runs/acts/ext_{name} {tok} --mode replace '
                     f"--layers {','.join(map(str, layers))} --vec runs/acts/ext_{name}.vec.f32 --vec-per-prompt --no-acts")  # fmt: skip
    for layer in STEER_LAYERS:
        lines.append(f'"$ACTX" --model "$MODEL" --prompts runs/acts/ext_steer.prompts --out runs/acts/ext_steer_L{layer} {tok} --mode add --layer {layer} '
                     f"--alpha 1 --vec runs/acts/ext_steer_L{layer}.vec.f32 --vec-per-prompt --no-acts")  # fmt: skip
    (ACTS / "ext_commands.sh").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"commands: {ACTS / 'ext_commands.sh'}")


def analyse() -> None:
    out = []

    def say(text: str = "") -> None:
        print(text)
        out.append(text)

    for name in ("cross", "within", "reverse_gate", "reverse_point"):
        path = ACTS / f"ext_{name}.tsv"
        if not path.exists():
            say(f"\n{name}: not run")
            continue
        t, pairs = pc.read_table(path), pd.read_csv(ACTS / f"ext_{name}.pairs.csv")
        if len(t) != len(pairs) * t.layer.nunique() or set(t.id) != set(pairs.id):
            say(f"\n{name}: the table has {len(t)} rows for {len(pairs)} pairs and {t.layer.nunique()} layers: incomplete, not analysed")
            continue
        t = t.merge(pairs[["id", "p_true_recipient", "p_true_donor"]], on="id", how="left")
        gap = logodds(t.p_true_recipient) - logodds(t.p_true_donor)
        t["share"] = np.where(np.abs(gap) > 1.0, (logodds(t.p_true_recipient) - logodds(t.p_true)) / gap, np.nan)
        t["lo"] = logodds(t.p_true)
        by = t.groupby("layer").agg(n=("p_true", "size"), says_true=("p_true", lambda x: int((x > 0.5).sum())), mean_log_odds=("lo", "mean"),
                                    mean_share_of_log_odds_distance=("share", "mean"), pairs_with_a_share=("share", "count"))  # fmt: skip
        say(f"\n{name}: {len(pairs)} pairs. Before any patch: recipients 'true' {int((pairs.p_true_recipient > 0.5).sum())}, mean log-odds "
            f"{logodds(pairs.p_true_recipient).mean():.2f}; donors 'true' {int((pairs.p_true_donor > 0.5).sum())}, mean log-odds {logodds(pairs.p_true_donor).mean():.2f}. "
            "After replacing the residual after each layer (share: of the log-odds distance from the recipient's answer to the donor's, pairs more than one unit apart):")  # fmt: skip
        say(by.round(3).to_string())
    index = ACTS / "ext_steer.index.csv"
    for layer in STEER_LAYERS:
        path = ACTS / f"ext_steer_L{layer}.tsv"
        if not path.exists() or not index.exists():
            say(f"\nsteer, layer {layer}: not run")
            continue
        t = pc.read_table(path).merge(pd.read_csv(index), on="id", how="inner")
        t["lo"], t["kind"] = logodds(t.p_true), np.where(t.direction == "declared", "declared", "random")
        base = logodds(t.drop_duplicates("recipient").p_true_recipient).mean()
        per = t.groupby(["dose", "kind", "direction"]).agg(lo=("lo", "mean"), true=("p_true", lambda x: float((x > 0.5).mean()))).reset_index()
        table = per.groupby(["dose", "kind"]).agg(mean_log_odds=("lo", "mean"), sd_over_directions=("lo", "std"), share_true=("true", "mean")).unstack("kind")
        say(f"\nsteer, layer {layer}: {t.recipient.nunique()} recipients, all 'true' before (mean log-odds {base:.2f}). dose times the direction is added; "
            "a positive dose points from wrongly affirmed prompts towards prompts that are true by the rule. random: mean over directions of equal norm, and the standard deviation of their means:")  # fmt: skip
        say(table.round(3).to_string())
    (ROOT / "results").mkdir(exist_ok=True)
    (ROOT / "results" / "mech_ext_causal.txt").write_text("\n".join(out) + "\n", encoding="utf-8")


if __name__ == "__main__":
    {"prepare": prepare, "analyse": analyse}[sys.argv[1] if len(sys.argv) > 1 else "analyse"]()
