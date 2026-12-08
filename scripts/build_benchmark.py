"""Write the benchmark to files and record their checksums.

    python scripts/build_benchmark.py            # write benchmark/*.jsonl and benchmark/MANIFEST.json
    python scripts/build_benchmark.py --check    # rebuild in memory and compare with the manifest (exit 1 if different)

Building is deterministic: the same source file and code give byte-identical output. The manifest is the freeze
record. The held-out file is DATA; writing it involves no model. It must not be used for development.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
from collections import Counter
from dataclasses import asdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from clinrevise import meta, plans  # noqa: E402
from clinrevise.policy import Decision  # noqa: E402
from clinrevise.scenarios import MARGIN_FAR, MARGIN_MIN, MARGIN_NEAR_MAX, STRATA_SETS, T_MAX, T_MIN  # noqa: E402
from clinrevise.sources import SOURCE_MD5, source_md5  # noqa: E402
from clinrevise.topics import (  # noqa: E402
    K_MAX,
    K_MIN,
    MAX_ABS_LOG_OR,
    MAX_SE,
    SPLIT_SEED,
    eligibility_table,
    eligible_topics,
)

OUT = ROOT / "benchmark"
VERSION = "0.1"


def _lines(objs) -> bytes:
    return ("\n".join(json.dumps(o, sort_keys=True, ensure_ascii=False) for o in objs) + "\n").encode()


def build() -> dict[str, bytes]:
    topics = eligible_topics()
    items = plans.all_scenarios(topics)
    files = {"topics.jsonl": _lines(asdict(t) for t in topics)}
    for split in ("dev", "heldout"):
        files[f"scenarios_{split}.jsonl"] = _lines(asdict(s) for _, s in items if s.split == split)

    two = [(s, p) for _, s in items if len(s.versions) == 2 for p in s.patients]
    aff = [p for _, p in two if p.role == "affected"]
    una = [p for _, p in two if p.role == "unaffected"]
    trivial = {"keep the earlier decision": {"revision": 0.0, "preservation": 1.0, "bsra": 0.5},
               "uniform random": {"revision": 1 / 3, "preservation": 1 / 3, "bsra": 1 / 3}}  # fmt: skip
    for d in Decision:
        r = sum(p.decisions[1] == d.value for p in aff) / len(aff)
        q = sum(p.decisions[1] == d.value for p in una) / len(una)
        trivial[f"always {d.value}"] = {"revision": round(r, 4), "preservation": round(q, 4), "bsra": round((r + q) / 2, 4)}

    elig = eligibility_table()
    summary = {
        "benchmark_version": VERSION,
        "source": {"doi": "10.5281/zenodo.12795970", "licence": "CC BY 4.0", "md5": source_md5(), "md5_published": SOURCE_MD5},
        "reference_synthesis": meta.REFERENCE_SPEC.label(),
        "eligibility": {"k_min": K_MIN, "k_max": K_MAX, "max_abs_log_or": MAX_ABS_LOG_OR, "max_se": MAX_SE,
                        "counts": dict(Counter(elig["excluded"].replace("", "eligible")))},  # fmt: skip
        "patient_rules": {"margin_min_pp": MARGIN_MIN, "margin_near_max_pp": MARGIN_NEAR_MAX, "margin_far_pp": MARGIN_FAR,
                          "threshold_range_pp": [T_MIN, T_MAX], "strata_sets": [list(s) for s in STRATA_SETS]},  # fmt: skip
        "split": {"seed": SPLIT_SEED,
                  "topics": dict(Counter(t.split for t in topics)),
                  "clusters": {s: len({t.cluster for t in topics if t.split == s}) for s in ("dev", "heldout")}},  # fmt: skip
        "scenarios": {"total": len(items),
                      "by_kind": {k: {"n": n, "dev": sum(1 for _, s in items if s.kind == k and s.split == "dev")}
                                  for k, n in sorted(Counter(s.kind for _, s in items).items())},
                      "by_provenance": dict(Counter(s.provenance for _, s in items))},  # fmt: skip
        "patients_two_version": {"affected": len(aff), "unaffected": len(una),
                                 "transitions": dict(sorted(Counter(p.transition for _, p in two).items())),
                                 "margin_by_role": {f"{r}/{m}": n for (r, m), n in sorted(Counter((p.role, p.margin_class) for _, p in two).items())}},  # fmt: skip
        "trivial_policies_two_version": trivial,
    }
    manifest = {**summary, "files": {name: {"sha256": hashlib.sha256(b).hexdigest(), "bytes": len(b), "lines": b.count(b"\n")}
                                     for name, b in sorted(files.items())}}  # fmt: skip
    files["MANIFEST.json"] = (json.dumps(manifest, indent=1, sort_keys=True) + "\n").encode()
    return files


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true")
    args = ap.parse_args()
    files = build()
    if args.check:
        bad = [n for n, b in files.items() if not (OUT / n).exists() or (OUT / n).read_bytes() != b]
        print("benchmark files match the code" if not bad else f"DIFFERENT: {bad}")
        return 1 if bad else 0
    OUT.mkdir(exist_ok=True)
    for name, b in files.items():
        (OUT / name).write_bytes(b)
    m = json.loads(files["MANIFEST.json"])
    print(json.dumps({k: m[k] for k in ("eligibility", "split", "scenarios", "patients_two_version", "trivial_policies_two_version")}, indent=1))
    print({n: (f["bytes"], f["sha256"][:16]) for n, f in m["files"].items()})
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
