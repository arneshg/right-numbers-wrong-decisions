# Confirmatory protocol

Status: **DRAFT, not frozen.** No held-out topic has been shown to a model. This document becomes binding when its
status line reads frozen and it names the hash of the plan printed by `experiments/confirm.py --split heldout
--stage plan`; that script refuses held-out topics until then. Section 12 lists what is still open.

Everything up to here was done on 36 development topics (30 evidence clusters) and on controlled prompts with no
clinical topic. The record is `LEDGER.md`.

## 1. What development found, and what is to be confirmed

A frozen model (MedGemma 2 E4B, 4-bit) is given the evidence for a clinical question as a pooled estimate with a
95% interval, converted to an absolute risk reduction at the patient's baseline risk, and a rule: favour the
intervention if the lower limit L of that interval is at or above the patient's minimum required benefit T, favour
the comparator if the upper limit U is below T, otherwise the evidence is insufficient. The model answers with a
structured derivation: the three numbers, the two comparisons `a = [L ≥ T]` and `b = [U < T]`, and the decision.

|     | Finding on development material                                                                                                                                                                                                                        | Ledger                    |
| --- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ | ------------------------- |
| F1  | The numbers are read correctly; the decision follows from the model's own two comparisons; the comparisons are wrong                                                                                                                                   | R0d, R3                   |
| F2  | With correct numbers written, comparison a is answered as "L is above zero and T is below the point estimate P", not as declared. In controlled intervals the change of answer follows P one for one, ignores U, and appears only when L is above zero | R1, R2, R6                |
| F3  | Comparison b is almost never affirmed, at any distance of T above U, and a "comparator" decision depends on the order of the rule's lines                                                                                                              | R1, R2, R6                |
| F4  | Every error leans towards the intervention. At a revised version the model's fresh answer scores no better than answers that need no model                                                                                                             | R1 (with its corrections) |
| F5  | With reasoning switched on the model applies the rule, at 16 times the tokens                                                                                                                                                                          | R3                        |
| F6  | Writing each condition of the rule with the numbers filled in, immediately before its boolean, removes most of the failure at under twice the tokens                                                                                                   | R4                        |

The confirmatory run tests F2, F4 and F6 on evidence the model and the author have not used, and F2 again on a
second set of controlled values. F1, F3 and F5 are measured on the same material and reported, without a
hypothesis test.

## 2. Materials

- **Model.** `medgemma-2-E4B-it-Q4_K_M.gguf`, SHA-256 `dd1faa93…da6f`, weights frozen, run locally with llama.cpp
  build `b12774-171527522`, context 4,096 tokens, greedy decoding for every scored output (`docs/MODEL.md`).
  Control model for probes only: `gemma-4-E4B-it-UD-Q4_K_XL.gguf`, SHA-256 `3cf61de1…df80`.
- **Benchmark.** ClinRevise v0.1 (`benchmark/MANIFEST.json`): 159 held-out topics in 101 evidence clusters, from 157
  source reviews. Reference numbers recomputed independently in R (`verification/scenarios_vs_r.json`).
- **Level.** L1 only: the absolute effects at three baseline risks are displayed. No result is reported at L2 or L3.
- **Response formats** (`src/clinrevise/formats.py`). The default is v1. The format under test, written F* below,
  is chosen from v2, v3 and v3m by the rule written in that file before v3 and v3m were run: **[to be entered when
  the development runs of v3 and v3m are complete; section 12]**.

## 3. Sample

Fixed by `experiments/confirm.py`; the plan it prints is stored in `benchmark/confirm_plan_heldout.json` and its
hash is entered in the status line when this protocol is frozen.

- **Items.** One scenario for every held-out topic, of one of the ten kinds with a single update (`add_new`,
  `withdraw_hi`, `withdraw_lo`, `uncertainty`, `correct`, `dedup`, `criteria_rct`, `criteria_rob`,
  `irrelevant_admin`, `irrelevant_other`). Topics are taken in the order of a keyed hash and each receives the kind
  given least often so far among those it has. All four patients of the scenario are used. Result: 158 scenarios
  (15 or 16 of each kind), 632 patients, of whom 202 have a reference decision that changes at the update.
  Scenarios with several updates (`chain`, `reversal`) are not part of this run: a conversation holding more than
  two versions of an evidence table does not fit the context that this machine's memory allows.
