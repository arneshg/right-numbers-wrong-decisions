# Review package for independent human reviewers

Prepared on 2026-12-10. **Nothing in this folder has been sent to anyone.** It is for the owner of the project to
hand to reviewers of his or her choosing.

## Why this exists

Every review of this project so far was made by language-model agents briefed by the author. They found real
faults, and they are not independent reviewers. No clinician and no statistician has read the benchmark, the
decision rule or the claims. This package asks three people to do that: a clinician, a statistician and a
researcher in machine learning.

## What a reviewer is shown, and what is held back

The review is **results-blind**. Reviewers see the question, the benchmark, the rule, the method and the plan of
analysis. They do not see what the model answered on the test material, so that their judgement of the design
cannot follow the results. Development findings that shaped the design are part of the protocol and are shown to
the machine-learning reviewer, labelled as such.

| Reviewer                    | Time            | Reads                                                                                                                                                                                                           | Answers                |
| --------------------------- | --------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ---------------------- |
| Clinician                   | about 1.5 hours | `clinician/scenarios.md` (twenty scenarios; ten are enough if time is short)                                                                                                                                    | `clinician/form.md`    |
| Statistician                | 2 to 3 hours    | `statistician/syntheses.md`, then `statistician/answers.md`; `docs/DATA.md` ("Exact definitions of the reference"); `docs/PROTOCOL.md` sections 5 to 7                                                          | `statistician/form.md` |
| Machine-learning researcher | 2 to 3 hours    | `docs/PROTOCOL.md`; `paper/manuscript.md` sections 1 to 6 and 8 (section 7 is not to be read first); `src/clinrevise/formats.py` and `render.py`; `docs/EXTENSION_PROTOCOL.md` if the extension is under review | `ml/form.md`           |

The scenarios and evidence sets were chosen by a rule on their identifiers (`build_package.py`), not by hand.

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
replicate the work, and their agreement is not validation of the results. The manuscript says which of these
reviews took place, by whom in role, and what each was shown.

## For the owner

Before sending: decide whom to ask, and say in your own words why you are asking them. Reviews by people with no
tie to the project count for more than reviews by friends. Nothing here commits a reviewer to anything beyond the
form. This project is independent research and is not affiliated with, endorsed by or conducted with Google or
Google DeepMind; a reviewer should be told so.
