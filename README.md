# ClinRevise

Does a frozen medical foundation model reach the right patient-level decision when the evidence behind it changes,
and if not, at which step does it go wrong?

This directory holds a benchmark built from real meta-analytic evidence, a deterministic reference checked
independently in R, a harness that runs MedGemma 2 locally and records every step of its derivation, and the record
of what was found. Everything was run on one laptop with no paid service.

**Status (2026-12-11).** The confirmatory run is complete. The protocol was frozen on 2026-12-09 at 21:45
(`docs/PROTOCOL.md`; commit `55fe44d`, plan `473ab47de7cb92ea…`) after three reviews by
language-model agents briefed by the author (not independent experts), run once on the held-out topics from 21:47,
and analysed by the frozen analysis on 2026-12-11 at 00:05 (`results/confirm_heldout_report_*.txt`; `LEDGER.md`).
The machine was force-restarted three times during the probe stages of the two other models; those stages resumed
from stored rows, as the protocol provides, and the main model's stages were complete before the first restart.

## What the confirmatory run found

On 632 held-out patient decisions (101 evidence clusters, 156 source reviews), in prompts that show one version of
the evidence. BSRA is the mean of two shares of correct decisions at the revised version: among the decisions that
should change, and among those that should stay; never changing scores 50.

1. **Confirmed (H1, primary).** Writing each condition of the rule with its numbers before evaluating it raised
   BSRA from 63.0 to 99.8, a difference of 36.8 points (95% interval 32.6 to 41.6 by evidence cluster, 32.2 to 41.4
   by source review). The best answer that needs no model scores 56.3.
2. **Confirmed, in the order fixed beforehand.** That format is more accurate than a generic reasoning field before
   the answer (BSRA 64.9); writing the condition is what helps (the same numbers side by side without the condition
   score 79.8); under it more than 90% of the decisions follow the stated rule, among those that should change and
   among those that should not. It costs 84 generated tokens per correct decision, against 85 for the default.
3. **Confirmed (H2 to H4): where the default format goes wrong.** "Upper limit < requirement" is affirmed at 11.7%
   of the requirements where it is true. "Lower limit ≥ requirement" is wrongly affirmed at 75.5% of the
   requirements between the lower limit and the point estimate when the lower limit is above zero, at 30.4% of
   those between the point estimate and the upper limit, and at 0.2% when the lower limit is not above zero. Where
   an error could go either way it went to the intervention (52 of 52).
4. **Confirmed (H5).** With the earlier evidence, the model's own earlier answer and the update notice in context,
   the written-condition format was right on 632 of 632 decisions.
5. **Not replicated.** The exact form that development found for the first comparison (item 2 of the next section)
   met two of its four pre-specified conditions on a second set of controlled intervals. By the definition fixed in
   advance, the verdict on whether the second 4-bit conversion and the Gemma 4 base model show the same pattern is
   therefore "no conclusion", for all three models.

The two-page summary is `paper/SUMMARY_heldout.md`, the manuscript `paper/manuscript.md`, the talk
`paper/slides_heldout.html` (one file, opens offline), and every recorded answer can be browsed in `demo/index.html`.

## What was found on development material

These are development findings on 36 topics and on controlled prompts. The confirmatory run tested hypotheses
derived from them (above); item 2's exact form is the part that did not replicate.

The model is given a pooled estimate with a 95% interval, converted to an absolute risk reduction at the patient's
baseline risk, and a rule: favour the intervention if the lower limit of that interval is at or above the patient's
minimum required benefit, favour the comparator if the upper limit is below it, otherwise the evidence is
insufficient. It answers with a structured derivation: the numbers, two comparisons, the decision.

1. It reads the numbers correctly and its decision follows from its own two comparisons. The comparisons are wrong.
2. In development, "lower limit ≥ requirement" was answered as if it read "the interval excludes zero and the
   requirement is below the point estimate". On the first set of controlled intervals the requirement at which the
   answer changed followed the point estimate with a slope of 1.01 and the upper limit with a slope of 0.00, and
   the wrong affirmations appeared only when the lower limit was above zero (184 of 189 probes against 0 of 330).
   The confirmatory run did not replicate this form on a second set of controlled intervals: the slope on the point
   estimate was 0.81, 0.71 and 1.00 by order of the rule's lines where at least 0.8 in each was needed, and the
   gate held at and below zero and just above it but failed at lower limits 3 and 5. It is therefore not offered as
   an account of what the model does. What the confirmatory run supports about this comparison is H2 as registered
   (above).
3. In development, "upper limit < requirement" was almost never affirmed, however far the requirement lay above the
   upper limit, although the model answered the same comparison correctly out of context (396 of 396 with neutral
   names). On held-out evidence (H3, met) it is affirmed at 11.7% of the 944 requirements where it is true: 103 of
   313 when "insufficient" is the first line of the rule, 1 of 329 when it is the second and 6 of 302 when it is
   the last.
4. Where an error can go either way it goes towards the intervention (23 of 23 in free generation).
5. In development, with reasoning switched on and greedy decoding the model applied the rule on 40 items (92.5%
   against 65.0%), at 16 times the tokens. On the held-out subsample of 60 items (reported without a test) the
   reasoning mode decoded greedily is right on 51 of 60 with 7 answers unfinished at the token limit, at 1,013
   generated tokens an answer, and with the model card's sampler on 60 of 60 at 828, against 41 of 60 at 52 tokens
   for the default format.
6. Writing each condition of the rule with the numbers filled in, before its boolean, makes every step correct on
   all 576 development items in teacher-forced probes, at under twice the tokens. In free generation on 288 items
   this format is right on 286 (an earlier variant on 284, the default on 156).

