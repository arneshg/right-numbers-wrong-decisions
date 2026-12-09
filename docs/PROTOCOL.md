# Confirmatory protocol

Status: **FROZEN** on 2026-12-09; plan sha256 `473ab47de7cb92ea5da2283516af0fe3d2ee7db0a0eb8095465b06da86c4e803`.
This document is binding from the commit that contains this paragraph. No held-out topic and no probe of the
second set of controlled values had been shown to a model before it. The plan is the one printed by
`experiments/confirm.py --split heldout --stage plan` and stored as `benchmark/confirm_plan_heldout.json`. From
here on both run loops of the harness accept held-out topics and the second controlled set only from the
confirmatory script under this plan (`src/clinrevise/lock.py`). Section 12 lists every change since the first
draft, with the reviews that caused them.

Everything so far was done on 36 development topics (30 evidence clusters) and on controlled prompts with no
clinical topic. The record is `LEDGER.md`.

## 1. What development found, and what is to be confirmed

A frozen model (MedGemma 2 E4B, one 4-bit conversion) is given the evidence for a clinical question as a pooled
estimate with a 95% interval, converted to an absolute risk reduction at the patient's baseline risk, and a rule:
favour the intervention if the lower limit L of that interval is at or above the patient's minimum required benefit
T, favour the comparator if the upper limit U is below T, otherwise the evidence is insufficient. The model answers
with a structured derivation: the three numbers, the comparisons `a = [L ≥ T]` and `b = [U < T]`, the decision.

|     | Finding on development material                                                                                                                                                                                                       | Ledger              | In this run               |
| --- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ------------------- | ------------------------- |
| F1  | The numbers are read correctly and the decision follows from the model's own comparisons; the comparisons are wrong                                                                                                                   | R0d, R1 stage A, R3 | reported                  |
| F2  | With correct numbers written, comparison a is answered as "L is above zero and T is below the point estimate P". In controlled intervals the change of answer follows P one for one, ignores U, and appears only when L is above zero | R1, R2, R6          | H2 and the replication    |
| F3  | Comparison b is almost never affirmed, at any distance of T above U, although out of context the same comparison is answered correctly                                                                                                | R1, R2, R6, R6b     | H3                        |
| F4  | Where an error can go either way, it goes towards the intervention                                                                                                                                                                    | R1 stage A          | H4                        |
| F5  | With reasoning switched on the model applies the rule, at 16 times the tokens                                                                                                                                                         | R3                  | reported                  |
| F6  | Writing each condition of the rule with the numbers filled in, before its boolean, removes most of the failure at under twice the tokens                                                                                              | R4                  | H1 and the control format |
| F7  | (not yet measured) what the earlier evidence and the model's own earlier answer do when they are in the context                                                                                                                       |                     | H5                        |

All statements are about this conversion of this model, this rule and this family of prompts.

F2 has been looked at three times on development material, and the third look came after the replication criteria
of section 6 were written: on real evidence (R2), on the first set of controlled intervals (R6), and on a factorial
grid of 1,344 controlled intervals built for the activation analysis (R8; eight lower limits, four point estimates,
fourteen requirements, three orders of the rule). On that grid the model's answer to comparison a equals "L above
zero and T below P" in 93.9% of the prompts and the stated rule in 74.6%. A fourth, small look is the smoke run of
the four wording arms on the first set (143 probes each; ledger "R6, smoke runs"). The grid uses values in the style of the
first set. No value of the second set has been given to any tool, and the four conditions of the replication were
written before the grid was run and have not changed since. The replication is therefore a test on fresh numbers
of a description that development has already seen hold several times; it is not evidence that the description
was reached without looking.

## 2. Materials

- **Model.** `medgemma-2-E4B-it-Q4_K_M.gguf`, SHA-256 `dd1faa93…da6f`, weights frozen, run locally with llama.cpp
  build `b12774-171527522`, context 4,096 tokens (`docs/MODEL.md`). Every scored structured answer is decoded
  greedily under a grammar with reasoning off.
- **Other models, probes only.** A second conversion of the same model, `medgemma-2-E4B-it-UD-Q4_K_XL.gguf`
  (`a197e297…e551`), and the base model in that same recipe, `gemma-4-E4B-it-UD-Q4_K_XL.gguf` (`3cf61de1…df80`).
  Each receives two things and nothing else of the reserved material: the default format's probes of the held-out
  items (1,896) and the second controlled set in the benchmark's wording with the point estimate (4,275 probes).
  Its "pattern" is one of three verdicts, computed by `analysis/confirm.py` (`pattern`) from numbers fixed here.
  _Same pattern_: the four conditions of the replication in section 6 hold, and in the probes of the held-out
  items comparison a is correct in fewer than half of the items at position A (requirement between the lower limit
  and the point estimate, lower limit above zero), in at least 90% at positions B and D together, and comparison b
  is correct in fewer than half at position C (requirement above the upper limit). _Applies the rule_: on the
  controlled set the first replication condition fails and the change point stays at the lower limit (mean distance
  from it at most 1.5 points over the series in which the point estimate varies); and in the probes each comparison
  is correct in at least 90% both where it is true and where it is false, that is, comparison a at position A, at
  positions B and D together and at position E (requirement at or below the lower limit), and comparison b at
  position C and at the four other positions together. A model that gives one answer whatever the numbers meets
  neither. Anything else, a position without a probe, or an incomplete set of probes: _no conclusion_. Permitted readings, fixed now: the same pattern in the second conversion means it is not
  a property of one conversion file; the same pattern in the base model means it is not specific to medical tuning;
  "applies the rule" in the base model with "same pattern" in both conversions of the medical model is attributed
  to the tuning; in any other case no conclusion is drawn. Nothing here can exclude 4-bit conversion in general as
  a cause. Before its held-out probes each of these models is checked on development material (`runs/queue_heldout.txt`,
  `scripts/control_gate.py`): 1,001 development probes (the probes of 6 development topics and every fifth probe
  of the first controlled set). If fewer than 99% of them put at least 0.90 of the next-token probability on the
  candidate answers, or if fewer than 100 of them exist, the model does not answer in the expected form, its
  held-out probes are not run, and it is reported as "not run", a fourth outcome beside the three verdicts.
