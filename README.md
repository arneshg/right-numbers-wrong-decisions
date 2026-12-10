# ClinRevise

Does a frozen medical foundation model reach the right patient-level decision when the evidence behind it changes,
and if not, at which step does it go wrong?

This directory holds a benchmark built from real meta-analytic evidence, a deterministic reference checked
independently in R, a harness that runs MedGemma 2 locally and records every step of its derivation, and the record
of what was found. Everything was run on one laptop with no paid service.

**Status (2026-12-09, 22:00).** Development is complete: findings on 36 development topics and on controlled prompts
are below. The confirmatory protocol was frozen at 21:45 (`docs/PROTOCOL.md`; commit `55fe44d`, plan
`473ab47de7cb92ea…`) after two rounds of adversarial review by language-model agents briefed by the author (not
independent experts), and the held-out run started at 21:47
(`runs/queue.log`). It takes about a day on this machine. Until its analysis has run, nothing below is a confirmed
result, and no held-out output is opened.

## What has been found on development material

The model is given a pooled estimate with a 95% interval, converted to an absolute risk reduction at the patient's
baseline risk, and a rule: favour the intervention if the lower limit of that interval is at or above the patient's
minimum required benefit, favour the comparator if the upper limit is below it, otherwise the evidence is
insufficient. It answers with a structured derivation: the numbers, two comparisons, the decision.

1. It reads the numbers correctly and its decision follows from its own two comparisons. The comparisons are wrong.
2. "Lower limit ≥ requirement" is answered as "the interval excludes zero and the requirement is below the point
   estimate". In controlled intervals the requirement at which the answer changes follows the point estimate one
   for one (slope 1.01), ignores the upper limit (slope 0.00), and the wrong affirmations appear only when the
   lower limit is above zero (184 of 189 probes against 0 of 330).
3. "Upper limit < requirement" is almost never affirmed, however far the requirement lies above the upper limit,
   although the model answers the same comparison correctly out of context (396 of 396 with neutral names).
4. Where an error can go either way it goes towards the intervention (23 of 23 in free generation).
5. With reasoning switched on the model applies the rule (92.5% against 65.0% on 40 items), at 16 times the tokens.
6. Writing each condition of the rule with the numbers filled in, before its boolean, makes every step correct on
   all 576 development items in teacher-forced probes, at under twice the tokens. In free generation on 288 items
   this format is right on 286 (an earlier variant on 284, the default on 156).

None of the general shapes here is new: a stated rule that loses to a familiar reading, an answer-first structured
format that fails, and a reasoning-first schema that repairs it are all described in earlier work
(`docs/NOVELTY.md`, section 4b). What this project offers is the instance: which rule a medical model applies in
place of the stated one, what that does to decisions when evidence changes, and which part of the remedy is needed.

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
- This is independent research. It is not affiliated with, endorsed by or conducted with Google or Google DeepMind.
  MedGemma is not a clinical device, and nothing here is clinical advice.

## Data and model terms

Study-level data: Salcher-Konrad M, Nguyen M, Naci H. Dataset: effect estimates obtained from randomised and
non-randomised studies. Zenodo, 2024, doi 10.5281/zenodo.12795970 (CC BY 4.0); see `docs/DATA.md`. Model:
MedGemma 2 under the Health AI Developer Foundations terms of use, which bind any use of the model or its
derivatives; no model weights are in this repository.
