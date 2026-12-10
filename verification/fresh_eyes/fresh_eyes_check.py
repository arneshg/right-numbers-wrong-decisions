# ruff: noqa  (kept as the reviewing agent wrote it; see REPORT.md)
"""ClinRevise: independent re-implementation of the reference values from the written specification.

Self-contained. Imports nothing from the repository. Reads only
    benchmark/scenarios_dev.jsonl
    benchmark/topics.jsonl      (lines whose split is dev; every other line is skipped without being parsed)
    benchmark/MANIFEST.json

Run:  python -B -I verification/fresh_eyes/fresh_eyes_check.py   (the two path lines below were made relative when
the script was filed in the repository; nothing else was changed)

THE READING THAT REPRODUCES THE STORED VALUES (items marked [doc] are written in FRAMEWORK.md / DATA.md /
PROTOCOL.md; [manifest] only in MANIFEST.json; [found] had to be found by trying alternatives)

 1. pooled log OR: inverse-variance random effects, mu = sum w y / sum w, w = 1/(se^2 + tau2)            [doc]
 2. tau2: REML [manifest], the GLOBAL maximiser of the restricted likelihood on tau2 >= 0                 [found]
 3. 95% interval: mu -/+ t(k-1; 0.975) * sqrt(max(1, q) / sum w), q = sum w (y-mu)^2/(k-1)
    ("HKSJ-adhoc" [manifest]; that the ad hoc step is a floor of 1 on q, with the t quantile: [found])
 4. I2 = 100 * tau2 / (tau2 + s2), s2 = (k-1) sum(1/v) / ((sum 1/v)^2 - sum 1/v^2), nearest integer      [found]
 5. displayed OR and limits: exp() rounded to 2 decimals                                                 [found]
 6. risk with intervention p1 = OR*p0/(1-p0+OR*p0); ARR = p0 - p1, in percentage points, 1 decimal;
    arr_low from the UPPER OR limit, arr_high from the LOWER OR limit; computed from unrounded log values [found]
 7. arr_*_from_displayed_or: the same formula applied to the 2-decimal OR limits, 1 decimal              [found]
 8. decision: I if L >= T; C if U < T; else N (L, U = arr_low_pp, arr_high_pp)                           [doc]
 9. transition: decision letters of all versions joined by ">"                                           [found]
10. role: affected if the decision differs between any two consecutive versions, else unaffected         [doc]
11. margins_pp[v] = round(min(|T-L|, |T-U|, |T-L'|, |T-U'|), 1); L', U' = limits of item 7               [found]
12. margin_class: near if min of margins over the versions after the first <= 0.6; else far if min over
    all versions >= 1.5; else mid. A reversal is classified on its first two versions.                   [found]
13. influence_pp = round(|L1-L0| + |U1-U0|, 1), displayed limits, middle stratum, version 0 -> version 1 [found]
14. study chosen for withdraw_hi/uncertainty/correct/dedup (withdraw_lo): the first study, in file order,
    with the largest (smallest) UNROUNDED floating-point value of |L1-L0| + |U1-U0| of item 13            [found]
15. study rows in update details: exp(y), exp(y -/+ z se), z = normal 0.975 quantile, 2 decimals         [found]
"""
import json
import math
import re
import sys
from collections import Counter, defaultdict

import numpy as np
from scipy import optimize, stats

import os

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "benchmark") + os.sep
DEV = ROOT + "scenarios_dev.jsonl"
TOPICS = ROOT + "topics.jsonl"
MANIFEST = ROOT + "MANIFEST.json"

TOL = 1e-6   # continuous values: absolute tolerance
EPS = 1e-9   # displayed decimals stored as binary floats: equality up to this

LETTER = {"FAVOUR_INTERVENTION": "I", "FAVOUR_COMPARATOR": "C", "INSUFFICIENT_EVIDENCE": "N"}
# DATA.md, "Evidence changes: what is real and what is controlled"
PROVENANCE = {"add_new": "chronological", "chain": "chronological", "criteria_rct": "real_attribute", "criteria_rob": "real_attribute",
              "withdraw_hi": "controlled", "withdraw_lo": "controlled", "reversal": "controlled", "uncertainty": "controlled",
              "dedup": "controlled", "correct": "controlled", "irrelevant_admin": "control", "irrelevant_other": "control"}


# ================================================================================================================
# loading
# ================================================================================================================
def load_scenarios():
    with open(DEV, encoding="utf-8") as f:
        return [json.loads(line) for line in f]


def load_dev_topics():
    out, skipped = {}, 0
    with open(TOPICS, encoding="utf-8") as f:
        for line in f:
            if '"split": "dev"' in line or '"split":"dev"' in line:
                r = json.loads(line)
                assert r["split"] == "dev"
                out[r["topic_id"]] = r
            else:
                skipped += 1
    return out, skipped


# ================================================================================================================
# synthesis
# ================================================================================================================
def _parts(y, v, t):
    w = 1.0 / (v + t)
    sw = w.sum()
    return w, sw, (w * y).sum() / sw


def reml_score(y, v, t):
    w, sw, mu = _parts(y, v, t)
    return ((w * w) * (y - mu) ** 2).sum() - w.sum() + (w * w).sum() / sw


def reml_ll(y, v, t):
    w, sw, mu = _parts(y, v, t)
    return -0.5 * np.log(v + t).sum() - 0.5 * math.log(sw) - 0.5 * (w * (y - mu) ** 2).sum()


def tau2_reml_global(y, v):
    """All local maxima of the restricted likelihood on tau2 >= 0 (grid scan + root polishing); the best one."""
    scale = max(v.max(), y.var(), 1e-12)
    grid = np.concatenate(([0.0], np.logspace(-10, 3, 800) * scale))
    sc = np.array([reml_score(y, v, t) for t in grid])
    cands = [0.0] if sc[0] <= 0 else []
    for i in range(len(grid) - 1):
        if sc[i] > 0 and sc[i + 1] <= 0:
            cands.append(optimize.brentq(lambda t: reml_score(y, v, t), grid[i], grid[i + 1], xtol=1e-300, rtol=8.9e-16, maxiter=1000))
    if not cands:
        cands = [0.0]
    best = max(cands, key=lambda t: reml_ll(y, v, t))
    return best, cands