None of the general shapes here is new: a stated rule that loses to a familiar reading, an answer-first structured
format that fails, and text written before the answer that repairs it are all described in earlier work
(`docs/NOVELTY.md`, section 4b). The first is claimed here only as far as H2 and H3 reach, since the exact reading
found in development was not replicated, and the generic reasoning-first schema of that work did not repair the
format here (BSRA 64.9 beside 63.0 for the default and 99.8 for the written condition). What this project offers is the instance: at which steps a medical model's
derivation fails under a stated interval rule, what that does to decisions when evidence changes, and which part
of the remedy is needed.

`LEDGER.md` has every run, with the corrections made after a review by language-model agents briefed by the author
(not independent experts).

## Layout

| Path                                            | What it is                                                                                                                                   |
| ----------------------------------------------- | -------------------------------------------------------------------------------------------------------------------------------------------- |
| `LEDGER.md`                                     | Every run that produced model output, what it was for, what it showed and did not show                                                       |
| `docs/FRAMEWORK.md`                             | Definitions fixed before any model output: decisions as computations over evidence, the primary endpoint, the failure taxonomy               |
| `docs/PROTOCOL.md`                              | The confirmatory protocol (frozen 2026-12-09): hypotheses, criteria, what freezing binds                                                               |
| `docs/DATA.md`, `docs/MODEL.md`                 | The source data and what the benchmark does with it; the model, the hardware, the inference settings                                         |
| `docs/NOVELTY.md`, `docs/literature/`           | Prior work, verified record by record, and what was not checked                                                                              |
| `benchmark/`                                    | The frozen benchmark v0.1: 195 topics, 2,082 scenarios, checksums                                                                            |
| `src/clinrevise/`                               | Reference statistics, scenario construction, prompts, response formats, the harness, cluster-aware statistics, the lock on held-out material |
| `experiments/`, `analysis/`                     | One file per run of the ledger; the analysis that prints each number the ledger quotes                                                       |
| `experiments/confirm.py`, `analysis/confirm.py` | The confirmatory pipeline and its analysis, with a rehearsal mode on development topics                                                      |
| `r/`, `verification/`                           | Independent recomputation of every reference number in R (metafor)                                                                           |
| `mech/`, `tools/actx.cpp`                       | Reading and intervening on the residual stream through llama.cpp                                                                             |
| `figures/`                                      | Figure code, the figures, and the plotted numbers as tables                                                                                  |
| `demo/`                                         | An interactive page built from recorded outputs (`demo/index.html`; `python demo/build.py`, `node demo/test_page.js`)                        |
| `runs/`                                         | Raw outputs (JSON lines), one file per run; the response cache is not committed                                                              |
| `results/` | What each analysis printed; the confirmatory analysis is `results/confirm_heldout_report_*.txt`, with the stored summary beside each report |

## Reproducing

Requirements: Python 3.12 with the packages of the repository's `pyproject.toml`, R with `metafor` and `jsonlite`,
llama.cpp 1.1.0 (build 12774), and about 6 GB of memory for the model.

```bash
# the model file (public weights; the terms of use of the Health AI Developer Foundations apply to any use)
bash scripts/fetch_model.sh ggml-org/medgemma-2-E4B-it-GGUF 4f44cb925ca052cb7152d759c0edfcfea68a6116 \
     medgemma-2-E4B-it-Q4_K_M.gguf dd1faa93f7ad4c163101340870d38a33d16d1006701290d96fc515fe5341da6f

# tests: reference statistics against R, benchmark well-posedness, scoring, statistics, the confirmatory analysis
python -m pytest -q

# rebuild the benchmark and check it against the frozen files; recompute every reference number in R
python scripts/build_benchmark.py --check
Rscript r/crosscheck_scenarios.R benchmark/scenarios_dev.jsonl benchmark/scenarios_heldout.jsonl out.json

# run experiments: put commands in runs/queue.txt, one per line, and start the governed runner
bash scripts/queue_runner.sh          # starts the model server, runs one job at a time, pauses under memory pressure
python analysis/r1_probes.py          # every analysis prints the numbers the ledger quotes
```

Run the full test suite and any heavy analysis only when no model is loaded on a small machine.

## Limits that apply to everything here

- One model (MedGemma 2 E4B) in one 4-bit conversion; the 26B checkpoint could not be run on this hardware.
- Patients, baseline risks and required benefits are hypothetical. Most evidence changes are controlled
  perturbations of real evidence (a study withdrawn, corrected, duplicated), not historical events; the update
  notices are templates and assert nothing about the named studies.
- One decision rule, one family of prompts, absolute effects displayed.
- The exact form of the wrong first comparison that development found was not replicated on new controlled
  numbers. The confirmatory run supports H2 as registered, not a named substitute rule, and gives no verdict on
  the two other models.
- The format that writes each condition is not the only way to a correct answer. On a subsample of 60 items the
  model's reasoning mode with the model card's sampler is also right on 60 of 60, at 828 generated tokens an answer
  against 83 (reported without a test). Under the format 630 of 632 answers are correct, not all.
- No clinician and no statistician has reviewed the benchmark, the rule or the claims; the reviews so far were
  made by language-model agents.
- This is independent research. It is not affiliated with, endorsed by or conducted with Google or Google DeepMind.
  MedGemma is not a clinical device, and nothing here is clinical advice.

## Data and model terms

Study-level data: Salcher-Konrad M, Nguyen M, Naci H. Dataset: effect estimates obtained from randomised and
non-randomised studies. Zenodo, 2024, doi 10.5281/zenodo.12795970 (CC BY 4.0); see `docs/DATA.md`. Model:
MedGemma 2 under the Health AI Developer Foundations terms of use, which bind any use of the model or its
derivatives; no model weights are in this repository.
