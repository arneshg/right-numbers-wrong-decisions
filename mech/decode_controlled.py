"""What is linearly available in the residual stream at the position where the first comparison is answered?

Input: the activations recorded by tools/actx on the factorial grid of mech/prepare_controlled.py (one vector per
prompt and layer, at the last token of the teacher-forced prefix), with the probability of " true" at that position.

For every layer, linear read-outs trained on some lower limits and tested on a lower limit never seen in training:

    numbers        the lower limit L, the point estimate P and the requirement T (ridge regression, R squared)
    lower > 0      what R6 calls the gate
    T < P          the comparison the model's answer follows
    T <= L         the comparison the declared rule asks for
    model answer   whether the model says "true"

and, for the question the project started from (is the knowledge there while the action is wrong?), the read-out of
"T <= L" restricted to prompts where the model answers "true", i.e. telling apart the cases where "true" is right
from those where it is the significance reading.

Two cautions built into what is printed. (1) L and T are both in the prompt, so a linear read-out of "T <= L" can
succeed because the two numbers are available, not because the model has computed the comparison; the read-out is
therefore also scored at the cells next to the boundary of a lower limit it has not seen, where a read-out that
only tracks the size of T fails. (2) Every score is given beside the score of the same read-out trained on shuffled
labels.

Nothing here is confirmatory. No clinical topic is involved.

    python mech/decode_controlled.py [stem = runs/acts/controlled_a]
"""

from __future__ import annotations

import json
import sys
import warnings
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.decomposition import PCA
from sklearn.linear_model import LogisticRegression, Ridge
from sklearn.metrics import r2_score, roc_auc_score
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

ROOT = Path(__file__).resolve().parents[1]
STEM = sys.argv[1] if len(sys.argv) > 1 else "runs/acts/controlled_a"
N_COMP = 64
SEED = 20261209


def load():
    idx = pd.read_csv(ROOT / f"{STEM}.index.csv")
    tsv = pd.read_csv(ROOT / f"{STEM}.tsv", sep="\t", quoting=3)
    tsv.columns = [c.strip() for c in tsv.columns]
    pt = next(c for c in tsv.columns if c.startswith("p[") and "true" in c)
    pf = next(c for c in tsv.columns if c.startswith("p[") and "false" in c)
    assert list(tsv.id) == list(idx.id), "the table and the index are not in the same order"
    idx["p_true"] = tsv[pt] / (tsv[pt] + tsv[pf])
    idx["says_true"] = (idx.p_true > 0.5).astype(int)
    n, n_layer, d = map(int, (ROOT / f"{STEM}.shape").read_text().split())
    acts = np.memmap(ROOT / f"{STEM}.f32", dtype=np.float32, mode="r", shape=(n, n_layer, d))
    assert n == len(idx)
    return idx, acts


def clf():
    return make_pipeline(StandardScaler(), PCA(N_COMP, random_state=SEED), LogisticRegression(C=1.0, max_iter=2000))


def reg():
    return make_pipeline(StandardScaler(), PCA(N_COMP, random_state=SEED), Ridge(alpha=1.0))


def cv_binary(X: np.ndarray, y: np.ndarray, groups: np.ndarray, mask: np.ndarray | None = None) -> tuple[float, float, np.ndarray]:
    """Leave-one-group-out AUROC and accuracy; also the out-of-fold predictions (NaN where not predicted)."""
    pred = np.full(len(y), np.nan)
    use = np.ones(len(y), bool) if mask is None else mask
    aucs, accs = [], []
    for g in np.unique(groups[use]):
        tr, te = use & (groups != g), use & (groups == g)
        if len(np.unique(y[tr])) < 2:
            continue
        m = clf().fit(X[tr], y[tr])
        p = m.predict_proba(X[te])[:, 1]
        pred[te] = p
        accs.append(((p > 0.5) == y[te]).mean())
        if len(np.unique(y[te])) == 2:
            aucs.append(roc_auc_score(y[te], p))
    return (float(np.mean(aucs)) if aucs else float("nan")), (float(np.mean(accs)) if accs else float("nan")), pred


def cv_r2(X: np.ndarray, y: np.ndarray, groups: np.ndarray) -> float:
    pred = np.full(len(y), np.nan)
    for g in np.unique(groups):
        tr, te = groups != g, groups == g
        pred[te] = reg().fit(X[tr], y[tr]).predict(X[te])
    return float(r2_score(y, pred))


