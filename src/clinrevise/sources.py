"""Loading the source evidence: the IMPACT-HTA study-level dataset.

Salcher-Konrad M, Nguyen M, Naci H. "Dataset: effect estimates obtained from randomised and non-randomised
studies". Zenodo, 2024. doi:10.5281/zenodo.12795970. Licence CC BY 4.0.

Each row is one study in one clinical topic, with a standardised log odds ratio and its standard error. In the
dataset's convention an odds ratio below 1 favours the experimental intervention (verified empirically in
docs/DATA.md and against the source publication).
"""

from __future__ import annotations

import hashlib
from pathlib import Path

import pandas as pd

__all__ = ["SOURCE_DIR", "SOURCE_MD5", "load_studies", "source_md5"]

SOURCE_DIR = Path(__file__).resolve().parents[2] / "sources" / "impact_hta"
SOURCE_XLSX = SOURCE_DIR / "IMPACT-HTA_NRS_vs_RCT_database.xlsx"
SOURCE_MD5 = "ce638295d243aa4eda6b2776e235ea69"  # as published on the Zenodo record

_RENAME = {
    "Topic ID": "topic_id",
    "Source meta-analysis ID": "source_ma_id",
    "Source meta-analysis": "source_ma",
    "Topic description": "topic",
    "Therapeutic area (ATC code first level)": "atc_area",
    "Topic narrowness categorical": "narrowness",
    "Cochrane review": "cochrane",
    "Top journal": "top_journal",
    "Time period": "time_period",
    "Comparator Type": "comparator_type",
    "Outcome Type": "outcome_type",
    "Number of NRS in topic": "n_nrs_topic",
    "Number of RCTs in topic": "n_rct_topic",
    "Median risk of bias NRS": "median_rob_nrs",
    "Median risk of bias RCT": "median_rob_rct",
    "Study name": "study",
    "Year": "year",
    "Study type": "study_type",  # 0 = randomised trial, 1 = non-randomised study
    "NRS type": "nrs_type",
    "NRS analytical method": "nrs_method",
    "NRS data source": "nrs_source",
    "Risk of bias": "rob",  # 1 low, 2 moderate, 3 high, missing = not available
    "logOR standardised": "log_or",
    "selogOR": "se",
}


def source_md5() -> str:
    """MD5 of the workbook as stored in the repository."""
    return hashlib.md5(SOURCE_XLSX.read_bytes()).hexdigest()  # noqa: S324 - integrity check against Zenodo


def load_studies() -> pd.DataFrame:
    """Study-level rows with tidy column names. ``row`` is the 0-based row order of the source sheet."""
    df = pd.read_csv(SOURCE_DIR / "study_level_data.csv")
    df.columns = [c.strip() for c in df.columns]
    missing = set(_RENAME) - set(df.columns)
    if missing:
        raise ValueError(f"source columns missing: {sorted(missing)}")
    df = df.rename(columns=_RENAME)[list(_RENAME.values())]
    df.insert(0, "row", range(len(df)))
    df["design"] = df["study_type"].map({0: "RCT", 1: "NRS"})
    df["var"] = df["se"] ** 2
    for col in ("topic", "study", "source_ma"):
        df[col] = df[col].astype(str).str.strip()
    return df