- **Sweep.** Every held-out topic, full evidence, three baseline risks, the requirement placed at up to 13 positions
  relative to the interval (`experiments/r2_sweep.py`), the three baseline-risk rows of a topic under three
  different orders of the rule's lines: 9,834 probes.
- **Reasoning subsample.** 60 of the items at the revised version, 12 from each of the five positions of the
  requirement (`plans.STRATA`), drawn with a fixed seed, at most two per topic and position.
- **Controlled intervals, second set.** The design of R6 with every number changed (`DESIGNS["d2"]` in
  `experiments/r6_controlled.py`, fixed in commit `aff86bc` before it was run): baseline risk
  40%, requirements ending in .7. 7,425 probes. No clinical topic.

Counting labels in the held-out plan (how many items change, where requirements lie) used the benchmark's reference
values only. No model output on a held-out topic exists.

## 4. Conditions

| Condition      | What the model sees                                                                         | Calls     |
| -------------- | ------------------------------------------------------------------------------------------- | --------- |
| Fresh, v1      | The current evidence, the rule, one patient; earlier and revised version separately         | 1,264     |
| Fresh, F*      | The same, asking for format F*                                                              | 1,264     |
| Sequential, v1 | Earlier evidence, the model's own v1 answer, the update notice, the revised evidence        | up to 632 |
| Sequential, F* | The same in format F*                                                                       | up to 632 |
| Recognition    | Study table and update notice: what kind of change, which studies, does the evidence change | 158       |
| Reasoning      | Fresh at the revised version with thinking on, at most 2,500 new tokens                     | 60        |
| Probes         | Fresh at the revised version, reference text written up to each step, both formats          | 3,792     |

A sequential call exists only where the model's earlier answer is a valid object; an item without one counts as
wrong in the sequential condition. The control model receives the sweep, the v1 probes and the second set of
controlled intervals.

**Selective revision** is evaluated without further calls. For each scenario the recognition answer decides: if the
model says the evidence does not change, each patient keeps the model's fresh F* decision at the earlier version;
otherwise the fresh F* decision at the revised version is used. Its cost is the recognition call plus the
recomputations it triggers.

## 5. Endpoints

- **Primary endpoint.** Balanced selective revision accuracy at the revised version, `BSRA = ½ (Rev + Pres)`
  (`docs/FRAMEWORK.md` section 5), in free generation, fresh condition. An item is correct if the decision in the
  model's answer equals the reference decision; an invalid answer is wrong.
- **Reported with it, always.** Revision and preservation separately; the conditional result (items whose earlier
  answer by the same format was correct) with the counts of right-from-a-wrong-start and of corrections; the scores
  of answers that need no model on the same items (never change, each constant, and for sequential conditions the
  most frequent revised decision for each kind of update and earlier decision, fitted on development items).
- **Step measures.** In free generation: numbers read correctly, each comparison correct, decision consistent with
  the model's own comparisons. In probes: each step correct given reference text before it.

## 6. Hypotheses and what counts as confirmation

One primary hypothesis and three key secondary hypotheses. Each has a criterion fixed here. A hypothesis that does
not meet its criterion is reported as not confirmed, with its estimate and interval.

**H1 (primary; F6).** On the 632 items, fresh condition, free generation, BSRA under F* is higher than under v1.
Estimand: the paired difference of BSRA between the two formats on the same items. Criterion: the lower end of its
95% interval is above zero with evidence clusters as the unit and with source reviews as the unit. The statement
"the written conditions restore the rule" is made only if that lower end is above 10 points; between 0 and 10 the
result is reported as an effect smaller than development indicated.

**H2 (F2, real evidence).** In the sweep, among thresholds where L is above zero and the rule says "false" for
comparison a (T above L and not above U), the model affirms a more often when T is at or below the point estimate
than when it is above it, and does so in the majority of the former. Estimands: `p_in`, the share affirmed with
L < T ≤ P; `p_out`, the share affirmed with P < T ≤ U. Criterion: the lower end of the interval of `p_in − p_out` is
above zero and the lower end of the interval of `p_in` is above one half, under both units.

**H3 (F4).** Among wrong valid decisions of v1 in the fresh condition at the revised version, more than half lean
further towards the intervention than the reference (comparator < insufficient < intervention). Criterion: the
lower end of the interval of that share is above one half, under both units. If v1 makes fewer than 30 such errors
the hypothesis is not tested and the count is reported.