def main() -> None:
    warnings.filterwarnings("ignore", category=FutureWarning)
    idx, acts = load()
    n, n_layer, _ = acts.shape
    rng = np.random.default_rng(SEED)
    print(f"prompts {n}; layers {n_layer}; model says true at {int(idx.says_true.sum())}")
    print("behaviour on the grid: share answered 'true' by lower limit above zero (rows) and requirement below the point estimate (columns)")
    print((100 * idx.pivot_table(index="lower_above_zero", columns="below_point", values="says_true", aggfunc="mean")).round(1).to_string())
    print(f"answer equals 'L above zero and T below P' in {100 * (idx.says_true == idx.heuristic_true).mean():.1f}% of prompts; equals the declared rule in "
          f"{100 * (idx.says_true == idx.declared_true).mean():.1f}%")  # fmt: skip

    low, point, t = idx.lower.to_numpy(), idx.point.to_numpy(), idx.required.to_numpy()
    targets = {"lower_above_zero": (idx.lower_above_zero.to_numpy(), low), "below_point": (idx.below_point.to_numpy(), point),
               "declared_true": (idx.declared_true.to_numpy(), low), "says_true": (idx.says_true.to_numpy(), low)}  # fmt: skip
    print("read-outs: AUROC with one point estimate left out of training; accuracy with one lower limit left out")
    yes = idx.says_true.to_numpy() == 1
    near = np.abs(t - low) <= 1.5  # the two swept requirements either side of the lower limit
    rows = []
    for layer in range(n_layer):
        X = np.asarray(acts[:, layer, :], dtype=np.float64)
        row: dict = {"layer": layer}
        for name, (y, _groups) in targets.items():
            # discrimination with a point estimate left out of training; accuracy on a lower limit never seen
            row[f"auc_{name}"] = cv_binary(X, y, point)[0]
            row[f"acc_{name}"] = cv_binary(X, y, low)[1]
        shuffled = rng.permutation(targets["declared_true"][0])
        row["auc_shuffled"] = cv_binary(X, shuffled, low)[0]
        # the declared comparison among prompts answered "true": right "true" against significance reading
        auc, acc, pred = cv_binary(X, targets["declared_true"][0], low, mask=yes & (low > 0))
        row["auc_declared_given_true"], row["acc_declared_given_true"] = auc, acc
        m = yes & (low > 0) & near & ~np.isnan(pred)
        row["acc_declared_at_boundary"] = float(((pred[m] > 0.5) == targets["declared_true"][0][m]).mean()) if m.any() else float("nan")
        row["n_boundary"] = int(m.sum())
        for name, y, groups in (("L", low, point), ("P", point, low), ("T", t, low)):
            row[f"r2_{name}"] = cv_r2(X, y, groups)
        rows.append(row)
        if layer % 6 == 0 or layer == n_layer - 1:
            print(f"  layer {layer}: AUROC gate {row['auc_lower_above_zero']:.3f} (accuracy on an unseen lower limit {row['acc_lower_above_zero']:.2f})  T<P {row['auc_below_point']:.3f}  "
                  f"T<=L {row['auc_declared_true']:.3f}  answer {row['auc_says_true']:.3f}  T<=L among 'true' {row['auc_declared_given_true']:.3f} "
                  f"(boundary accuracy {row['acc_declared_at_boundary']:.2f})  shuffled {row['auc_shuffled']:.3f}  R2 L {row['r2_L']:.2f} P {row['r2_P']:.2f} T {row['r2_T']:.2f}", flush=True)  # fmt: skip
    res = pd.DataFrame(rows)
    out = ROOT / "results" / f"mech_decode_{Path(STEM).name}.csv"
    res.round(4).to_csv(out, index=False)
    best = {c: (int(res[c].idxmax()), float(res[c].max())) for c in res.columns if c.startswith(("auc_", "r2_", "acc_")) and res[c].notna().any()}
    (ROOT / "results" / f"mech_decode_{Path(STEM).name}.json").write_text(json.dumps({"n": n, "layers": n_layer, "best": best}, indent=1) + "\n")
    print(f"\nwritten {out}")
    print("best layer and score:", {k: (v[0], round(v[1], 3)) for k, v in best.items()})


if __name__ == "__main__":
    main()