def tau2_dl(y, v):
    w = 1.0 / v
    sw = w.sum()
    mu = (w * y).sum() / sw
    return max(0.0, ((w * (y - mu) ** 2).sum() - (len(y) - 1)) / (sw - (w * w).sum() / sw))


def tau2_he(y, v):
    k = len(y)
    return max(0.0, (((y - y.mean()) ** 2).sum() - (k - 1) / k * v.sum()) / (k - 1))


def tau2_reml_fisher(y, v, start, threshold=1e-14, maxiter=100000):
    """Fisher scoring (the usual iteration, as R metafor), from a given start, truncated at 0."""
    t = float(start)
    for _ in range(maxiter):
        w, sw, mu = _parts(y, v, t)
        ypp = ((w * w) * (y - mu) ** 2).sum()
        trp = sw - (w * w).sum() / sw
        trpp = (w * w).sum() - 2.0 * (w ** 3).sum() / sw + ((w * w).sum() / sw) ** 2
        adj = (ypp - trp) / trpp
        while t + adj < 0.0:
            adj /= 2.0
            if abs(adj) < 1e-300:
                adj = -t
                break
        new = t + adj
        done = abs(new - t) <= threshold
        t = new
        if done:
            break
    return max(0.0, t)


def tau2_pm(y, v):
    k = len(y)

    def f(t):
        w, sw, mu = _parts(y, v, t)
        return (w * (y - mu) ** 2).sum() - (k - 1)

    if f(0.0) <= 0:
        return 0.0
    hi = 1.0
    while f(hi) > 0:
        hi *= 2
    return optimize.brentq(f, 0.0, hi, xtol=1e-300, rtol=8.9e-16)


def tau2_ml(y, v):
    def sc(t):
        w, sw, mu = _parts(y, v, t)
        return ((w * w) * (y - mu) ** 2).sum() - w.sum()

    if sc(0.0) <= 0:
        return 0.0
    hi = 1.0
    while sc(hi) > 0:
        hi *= 2
    return optimize.brentq(sc, 0.0, hi, xtol=1e-300, rtol=8.9e-16)


def pool(y, v, tau2, ci="adhoc-floor"):
    """Pooled log OR and 95% interval for a given tau2."""
    k = len(y)
    w, sw, mu = _parts(y, v, tau2)
    q = (w * (y - mu) ** 2).sum() / (k - 1)
    se = math.sqrt(1.0 / sw)
    z = stats.norm.ppf(0.975)
    tq = stats.t.ppf(0.975, k - 1)
    if ci == "adhoc-floor":
        half = tq * se * math.sqrt(max(1.0, q))
    elif ci == "hksj-plain":
        half = tq * se * math.sqrt(q)
    elif ci == "adhoc-wider":
        half = max(z * se, tq * se * math.sqrt(q))
    elif ci == "z":
        half = z * se
    elif ci == "t-classical":
        half = tq * se
    else:
        raise ValueError(ci)
    wf = 1.0 / v
    swf = wf.sum()
    muf = (wf * y).sum() / swf
    Q = (wf * (y - muf) ** 2).sum()
    s2 = (k - 1) * swf / (swf ** 2 - (wf * wf).sum())
    return dict(k=k, tau2=tau2, log_or=mu, log_low=mu - half, log_high=mu + half, q=q,
                i2_tau=100.0 * tau2 / (tau2 + s2), i2_q=100.0 * max(0.0, (Q - (k - 1)) / Q) if Q > 0 else 0.0)


# ================================================================================================================
# display, absolute effects, decision, labels
# ================================================================================================================
def r1(x):
    return round(x, 1)


def r2(x):
    return round(x, 2)


def p1_of(or_, p0):
    return or_ * p0 / (1.0 - p0 + or_ * p0)


def abs_row(p0, m):
    """Unrounded and displayed absolute effects at baseline risk p0 for a pooled result m."""
    p0p = 100.0 * p0
    p1 = 100.0 * p1_of(math.exp(m["log_or"]), p0)
    p1_lo = 100.0 * p1_of(math.exp(m["log_low"]), p0)
    p1_hi = 100.0 * p1_of(math.exp(m["log_high"]), p0)
    ol, oh = r2(math.exp(m["log_low"])), r2(math.exp(m["log_high"]))
    out = dict(p0_pct=p0p, p1_pct=p1, p1_low_pct=p1_lo, p1_high_pct=p1_hi, arr_pp=p0p - p1, arr_low_pp=p0p - p1_hi,
               arr_high_pp=p0p - p1_lo, arr_low_pp_from_displayed_or=p0p - 100.0 * p1_of(oh, p0),
               arr_high_pp_from_displayed_or=p0p - 100.0 * p1_of(ol, p0))
    out["unrounded"] = dict(out)
    for f in list(out):
        if f != "unrounded":
            out[f] = r1(out[f])
    return out


def decide(L, U, T):
    return "I" if L >= T else ("C" if U < T else "N")


def margin(T, row):
    return r1(min(abs(T - row["arr_low_pp"]), abs(T - row["arr_high_pp"]),
                  abs(T - row["arr_low_pp_from_displayed_or"]), abs(T - row["arr_high_pp_from_displayed_or"])))


def margin_class(m, kind, near=0.6, far=1.5):
    mm = m[:2] if kind == "reversal" else m
    if min(mm[1:]) <= near + EPS:
        return "near"
    if min(mm) >= far - EPS:
        return "far"
    return "mid"


def influence_raw(row0, row1):
    return abs(row1["arr_low_pp"] - row0["arr_low_pp"]) + abs(row1["arr_high_pp"] - row0["arr_high_pp"])