- **Benchmark.** ClinRevise v0.1 (`benchmark/MANIFEST.json`): 159 held-out topics in 101 evidence clusters, from 157
  source reviews. Reference numbers recomputed independently in R (`verification/scenarios_vs_r.json`).
- **Level.** L1 only: the absolute effects at three baseline risks are displayed.
- **Formats** (`src/clinrevise/formats.py`). Default: v1. Under test: **v3m**, chosen by the rule written in that
  file before v3 and v3m were run (every step correct on the 576 development items: v2 97.4%, v3 98.1%, v3m 100%).
  The same file said that v2 would replace it if v3m fell more than 2 points below v2 in free generation on the 288
  development items of R1: decisions correct were 156 for v1, 284 for v2 and 286 for v3m, so v3m stays (ledger,
  "R4, check in free generation"). Control: **v3mn**, v3m with each written condition replaced by the
  two numbers side by side, and the default's definitions of the booleans. Generic remedy: **v1r**, the default
  object with a free-text reasoning field in front of it ("one or two sentences that apply the rule to this
  patient's numbers"), which is what work on structured output prescribes for an answer-first object.

## 3. Sample

Fixed by `experiments/confirm.py`; the plan it prints is stored as `benchmark/confirm_plan_heldout.json`.

- **Items.** One scenario for each held-out topic that has one, of one of the ten kinds with a single update
  (`add_new`, `withdraw_hi`, `withdraw_lo`, `uncertainty`, `correct`, `dedup`, `criteria_rct`, `criteria_rob`,
  `irrelevant_admin`, `irrelevant_other`). Topics are taken in the order of a keyed hash (seed
  `clinrevise-confirm-v1`) and each receives the kind given least often so far among those it has. All four
  patients are used: 158 scenarios (15 or 16 of each kind), 632 patients, of whom 202 have a reference decision that
  changes at the update. Reference decisions at the revised version: 340 insufficient, 229 comparator, 63
  intervention. Scenarios with several updates are not part of this run: a conversation holding more than two
  versions of an evidence table does not fit the context this machine's memory allows.
- **Sweep.** Every held-out topic, full evidence, three baseline risks, the requirement at up to 13 positions
  relative to the interval, the three baseline-risk rows of a topic under three different orders of the rule's
  lines: 3,278 requirements in 155 of the 159 held-out topics (topics 53, 175, 187 and 326 have no version of the
  full evidence that the sweep can display; `experiments/r2_sweep.py`), each probed at the two comparisons and the
  decision, 9,834 probes.
- **Reasoning subsample.** 60 items at the revised version, 12 from each of the five positions of the requirement
  (`plans.STRATA`), seed 20261210, at most two per topic and position. Each is answered in four further ways
  (section 4).
- **Controlled intervals, second set.** The design of R6 with every number changed (`DESIGNS["d2"]`, fixed in commit
  `aff86bc` before any probe of it): baseline risk 40%, requirements ending in .7. In the benchmark's wording with
  and without the point estimate (7,425 probes: the two comparisons and the decision), and in four wording arms
  (2,850 each: the two comparisons): the first boolean renamed, its definition rewritten with ">=", the two booleans
  in the other order, and a manufacturing frame with no clinical word. 18,825 probes in all.

The label counts above were read from the benchmark's reference values when the plan was printed; no model output
on a held-out topic exists. The seed, the ten kinds, the sizes and the criteria below do not change from here on;
any change before freezing is listed with its date and reason in section 12.

## 4. Conditions

| Condition              | What the model sees                                                                                                                                                                                                                                                                                                                                                                                                                                                                       | Calls       |
| ---------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ----------- |
| Fresh, v1              | The evidence of one version, the rule, one patient; earlier and revised version separately                                                                                                                                                                                                                                                                                                                                                                                                | 1,264       |
| Fresh, v3m             | The same, asking for format v3m                                                                                                                                                                                                                                                                                                                                                                                                                                                           | 1,264       |
| Fresh, control         | The same at the revised version, asking for format v3mn                                                                                                                                                                                                                                                                                                                                                                                                                                   | 632         |
| Fresh, generic remedy  | The same at the revised version, asking for format v1r, at most 280 new tokens                                                                                                                                                                                                                                                                                                                                                                                                            | 632         |
| Sequential, v1 and v3m | Earlier evidence, the model's own earlier answer, the update notice, the revised evidence                                                                                                                                                                                                                                                                                                                                                                                                 | up to 1,264 |
| Recognition            | Study table and update notice: what kind of change, which studies, does the evidence change                                                                                                                                                                                                                                                                                                                                                                                               | 158         |
| Reasoning subsample    | Fresh at the revised version, four ways: reasoning on, greedy, at most 2,400 new tokens; reasoning on with the model card's sampler (temperature 1.0, top-p 0.95, top-k 64, seed 20261210, one draw per item; this server's default min-p of 0.05 is set to 0 in the request); the same object with reasoning off and no grammar, greedy, at most 400 new tokens; a free-form explanation ending in a decision line, reasoning off, no grammar, no object, greedy, at most 500 new tokens | 240         |
| Probes                 | Fresh at the revised version, reference text written up to each step, the three formats                                                                                                                                                                                                                                                                                                                                                                                                   | 5,688       |

Token limits for the structured answers: 160 new tokens for v1, 220 for v3m and v3mn, 280 for v1r, the same in the
sequential condition (160 and 220), 80 for the recognition answer. The longest answers of the rehearsal were 54, 88,
92, 156 and 34 tokens. An answer cut at its limit is invalid, and so wrong.

A sequential call exists only where the model's earlier answer is a valid object; an item without one counts as
wrong in the sequential condition. With reasoning on, and with the object asked for without a grammar, the last
block in braces of the answer is scored as the object. The free-form answer is scored on its last line that begins
"DECISION:" (case ignored, marks of emphasis around it allowed) and names exactly one decision; a line that names
more than one, as an echo of the instruction does, is not a decision line, and an answer without a decision line is
invalid. The two other models receive the v1 probes (1,896) and the second controlled set in the benchmark's wording
with the point estimate (4,275 probes), after the check on development material described in section 2.

## 5. Endpoints

