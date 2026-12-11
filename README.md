# ClinRevise

When the evidence behind a clinical question changes, does a medical language model change exactly the
patient-level decisions that the change affects, and leave the others alone? If not, at which step of its
derivation does it go wrong, and what puts it right?

This repository holds a benchmark built from real meta-analytic evidence, a deterministic reference checked
independently in R, a harness that runs open-weight models locally through llama.cpp and records every step of
their derivation, two pre-registered studies run on that benchmark, and the record of everything that was run.

Author: Arnesh Gade, All India Institute of Medical Sciences (AIIMS), New Delhi. This is independent research. It
is not affiliated with, endorsed by or conducted with Google or Google DeepMind. Public repository: https://github.com/arneshg/right-numbers-wrong-decisions.

## The task in one paragraph

The model is given the evidence for a clinical question (the studies, a pooled estimate with its 95% interval
converted to an absolute risk reduction at the patient's baseline risk), a hypothetical patient's minimum required
benefit, and a stated rule: favour the intervention if the lower limit of the interval is at or above the
requirement, favour the comparator if the upper limit is below it, otherwise the evidence is insufficient. It
answers in a structured derivation (the numbers, two comparisons, the decision), decoded greedily under a grammar.
The primary endpoint is BSRA (balanced selective revision accuracy): the mean of the share of correct decisions
among those that should change with the update and among those that should not. Never changing scores 50. Four
response formats are compared: the default answer-first object (v1), a free-text reasoning field before it (v1r),
the numbers side by side without the condition (v3mn), and each condition of the rule written with its numbers
before its boolean (v3m).

## Two studies with different standing

**Part I, the confirmatory study.** Hypotheses H1 to H5 and a replication were derived from development material
(36 topics and controlled prompts) and frozen by hash before any held-out item was shown to a model
(`docs/PROTOCOL.md`; frozen 2026-12-09; plan sha256 `473ab47de7cb92ea…`). The held-out run was made once, on 632
patient decisions (158 scenarios, 101 evidence clusters), with MedGemma 2 E4B in one 4-bit conversion on one laptop
(Apple M2, 8 GB), and analysed by the frozen analysis on 2026-12-11.

**Part II, the registered extension.** Designed after Part I's results were known, which every report of it says.
Its protocol was frozen by hash before its own held-out run (`docs/EXTENSION_PROTOCOL.md`; frozen 2026-12-11, 06:00
IST; extension plan sha256 `79fcb584…`). It reuses Part I's 632 items, prompts, grammars, endpoints, units of
inference and verdict functions through the frozen code, and was run in private sessions on a free notebook tier
(two Tesla T4 GPUs). It asks two questions: do Part I's findings hold for the official weights at full precision
(family A, Q1 to Q3), and do they hold in five medical models from other developers (family B, X1 to X3). Three
arms are descriptive, with no hypothesis: Part I's 4-bit file asked again (A0R), the larger MedGemma 2 26B in 4 bits
(S), and the Gemma 4 E4B base model at full precision (G).

Part II is weaker evidence than Part I in one respect that cannot be undone: its design was written by someone who
knew Part I's results. What was fixed before those results existed, and what was changed after, is listed in
section 0 and section 11 of `docs/EXTENSION_PROTOCOL.md`. Neither protocol was publicly registered; for an outside
reader a freeze by commit rests on the repository's history and the author's word.

## Main results

Every number is from the registered reports: `results/confirm_heldout_report_medgemma2-e4b-q4km.txt` (Part I) and
`extension/results/report_heldout.md` (Part II). Intervals are percentile cluster bootstraps by evidence cluster;
every criterion had to hold under a second unit (the source review) as well. "Description" means reported without
a test, licensing no sentence.

| Statement                                                                                                                          | Result                                                                                                                                                                                                                | Status                       |
| ---------------------------------------------------------------------------------------------------------------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ---------------------------- |
| **Part I** (MedGemma 2 E4B, 4-bit, 632 held-out decisions)                                                                         |                                                                                                                                                                                                                       |                              |
| H1: writing each condition (v3m) is more accurate than the default (v1)                                                            | BSRA 63.0 to 99.8; difference 36.8 (95% 32.6 to 41.6). The best answer that needs no model scores 56.3                                                                                                                | Confirmed                    |
| H1, further sentences in fixed order: better than a reasoning field; the written condition is what helps; over 90% follow the rule | v1r 64.9; v3mn 79.8; v3m revision 100.0, preservation 99.5                                                                                                                                                            | Confirmed                    |
| H2: "lower limit ≥ requirement" wrongly affirmed where the lower limit is above zero                                               | 75.5% of requirements between lower limit and point estimate; 30.4% between point estimate and upper limit; 0.2% when the lower limit is not above zero                                                               | Confirmed                    |
| H3: "upper limit < requirement" seldom affirmed where true                                                                         | 11.7% of 944 requirements                                                                                                                                                                                             | Confirmed                    |
| H4: errors that could go either way favour the intervention                                                                        | 52 of 52                                                                                                                                                                                                              | Confirmed                    |
| H5: with the earlier evidence, its own earlier answer and the notice in context, v3m keeps its accuracy                            | BSRA 100.0 (632 of 632 sequential calls)                                                                                                                                                                              | Confirmed                    |
| Replication of the exact form of the lower-limit error found in development                                                        | Two of four pre-specified conditions met                                                                                                                                                                              | Not replicated               |
| Pattern verdict (does another model or conversion show the same pattern?)                                                          | "no conclusion" for all three models probed, by the definition fixed in advance                                                                                                                                       | No conclusion                |
| **Part II, family A** (official weights at full precision)                                                                         |                                                                                                                                                                                                                       |                              |
| Q1: v3m more accurate than v1 at full precision                                                                                    | 37.9 points (97.5% 33.4 to 43.1)                                                                                                                                                                                      | Confirmed                    |
| Q2: H2 and H3 at full precision                                                                                                    | 74.1% and 30.9% (H2); 10.3% (H3)                                                                                                                                                                                      | Confirmed                    |
| Q3: full precision and the 4-bit file agree within 5 points of BSRA                                                                | v1 −1.0 (97.5% −3.0 to 1.5); v3m 0.1 (−0.4 to 0.7), against Part I's answers and against the control on the same machine                                                                                              | Confirmed (both formats)     |
| Reading fixed in advance                                                                                                           | Q1 confirmed with the verdict "no conclusion": a faithful replication, which licenses Q1 to Q3 as they came out and nothing more                                                                                      | No further reading           |
| **Part II, family B** (five other medical models, 4-bit)                                                                           |                                                                                                                                                                                                                       |                              |
| X1: v3m more accurate than v1, averaged over the five                                                                              | 6.3 points (97.5% 3.7 to 9.0); 7.1 (4.1 to 10.5) on the four that passed the probe gate                                                                                                                               | Confirmed                    |
| X2: the same in each model (Holm, m = 5)                                                                                           | Rejected in HuatuoGPT-o1-7B, Meditron3-Gemma2-9B, II-Medical-8B; not in Llama3-Med42-8B (v3m worse) or BioMistral-7B                                                                                                  | Not confirmed                |
| X3: v3m better than v1r, then better than v3mn, averaged over models                                                               | Not reached because X2 failed (estimates 10.2 and 11.2 are reported, marked not tested)                                                                                                                               | Not tested                   |
| **Part II, descriptive arms**                                                                                                      |                                                                                                                                                                                                                       |                              |
| A0 and A0R: Part I's 4-bit file on the notebook GPUs, twice                                                                        | Same decision as Part I on 99.2% (v1) and 100.0% (v3m) of items; the repeat 100.0% in both                                                                                                                            | Description                  |
| S: MedGemma 2 26B-A4B, 4-bit                                                                                                       | BSRA 71.1 (v1), 99.9 (v3m); does not fail in the same way as the 4B model                                                                                                                                             | Description                  |
| G: Gemma 4 E4B base model, full precision                                                                                          | BSRA 60.9 (v1), 99.1 (v3m); difference 38.1 (95% 34.4 to 43.3). Sentence fixed in advance applies: the failure and its repair are also present in the base model, so nothing found here is specific to medical tuning | Description (fixed sentence) |
| Causal experiments on activations (Part I's 4-bit file, controlled prompts)                                                        | No state specific to the rule's comparison shown by patching; a steering direction changes the answer where random directions do not, but may encode confidence                                                       | Exploratory                  |

## What did not hold

- **The exact form of the error.** In development, "lower limit ≥ requirement" behaved as "the interval excludes
  zero and the requirement is below the point estimate". On a second set of controlled intervals fixed in advance
  this form met two of its four conditions (slopes on the point estimate 0.81, 0.71 and 1.00 where 0.8 was needed
  in each; the gate failed at lower limits 3 and 5). It is not offered as an account of what the model does; what
  is supported is H2 as registered. The pattern verdict is therefore "no conclusion" for every model probed, in
  Part I and at full precision in Part II.
- **The remedy across other models.** Writing the condition helped on average (X1) but not in every model (X2). In
  Llama3-Med42-8B BSRA fell from 46.8 to 34.6 (difference −12.2, 97.5% −17.6 to −7.3); in BioMistral-7B the
  difference was 3.2 (−3.7 to 8.4). Without the two models trained to reason (HuatuoGPT-o1-7B, II-Medical-8B) the
  mean difference was 1.6 (−1.8 to 4.4; a description). Under v3m the five scored 34.6 to 77.7, against 99.8 for
  MedGemma, and none of them fails in MedGemma's way: for them other steps fail too.
- **X3** was not reached, so nothing is claimed about which part of the remedy matters in the other models.
- **No replication on fresh evidence.** The one large open collection found (study-level counts derived from
  Cochrane reviews) cannot be used as delivered (`extension/fresh/SEARCH.md`).

## Limits

The full list is `docs/LIMITATIONS.md`. In brief:

- One decision rule, one family of prompts, absolute effects always displayed. Clinical decisions are not made this
  way, and a model that misapplies this rule has not thereby been shown to fail at clinical reasoning.
- Patients, baseline risks and requirements are hypothetical. Most evidence changes are controlled perturbations of
  real evidence (a study withdrawn, corrected, duplicated); one update per conversation.
- Every scored answer is decoded greedily under a grammar. The two models trained to reason cannot answer in their
  own way in the structured formats, and the free-form arm measures instruction-following for two models that wrote
  no decision line.
- Part I ran one 4-bit community conversion on one laptop; Part II ran on notebook GPUs, and four of the five other
  models are 4-bit conversions made by third parties. The statements of family B are about these five files on
  these 632 decisions, not about medical models in general.
- One author designed, ran and analysed both studies. All reviews so far were made by AI agents briefed by the
  author; no clinician, statistician or other human expert has reviewed the benchmark, the rule or the claims.
- Nothing here is clinical advice, and nothing bears on the clinical validity or safety of any model. MedGemma is
  not a medical device.

## Where to read further

| What                                    | Where                                                                                    |
| --------------------------------------- | ---------------------------------------------------------------------------------------- |
| The paper (Parts I and II)              | `paper/paper.md`; supplement `paper/supplement.md` (appendices A to F)                   |
| The paper as PDFs                       | `paper/pdf/manuscript.pdf` and `paper/pdf/supplement.pdf`, built by `paper/build_pdf.py` |
| The full Part I manuscript              | `paper/manuscript.md` (the source of most of the supplement)                             |
| How to reproduce everything             | `docs/REPRODUCING.md`                                                                    |
| The two protocols                       | `docs/PROTOCOL.md` (Part I), `docs/EXTENSION_PROTOCOL.md` (Part II)                      |
| Every run, with what it showed          | `LEDGER.md`                                                                              |
| Review packages for human reviewers     | `review/` (`review/README.md`); nothing has been sent                                    |
| What was asked for and what exists      | `docs/COVERAGE.md`                                                                       |
| Prior work                              | `docs/NOVELTY.md`, `docs/literature/`                                                    |
| Every recorded Part I answer, browsable | `demo/index.html` (one file, opens offline)                                              |

## Layout

| Path                        | What it is                                                                                                                                                     |
| --------------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `LEDGER.md`                 | Every run that produced model output, what it was for, what it showed and did not show                                                                         |
| `docs/`                     | Framework, both protocols, data and model documentation, limitations, coverage, prior work, reproduction                                                       |
| `benchmark/`                | The frozen benchmark v0.1 (195 topics, 2,082 scenarios, checksums) and Part I's stored plans                                                                   |
| `src/clinrevise/`           | Reference statistics, scenario construction, prompts, response formats, the harness, cluster-aware statistics, the lock on held-out material                   |
| `experiments/`, `analysis/` | One file per development run; `experiments/confirm.py` and `analysis/confirm.py` are Part I's pipeline and its frozen analysis                                 |
| `r/`, `verification/`       | Independent recomputation of every reference number in R (metafor); records of checks and reviews                                                              |
| `scripts/`                  | Benchmark build, model download, the model server, Part I's queue runner and freeze check                                                                      |
| `extension/`                | Part II: registry of models (`models.json`, `MODELS.md`), plan, harness (`run.py`), analysis (`analyse.py`), rows (`runs/`), results (`results/`)              |
| `extension/kaggle/`         | The notebook sessions: `push.py` (start, fetch), `run_models.py` and `run_mech.py` (what a session does), `sessions/` (every session's output and `log.jsonl`) |
| `post_freeze/`              | Files written after Part II's freeze: the independent recomputation from rows, the correction of one causal patch set                                          |
| `mech/`, `tools/actx.cpp`   | Reading and intervening on the residual stream through llama.cpp                                                                                               |
| `paper/`                    | The paper, its supplement, the generators of its result sections, the PDF build                                                                                |
| `review/`                   | Results-blind material and forms for a clinician, a statistician and a machine-learning reviewer; `bundle.py` packs them                                       |
| `figures/`, `demo/`         | Figure code and figures; an interactive page built from Part I's recorded outputs                                                                              |
| `runs/`, `results/`         | Part I's raw outputs (JSON lines) and what each analysis printed                                                                                               |

## Data and model terms

The code and documentation in this repository are released under the MIT licence (`LICENSE`). The licence
does not extend to the data and models below, which keep their own terms.

Study-level data: Salcher-Konrad M, Nguyen M, Naci H. Dataset: effect estimates obtained from randomised and
non-randomised studies. Zenodo, 2024, doi 10.5281/zenodo.12795970 (CC BY 4.0); see `docs/DATA.md`. MedGemma 2 is
used under the Health AI Developer Foundations terms of use, which bind any use of the model or its derivatives
(`docs/MODEL.md`). The other models of Part II are used under the licences recorded in `extension/MODELS.md`
(Apache 2.0, the Llama 3 community licence, the Gemma terms); the Gemma 4 base model under its publisher's terms. No
model weights are in this repository: every file is fetched from its public repository at a pinned revision and
checked against its SHA-256.
