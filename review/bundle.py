"""Builds one archive for each reviewer from the files of this folder and the documents they are asked to read.

    python review/bundle.py        # writes review/bundles/clinician.zip, statistician.zip, ml.zip, full.zip (not committed)

Nothing is sent from here. The clinician's and the statistician's archives hold no result of the study. The
machine-learning reviewer's archive has two parts: what is read before answering questions 1 to 8 (the two
protocols, the code of the formats, and the manuscript as it stood before any held-out result existed, taken from
the repository's history), and a second folder, to be opened only afterwards, with the paper and its supplement as
PDFs. The full archive is for a reader of the finished paper: the two PDFs, both protocols, the reports of record
of both parts, the independent recomputation of Part II from its rows, and the instructions for reproducing it.
Build the PDFs first (paper/build_pdf.py).
"""

from __future__ import annotations

import subprocess
import zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
BEFORE_RESULTS = "17d7fbc"  # the last commit before the confirmatory analysis ran (2026-12-10, 18:08)


def before(path: str) -> bytes:
    return subprocess.run(["git", "-C", str(ROOT), "show", f"{BEFORE_RESULTS}:clinrevise/{path}"], capture_output=True, check=True).stdout


def build(name: str, files: dict[str, bytes | Path]) -> None:
    out = HERE / "bundles" / f"{name}.zip"
    out.parent.mkdir(exist_ok=True)
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        for arc, src in files.items():
            z.writestr(f"clinrevise_review_{name}/{arc}", src.read_bytes() if isinstance(src, Path) else src)
    print(f"{out.relative_to(ROOT)}: {len(files)} files, {out.stat().st_size // 1024} KB")


def main() -> None:
    build("clinician", {
        "0_cover_note.md": HERE / "cover_clinician.md", "1_about_this_review.md": HERE / "README.md",
        "2_scenarios.md": HERE / "clinician" / "scenarios.md", "3_form.md": HERE / "clinician" / "form.md"})  # fmt: skip
    build("statistician", {
        "0_cover_note.md": HERE / "cover_statistician.md", "1_about_this_review.md": HERE / "README.md",
        "2_syntheses.md": HERE / "statistician" / "syntheses.md", "3_answers.md": HERE / "statistician" / "answers.md",
        "4_form.md": HERE / "statistician" / "form.md", "reference/DATA.md": ROOT / "docs" / "DATA.md", "reference/PROTOCOL.md": ROOT / "docs" / "PROTOCOL.md"})  # fmt: skip
    pdf = ROOT / "paper" / "pdf"
    build("ml", {
        "0_cover_note.md": HERE / "cover_ml.md", "1_about_this_review.md": HERE / "README.md", "2_form.md": HERE / "ml" / "form.md",
        "part1_read_first/PROTOCOL.md": ROOT / "docs" / "PROTOCOL.md", "part1_read_first/EXTENSION_PROTOCOL.md": ROOT / "docs" / "EXTENSION_PROTOCOL.md",
        "part1_read_first/manuscript_before_results.md": before("paper/manuscript.md"), "part1_read_first/NOVELTY.md": ROOT / "docs" / "NOVELTY.md",
        "part1_read_first/formats.py": ROOT / "src" / "clinrevise" / "formats.py", "part1_read_first/render.py": ROOT / "src" / "clinrevise" / "render.py",
        "part2_open_after_question_8/paper.pdf": pdf / "manuscript.pdf", "part2_open_after_question_8/supplement.pdf": pdf / "supplement.pdf",
        "part2_open_after_question_8/SUMMARY.md": ROOT / "paper" / "SUMMARY_heldout.md"})  # fmt: skip
    # the whole package, for a reader who reviews the finished paper (not results-blind)
    build("full", {
        "0_README.md": HERE / "README.md", "paper.pdf": pdf / "manuscript.pdf", "supplement.pdf": pdf / "supplement.pdf",
        "protocols/PROTOCOL.md": ROOT / "docs" / "PROTOCOL.md", "protocols/EXTENSION_PROTOCOL.md": ROOT / "docs" / "EXTENSION_PROTOCOL.md",
        "reports/part1_report.txt": ROOT / "results" / "confirm_heldout_report_medgemma2-e4b-q4km.txt",
        "reports/part2_report.md": ROOT / "extension" / "results" / "report_heldout.md",
        "reports/part2_recomputed_from_rows.txt": ROOT / "post_freeze" / "recompute_from_rows.txt",
        "REPRODUCING.md": ROOT / "docs" / "REPRODUCING.md", "LIMITATIONS.md": ROOT / "docs" / "LIMITATIONS.md"})  # fmt: skip


if __name__ == "__main__":
    main()
