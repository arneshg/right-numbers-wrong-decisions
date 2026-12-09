"""Causal tests on the residual stream at the position where the first comparison is answered (controlled grid).

All interventions touch one position (the last token of the teacher-forced prefix) after one layer, through
tools/actx2. They use the activations recorded by the plain pass over the factorial grid
(mech/prepare_controlled.py, then tools/actx).

    prepare   write, under runs/acts/, the prompt files and vector files for three experiments
    analyse   read the tables the tool wrote and print the results

Experiments (recipients are prompts on which the model wrongly answers "true": lower limit L above zero and the
requirement T between L and the point estimate P):

  gate    replace the recipient's residual after layer l by that of the SAME prompt with the lower limit mirrored
          below zero (L -> -L; the model answers "false" there). From which layer on does the answer follow the
          donor? Control: the donor is the same prompt with a different rule order of the same answer ("true").
  point   the same with a donor whose point estimate lies below the requirement (same L, T; the model answers
          "false" there).
  steer   add a direction after one layer: the difference of mean residuals between the prompts answered "true"
          for the right reason (T at or below L) and the recipients' own kind (T between L and P), estimated on
          lower limits other than the recipient's, scaled by -alpha. If the model's answer does not read that
          direction, pushing along it leaves the answer where it was. Control: random directions of equal norm.

Nothing here is confirmatory, and prior work found that such interventions rarely repair a model's errors; a null
result is reported as one.

    python mech/patch_controlled.py prepare
    bash scripts/governed.sh tools/actx2 --model M.gguf --prompts runs/acts/patch_gate.prompts --out runs/acts/patch_gate \
         --tokens " true| false" --mode replace --layers <list> --vec runs/acts/patch_gate.vec.f32 --vec-per-prompt
    python mech/patch_controlled.py analyse
"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
ACTS = ROOT / "runs" / "acts"
STEM = ACTS / "controlled_a"
LAYERS = list(range(0, 42, 3)) + [41]  # every third layer and the last
STEER_LAYERS = (12, 18, 24, 30, 36)
ALPHAS = (1.0, 2.0, 4.0)
N_RANDOM = 3
SEED = 20261209


def load():
    idx = pd.read_csv(f"{STEM}.index.csv")
    tsv = pd.read_csv(f"{STEM}.tsv", sep="\t", quoting=3)
    tsv.columns = [c.strip() for c in tsv.columns]
    pt = next(c for c in tsv.columns if c.startswith("p[") and "true" in c)
    pf = next(c for c in tsv.columns if c.startswith("p[") and "false" in c)
    assert list(tsv.id) == list(idx.id)
    idx["p_true"] = tsv[pt] / (tsv[pt] + tsv[pf])
    n, n_layer, d = map(int, Path(f"{STEM}.shape").read_text().split())
    acts = np.memmap(f"{STEM}.f32", dtype=np.float32, mode="r", shape=(n, n_layer, d))
    texts = {}
    with open(f"{STEM}.prompts", "rb") as fh:
        while head := fh.readline():
            _, pid, nb = head.decode().split()
            texts[pid] = fh.read(int(nb))
            fh.read(1)
    return idx, acts, texts


def write_prompts(path: Path, ids: list[str], texts: dict) -> None:
    with open(path, "wb") as fh:
        for pid in ids:
            fh.write(f"### {pid} {len(texts[pid])}\n".encode() + texts[pid] + b"\n")


def key(r) -> tuple:
    return (int(r.order_index), float(r.lower), float(r.point), float(r.required))


def prepare() -> None:
    idx, acts, texts = load()
    row = {key(r): i for i, r in enumerate(idx.itertuples())}
    rec = idx[(idx.lower > 0) & (idx.required > idx.lower) & (idx.required < idx.point) & (idx.p_true > 0.5)]
    print(f"recipients (wrong 'true'): {len(rec)} of {int(((idx.lower > 0) & (idx.required > idx.lower) & (idx.required < idx.point)).sum())} such prompts")

    def donors(kind: str):
        pairs = []
        for r in rec.itertuples():
            o, low, p, t = key(r)
            if kind == "gate":
                d = row.get((o, -low, p, t))
            elif kind == "point":
                lower_points = sorted(q for q in idx.point.unique() if q < t)
                d = row.get((o, low, lower_points[-1], t)) if lower_points else None
            else:  # control: another rule order, same numbers (also answered "true")
                d = row.get(((o + 1) % 3, low, p, t))
            if d is not None and (kind == "control") == bool(idx.p_true.iloc[d] > 0.5):
                pairs.append((r.Index, d))
        return pairs

    for kind in ("gate", "point", "control"):
        pairs = donors(kind)
        ids = [idx.id.iloc[i] for i, _ in pairs]
        write_prompts(ACTS / f"patch_{kind}.prompts", ids, texts)
        vec = np.stack([np.stack([acts[d, layer] for _, d in pairs]) for layer in LAYERS]).astype(np.float32)  # layers x prompts x d
        vec.tofile(ACTS / f"patch_{kind}.vec.f32")
        pd.DataFrame({"id": ids, "donor": [idx.id.iloc[d] for _, d in pairs], "p_true_recipient": [idx.p_true.iloc[i] for i, _ in pairs],
                      "p_true_donor": [idx.p_true.iloc[d] for _, d in pairs]}).to_csv(ACTS / f"patch_{kind}.pairs.csv", index=False)  # fmt: skip
        print(f"  {kind}: {len(pairs)} pairs; layers {','.join(map(str, LAYERS))}")

    # steering: right "true" (T <= L) minus wrong "true" (L < T < P), both among prompts the model answers "true"
    yes = idx.p_true > 0.5
    right = yes & (idx.required <= idx.lower)
    wrong = yes & (idx.lower > 0) & (idx.required > idx.lower) & (idx.required < idx.point)
    ids = list(rec.id)
    write_prompts(ACTS / "steer.prompts", ids, texts)
    rng = np.random.default_rng(SEED)
    plan = []
    for layer in STEER_LAYERS:
        blocks = []
        for r in rec.itertuples():  # leave the recipient's own lower limit out of the estimate
            other = idx.lower != r.lower
            v = np.asarray(acts[(right & other).to_numpy(), layer]).mean(0) - np.asarray(acts[(wrong & other).to_numpy(), layer]).mean(0)
            blocks.append(v)
        v = np.stack(blocks).astype(np.float32)
        v.tofile(ACTS / f"steer_L{layer}_declared.vec.f32")
        norms = np.linalg.norm(v, axis=1, keepdims=True)
        for k in range(N_RANDOM):
            g = rng.normal(size=v.shape).astype(np.float32)
            (g / np.linalg.norm(g, axis=1, keepdims=True) * norms).astype(np.float32).tofile(ACTS / f"steer_L{layer}_random{k}.vec.f32")
        plan.append((layer, float(norms.mean()), float(np.linalg.norm(np.asarray(acts[rec.index.to_numpy(), layer]), axis=1).mean())))
    print("steering: layer, mean norm of the direction, mean norm of the residual:", [(a, round(b, 1), round(c, 1)) for a, b, c in plan])
    print("\ncommands (one model process at a time; run through scripts/governed.sh):")
    m = "<model.gguf>"
    for kind in ("gate", "point", "control"):
        print(f"  tools/actx2 --model {m} --prompts runs/acts/patch_{kind}.prompts --out runs/acts/patch_{kind} --tokens \" true| false\" "
              f"--mode replace --layers {','.join(map(str, LAYERS))} --vec runs/acts/patch_{kind}.vec.f32 --vec-per-prompt")  # fmt: skip
    for layer in STEER_LAYERS:
        for name in ["declared"] + [f"random{k}" for k in range(N_RANDOM)]:
            for alpha in ALPHAS:
                print(f"  tools/actx2 --model {m} --prompts runs/acts/steer.prompts --out runs/acts/steer_L{layer}_{name}_a{alpha:g} --tokens \" true| false\" "
                      f"--mode add --layer {layer} --alpha {-alpha:g} --vec runs/acts/steer_L{layer}_{name}.vec.f32 --vec-per-prompt --no-acts")  # fmt: skip


def read_table(path: Path) -> pd.DataFrame:
    t = pd.read_csv(path, sep="\t", quoting=3)
    t.columns = [c.strip() for c in t.columns]
    pt = next(c for c in t.columns if c.startswith("p[") and "true" in c)
    pf = next(c for c in t.columns if c.startswith("p[") and "false" in c)
    t["p_true"] = t[pt] / (t[pt] + t[pf])
    return t


def analyse() -> None:
    out = {}
    for kind in ("gate", "point", "control", "control_third"):  # control_third: every third pair of the control set
        path = ACTS / f"patch_{kind}.tsv"
        if not path.exists():
            continue
        t = read_table(path)
        pairs = pd.read_csv(ACTS / f"patch_{kind}.pairs.csv")
        if len(t) != len(pairs) * t.layer.nunique() or set(t.id) != set(pairs.id):
            print(f"\npatch `{kind}`: the table has {len(t)} rows for {len(pairs)} pairs and {t.layer.nunique()} layers: incomplete, not analysed")
            continue
        # The count of answers across one half mixes when the answer moves with how far it has to move (a weakly
        # "false" donor is reached later). The share of the log-odds distance from the recipient's own answer to the
        # donor's that the patch covers does not: 0 = nothing changed, 1 = the patched answer equals the donor's own.
        lo = lambda q: np.log(q / (1 - q))  # noqa: E731
        t = t.merge(pairs[["id", "p_true_recipient", "p_true_donor"]], on="id", how="left")
        gap = lo(t.p_true_recipient) - lo(t.p_true_donor)
        t["share"] = np.where(gap.abs() > 1.0, (lo(t.p_true_recipient) - lo(t.p_true)) / gap, np.nan)  # undefined where donor and recipient agree
        by = t.groupby("layer").agg(n=("p_true", "size"), still_true=("p_true", lambda x: int((x > 0.5).sum())), says_true=("p_true", lambda x: float((x > 0.5).mean())),
                                    mean_p=("p_true", "mean"), mean_share_of_logodds_distance=("share", "mean"), pairs_with_a_share=("share", "count"))  # fmt: skip
        print(f"\npatch `{kind}`: {len(pairs)} recipients ('true' before: {int((pairs.p_true_recipient > 0.5).sum())} of {len(pairs)}; donors 'true': "
              f"{int((pairs.p_true_donor > 0.5).sum())} of {len(pairs)}; mean probability of 'true', recipients {pairs.p_true_recipient.mean():.4f}, donors "
              f"{pairs.p_true_donor.mean():.4f}). After replacing the residual after each layer: recipients still 'true', and the mean share of the log-odds "
              "distance to the donor's own answer that the patch covers (pairs whose donor differs by more than one unit):")  # fmt: skip
        print(by.assign(percent_still_true=(100 * by.says_true).round(1))[["still_true", "n", "percent_still_true", "mean_p", "mean_share_of_logodds_distance", "pairs_with_a_share"]].round(4).to_string())
        out[kind] = by
    rows = []
    for path in sorted(ACTS.glob("steer_L*_a*.tsv")):
        _, layer, name, alpha = path.stem.split("_")
        t = read_table(path)
        rows.append({"layer": int(layer[1:]), "direction": "declared" if name == "declared" else "random", "alpha": float(alpha[1:]),
                     "says_true": float((t.p_true > 0.5).mean()), "mean_p": float(t.p_true.mean()), "n": len(t)})  # fmt: skip
    if rows:
        s = pd.DataFrame(rows).groupby(["layer", "alpha", "direction"]).agg(says_true=("says_true", "mean"), runs=("n", "size")).reset_index()
        print("\nsteering: share of recipients still answering 'true' (all answered 'true' before); random = mean over random directions of equal norm")
        print((100 * s.pivot_table(index=["layer", "alpha"], columns="direction", values="says_true")).round(1).to_string())
    if out or rows:
        (ROOT / "results").mkdir(exist_ok=True)
        with open(ROOT / "results" / "mech_patch_controlled.txt", "w") as fh:
            for kind, by in out.items():
                fh.write(f"patch {kind}\n{by.round(4).to_string()}\n\n")
            if rows:
                fh.write(pd.DataFrame(rows).round(4).to_string(index=False) + "\n")


if __name__ == "__main__":
    {"prepare": prepare, "analyse": analyse}[sys.argv[1] if len(sys.argv) > 1 else "analyse"]()