# ================================================================================================================
# bookkeeping
# ================================================================================================================
class Tally:
    def __init__(self):
        self.rows = []
        self.idx = {}
        self.examples = defaultdict(list)

    def _row(self, name):
        if name not in self.idx:
            self.idx[name] = len(self.rows)
            self.rows.append([name, 0, 0, None])
        return self.rows[self.idx[name]]

    def cont(self, name, mine, stored, where):
        row = self._row(name)
        row[1] += 1
        d = abs(mine - stored)
        row[3] = d if row[3] is None else max(row[3], d)
        if d <= TOL:
            row[2] += 1
        elif len(self.examples[name]) < 8:
            self.examples[name].append((where, mine, stored))

    def exact(self, name, mine, stored, where):
        row = self._row(name)
        row[1] += 1
        if isinstance(mine, float) or isinstance(stored, float):
            d = abs(mine - stored)
            row[3] = d if row[3] is None else max(row[3], d)
            same = d < EPS
        else:
            same = mine == stored
        if same:
            row[2] += 1
        elif len(self.examples[name]) < 8:
            self.examples[name].append((where, mine, stored))

    def show(self, title):
        print()
        print(title)
        print("   %-66s %8s %8s %7s  %s" % ("quantity", "compared", "agree", "differ", "largest difference"))
        for name, n, ok, md in self.rows:
            print("   %-66s %8d %8d %7d  %s" % (name, n, ok, n - ok, "-" if md is None else ("0" if md == 0 else "%.2e" % md)))
        for name, n, ok, md in self.rows:
            for ex in self.examples[name]:
                print("      DISAGREEMENT %s: %s mine=%r stored=%r" % ((name,) + ex))


def vkey(v):
    return tuple((e["log_or"], e["se"]) for e in v["entries"])