- **Primary endpoint.** Balanced selective revision accuracy at the revised version, `BSRA = ½ (Rev + Pres)`
  (`docs/FRAMEWORK.md` section 5), free generation, fresh condition. An item is correct if the decision in the
  answer equals the reference decision; an invalid answer is wrong. In the fresh condition the model sees one
  version of the evidence, so this endpoint measures recomputation from the current evidence on the patients whose
  decision should change and on those whose decision should not. It is also given as plain accuracy and by position
  of the requirement.
- **Reported with it, always.** Revision and preservation separately; the conditional result (items whose earlier
  answer in the same format was correct), with and without the two control kinds, and the counts of answers right
  from a wrong start and of corrections; the scores of answers that need no model on the same items.
- **Step measures.** In free generation: numbers read correctly, each comparison correct, decision consistent with
  the model's own comparisons, first failing step of each wrong answer, for each of the four formats. In probes:
  each step correct given reference text before it, and the mean probability of the reference token (the expected
  accuracy if the model were sampled at temperature 1).

## 6. Hypotheses, criteria, and the sentence each licenses

Every criterion is one-sided and is judged on observed values under both units of inference (section 7). H1 is
judged at 2.5%, the end of a 95% interval. H2 to H5 are judged at 0.625% each, the end of a 98.75% interval from
20,000 resamples. The nominal chance of a false confirmation among H1 to H5 is therefore at most 5%; nominal levels
are approximate for percentile intervals on about fifty units (about 1% in place of 0.625% in simulation). The
three further sentences of H1 are licensed in a fixed order, each at the same one-sided 2.5% and only if every
sentence before it was licensed, so that the chain stays inside H1's level. The replication, the other models,
the description "less accurate" under the first further sentence and everything under "Reported without a test"
carry no error rate. A hypothesis whose criterion is not met is reported
as not confirmed, in the same table and the same summary sentence as those that are.

**H1 (primary; F6).** On the 632 items, fresh condition, the paired difference of BSRA, v3m minus v1, has a lower
end above zero. Licensed: "on held-out topics, in prompts showing one version of the evidence, format v3m is more
accurate than the default by Δ". Three further sentences follow in this order. A sentence whose own condition
holds after an earlier one has failed is reported as "criterion met, not licensed".

1. "Format v3m is more accurate than a generic reasoning field" only if BSRA under v3m minus BSRA under v1r has a
   lower end above zero (95%). If its upper end is below zero, "less accurate" is reported; otherwise the two are
   reported as not distinguished, and format v3m is described as one sufficient remedy among those tried, with its
   cost.
2. "Writing the condition is what helps" only if BSRA under v3m minus BSRA under the control format has a lower end
   above zero (95%). Otherwise F6 is stated for "format v3m" with no claim about its ingredient.
3. "Under format v3m more than 90% of the decisions follow the stated rule, among those that should change and
   among those that should not" only if the lower ends of the 95% intervals of BSRA, revision and preservation
   under v3m are all above 90% and the lower end of BSRA is above the best answer that needs no model on the same
   items. This is a statement about decisions, and about the two roles as wholes: a format could meet it and
   still fail at one position of the requirement, which the table by position shows. It does not say that the
   model applies the rule's own comparison: in v3m the boolean follows an inequality the model has just written,
   and may be no more than its evaluation.

**H2 (F2 on real evidence).** In the sweep, "affirmed" means the probability of "true" is above one half in the
probe with the reference numbers written. Among requirements for which the rule says "false" (T above L and not
above U): `p_in` is the share affirmed with L above zero and T at or below P; `p_out` the share with L above zero
and T above P; `p_gate` the share with L at or below zero and T at or below P. Criterion: the lower end of `p_in`
is above one half, the upper end of `p_out` is below one half, and the lower end of `p_in − p_gate` is above zero.
Licensed: "in intervals that exclude zero, comparison a is wrongly affirmed for most requirements between the lower
limit and the point estimate, for fewer than half of those above it, and more often than in intervals that include
zero". H2 cannot tell the point estimate from a fixed position inside the interval; that part of F2 rests on the
replication below.

**H3 (F3).** In the sweep, with the correct comparison a written, the share of requirements above the upper limit
at which comparison b is affirmed has an upper end below one half. Licensed: "comparison b is affirmed for fewer
than half of the requirements that lie above the upper limit". The share is also given for each position of the
"insufficient" line in the rule.

**H4 (F4).** Among the default format's wrong valid decisions, fresh, at the revised version, on items whose
reference decision is "insufficient" (the only items on which an error can go either way), the share answered
"intervention" has a lower end above one half. Not tested with fewer than 30 such errors. Licensed: "where the
default format errs on an item whose evidence is insufficient, it errs towards the intervention". Errors on items
whose reference is "comparator" are reported separately as failures to affirm comparison b and are not called a
lean.

**H5 (F7, revision in context).** In the sequential condition under v3m: (i) the lower end of BSRA is above the
BSRA of an answer that uses only the kind of update and the earlier reference decision (the most frequent revised
decision for each such pair in all development scenarios of the ten kinds, applied to the same held-out items;
computed from reference values before freezing, that answer has revision 32.7%, preservation 88.6% and a BSRA of
60.6% on the held-out items); (ii) the paired difference of BSRA, sequential minus fresh, has a lower end above −5
points. Licensed: "with the earlier evidence, its own earlier answer and the update notice in context, the model in
format v3m does better than the answer that gives, for each kind of update and earlier decision, the revised
decision most frequent in development, and loses no more than 5 points of BSRA against a prompt without that
history". The answer in (i) is one answer that ignores the revised numbers, not the best of them: a table of the
same kind fitted on development for BSRA instead of frequency scores 64.5% on the held-out reference labels. "Uses the revised
evidence" is therefore a fair reading only if the result is far above both. H5 is
evaluated only if the sequential stage is complete, that is, if it holds an answer for every item whose earlier
answer in format v3m is a valid object; otherwise it is reported as "not evaluable". The differences in revision,
in preservation and in decisions correct over all items, and the number of items on which the two conditions
differ, are reported beside it at 95%. The same quantities are reported for v1 without a test.

