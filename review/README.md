# Review packages for independent human reviewers

**Nothing in this folder has been sent to anyone.** It is for the author, Arnesh Gade, to hand to reviewers of the
author's choosing. This project is independent research and is not affiliated with, endorsed by or conducted with Google or
Google DeepMind; a reviewer should be told so.

## Why this exists

Every review of this project so far, of both protocols, the code and the manuscript, was made by AI agents briefed
by the author. They found real faults, and they are not independent reviewers. No clinician, no statistician and no
other human expert has read the benchmark, the decision rule or the claims. These packages ask three people to do
that: a clinician, a statistician and a researcher in machine learning. A fourth package is for a reader of the
finished paper.

## The four packages

`review/bundle.py` builds one archive for each, from the files of this folder and the documents each reader is asked
to read. The clinician's and the statistician's packages hold no result of either study. The machine-learning
package is results-blind up to the end of its question 8 and holds the results in a second folder to be opened only
afterwards. The full package is not results-blind.

| Package            | Time            | Holds                                                                                                                                                                                                                                                                                                                                                                     | Answers in  |
| ------------------ | --------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ----------- |
| `clinician.zip`    | about 1.5 hours | A cover note; this file; twenty scenarios as the model sees them, with the reference decisions (`clinician/scenarios.md`; ten are enough if time is short); the form                                                                                                                                                                                                      | `3_form.md` |
| `statistician.zip` | 2 to 3 hours    | A cover note; this file; ten evidence sets to pool by the stated method (`statistician/syntheses.md`), then the benchmark's values for them (`statistician/answers.md`, to be opened after computing); the form; `docs/DATA.md` and `docs/PROTOCOL.md` for reference                                                                                                      | `4_form.md` |
| `ml.zip`           | 2 to 3 hours    | A cover note; this file; the form. `part1_read_first/`: both protocols, the manuscript as it stood before any held-out result existed (taken from the repository's history), `docs/NOVELTY.md`, and the code of the formats and of the prompts (`formats.py`, `render.py`). `part2_open_after_question_8/`: the paper and its supplement as PDFs and the two-page summary | `2_form.md` |
| `full.zip`         | as needed       | For a reader of the finished paper: the paper and its supplement as PDFs, both protocols, the reports of record of both parts, the independent recomputation of Part II from its rows, `docs/REPRODUCING.md` and `docs/LIMITATIONS.md`                                                                                                                                    | no form     |

Results-blind means that a reviewer sees the question, the benchmark, the rule, the method and the plan of analysis,
and not what any model answered on the test material, so that the judgement of the design cannot follow the results.
The development findings that shaped the design are part of the protocols and are shown to the machine-learning
reviewer, labelled as such. The scenarios and evidence sets were chosen by a rule on their identifiers
(`build_package.py`), not by hand.

## Building the packages

1. Build the PDFs of the paper and the supplement first: `uv run python paper/build_pdf.py` (needs pandoc and Google
   Chrome; `docs/REPRODUCING.md`, section 7). The machine-learning and full packages include them.
2. If the results-blind material is to be rebuilt: `uv run python review/build_package.py` (scenarios, evidence sets
   and answers; the forms and this file are written by hand and are not touched).
3. `uv run python review/bundle.py` writes `review/bundles/clinician.zip`, `statistician.zip`, `ml.zip` and
   `full.zip` (not committed). It needs git and the repository's history, because the machine-learning package takes
   the manuscript as it stood at commit `17d7fbc`, before the confirmatory analysis ran.

The cover notes (`cover_clinician.md`, `cover_statistician.md`, `cover_ml.md`) are drafts for the author to edit.

## What happens to a review

- A review is used as given. Criticism that the author does not act on is published with the paper beside the
  reason.
- A reviewer is named only with his or her written consent, and may ask to be described by role alone.
- A reviewer is not an author and takes no responsibility for the work. The reverse also holds: a review is not
  described as an endorsement.
- Each form asks for conflicts of interest and for what the reviewer was and was not shown.
- No patient data of any kind is involved: every patient in the benchmark is hypothetical.

## What a review can and cannot establish

Three reviewers reading for a few hours can find errors of design, of statistics and of clinical sense. They do not
replicate the work, and their agreement is not validation of the results. The paper will say which of these
reviews took place, by whom in role, and what each was shown.

## For the author

Before sending: decide whom to ask, and say in your own words why you are asking them. Reviews by people with no
tie to the project count for more than reviews by friends. Nothing here commits a reviewer to anything beyond the
form.