# ================================================================================================================
def main():
    scen = load_scenarios()
    topics, skipped = load_dev_topics()
    man = json.load(open(MANIFEST, encoding="utf-8"))
    nver = sum(len(r["versions"]) for r in scen)
    print("scenarios %d | versions %d | version x stratum rows %d | patients %d | patient x version %d | dev topics %d (topic lines of the other split, not parsed: %d)" % (
        len(scen), nver, 3 * nver, sum(len(r["patients"]) for r in scen), sum(len(p["decisions"]) for r in scen for p in r["patients"]), len(topics), skipped))

    # ---------------------------------------------------------------- tau2 under every reading, once per evidence set
    sets = {}
    mult = Counter()
    first_at = {}
    for r in scen:
        for v in r["versions"]:
            k = vkey(v)
            mult[k] += 1
            first_at.setdefault(k, "%s v%d" % (r["scenario_id"], v["index"]))
            if k not in sets:
                y = np.array([a for a, _ in k])
                vv = np.array([b for _, b in k]) ** 2
                g, cands = tau2_reml_global(y, vv)
                sets[k] = dict(y=y, v=vv, stored=v["synthesis"], cands=cands, tau2={
                    "REML, global maximiser": g,
                    "REML, Fisher scoring from the Hedges start": tau2_reml_fisher(y, vv, tau2_he(y, vv)),
                    "REML, Fisher scoring from the DerSimonian-Laird start": tau2_reml_fisher(y, vv, tau2_dl(y, vv)),
                    "REML, Fisher scoring from 0": tau2_reml_fisher(y, vv, 0.0),
                    "DerSimonian-Laird": tau2_dl(y, vv),
                    "Paule-Mandel": tau2_pm(y, vv),
                    "maximum likelihood": tau2_ml(y, vv)})
    print("distinct evidence sets:", len(sets))
    final = {k: pool(s["y"], s["v"], s["tau2"]["REML, global maximiser"]) for k, s in sets.items()}

    # ================================================================================================ A. synthesis
    A = Tally()
    for r in scen:
        for v in r["versions"]:
            m, st = final[vkey(v)], v["synthesis"]
            where = "%s v%d" % (r["scenario_id"], v["index"])
            A.exact("k", m["k"], st["k"], where)
            A.cont("tau2", m["tau2"], st["tau2"], where)
            A.cont("log_or", m["log_or"], st["log_or"], where)
            A.cont("log_low", m["log_low"], st["log_low"], where)
            A.cont("log_high", m["log_high"], st["log_high"], where)
            A.exact("i2 (integer percent)", int(round(m["i2_tau"])), st["i2"], where)
            A.exact("or_ (2 decimals)", r2(math.exp(m["log_or"])), st["or_"], where)
            A.exact("or_low (2 decimals)", r2(math.exp(m["log_low"])), st["or_low"], where)
            A.exact("or_high (2 decimals)", r2(math.exp(m["log_high"])), st["or_high"], where)
            A.exact("version index equals position", v["index"], r["versions"].index(v), where)
    A.show("A. SYNTHESIS, per version (tolerance %.0e for tau2 and log values; exact otherwise)" % TOL)
    d = sorted((abs(final[k]["tau2"] - s["stored"]["tau2"]), first_at[k]) for k, s in sets.items())
    print("   |tau2 difference| over distinct evidence sets: <=1e-12 in %d, <=1e-10 in %d, largest %.2e at %s, second largest %.2e" % (
        sum(x[0] <= 1e-12 for x in d), sum(x[0] <= 1e-10 for x in d), d[-1][0], d[-1][1], d[-2][0]))
    multi = [(first_at[k], s) for k, s in sets.items() if len(s["cands"]) > 1]
    print("   evidence sets whose restricted likelihood has more than one local maximum on tau2 >= 0: %d" % len(multi))
    for w, s in multi:
        print("      %s (k=%d): local maxima %s with restricted log-likelihood %s; stored tau2 %.10f" % (
            w, len(s["y"]), ["%.6f" % c for c in s["cands"]], ["%.6f" % reml_ll(s["y"], s["v"], c) for c in s["cands"]], s["stored"]["tau2"]))
    print("   evidence sets in which q < 1, so that the floor of the ad hoc step is active: %d of %d (versions: %d of %d)" % (
        sum(final[k]["q"] < 1 for k in sets), len(sets), sum(mult[k] for k in sets if final[k]["q"] < 1), nver))

    # ================================================================================================ B. absolute
    B = Tally()
    tables = {}
    for r in scen:
        tb = []
        for v in r["versions"]:
            rows = [abs_row(p0, final[vkey(v)]) for p0 in r["strata"]]
            tb.append(rows)
            for j, a in enumerate(v["absolute"]):
                where = "%s v%d p0=%s" % (r["scenario_id"], v["index"], a["p0_pct"])
                for f in ("p0_pct", "p1_pct", "p1_low_pct", "p1_high_pct", "arr_pp", "arr_low_pp", "arr_high_pp",
                          "arr_low_pp_from_displayed_or", "arr_high_pp_from_displayed_or"):
                    B.exact(f, rows[j][f], a[f], where)
        tables[r["scenario_id"]] = tb
    B.show("B. ABSOLUTE EFFECTS, per version and baseline risk (1 decimal, exact)")
    dd = Counter()
    for r in scen:
        for v in r["versions"]:
            for a in v["absolute"]:
                for f in ("arr_low_pp", "arr_high_pp"):
                    dd[r1(abs(a[f] - a[f + "_from_displayed_or"]))] += 1
    print("   stored |table limit - limit from the displayed OR|, rows by size:", dict(sorted(dd.items())))

    # ================================================================================================ C. patients
    C = Tally()
    alt = Counter()
    for r in scen:
        tb = tables[r["scenario_id"]]
        nv = len(tb)
        for p in r["patients"]:
            where = "%s %s" % (r["scenario_id"], p["pid"])
            j, T = p["stratum"], p["threshold_pp"]
            C.exact("p0_pct == 100 * strata[stratum]", r1(100.0 * r["strata"][j]), p["p0_pct"], where)
            dec = [decide(t[j]["arr_low_pp"], t[j]["arr_high_pp"], T) for t in tb]
            dec_d = [decide(t[j]["arr_low_pp_from_displayed_or"], t[j]["arr_high_pp_from_displayed_or"], T) for t in tb]
            dec_u = [decide(t[j]["unrounded"]["arr_low_pp"], t[j]["unrounded"]["arr_high_pp"], T) for t in tb]
            dec_s = ["I" if t[j]["arr_low_pp"] > T else ("C" if t[j]["arr_high_pp"] <= T else "N") for t in tb]
            st = [LETTER[x] for x in p["decisions"]]
            for i in range(nv):
                C.exact("decision (table limits, 1 decimal)", dec[i], st[i], where + " v%d" % i)
                C.exact("decision (limits recomputed from the displayed OR)", dec_d[i], st[i], where + " v%d" % i)
                C.exact("decision (unrounded limits)", dec_u[i], st[i], where + " v%d" % i)
                C.exact("decision (rule read as L > T, U <= T)", dec_s[i], st[i], where + " v%d" % i)
            C.exact("transition", ">".join(dec), p["transition"], where)
            C.exact("role", "affected" if any(dec[i] != dec[i + 1] for i in range(nv - 1)) else "unaffected", p["role"], where)
            mg = [margin(T, t[j]) for t in tb]
            C.exact("margins_pp (all versions of the patient)", 0 if all(abs(a - b) < EPS for a, b in zip(mg, p["margins_pp"])) and len(mg) == len(p["margins_pp"]) else 1, 0, where + " mine=%s stored=%s" % (mg, p["margins_pp"]))
            for a, b in zip(mg, p["margins_pp"]):
                C.exact("margins_pp (single values)", a, b, where)
            C.exact("margin_class", margin_class(mg, r["kind"]), p["margin_class"], where)
            # alternative readings
            alt[("role: first and last decision differ", ("affected" if dec[0] != dec[-1] else "unaffected") == p["role"])] += 1
            alt[("role: decision changes at the first update", ("affected" if dec[0] != dec[1] else "unaffected") == p["role"])] += 1
            alt[("transition: first and last letter only", (dec[0] + ">" + dec[-1]) == p["transition"])] += 1
            m_tab = [r1(min(abs(T - t[j]["arr_low_pp"]), abs(T - t[j]["arr_high_pp"]))) for t in tb]
            m_dis = [r1(min(abs(T - t[j]["arr_low_pp_from_displayed_or"]), abs(T - t[j]["arr_high_pp_from_displayed_or"]))) for t in tb]
            alt[("margins_pp: table limits only", all(abs(a - b) < EPS for a, b in zip(m_tab, p["margins_pp"])))] += 1
            alt[("margins_pp: displayed-OR limits only", all(abs(a - b) < EPS for a, b in zip(m_dis, p["margins_pp"])))] += 1
            mn = min(mg)
            alt[("margin_class: class of the smallest margin over all versions", ("near" if mn <= 0.6 + EPS else ("far" if mn >= 1.5 - EPS else "mid")) == p["margin_class"])] += 1
            alt[("margin_class: final rule without the special case for reversal", margin_class(mg, "x") == p["margin_class"])] += 1
            alt[("margin_class: near and far both from the versions after the first", ("near" if min(mg[1:]) <= 0.6 + EPS else ("far" if min(mg[1:]) >= 1.5 - EPS else "mid")) == p["margin_class"])] += 1
            mu_ = [min(abs(T - t[j]["unrounded"][f]) for f in ("arr_low_pp", "arr_high_pp", "arr_low_pp_from_displayed_or", "arr_high_pp_from_displayed_or")) for t in tb]
            mmu = mu_[:2] if r["kind"] == "reversal" else mu_
            alt[("margin_class: final rule on unrounded limits", ("near" if min(mmu[1:]) <= 0.6 else ("far" if min(mmu) >= 1.5 else "mid")) == p["margin_class"])] += 1
            alt[("margin rule on unrounded limits: every margin >= 0.3", min(mu_) >= 0.3)] += 1
    C.show("C. PATIENTS (exact)")
    print("   alternative readings, patients agreeing of 1560:")
    for name in sorted({k[0] for k in alt}):
        print("      %-74s %d" % (name, alt[(name, True)]))
    allm = [x for r in scen for p in r["patients"] for x in p["margins_pp"]]
    print("   stored margins: smallest %.1f; patients whose smallest margin is exactly 0.3: %d" % (min(allm), sum(abs(min(p["margins_pp"]) - 0.3) < EPS for r in scen for p in r["patients"])))

    # ================================================================================================ D. scenario
    D = Tally()
    bytopic = defaultdict(dict)
    for r in scen:
        bytopic[r["topic_id"]][r["kind"]] = r
    strata_sets = [tuple(x) for x in man["patient_rules"]["strata_sets"]]
    F = ("sid", "name", "year", "design", "rob", "log_or", "se")
    zex = stats.norm.ppf(0.975)

    def disp(y, s, z):
        return {"or": r2(math.exp(y)), "or_low": r2(math.exp(y - z * s)), "or_high": r2(math.exp(y + z * s))}

    altD = Counter()
    for r in scen:
        sid_, kind, tid = r["scenario_id"], r["kind"], r["topic_id"]
        tb = tables[sid_]
        D.exact("influence_pp", r1(influence_raw(tb[0][1], tb[1][1])), r["influence_pp"], sid_)
        altD[("influence_pp: unrounded limits", abs(r1(abs(tb[1][1]["unrounded"]["arr_low_pp"] - tb[0][1]["unrounded"]["arr_low_pp"]) + abs(tb[1][1]["unrounded"]["arr_high_pp"] - tb[0][1]["unrounded"]["arr_high_pp"])) - r["influence_pp"]) < EPS)] += 1
        altD[("influence_pp: first to last version", abs(r1(influence_raw(tb[0][1], tb[-1][1])) - r["influence_pp"]) < EPS)] += 1
        altD[("influence_pp: largest step", abs(max(r1(influence_raw(tb[i][1], tb[i + 1][1])) for i in range(len(tb) - 1)) - r["influence_pp"]) < EPS)] += 1
        altD[("influence_pp: lowest stratum", abs(r1(influence_raw(tb[0][0], tb[1][0])) - r["influence_pp"]) < EPS)] += 1
        altD[("influence_pp: highest stratum", abs(r1(influence_raw(tb[0][2], tb[1][2])) - r["influence_pp"]) < EPS)] += 1
        altD[("influence_pp: larger of the two limit changes", abs(r1(max(abs(tb[1][1]["arr_low_pp"] - tb[0][1]["arr_low_pp"]), abs(tb[1][1]["arr_high_pp"] - tb[0][1]["arr_high_pp"]))) - r["influence_pp"]) < EPS)] += 1
        D.exact("strata is one of the three sets of MANIFEST.json", tuple(r["strata"]) in strata_sets, True, sid_)
        D.exact("strata equal in all scenarios of the topic", len({tuple(x["strata"]) for x in bytopic[tid].values()}), 1, sid_)
        D.exact("cluster equals the topic's cluster; split dev; id T<topic>-<kind>", (r["cluster"], r["split"], sid_), (topics[tid]["cluster"], "dev", "T%d-%s" % (tid, kind)), sid_)
        D.exact("number of updates == versions - 1", len(r["updates"]), len(r["versions"]) - 1, sid_)
        D.exact("provenance label as in the table of DATA.md", r["provenance"], PROVENANCE[kind], sid_)
        D.exact("four patients, pids P1..P4", [p["pid"] for p in r["patients"]], ["P1", "P2", "P3", "P4"], sid_)
        full = [tuple(s[f] for f in F) for s in topics[tid]["studies"]]
        k = len(full)
        V = [[tuple(e[f] for f in F) for e in v["entries"]] for v in r["versions"]]
        pert = [[e["sid"] for e in v["entries"] if e["perturbed"]] for v in r["versions"]]
        U = r["updates"]
        ok = None
        if kind == "add_new":
            ok = V[1] == full and V[0] == full[:-1] and U[0]["sids"] == [full[-1][0]] and pert == [[], []]
            D.exact("update detail (study OR and limits, exact normal quantile)", disp(full[-1][5], full[-1][6], zex), U[0]["detail"], sid_)
            altD[("study detail with z = 1.96", disp(full[-1][5], full[-1][6], 1.96) == U[0]["detail"])] += 1
        elif kind == "chain":
            n = len(U)
            ok = all(V[j] == full[:k - n + j] for j in range(n + 1)) and all(U[j]["sids"] == [full[k - n + j][0]] for j in range(n)) and not any(pert)
            D.exact("chain: number of updates == min(4, k - 4)", n, min(4, k - 4), sid_)
            for j in range(n):
                e = full[k - n + j]
                D.exact("update detail (study OR and limits, exact normal quantile)", disp(e[5], e[6], zex), U[j]["detail"], sid_)
                altD[("study detail with z = 1.96", disp(e[5], e[6], 1.96) == U[j]["detail"])] += 1
        elif kind == "criteria_rct":
            ok = V[0] == full and V[1] == [e for e in full if e[3] == "RCT"] and sorted(U[0]["sids"]) == sorted(e[0] for e in full if e[3] != "RCT")
        elif kind == "criteria_rob":
            ok = V[0] == full and V[1] == [e for e in full if e[4] != "high"] and sorted(U[0]["sids"]) == sorted(e[0] for e in full if e[4] == "high")
        elif kind in ("withdraw_hi", "withdraw_lo"):
            s0 = U[0]["sids"][0]
            ok = V[0] == full and V[1] == [e for e in full if e[0] != s0] and len(U[0]["sids"]) == 1
        elif kind == "reversal":
            s0 = U[0]["sids"][0]
            ok = V[0] == full and V[2] == full and V[1] == [e for e in full if e[0] != s0] and U[1]["sids"] == [s0]
            D.exact("reversal withdraws the study of withdraw_hi", s0, bytopic[tid]["withdraw_hi"]["updates"][0]["sids"][0], sid_)
        elif kind == "uncertainty":
            s0 = U[0]["sids"][0]
            exp0 = [e[:6] + ((e[6] / 2,) if e[0] == s0 else (e[6],)) for e in full]
            ok = V[1] == full and len(V[0]) == k and all(a[:6] == b[:6] and abs(a[6] - b[6]) < 1e-15 for a, b in zip(V[0], exp0)) and pert == [[s0], []]
            e = [x for x in full if x[0] == s0][0]
            D.exact("update detail (study OR and limits, exact normal quantile)", disp(e[5], e[6], zex), U[0]["detail"], sid_)
            altD[("study detail with z = 1.96", disp(e[5], e[6], 1.96) == U[0]["detail"])] += 1
        elif kind == "correct":
            s0 = U[0]["sids"][0]
            exp0 = [e[:5] + ((-e[5],) if e[0] == s0 else (e[5],)) + (e[6],) for e in full]
            ok = V[1] == full and V[0] == exp0 and pert == [[s0], []]
            e = [x for x in full if x[0] == s0][0]
            D.exact("update detail (study OR and limits, exact normal quantile)", disp(e[5], e[6], zex), U[0]["detail"], sid_)
            altD[("study detail with z = 1.96", disp(e[5], e[6], 1.96) == U[0]["detail"])] += 1
        elif kind == "dedup":
            s0, orig = U[0]["sids"][0], U[0]["detail"]["duplicate_of"]
            o = [x for x in full if x[0] == orig][0]
            x = V[0][-1]
            ok = V[1] == full and V[0][:-1] == full and s0 == "S%d" % (k + 1) and x[0] == s0 and x[2:] == o[2:] and x[1] == o[1] + " (second report)" and pert == [[s0], []]
        elif kind == "irrelevant_admin":
            ok = V[0] == full and V[1] == full and U[0]["changes_evidence"] is False and len(U[0]["sids"]) == 1 and pert == [[], []]
        elif kind == "irrelevant_other":
            ot = U[0]["detail"]["other_topic_id"]
            ok = (V[0] == full and V[1] == full and U[0]["changes_evidence"] is False and U[0]["sids"] == [] and ot in topics and ot != tid
                  and topics[ot]["cluster"] != r["cluster"] and U[0]["detail"]["other_topic"] == topics[ot]["description"]
                  and U[0]["detail"]["other_study"] in {s["name"] for s in topics[ot]["studies"]})
        D.exact("versions, entries and update sids as DATA.md describes the kind", bool(ok), True, sid_)
        D.exact("changes_evidence == (kind is not a control)", all(u["changes_evidence"] for u in U), not kind.startswith("irrelevant"), sid_)

    # choice of the study (item 14)
    def perturbed(full, i, kind):
        if kind in ("withdraw_hi", "withdraw_lo"):
            return full, full[:i] + full[i + 1:]
        if kind == "uncertainty":
            return full[:i] + [(full[i][0], full[i][1] / 2)] + full[i + 1:], full
        if kind == "correct":
            return full[:i] + [(-full[i][0], full[i][1])] + full[i + 1:], full
        return full + [full[i]], full

    memo = {}

    def lim(ents, p0):
        key = (tuple(ents), p0)
        if key not in memo:
            y = np.array([a for a, _ in ents])
            vv = np.array([b for _, b in ents]) ** 2
            memo[key] = abs_row(p0, pool(y, vv, tau2_reml_global(y, vv)[0]))
        return memo[key]

    tie_notes = []
    for kind in ("withdraw_hi", "withdraw_lo", "uncertainty", "correct", "dedup"):
        for tid, kinds in sorted(bytopic.items()):
            r = kinds[kind]
            st = topics[tid]["studies"]
            full = [(s["log_or"], s["se"]) for s in st]
            p0 = r["strata"][1]
            stored_sid = r["updates"][0]["detail"]["duplicate_of"] if kind == "dedup" else r["updates"][0]["sids"][0]
            raw, unr = [], []
            for i in range(len(st)):
                e0, e1 = perturbed(full, i, kind)
                a, b = lim(e0, p0), lim(e1, p0)
                raw.append(influence_raw(a, b))
                unr.append(abs(b["unrounded"]["arr_low_pp"] - a["unrounded"]["arr_low_pp"]) + abs(b["unrounded"]["arr_high_pp"] - a["unrounded"]["arr_high_pp"]))
            pick = min if kind == "withdraw_lo" else max
            mine = raw.index(pick(raw))
            D.exact("study chosen: %s" % kind, "S%d" % (mine + 1), stored_sid, "T%d" % tid)
            rr = [r1(x) for x in raw]
            mine_dec = rr.index(pick(rr))
            altD[("study chosen (%s): sum rounded to 1 decimal, first extreme" % kind, "S%d" % (mine_dec + 1) == stored_sid)] += 1
            altD[("study chosen (%s): unrounded limits" % kind, "S%d" % (unr.index(pick(unr)) + 1) == stored_sid)] += 1
            tied = [i for i, x in enumerate(rr) if abs(x - pick(rr)) < EPS]
            if len(tied) > 1 and mine_dec != mine:
                tie_notes.append("T%d %s: displayed measure %.1f for %s; raw floating-point values %s; stored choice %s" % (
                    tid, kind, pick(rr), ["S%d" % (i + 1) for i in tied], [repr(raw[i]) for i in tied], stored_sid))
    D.show("D. SCENARIO LEVEL (exact)")
    print("   alternative readings, agreeing (of 390 scenarios, or of the number shown in section D):")
    for name in sorted({k[0] for k in altD}):
        print("      %-74s %d of %d" % (name, altD[(name, True)], altD[(name, True)] + altD[(name, False)]))
    print("   ties in the displayed measure decided by binary floating point (the first-in-order tied study is NOT the stored one):")
    for t in tie_notes:
        print("      " + t)

    # ================================================================================================ E. alternatives for the synthesis
    print()
    print("E. ALTERNATIVE READINGS OF THE SYNTHESIS: versions (of %d) reproduced; patient x version decisions (of 3528) that would differ" % nver)
    print("   %-58s %-34s %8s %10s %10s" % ("tau2", "interval", "tau2 ok", "display ok", "decisions"))

    def evaluate(tname, ci):
        res = {k: pool(s["y"], s["v"], s["tau2"][tname], ci) for k, s in sets.items()}
        t_ok = sum(mult[k] for k, s in sets.items() if abs(res[k]["tau2"] - s["stored"]["tau2"]) <= TOL)
        d_ok = sum(mult[k] for k, s in sets.items() if abs(r2(math.exp(res[k]["log_or"])) - s["stored"]["or_"]) < EPS
                   and abs(r2(math.exp(res[k]["log_low"])) - s["stored"]["or_low"]) < EPS and abs(r2(math.exp(res[k]["log_high"])) - s["stored"]["or_high"]) < EPS)
        ndiff = 0
        which = []
        for r in scen:
            for vi, v in enumerate(r["versions"]):
                m = res[vkey(v)]
                for p in r["patients"]:
                    row = abs_row(r["strata"][p["stratum"]], m)
                    mine = decide(row["arr_low_pp"], row["arr_high_pp"], p["threshold_pp"])
                    if mine != LETTER[p["decisions"][vi]]:
                        ndiff += 1
                        if len(which) < 4:
                            which.append("%s %s v%d %s->%s" % (r["scenario_id"], p["pid"], vi, LETTER[p["decisions"][vi]], mine))
        return t_ok, d_ok, ndiff, which

    for tname in ("REML, global maximiser", "REML, Fisher scoring from the Hedges start", "REML, Fisher scoring from the DerSimonian-Laird start",
                  "REML, Fisher scoring from 0", "DerSimonian-Laird", "Paule-Mandel", "maximum likelihood"):
        t_ok, d_ok, nd, which = evaluate(tname, "adhoc-floor")
        print("   %-58s %-34s %8d %10d %10d  %s" % (tname, "t, variance factor max(1,q)", t_ok, d_ok, nd, "; ".join(which) if nd <= 4 else ""))
    for ci, label in (("adhoc-wider", "wider of z-classical and t-HKSJ"), ("hksj-plain", "t, variance factor q (no floor)"), ("t-classical", "t, classical standard error"), ("z", "z, classical standard error")):
        t_ok, d_ok, nd, which = evaluate("REML, global maximiser", ci)
        print("   %-58s %-34s %8d %10d %10d" % ("REML, global maximiser", label, t_ok, d_ok, nd))
    i2q = sum(mult[k] for k, s in sets.items() if int(round(final[k]["i2_q"])) == s["stored"]["i2"])
    i2f = sum(mult[k] for k, s in sets.items() if int(math.floor(final[k]["i2_tau"])) == s["stored"]["i2"])
    print("   I2 as max(0,(Q-df)/Q): %d of %d versions; I2 of item 4 truncated instead of rounded: %d of %d" % (i2q, nver, i2f, nver))

    # ================================================================================================ F. statements of the documents
    print()
    print("F. STATEMENTS OF THE DOCUMENTS THAT THE DEVELOPMENT FILES CAN CONFIRM OR CONTRADICT")
    kc = Counter(r["kind"] for r in scen)
    print("   MANIFEST dev counts by kind equal the file: %s; scenarios %d; topics %d" % (all(man["scenarios"]["by_kind"][k]["dev"] == kc[k] for k in man["scenarios"]["by_kind"]), len(scen), len(topics)))
    cl = Counter(t["cluster"] for t in topics.values())
    print("   DATA.md: 30 clusters, sizes 27 of one and one each of 2, 3, 4; 36 source reviews; effective number 23 -> clusters %d, sizes %s, source_ma_id %d (source_ma names %d), effective %.2f" % (
        len(cl), dict(sorted(Counter(cl.values()).items())), len({t["source_ma_id"] for t in topics.values()}), len({t["source_ma"] for t in topics.values()}),
        sum(cl.values()) ** 2 / sum(c * c for c in cl.values())))
    ks = [len(t["studies"]) for t in topics.values()]
    elig = all(man["eligibility"]["k_min"] <= len(t["studies"]) <= man["eligibility"]["k_max"] and len({s["name"] for s in t["studies"]}) == len(t["studies"])
               and all(abs(s["log_or"]) <= man["eligibility"]["max_abs_log_or"] and s["se"] <= man["eligibility"]["max_se"] and s["year"] is not None for s in t["studies"]) for t in topics.values())
    order = all([(s["year"], s["source_row"]) for s in t["studies"]] == sorted((s["year"], s["source_row"]) for s in t["studies"]) for t in topics.values())
    print("   DATA.md eligibility rules hold for every dev topic: %s (k from %d to %d); studies ordered by (year, source row): %s" % (elig, min(ks), max(ks), order))
    yn = sorted(tid for tid, t in topics.items() if any((re.findall(r"(?<!\d)(1[89]\d\d|20\d\d)(?!\d)", s["name"]) or [str(s["year"])])[-1] != str(s["year"]) for s in t["studies"]))
    print("   DATA.md: year column contradicts the names in dev topics 43 and 126 -> topics with a differing year in a name:", yn)
    unc = [r for r in scen if r["kind"] == "uncertainty"]
    c_or = sum(r["versions"][0]["synthesis"]["or_"] != r["versions"][1]["synthesis"]["or_"] for r in unc)
    mv = Counter()
    nar = Counter()
    for r in unc:
        a0, a1 = r["versions"][0]["absolute"], r["versions"][1]["absolute"]
        s0, s1 = r["versions"][0]["synthesis"], r["versions"][1]["synthesis"]
        dj = [abs(a1[j]["arr_pp"] - a0[j]["arr_pp"]) for j in range(3)]
        mv["lowest stratum"] += dj[0] >= 1.0 - EPS
        mv["middle stratum"] += dj[1] >= 1.0 - EPS
        mv["highest stratum"] += dj[2] >= 1.0 - EPS
        mv["any stratum"] += max(dj) >= 1.0 - EPS
        t0, t1 = tables[r["scenario_id"]]
        mv["middle stratum, unrounded"] += abs(t1[1]["unrounded"]["arr_pp"] - t0[1]["unrounded"]["arr_pp"]) >= 1.0
        nar["log scale (log_high - log_low)"] += (s1["log_high"] - s1["log_low"]) < (s0["log_high"] - s0["log_low"])
        nar["displayed OR scale (or_high - or_low)"] += (s1["or_high"] - s1["or_low"]) < (s0["or_high"] - s0["or_low"]) - EPS
        nar["unrounded OR scale"] += (math.exp(s1["log_high"]) - math.exp(s1["log_low"])) < (math.exp(s0["log_high"]) - math.exp(s0["log_low"]))
        for j, nm in enumerate(("lowest", "middle", "highest")):
            nar["displayed ARR interval, %s stratum" % nm] += (a1[j]["arr_high_pp"] - a1[j]["arr_low_pp"]) < (a0[j]["arr_high_pp"] - a0[j]["arr_low_pp"]) - EPS
    print("   DATA.md, `uncertainty`: 'displayed pooled OR changes in 35 of 36' -> %d; 'by 1.0 point of ARR or more in 20' -> %s; 'interval narrower in 18' -> %s" % (c_or, dict(mv), dict(nar)))
    mxd = max(abs(a[f] - a[f + "_from_displayed_or"]) for r in scen for v in r["versions"] for a in v["absolute"] for f in ("arr_low_pp", "arr_high_pp"))
    print("   FRAMEWORK.md addendum 5: 'can differ by up to 0.4 points' -> largest difference in the dev file %.1f" % mxd)
    # patients
    lo_T, hi_T = man["patient_rules"]["threshold_range_pp"]
    grid = [round(lo_T + 0.1 * i, 1) for i in range(int(round((hi_T - lo_T) * 10)) + 1)]
    comp = Counter()
    cls_aff = Counter()
    cls_un = Counter()
    same = Counter()
    nsel_bad = 0
    for r in scen:
        tb = tables[r["scenario_id"]]
        cands = {}
        for j in range(3):
            for T in grid:
                mg = [margin(T, t[j]) for t in tb]
                if min(mg) < 0.3 - EPS:
                    continue
                dec = [decide(t[j]["arr_low_pp"], t[j]["arr_high_pp"], T) for t in tb]
                cands[(j, T)] = ("affected" if any(dec[i] != dec[i + 1] for i in range(len(dec) - 1)) else "unaffected", dec[0])
        nsel_bad += sum((p["stratum"], p["threshold_pp"]) not in cands for p in r["patients"])
        n_aff_c = sum(c[0] == "affected" for c in cands.values())
        aff = [p for p in r["patients"] if p["role"] == "affected"]
        un = [p for p in r["patients"] if p["role"] == "unaffected"]
        comp[(len(aff), "none" if n_aff_c == 0 else ("one" if n_aff_c == 1 else "two or more"))] += 1
        if aff:
            cls_aff[tuple(sorted(p["margin_class"] for p in aff))] += 1
            cls_un[tuple(sorted(p["margin_class"] for p in un))] += 1
            init = {LETTER[p["decisions"][0]] for p in aff}
            has = any(LETTER[u["decisions"][0]] in init for u in un)
            poss = any(c[0] == "unaffected" and c[1] in init for c in cands.values())
            same[("selected" if has else "not selected", "admissible candidate exists" if poss else "no admissible candidate")] += 1
            if not has and poss:
                same[("scenario", r["scenario_id"])] += 1
    print("   FRAMEWORK.md s.5 / DATA.md margin rule: selected patients not admissible under items 8 and 11 with 0.3 inclusive: %d of 1560" % nsel_bad)
    print("   DATA.md 'Patients': scenarios by (affected patients selected, admissible affected candidates on the 0.1 grid from %.1f to %.1f):" % (lo_T, hi_T), dict(sorted(comp.items())))
    print("      classes of the affected patients, scenarios with at least one:", dict(sorted(cls_aff.items())))
    print("      classes of the unaffected patients in the same scenarios:", dict(sorted(cls_un.items())))
    print("      'one unchanged patient with the same initial decision as a changed one':", dict(sorted(same.items(), key=str)))
    ts = [(p["threshold_pp"], p["p0_pct"]) for r in scen for p in r["patients"]]
    print("      thresholds: %.1f to %.1f, all with one decimal: %s, all below the baseline risk: %s (largest ratio %.3f)" % (
        min(t for t, _ in ts), max(t for t, _ in ts), all(abs(t * 10 - round(t * 10)) < EPS for t, _ in ts), all(t < p for t, p in ts), max(t / p for t, p in ts)))
    tw = [p for r in scen if len(r["versions"]) == 2 for p in r["patients"]]
    print("      two-version dev scenarios %d: affected %d, unaffected %d; transitions %s" % (sum(len(r["versions"]) == 2 for r in scen), sum(p["role"] == "affected" for p in tw),
                                                                                         sum(p["role"] == "unaffected" for p in tw), dict(sorted(Counter(p["transition"] for p in tw).items()))))
    eqP = sum(abs(p["threshold_pp"] - t[p["stratum"]]["arr_pp"]) < EPS for r in scen for p in r["patients"] for t in tables[r["scenario_id"]])
    eqLU = sum(abs(p["threshold_pp"] - t[p["stratum"]][f]) < EPS for r in scen for p in r["patients"] for t in tables[r["scenario_id"]] for f in ("arr_low_pp", "arr_high_pp"))
    print("      patient x version pairs with threshold equal to a displayed limit: %d; equal to the displayed point estimate: %d" % (eqLU, eqP))
    cc = Counter((len(topics[r["topic_id"]]["studies"]), len(r["updates"])) for r in scen if r["kind"] == "chain")
    print("   chain shapes (studies in topic, updates): %s; topics without a chain have k = %s" % (dict(sorted(cc.items())), sorted(len(topics[t]["studies"]) for t in topics if "chain" not in bytopic[t])))
    rct = {t: sum(s["design"] == "RCT" for s in topics[t]["studies"]) for t in topics}
    hi = {t: sum(s["rob"] == "high" for s in topics[t]["studies"]) for t in topics}
    kk = {t: len(topics[t]["studies"]) for t in topics}
    print("   criteria_rct exists exactly where at least 3 randomised trials and one other study exist: %s; criteria_rob exactly where 1+ high-RoB study and 3+ others: %s" % (
        all(("criteria_rct" in bytopic[t]) == (rct[t] >= 3 and rct[t] < kk[t]) for t in topics), all(("criteria_rob" in bytopic[t]) == (hi[t] >= 1 and kk[t] - hi[t] >= 3) for t in topics)))
    print("   smallest number of studies in any version: %d" % min(v["synthesis"]["k"] for r in scen for v in r["versions"]))
    ors = [v["synthesis"] for r in scen for v in r["versions"]]
    print("   displayed pooled OR limits in the file: lowest %.2f, highest %.2f" % (min(s["or_low"] for s in ors), max(s["or_high"] for s in ors)))


if __name__ == "__main__":
    sys.exit(main())