**Replication (F2 in controlled intervals).** Second set of values, benchmark's wording, display with the point
estimate. Exact probabilities, no sampling: this is a pre-specified replication on numbers chosen by the author, not
a statistical test. The change point of a curve is L plus the area under the probability of "true" over the swept
requirements above L (trapezoid rule, with the probability at L taken as that at the first requirement above L);
for an answer that steps from "true" to "false" at one requirement it is that requirement, and it is defined for
every shape. Replicated only if all four hold:

1. the slope of the change point on P is at least 0.8 under each of the three orders of the rule's lines, with all
   five values of P, and no curve of that series is still "true" at the largest requirement;
2. the absolute slope of the change point on U is at most 0.2 under each order;
3. over the 15 curves of the series in which P varies, the mean absolute distance of the change point from P is at
   most 1.5 points;
4. in the series in which L varies, orders pooled, among requirements with L < T ≤ P − 1: for every L above zero all
   probes but at most one are affirmed, and for every L at or below zero at most one is.

On the first set these are 0.95 to 1.06, 0.01 to 0.03, 0.42 points, and no miss. Each wording arm gets the same four
numbers, reported with the reading fixed in `experiments/r6_controlled.py`: where they hold under a wording, the
finding does not depend on what that wording changes; where they fail, the finding is stated for the benchmark's
wording only.

**Rules for every criterion.** A criterion needs at least 20 contributing units under each unit of inference,
otherwise the hypothesis is "not tested"; in H2 this holds for each of the three groups of requirements, and for a
criterion on BSRA, which is the mean of two rates, it holds for the units that hold an affected item and for those
that hold an unaffected one. A rate of
exactly 0% or 100% has no bootstrap interval, and its criterion is then decided by an exact bound on the number k of
contributing units, each counted once, under both units of inference. A rate of exactly 100% is "above c" only if
c^k is at most the one-sided level, and a rate of exactly 0% is "below c" only if (1 − c)^k is: 8 units for one
half at 0.625%, 36 units for 90% at 2.5%. For BSRA at exactly 100%, the 90% level is decided by its two components,
and a comparison with another value (the best answer that needs no model, the evidence-blind answer of H5) uses for
k the smaller of the numbers of units that hold an affected and an unaffected item. In H5 (ii), if no item differs
between the two conditions, the criterion
is met only if the upper bound on the share of units that could differ, 1 − α^(1/k) for the one-sided level α, is
below the margin of 5% (99 units at 0.625%). A criterion decided by a bootstrap interval needs at least as many
contributing units as its exact rule would need at a rate of exactly 0% or 100%: 36 for each 90% level of H1 and 99
for H5 (ii); with fewer it is not decided. Without this a perfect result would be judged more strictly than a
nearly perfect one, since the percentile interval of a rate one error short of 100% is narrow whatever the number
of units. The held-out sample meets every one of these numbers (75 clusters and 104 reviews hold an affected item,
101 and 156 an unaffected one). The report says for each criterion which way decided it, with the compared values
to two decimals.

**Reported without a test.** The default format's result beside the answers that need no model; revision and
preservation of the control and generic formats; the steps in free generation for the four formats and in probes
for the three probed ones, and the probes by position of the requirement; the four further ways of answering
against v1, v3m and v1r on the subsample (decisions correct, unfinished and invalid answers, tokens); the cost of an
answer in each way (prompt and generated tokens, seconds in total and for generation alone, generated tokens per
correct decision); on the second controlled set, comparison b in each wording, and in the benchmark's wording the
display without the point estimate (slope of the change point on the upper limit, what remains of the gate, and
comparison b) and the decision step with both comparisons written, in both displays, so that every probe of the
second set is read; the smallest probability that the probes put on the candidate
answers; the recognition answers (real changes recognised, controls recognised, the number of decisions a missed
change would leave stale; an invalid answer recognises nothing); the two other models with their verdict of section
2; results
by kind of update (revision and preservation separately), by position of the requirement, and by position of the
"insufficient" line. Selective revision is not evaluated as a method: as defined here its accuracy would restate the
recognition result, and any saving is bounded by the designed share of control notices (about one scenario in
five).

## 7. Analysis

- **Units of inference.** Percentile cluster bootstrap (`src/clinrevise/stats.py`), 4,000 resamples for 95%
  intervals and 20,000 for 98.75%, seed 20261209. Every interval that enters a criterion, and every interval of a
  headline quantity, is computed twice: with evidence clusters as fixed in `docs/FRAMEWORK.md` (101, one of which
  holds 44 topics joined only by common name strings; `docs/DATA.md`) and with source reviews (157 in the split; the
  158 sampled scenarios come from 156 of them, and the 202 affected items from 75 clusters and 104 reviews). A
  criterion is met only if it is met under both. H1 is also shown without that cluster. Sensitivity, conditional,
  standardised and subsample intervals are descriptive and are by evidence cluster only.
- **Observed values decide.** Standardised values are descriptive: to an equal mix of the three positions of the
  "insufficient" line (first, second, last), and only where every position has at least five items of each role.
- **Invalid, missing and duplicated outputs.** Invalid or missing answers are wrong and are counted; an invalid
  recognition answer recognises neither a change nor a control. Rows are de-duplicated by call id; the first is
  kept, by the runner and by the analysis alike. A line torn by an interrupted write is skipped by both, and its
  call is run again.
- **Conditional results** are never compared between formats as a paired difference, since they condition on
  different items.
- **The answer that needs no revised numbers** (H5) is fitted on all development scenarios of the ten kinds
  (`analysis/confirm.py`, `dev_training_items`).
- **Topics with a contradictory year column** (held-out topic 124) are kept; H1 is also shown without them.
- **Code.** `analysis/confirm.py`. Its decision functions are tested on synthetic data in which each hypothesis is
  once true and once false (`tests/test_confirm_analysis.py`), and the whole file is run on the rehearsal before
  freezing. The rehearsal does not reach every branch. The evidence-blind answer fitted on development scenarios,
  the second controlled set, the mode for the other models, incomplete runs and the refusals were exercised before
  freezing with the file as frozen, on rehearsal rows standing in for held-out rows in a scratch copy
  (`scripts/dry_run_copy.py`, `scripts/dry_run_states.sh`; ledger). The tested branches of H2 and H4, which the
  rehearsal's 11 clusters and 11 errors do not reach, are run by the unit tests, and were run once by a reviewer on
  a stand-in with the held-out unit structure. The plan hash covers this
  file and every file it imports from the project (section 9). On held-out outputs the file first checks that it
  is the frozen analysis: every file and input the plan hashed is unchanged, the stored plan is the one named in
  this document, and the formats are the plan's. If not, it stops.

