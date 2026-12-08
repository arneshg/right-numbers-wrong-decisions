"""Eligible clinical topics, evidence clusters and the development / held-out split.

Eligibility is fixed here from properties of the source data alone (no model output is involved):

* between ``K_MIN`` and ``K_MAX`` studies in the topic (enough to remove one and still pool; short enough to show);
* no numerically degenerate study (|log OR| > ``MAX_ABS_LOG_OR`` or SE > ``MAX_SE``; these arise from empty cells);
* publication year known for every study (needed for the chronological addition).

Topics that share a source meta-analysis or any study name are joined into one EVIDENCE CLUSTER. The cluster is
the unit of statistical inference and of the split, so that no study and no review appears on both sides.
"""

from __future__ import annotations

import hashlib
from dataclasses import dataclass

import pandas as pd

from .sources import load_studies

__all__ = ["K_MAX", "K_MIN", "SPLIT_SEED", "Study", "Topic", "assign_splits", "eligible_topics", "evidence_clusters"]

K_MIN = 5
K_MAX = 15
MAX_ABS_LOG_OR = 5.0
MAX_SE = 3.0
SPLIT_SEED = "clinrevise-split-v1"
N_DEV_CLUSTERS = 30

ROB_LABEL = {1.0: "low", 2.0: "moderate", 3.0: "high"}
COMPARATOR_LABEL = {0: "an active comparator", 1: "placebo or no treatment"}
OUTCOME_LABEL = {1: "mortality", 2: "objective", 3: "subjective"}


@dataclass(frozen=True)
class Study:
    """One study of one topic. ``sid`` is stable within the topic (chronological order, then source order)."""

    sid: str
    name: str
    year: int
    design: str  # RCT | NRS
    rob: str  # low | moderate | high | not reported
    log_or: float
    se: float
    source_row: int

    @property
    def var(self) -> float:
        return self.se**2


@dataclass(frozen=True)
class Topic:
    topic_id: int
    description: str
    source_ma: str
    source_ma_id: int
    comparator: str
    outcome_type: str
    atc_area: int
    studies: tuple[Study, ...]
    cluster: str = ""
    split: str = ""

    @property
    def k(self) -> int:
        return len(self.studies)


def _topic_from_rows(tid: int, g: pd.DataFrame) -> Topic:
    g = g.sort_values(["year", "row"], kind="stable")
    studies = tuple(
        Study(
            sid=f"S{i + 1}", name=r.study, year=int(r.year), design=r.design,
            rob=ROB_LABEL.get(r.rob, "not reported"), log_or=float(r.log_or), se=float(r.se), source_row=int(r.row),
        )  # fmt: skip
        for i, r in enumerate(g.itertuples(index=False))
    )
    first = g.iloc[0]
    return Topic(
        topic_id=int(tid), description=str(first.topic), source_ma=str(first.source_ma),
        source_ma_id=int(first.source_ma_id), comparator=COMPARATOR_LABEL[int(first.comparator_type)],
        outcome_type=OUTCOME_LABEL[int(first.outcome_type)], atc_area=int(first.atc_area), studies=studies,
    )  # fmt: skip


def eligibility_table(studies: pd.DataFrame | None = None) -> pd.DataFrame:
    """One row per source topic with the reason for exclusion (empty string = eligible)."""
    d = load_studies() if studies is None else studies
    rows = []
    for tid, g in d.groupby("topic_id"):
        reason = ""
        if len(g) < K_MIN:
            reason = f"fewer than {K_MIN} studies"
        elif len(g) > K_MAX:
            reason = f"more than {K_MAX} studies"
        elif g["log_or"].abs().max() > MAX_ABS_LOG_OR or g["se"].max() > MAX_SE:
            reason = "degenerate study estimate"
        elif g["year"].isna().any():
            reason = "publication year missing"
        elif g["study"].duplicated().any():
            reason = "duplicate study name within topic"
        rows.append({"topic_id": int(tid), "k": len(g), "n_rct": int((g["design"] == "RCT").sum()), "excluded": reason})
    return pd.DataFrame(rows)


def evidence_clusters(studies: pd.DataFrame | None = None) -> dict[int, str]:
    """Map every source topic to its evidence cluster (connected components over shared reviews and study names).

    Clusters are computed over ALL source topics, eligible or not, so that an ineligible topic can still link two
    eligible ones. The cluster name is ``C`` plus the smallest topic id in the component.
    """
    d = load_studies() if studies is None else studies
    parent: dict[int, int] = {int(t): int(t) for t in d["topic_id"].unique()}

    def find(a: int) -> int:
        while parent[a] != a:
            parent[a] = parent[parent[a]]
            a = parent[a]
        return a

    def union(a: int, b: int) -> None:
        ra, rb = find(a), find(b)
        if ra != rb:
            parent[max(ra, rb)] = min(ra, rb)

    for key in ("source_ma_id", "study"):
        for _, tids in d.groupby(key)["topic_id"]:
            ids = [int(t) for t in tids.unique()]
            for other in ids[1:]:
                union(ids[0], other)
    return {t: f"C{find(t)}" for t in parent}


def assign_splits(clusters: list[str], n_dev: int = N_DEV_CLUSTERS, seed: str = SPLIT_SEED) -> dict[str, str]:
    """Deterministic split of clusters: the ``n_dev`` with the smallest keyed hash are development, the rest held out.
    """
    ranked = sorted(set(clusters), key=lambda c: hashlib.sha256(f"{seed}|{c}".encode()).hexdigest())
    return {c: ("dev" if i < n_dev else "heldout") for i, c in enumerate(ranked)}


def eligible_topics() -> list[Topic]:
    """All eligible topics with cluster and split assigned, ordered by topic id."""
    d = load_studies()
    table = eligibility_table(d)
    ok = set(table.loc[table["excluded"] == "", "topic_id"])
    cl = evidence_clusters(d)
    split = assign_splits([cl[t] for t in ok])
    out = []
    for tid, g in d.groupby("topic_id"):
        if int(tid) in ok:
            t = _topic_from_rows(int(tid), g)
            c = cl[int(tid)]
            out.append(Topic(**{**t.__dict__, "cluster": c, "split": split[c]}))
    return out
