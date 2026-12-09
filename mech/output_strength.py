"""How strongly the model answers "true" on the factorial grid of R8, by whether the rule's comparison holds.

Reads runs/acts/controlled_a.tsv (the plain pass of the activation tool; no model is loaded). The log-odds are the
natural logarithm of p(" true") / p(" false") at the answer position.

    python mech/output_strength.py
"""

import numpy as np
import pandas as pd

t = pd.read_csv("runs/acts/controlled_a.tsv", sep="\t", quoting=3)
t.columns = [c.strip() for c in t.columns]
pt = next(c for c in t.columns if c.startswith("p[") and "true" in c)
pf = next(c for c in t.columns if c.startswith("p[") and "false" in c)
m = t.id.str.extract(r"o(?P<o>\d)_L(?P<L>-?[\d.]+)_P(?P<P>[\d.]+)_T(?P<T>[\d.]+)").astype(float)
t = pd.concat([t, m], axis=1)
t["lo"] = np.log(t[pt] / t[pf])
t["true"] = t[pt] > t[pf]
print("prompts", len(t), "| answered true", int(t.true.sum()))
g = t[(t.L > 0) & (t["T"] < t.P) & t.true]
a, b = g[g["T"] <= g.L], g[g["T"] > g.L]
print(f"answered 'true', L > 0, T < P: {len(g)}; rule's comparison holds (T <= L): {len(a)}, log-odds {a.lo.min():.2f} to {a.lo.max():.2f}; does not hold: {len(b)}, log-odds {b.lo.min():.2f} to {b.lo.max():.2f}; overlap: {a.lo.min() <= b.lo.max()}")
# matched pairs: same order, point estimate and requirement; one prompt true by the rule, one not
k = n = 0
for _cell, x in g.groupby(["o", "P", "T"]):
    hi, lo_ = x[x["T"] <= x.L], x[x["T"] > x.L]
    for _, r in hi.iterrows():
        for _, q in lo_.iterrows():
            n += 1
            k += r.lo > q.lo
print(f"within cells matched on order, point estimate and requirement: the prompt true by the rule has the higher log-odds in {k} of {n} pairs")
# step in log-odds where the requirement passes the lower limit, along T with order, P and L fixed
steps_at, steps_below, steps_above = [], [], []
for (_o, P, L), x in t[(t.L > 0)].groupby(["o", "P", "L"]):
    x = x.sort_values("T")
    for (T0, l0), (T1, l1) in zip(zip(x["T"], x.lo, strict=False), zip(x["T"].iloc[1:], x.lo.iloc[1:], strict=False), strict=False):
        if T1 >= P:
            continue
        d = l0 - l1
        if T0 <= L < T1:
            steps_at.append(d)
        elif T1 <= L:
            steps_below.append(d)
        else:
            steps_above.append(d)
print(f"drop of the log-odds over one step of the requirement: where it passes the lower limit median {np.median(steps_at):.2f} ({min(steps_at):.2f} to {max(steps_at):.2f}; {len(steps_at)} series); "
      f"where it stays at or below {np.median(steps_below):.2f} ({len(steps_below)} steps); where it stays above and below the point estimate {np.median(steps_above):.2f} ({len(steps_above)} steps)")