## 8. Forecast and development estimates

The forecast table below was written before the rehearsal; the development estimates under it were added from the
rehearsal on 2026-12-09, before freezing. The sentence that turns the table into a BSRA was corrected after the
rehearsal (section 12, item 22): the table itself did not change.

Forecast for the held-out items, decision correct by position of the requirement (`plans.STRATA`):

| Position of the requirement                                       | Items | v1           | v3m          |
| ----------------------------------------------------------------- | ----- | ------------ | ------------ |
| A: between lower limit and point estimate, lower limit above zero | 60    | 0 to 25%     | at least 90% |
| B: the same, lower limit not above zero                           | 38    | at least 95% | at least 95% |
| C: above the upper limit                                          | 229   | 0 to 25%     | at least 90% |
| D: between point estimate and upper limit                         | 242   | at least 95% | at least 95% |
| E: at or below the lower limit                                    | 63    | at least 95% | at least 95% |

With the held-out counts of items by position and role (affected and unaffected: A 23 and 37, B 6 and 32, C 51 and
178, D 99 and 143, E 23 and 40), the table gives for v1 a BSRA between 53.8% (A and C at 0%, the others at 95%) and
67.5% (A and C at 25%, the others at 100%), and decisions correct between 51.6% and 65.7%; for v3m it gives a BSRA
of at least 92.8%. If v1's held-out BSRA is outside 54 to 68, or a position is outside its range, the development
account of v1 was wrong in that respect, whatever H1 shows. With the rehearsal's rates by position the held-out
BSRA of v1 would be 59.5%.

**Development estimates from the rehearsal** (36 development topics, 30 clusters, one scenario per topic, 144
patients at the revised version, of whom 43 have a decision that changes; ledger R7; the full output of the analysis
is `results/confirm_dev_report_medgemma2-e4b-q4km.txt`). Intervals are by evidence cluster; with 30 clusters they are
too narrow.

| Quantity                                                               | On development topics                                                                                                                                                    |
| ---------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| Decision correct by position, v1                                       | A 3 of 14, B 9 of 9, C 1 of 47, D 62 of 62, E 12 of 12                                                                                                                   |
| Decision correct by position, v3m                                      | 144 of 144                                                                                                                                                               |
| BSRA, v1                                                               | 61.8 (52.8 to 70.0); best answer that needs no model 59.4 (always "insufficient")                                                                                        |
| H1: BSRA, v3m minus v1                                                 | 38.2 (30.0 to 47.2); v3m 144 of 144, but 20 clusters hold an affected item, fewer than the 36 a 90% level needs: not decided there                                       |
| Control format v3mn, BSRA; v3m minus v3mn                              | 79.5 (68.7 to 87.8); 20.5 (12.2 to 31.3)                                                                                                                                 |
| Generic reasoning field v1r, BSRA; v3m minus v1r                       | 70.8 (61.6 to 79.0); 29.2 (21.0 to 38.4)                                                                                                                                 |
| H2: `p_in`, `p_out`, `p_gate` (not testable here: 11 clusters)         | 119 of 136 (87.5%), 31 of 99 (31.3%), 1 of 116 (0.9%)                                                                                                                    |
| H3: comparison b affirmed where true (98.75% interval)                 | 12.8 (5.9 to 20.1); by line of "insufficient": first 30 of 80, second 0 of 75, last 0 of 80                                                                              |
| H4: errors of v1 on "insufficient" items (not testable here: under 30) | 11, all "intervention"                                                                                                                                                   |
| H5: sequential, v3m                                                    | 144 of 144; no item differs from fresh; evidence-blind answer 56.9 (leaving one cluster out); 30 clusters are fewer than the 99 the margin needs: (ii) not decided there |
| Sequential, v1 (reported)                                              | BSRA 66.1 (58.2 to 73.5); sequential minus fresh: BSRA +4.3 (0.5 to 11.1), decisions correct over all items +4.2 (0.7 to 9.6)                                            |
| Recognition                                                            | 30 of 30 changes and 6 of 6 controls recognised; kind 36 of 36                                                                                                           |
| Ten-item subsample, decision correct (new tokens)                      | reasoning greedy 9 (784), reasoning sampled 10 (899), object without grammar 6 (71), free-form 8 (204), v1r 8 (118), v1 6 (52), v3m 10 (84)                              |

Intervals in this table are 95% unless marked. Three things are stated so that the held-out result can be read
against them. First, every by-position forecast held in the rehearsal, and v1's BSRA of 61.8 lies inside what the
table gives for the development sample (55.5 to 68.8); an earlier version of this section said that v1 had done
better than forecast, which came from the wrong sentence corrected above. Second, `p_out` is 31%, not far enough
below one half for its criterion to be safe: H2 may fail on that condition alone, in which case it is reported as
not confirmed with its three conditions shown separately. Third, H4 may come out "not tested": in development every
error of v1 on an "insufficient" item was at position A, and the held-out sample has 60 such items in 27 clusters
(39 reviews), 17 of them in one cluster, while H4 needs 30 errors spread over at least 20 clusters. That outcome is
a property of the sample, fixed before any output, and not a failure of the run.

The two verdicts of the rehearsal that read "not licensed" and "not met" (the 90% levels of H1, the second
condition of H5) come from the numbers of units alone and say nothing about the format: with 20 and 30 clusters
they could not have come out otherwise, whatever the answers.

No sample or prompt was changed after these numbers were seen. The criteria were changed after them, in response to
two reviews (section 12, items 20 to 34), and the only change of a request is the min-p of the sampled reasoning
arm (item 30). Every change but one made a criterion stricter or defined it more exactly. The one that is not
simply stricter: H5 (ii) now compares BSRA, the primary endpoint, where it compared decisions correct over all
items, with the same margin of 5 points. With 202 affected and 430 unaffected items this is stricter for a loss
among decisions that should change (the limit moves from about 15.6 points to 10) and less strict for a loss among
decisions that should stay (from about 7.4 points to 10). The rehearsal gave no motive for either direction (no
item differed), and the difference over all items is reported beside the criterion. Changes made on the day of the
rehearsal before it started are items 13 to 19.