**H4 (F2, controlled values).** With the second set of values, display with the point estimate: (i) the slope of
the change point on the point estimate is at least 0.8 under each of the three orders of the rule's lines; (ii) the
absolute slope on the upper limit is at most 0.2 under each; (iii) of the thresholds between L and P, at least 90%
are affirmed for every L above zero and at most 10% for every L at or below zero. These are exact probabilities
with no sampling; the criterion is met or not.

The three key secondary hypotheses are judged at 98.75% intervals (0.05 divided by 4, with H1) so that the four
statements together carry at most a 5% chance of a false confirmation; H1 is judged at 95% as the single primary
test. Intervals for H2 and H3 use 20,000 resamples.

**Measured and reported without a test:** accuracy of the two comparisons and of the decision step in probes, both
formats (F1, F3); the model's fresh v1 result beside the model-free answers; sequential against fresh, for each
format (the paired difference is the effect of having the earlier evidence and the model's own earlier answer in
the context); selective revision against full recomputation in F* (BSRA and tokens); reasoning mode against v1 and
F* on the subsample (correct decisions, unfinished answers, tokens); the control model on the sweep, the v1 probes
and the controlled intervals; every result by kind of update, by order of the rule's lines, and standardised to an
equal mix of orders.

## 7. Analysis

- **Unit of inference.** Percentile cluster bootstrap (`src/clinrevise/stats.py`), 4,000 resamples unless stated,
  seed 20261209. Every interval is computed twice: with evidence clusters as fixed in `docs/FRAMEWORK.md` (101, of
  which one holds 44 topics joined only by common name strings; `docs/DATA.md`) and with source reviews (157). A
  criterion is met only if it is met under both. Results without that cluster of 44 topics are shown as a
  sensitivity analysis.
- **Small numbers of units.** An interval resting on fewer than 20 units is marked approximate. A rate of 0% or 100%
  is given with its counts.
- **Invalid and missing outputs.** Counted as wrong; their number is reported for every condition. A prompt that
  does not fit the context stops the run; no truncated prompt is scored.
- **Order of the rule's lines.** Assigned by a hash of the scenario id. Pooled results are given as observed and
  standardised to an equal mix of the six orders.
- **Topics with a contradictory year column** (held-out topic 124) are kept; results without them are shown.
- **Code.** `analysis/confirm.py`, written and run on the development rehearsal (`--split dev`) before freezing; its
  hash is entered in section 12. The same file is run unchanged on the held-out outputs.

## 8. Precision expected from development

**[To be filled from the rehearsal and the development runs: the estimate and interval of each quantity of section
6 on development material, and the half-width expected with 101 clusters and with 157 source reviews.]**

## 9. Order of work and what happens if something goes wrong

1. Freeze: status line, plan hash, analysis hash, a ledger entry. Push.
2. Run, in this order, each stage resumable: probes, sweep, items, sequential, recognition, reasoning, controlled
   intervals; then the control model's probes. The first held-out prompt is sent only after step 1.
3. Run `analysis/confirm.py` once on the complete outputs.
4. Write the ledger entry before any further analysis.

A run that stops (power, memory) is resumed; a stored answer is reused only for the identical request. A defect in
the harness discovered after held-out outputs exist is recorded in the ledger before anything else is done; outputs
are regenerated only where the defect made them invalid (a wrong prompt, a truncated context), never to change a
choice made here, and both sets are kept. No prompt, format, sample or criterion is changed after freezing. Anything
done after the confirmatory analysis is labelled exploratory.

## 10. What is not confirmatory

The activation analyses (reading and steering the residual stream on controlled prompts), the comparison with the
control model, reasoning mode, the per-kind results and anything about cost are descriptive. Scenarios with several
updates were not run. Nothing here speaks about clinical use: patients, baseline risks and requirements are
hypothetical, and most evidence changes are controlled perturbations, not historical events.

## 11. Development revisions of the intervention

At most ten were allowed. Used so far: v2 (comparison written out with a chosen operator), v3 (the rule's condition
written with the numbers, operator fixed), v3m (v3 with the decision described as a function of the two booleans).
v1b and v1c are wording controls and were never candidates. **[Final count and the chosen format to be entered.]**

## 12. Open before freezing

- Results of v3 and v3m (probes), then the choice of F* by the pre-stated rule and its check in free generation.
- The rehearsal of this whole pipeline on development topics, and `analysis/confirm.py` tested on it.
- Section 8.
- An adversarial review of this document by readers who try to break it.
- Hashes: the plan, the analysis file, the commit that fixed the second set of controlled values.