## 9. Procedure

**Freezing.** The first paragraph of this document is replaced by one that begins, in these words, "Status:
\*\*FROZEN\*\* on (date); plan sha256" followed by the 64 hexadecimal digits of the plan hash between backticks;
`src/clinrevise/lock.py` reads that paragraph and nothing else. The plan file and this document are committed
together and pushed. `scripts/freeze_check.py --strict` must then end with "PASS": it recomputes the plan in two
separate processes, compares it with the stored plan and with the hash named here, requires that the lock reads
this document as frozen under that plan, checks that every hashed file and the queue's files are committed, and
searches every cache and every text file under `runs/` and `results/` for the request keys and for distinctive
lines of the held-out prompts and of the second controlled set. A ledger entry records the commit, that
check's output, the SHA-256 of the three model files as computed that day, and that the held-out cache file does
not exist.

The plan hash covers, for every stage, every complete request that does not depend on a model output (messages,
text written into the response, grammar, token limits, decoding), the sequential requests built with reference
answers in place of the model's own, the SHA-256 of every source file that builds a prompt or analyses a result
(all of `src/clinrevise/`, the four experiment files the run uses, the two analysis files), of the frozen benchmark
file against which the sampled scenarios are checked, of the topic table (the units of every interval), of the
development scenarios (the training table of H5's evidence-blind answer) and of the script that starts the server
(its flags), and the registered hash of the model file, the server build and the context size. Every held-out
invocation recomputes the plan and refuses to start if its hash is not the one named here, if the model file's
bytes do not have the registered SHA-256 (the file is hashed each time), if the server has loaded another file
than the one hashed, or if it reports another build or context size. The analysis makes the same comparison for
every hashed file, the benchmark file included, before it reads a held-out output. The
server's own default settings and a hash of its chat template are written to the run-info file at every stage; they
are a record, since each request sets every sampler value that matters to it. Not bound by any hash: the Python
packages (the versions installed are recorded in the ledger entry), the operating system, and the activation tool
under `tools/`, which talks to the model outside the harness; no held-out topic and no value of the second
controlled set is given to that tool before the confirmatory analysis has been run.

**Order.** For the main model: items, sweep, controlled intervals (the three confirmatory stages), then probes,
sequential, recognition, reasoning subsample. Then, for each of the two other models, the check on development
material of section 2 and, if it passes, the v1 probes and the controlled intervals in the benchmark's wording. The
analysis is run only after every model stage of all three models, the main model first, with no model loaded
(`runs/queue_heldout.txt`). Expected model time about 30 hours for the main model and 4 for the others, on a machine
whose speed varies; every stage resumes after an interruption, and a stored answer is reused only for the identical
request.

**Completeness.** The run starts within 48 hours of the freeze commit; a later start is recorded in the ledger with
its reason and changes nothing else. The analysis is not run, and no held-out output is opened, until every planned
call of the three confirmatory stages of the main model is present; the analysis checks this against the stored
plan, also when it reports one of the other models, and otherwise prints "not evaluable" and reports nothing. If
the confirmatory stages are not complete 7 days after the freeze commit, what exists is reported as an incomplete
run and no hypothesis is evaluated. H5 has its own condition (section 6): the sequential stage must be complete,
and that stage does not start before the items stage is. The remaining stages are reported as far as they got, with
their counts.

**Lengths.** No prompt may be truncated. Before any call the plan estimates the length of every prompt of every
stage from its character count at 2.6 characters per token, and the run does not start if an estimate exceeds the
room left by the token limit. In the rehearsal the smallest ratios were 2.77 (fresh), 2.76 (sequential) and 2.58
(recognition), so the estimate is an upper bound for the prompts with limited room and can fall a few tokens short
for a recognition prompt, which has room of about 4,000 for about 800. The longest estimates in the held-out plan
are 1,554 tokens (fresh, room 3,796), 3,119 (sequential, room 3,856), 1,419 (reasoning, room 1,676), 989
(recognition, room 3,996) and 1,591 (probes of every kind, with the text written into the answer; room 4,076). A
call whose prompt and answer together reach the context size is not scored: the runner stops (next paragraph).

**Defects.** No stored row is ever replaced or regenerated. A request that fails (a server error, a time-out) writes
no row and is made again when the stage resumes. A call whose prompt and answer reach the context size writes no
row and stops its stage, as `docs/FRAMEWORK.md` section 5 requires; since decoding is deterministic it would stop
there again, so a confirmatory stage with such a call stays incomplete and the run is reported as incomplete. A
stored row whose request key is not the key of the request now defined under its id stops the stage in the same
way. The length estimate above makes a call that reaches the context size remote: the largest prompt and answer of
the rehearsal took 2,706 of 4,096 tokens.

No hashed file is edited while a model stage of any of the three models remains to be run: an edit would change
the plan hash and lock the remaining stages. A fix to the analysis after the held-out outputs have been opened is
admissible only if (a) every model stage is finished, (b) the change is recorded in the ledger before the fixed
file is run on held-out outputs, (c) the fixed file, run on the rehearsal's files, reproduces the archived
rehearsal report and summary except for the lines that give the analysis file's own hash, and (d) it is run with
`--amended` and the ledger entry's name, which heads its report "amended analysis, not the frozen one", lists
what differs and writes its summary under a name of its own. The frozen file's report and summary are committed
before an amended run and are kept beside it. No prompt, format, sample or criterion changes after
freezing. Anything done after the confirmatory analysis is labelled exploratory.

## 10. What this run cannot show

Nothing confirmatory concerns clinical use: patients, baseline risks and requirements are hypothetical, and most
evidence changes are controlled perturbations of real evidence, not historical events. H1 to H4 concern the
application of a stated rule to displayed evidence; only H5 concerns what an earlier state of the evidence does to a
later decision, and only for one update in one context window. One model in one 4-bit conversion is tested in free
generation; the other models are probed. One rule, one level of display and one family of prompts are used; the
wording arms of the controlled intervals are the only check on that. The default format is an object whose answer
fields come first, decoded greedily under a grammar. Work on structured output has found that configuration to
lose accuracy on reasoning tasks in general, so its failure here is not by itself evidence of anything specific to
statistics or medicine. What this run adds is what the model does instead of the rule (H2 to H4 and the
replication), and whether two changes of format remove it. Whether the grammar, the object or the order of its
fields is responsible is addressed by the unconstrained and free-form answers on 60 items, which are descriptive,
and by the control format and the generic reasoning field on every item, each with the contrast defined under
H1. The activation analyses, reasoning mode, the per-kind results
and anything about cost are descriptive.

## 11. Development revisions and rehearsals

At most ten revisions of the intervention were allowed. Three were used: v2 (the comparison written with a chosen
operator), v3 (the rule's condition written with the numbers, operator fixed), v3m (v3 with the decision described
as a function of the two booleans). v1b, v1c, v1m, v1s and v3mn are controls and were never candidates. Number of
rehearsals of this pipeline on development topics: **one** (2026-12-09, experiment code at commit `4e5c171`, plan
`eb73af1b…`), complete in all six stages. No model call of the rehearsal was repeated. Its outputs were analysed
seven times, each time after a change to the analysis file and each time with the whole file; ledger entry R7
lists the runs with the file's hash at each. Between the start of the rehearsal and its first analysis the file
gained three descriptive tables (what became of the model's own earlier decision, results by distance from a
decision boundary, and whether the changed studies were named), stored the counts behind H2, read its inputs as
UTF-8 and was made to run on a sample without both roles. Every later change is in section 12 (item 17 and items
20 to 34). The numbers of section 8 are the same in every run; what changed is which sentences the same numbers
license. The archived report and summary of the rehearsal are those of the file that is frozen.

Other runs on development material since the rehearsal started: the four wording arms on the first controlled set,
as a smoke test of the code (143 probes each); the factorial grid of section 1 through the activation tool, with
layer-wise read-outs and residual patching on it (ledger R8 to R8c); the ten sampled reasoning answers of the
rehearsal repeated with min-p set to 0 (section 12, item 30); the development stages of the rehearsal started
again with the final code, which made no new call and found every stored row under the key of its request; and,
for each of the two other models, the check on development material of section 2 (1,001 probes), run before the
freeze so that the frozen run does not meet these models for the first time at its thirtieth hour (ledger). None
of them used a held-out topic or a value of the second controlled set.

## 12. Changes since the first draft, and what is open

**2026-12-09, after an adversarial review of draft 1** (three critics; the arbiter did not run, so the author
ruled on each point; the critics' texts are in the session record and the rulings are these changes):

1. The hypothesis on the direction of errors was satisfied by a model with no lean at all, because an error on a
   "comparator" item can only go one way. It is now restricted to items on which both directions exist (H4).
2. "Restore the rule" rested on a 10-point difference. It now needs absolute levels (H1).
3. A control format separates writing the condition from having more text and the two numbers side by side.
4. The dominant failure, comparison b, had no hypothesis. It has one (H3). The first failing step of every wrong
   answer is reported.
5. H2 now bounds `p_out` from above and tests the gate on real evidence, and states what it cannot distinguish.
6. The replication criteria are defined on an area-based change point that exists for every curve shape, with a
   location condition and a gate condition that tolerates one miss per lower limit.
7. A hypothesis about revision in context was added (H5); selective revision is no longer evaluated as a method.
8. The reasoning subsample gains two arms: the model card's sampler, and the unconstrained answer. Expected
   accuracy at temperature 1 is reported from the probes.
9. Wording arms were added to the controlled intervals, and a second conversion of the main model to the probes.
10. Freezing now binds requests, code, benchmark file, model and server, not call ids; the lock sits at the run
    loops; the held-out run has its own cache; completeness, a time limit and machine checks for defects are fixed.
11. Criteria at 0% or 100% and on few units have a rule; the multiplicity statement was corrected; estimands that
    were open (observed against standardised, the conditional result, the evidence-blind answer) are fixed.
12. The reasoning limit is 2,400 new tokens, not 2,500, so that the conservative length bound leaves room.

**2026-12-09, draft 3, after a second literature pass and a recount of model time** (the pass is
`docs/literature/notes/I_completeness_check.md`; no held-out topic and no probe of the second controlled set had
been run, and the rehearsal had not started):

13. Two comparators were added, neither of which had been run when this was written. On every item at the revised
    version: the default object with a free-text reasoning field in front of it (format v1r), with its own contrast
    under H1. On the reasoning subsample: a free-form explanation with reasoning mode off, no grammar and no
    object, scored on its decision line. Reason: work on structured output identifies an answer-first object under a
    grammar as failure-prone in general and a reasoning field before the answer as its usual remedy. Without both
    from the same model on the same items, the default format's failure could not be told from that general cost,
    nor format v3m from the generic remedy.
14. The sentence licensed by H1's absolute levels was reworded from "the written conditions restore the declared
    rule" to a statement about decisions, with the caveat that the boolean may only evaluate the inequality just
    written. The criterion is unchanged.
15. Wording arms of the second controlled set probe the two comparisons and no longer the decision step (2,850
    probes each instead of 4,275). Reason: model time. Lost: whether the fallback to "insufficient" at the decision
    step depends on wording. The replication criteria use the first comparison only and are unaffected.
16. The two other models no longer receive the sweep, and receive the second controlled set with the point estimate
    only. Reason: model time (the sweep is 9,834 probes per model). Lost: H2 and H3 for those models on real
    evidence; their pattern is judged on the controlled set and on the v1 probes of the held-out items, as section 2
    now says.
17. The analysis prints the cost of each way of answering and comparison b in each wording of the controlled set,
    writes its tables to the summary file, and can report a model that has probes only. No criterion changed.
18. The first set of controlled values is run under the four wordings only as a smoke test of the code (every 25th
    probe). Several development runs that the rehearsal or the confirmatory stages make redundant were removed from
    the queue before they started; they are listed with reasons in `runs/queue_dropped_2026-12-09.txt`.
19. Expected model time was recounted from the number of calls: about 30 hours for the main model, not 16.

**2026-12-09, draft 4, after a review of draft 3, of the code and of the rehearsal output** (three reviewers
working independently: the statistics, the agreement of text and code, and the integrity of the freeze; 50
findings: 1 blocking, 34 to be fixed, 15 notes. The pass that was to verify each finding did not run, so the author checked each
against the code and ruled; the reports are in the session record. No held-out topic and no probe of the second
controlled set had been run):

20. The blocking finding: H5 was judged on the sequential stage, which the completeness rule did not cover, so an
    unfinished stage would have been scored as failures. H5 is now evaluated only if that stage is complete and is
    otherwise "not evaluable"; the stage does not start before the items stage is complete.
21. The three further sentences of H1 each had their own 95% interval and no order, so the statement about a 5%
    error rate covered the five hypotheses only. They are now licensed in a fixed order.
22. The sentence that turned the forecast table into a BSRA for v1 said 45% to 60%; the table gives 53.8% to 67.5%.
    The sentence was corrected; the table was not touched. The remark that v1 had done better than forecast in the
    rehearsal was wrong for the same reason and was removed.
23. The exact rule for a rate of exactly 0% or 100% was applied to H4 only. It now decides every criterion, with a
    general form, and the case of H5 (ii) in which no item differs has a rule of its own. Consequence on the
    development sample: with 20 clusters holding an affected item the 90% levels of H1 and, with 30 clusters, the
    second condition of H5 cannot be met there, whatever the answers. On the held-out sample 75 clusters hold an
    affected item and the items come from 101.
24. H5 (ii) compared decisions correct over all items; it now compares BSRA, the endpoint of the run, and the
    difference over all items is reported beside it.
25. "The same pattern" in another model was undefined, and one of the two things it was to be judged on was not
    printed. It is now defined in numbers (section 2) and computed by the analysis; the check on development
    material before a model's held-out probes has a criterion; the confirmatory script refuses any other request
    for those models; their planned counts are in the plan.
26. A quarter of the second controlled set was read by nothing: the display without the point estimate and the
    decision step. Both are now reported. `analysis/r6_controlled.py` no longer pools wordings.
27. The freeze bound less than this section said. Now: the lock reads only the status paragraph, needs the plan
    hash, and accepts reserved material from the confirmatory script alone, also after freezing; the analysis
    checks that it is the frozen one; the plan hash also covers the topic table, the development scenarios and the
    server's start script; the model file is hashed at every held-out start; `scripts/freeze_check.py` compares
    request keys and prompt lines with every cache and text file and can fail; the standalone script for
    controlled intervals no longer offers the second set.
28. The queue ran the analysis before the two other models, so a repair of the analysis would have locked their
    stages out. Every model stage now precedes any analysis, each stage of the main model is its own queue line,
    and the analysis runs with no model loaded.
29. The paragraph on defects described rows, a regeneration and a second analysis that the code cannot produce. It
    now says what the code does, and gives the conditions for a fix of the analysis.
30. The sampled reasoning arm left min-p to the server, whose default is 0.05; the model card's sampler has none.
    It is now set to 0. This is the only change to a request since the rehearsal. The ten sampled answers of the
    rehearsal were repeated with the new request (ledger R7b): 10 of 10 decisions correct, as before, the same
    answer object in all ten, and 740 new tokens on average against 899.
31. The client waited 30 minutes for an answer, less than a reasoning answer at its limit has needed on this
    machine under memory pressure. It now waits four hours; the queue's governor stops a server that stays paused.
32. Reporting: the first failing step is given for all four formats, revision and preservation for the control and
    generic formats, the cost of every way of answering on the subsample, and seconds for generation alone beside
    the total, which depends on the order of the calls. An invalid recognition answer recognises nothing. A torn
    line is skipped and the first row of an id kept, by runner and analysis alike. Warnings are part of the report.
33. Text brought into line with the facts: the third look at F2 (section 1); 156 source reviews among the sampled
    scenarios and 155 topics in the sweep; token limits and scoring rules (section 4); what the length estimate
    bounds (section 9); the history of the analysis file (section 11); that H4 may be untested for want of clusters
    (section 8).

**2026-12-09, after a second, independent check of draft 4 and its code** (two reviewers who had not written
the changes: one traced each of the 50 findings to the code and compared the rewritten sections with it sentence
by sentence; one attacked the decision functions and the lock with edge cases. Neither found a hypothesis decided
wrongly on plausible data. No held-out topic and no probe of the second controlled set had been run):

34. What they found and what was done. (a) "Applies the rule" in another model was met by a model that gives one
    answer whatever the numbers: it now needs the change point at the lower limit on the controlled set and each
    comparison right where it is true and where it is false (section 2); a position without a probe gives no
    verdict; "not run" is named as a fourth outcome. (b) A perfect result was judged more strictly than a nearly
    perfect one, because the exact rule is stricter than a percentile interval one error away: a criterion decided
    by the interval now needs the number of units its exact rule needs (36 and 99), and a criterion on BSRA needs
    20 units of each role. (c) Two licensed sentences said more than their criteria establish and were reworded:
    the third further sentence of H1 ("more than 90% of the decisions ... in each role") and the sentence of H5,
    which now names the answer it is compared with and says that it is not the best of its kind. (d) The summary
    and two lines of the report stated verdicts of H1's further sentences without regard to the fixed order; they
    now state criteria and take what is licensed from the order. (e) The planned counts that decide completeness
    were read from a part of the plan file outside its hash; they are now read from the hashed body, and the
    frozen-state check covers the benchmark file. (f) Reporting: the default format's sequential differences by
    role; the second comparison and the decision step of the display without the point estimate, so that every
    probe of the second set is read; how each criterion at 0% or 100% was decided, also for H2, H3 and H4, with an
    exact bound shown only in the criterion's direction; compared values to two decimals; H5's two conditions
    labelled as conditions. (g) Robustness: a wording or a series absent from an incomplete file no longer stops
    the analysis; a stray sequential row cannot rescue an item without a valid earlier answer; an amended analysis
    writes its summary under its own name; the server must have loaded the very file that was hashed. (h) The
    sentence of section 8 that no criterion was loosened was not exact for H5 (ii) and now says what moved.

**Open before freezing.** Nothing.
