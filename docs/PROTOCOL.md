# Confirmatory protocol

Status: **DRAFT 3, not frozen.** No held-out topic and no probe of the second set of controlled values has been
shown to a model. The document becomes binding when this line reads frozen and names the hash of the plan printed
by `experiments/confirm.py --split heldout --stage plan`. Until then both run loops of the harness refuse held-out
topics and the second controlled set (`src/clinrevise/lock.py`). Section 12 lists what changed after an adversarial
review of the first draft and what is still open.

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

## 2. Materials

- **Model.** `medgemma-2-E4B-it-Q4_K_M.gguf`, SHA-256 `dd1faa93…da6f`, weights frozen, run locally with llama.cpp
  build `b12774-171527522`, context 4,096 tokens (`docs/MODEL.md`). Every scored structured answer is decoded
  greedily under a grammar with reasoning off.
- **Other models, probes only.** A second conversion of the same model, `medgemma-2-E4B-it-UD-Q4_K_XL.gguf`
  (`a197e297…e551`), and the base model in that same recipe, `gemma-4-E4B-it-UD-Q4_K_XL.gguf` (`3cf61de1…df80`).
  The "pattern" is judged on two things: the four numbers of the replication in section 6 on the second controlled
  set, and the step accuracies of the default format on the held-out items by position of the requirement.
  Permitted readings, fixed now: the same pattern in the second conversion means it is not a property of one
  conversion file; the same pattern in the base model means it is not specific to medical tuning; a different
  pattern in the base model, with the two conversions of the medical model agreeing, is attributed to the tuning; in
  any other case no conclusion is drawn. Nothing here can exclude 4-bit conversion in general as a cause.
- **Benchmark.** ClinRevise v0.1 (`benchmark/MANIFEST.json`): 159 held-out topics in 101 evidence clusters, from 157
  source reviews. Reference numbers recomputed independently in R (`verification/scenarios_vs_r.json`).
- **Level.** L1 only: the absolute effects at three baseline risks are displayed.
- **Formats** (`src/clinrevise/formats.py`). Default: v1. Under test: **v3m**, chosen by the rule written in that
  file before v3 and v3m were run (every step correct on the 576 development items: v2 97.4%, v3 98.1%, v3m 100%;
  the check in free generation is in section 8). Control: **v3mn**, v3m with each written condition replaced by the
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
  lines: 9,834 probes.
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

| Condition              | What the model sees                                                                                                                                                                                                                                                                                                                                                                                    | Calls       |
| ---------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ | ----------- |
| Fresh, v1              | The evidence of one version, the rule, one patient; earlier and revised version separately                                                                                                                                                                                                                                                                                                             | 1,264       |
| Fresh, v3m             | The same, asking for format v3m                                                                                                                                                                                                                                                                                                                                                                        | 1,264       |
| Fresh, control | The same at the revised version, asking for format v3mn | 632 |
| Fresh, generic remedy | The same at the revised version, asking for format v1r, at most 280 new tokens | 632 |
| Sequential, v1 and v3m | Earlier evidence, the model's own earlier answer, the update notice, the revised evidence                                                                                                                                                                                                                                                                                                              | up to 1,264 |
| Recognition            | Study table and update notice: what kind of change, which studies, does the evidence change                                                                                                                                                                                                                                                                                                            | 158         |
| Reasoning subsample | Fresh at the revised version, four ways: reasoning on, greedy, at most 2,400 new tokens; reasoning on with the model card's sampler (temperature 1.0, top-p 0.95, top-k 64, seed 20261210); the same object with reasoning off and no grammar, greedy, at most 400 new tokens; a free-form explanation ending in a decision line, reasoning off, no grammar, no object, greedy, at most 500 new tokens | 240 |
| Probes                 | Fresh at the revised version, reference text written up to each step, the three formats                                                                                                                                                                                                                                                                                                                | 5,688       |

A sequential call exists only where the model's earlier answer is a valid object; an item without one counts as
wrong in the sequential condition. The free-form answer is scored on its last line that begins "DECISION:" and names
one decision; an answer without such a line is invalid. The two other models receive the v1 probes (1,896) and the
second controlled set in the benchmark's wording with the point estimate (4,275 probes).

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
  the model's own comparisons, first failing step of each wrong answer. In probes: each step correct given
  reference text before it, and the mean probability of the reference token (the expected accuracy if the model
  were sampled at temperature 1).

## 6. Hypotheses, criteria, and the sentence each licenses

Every criterion is one-sided and is judged on observed values under both units of inference (section 7). H1 is
judged at 2.5%, the end of a 95% interval. H2 to H5 are judged at 0.625% each, the end of a 98.75% interval from
20,000 resamples. The nominal chance of any false confirmation is at most 5%; nominal levels are approximate for
percentile intervals on about fifty units (about 1% in place of 0.625% in simulation). A hypothesis whose criterion
is not met is reported as not confirmed, in the same table and the same summary sentence as those that are.

**H1 (primary; F6).** On the 632 items, fresh condition, the paired difference of BSRA, v3m minus v1, has a lower
end above zero. Licensed: "on held-out topics, in prompts showing one version of the evidence, format v3m is more
accurate than the default by Δ". Three further sentences have their own conditions:

- "under format v3m the decisions follow the stated rule" only if, in addition, the lower ends of the 95% intervals
  of BSRA, revision and preservation under v3m are all at or above 90% and BSRA is above the best answer that needs
  no model on the same items. This is a statement about decisions. It does not say that the model applies the
  rule's own comparison: in v3m the boolean follows an inequality the model has just written, and may be no more
  than its evaluation;
- "writing the condition is what helps" only if BSRA under v3m minus BSRA under the control format has a lower end
  above zero (95%). Otherwise F6 is stated for "format v3m" with no claim about its ingredient;
- "format v3m is more accurate than a generic reasoning field" only if BSRA under v3m minus BSRA under v1r has a
  lower end above zero (95%); "less accurate" if its upper end is below zero; otherwise the two are reported as not
  distinguished, and format v3m is described as one sufficient remedy among those tried, with its cost.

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
decision for each such pair in all development scenarios of the ten kinds, applied to the same held-out items);
(ii) the paired difference in decisions correct, sequential minus fresh, has a lower end above −5 points. Licensed:
"with the earlier evidence, its own earlier answer and the update notice in context, the model in format v3m uses
the revised evidence and is not disturbed by that history by more than 5 points". The same two quantities are
reported for v1 without a test.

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
otherwise the hypothesis is "not tested". A rate of exactly 0% or 100% has no bootstrap interval; the criterion is
then decided by the exact one-sided binomial bound on the number of contributing units, each counted once (k units
all on one side have probability 0.5^k under a rate of one half).

**Reported without a test.** The default format's result beside the answers that need no model; the steps in free
generation and in probes for the three formats; the four further ways of answering against v1, v3m and v1r on the
subsample (decisions correct, unfinished and invalid answers, tokens); the cost of an answer in each way (prompt and
generated tokens, seconds, generated tokens per correct decision); comparison b in each wording of the controlled
set; the recognition answers (real changes recognised,
controls recognised, and the number of decisions a missed change would leave stale); the two other models; results
by kind of update (revision and preservation separately), by position of the requirement, and by position of the
"insufficient" line. Selective revision is not evaluated as a method: as defined here its accuracy would restate the
recognition result, and any saving is bounded by the designed share of control notices (about one scenario in
five).

## 7. Analysis

- **Units of inference.** Percentile cluster bootstrap (`src/clinrevise/stats.py`), 4,000 resamples for 95%
  intervals and 20,000 for 98.75%, seed 20261209. Every interval is computed twice: with evidence clusters as fixed
  in `docs/FRAMEWORK.md` (101, one of which holds 44 topics joined only by common name strings; `docs/DATA.md`) and
  with source reviews (157). A criterion is met only if it is met under both. H1 is also shown without that cluster.
- **Observed values decide.** Standardised values are descriptive: to an equal mix of the three positions of the
  "insufficient" line (first, second, last), and only where every position has at least five items of each role.
- **Invalid, missing and duplicated outputs.** Invalid or missing answers are wrong and are counted. Rows are
  de-duplicated by call id; the first is kept.
- **Conditional results** are never compared between formats as a paired difference, since they condition on
  different items.
- **The answer that needs no revised numbers** (H5) is fitted on all development scenarios of the ten kinds
  (`analysis/confirm.py`, `dev_training_items`).
- **Topics with a contradictory year column** (held-out topic 124) are kept; H1 is also shown without them.
- **Code.** `analysis/confirm.py`. Its decision functions are tested on synthetic data in which each hypothesis is
  once true and once false (`tests/test_confirm_analysis.py`), and the whole file is run on the rehearsal before
  freezing. The plan hash covers this file and every file it imports from the project (section 9).

## 8. Forecast and development estimates

The forecast below was written before the rehearsal; the development estimates under it were added from the
rehearsal on 2026-12-09, before freezing.

Forecast for the held-out items, decision correct by position of the requirement (`plans.STRATA`):

| Position of the requirement                                       | Items | v1           | v3m          |
| ----------------------------------------------------------------- | ----- | ------------ | ------------ |
| A: between lower limit and point estimate, lower limit above zero | 60    | 0 to 25%     | at least 90% |
| B: the same, lower limit not above zero                           | 38    | at least 95% | at least 95% |
| C: above the upper limit                                          | 229   | 0 to 25%     | at least 90% |
| D: between point estimate and upper limit                         | 242   | at least 95% | at least 95% |
| E: at or below the lower limit                                    | 63    | at least 95% | at least 95% |

With these counts the forecast is a BSRA of about 45% to 60% for v1 and above 90% for v3m. If v1's held-out result
is far from this, the development account of v1 was wrong, whatever H1 shows.

**Development estimates from the rehearsal** (36 development topics, 30 clusters, one scenario per topic, 144
patients at the revised version, of whom 43 have a decision that changes; ledger R7; the full output of the analysis
is `results/confirm_dev_report_medgemma2-e4b-q4km.txt`). Intervals are by evidence cluster; with 30 clusters they are
too narrow.

| Quantity                                                               | On development topics                                                                   |
| ---------------------------------------------------------------------- | --------------------------------------------------------------------------------------- |
| Decision correct by position, v1                                       | A 3 of 14, B 9 of 9, C 1 of 47, D 62 of 62, E 12 of 12                                  |
| Decision correct by position, v3m                                      | 144 of 144                                                                              |
| BSRA, v1                                                               | 61.8 (52.8 to 70.0); best answer that needs no model 59.4 (always "insufficient")       |
| H1: BSRA, v3m minus v1                                                 | 38.2 (30.0 to 47.2); absolute levels of v3m all 100                                     |
| Control format v3mn, BSRA; v3m minus v3mn                              | 79.5 (68.7 to 87.8); 20.5 (12.2 to 31.3)                                                |
| Generic reasoning field v1r, BSRA; v3m minus v1r                       | 70.8 (61.6 to 79.0); 29.2 (21.0 to 38.4)                                                |
| H2: `p_in`, `p_out`, `p_gate` (not testable here: 11 clusters)         | 119 of 136 (87.5%), 31 of 99 (31.3%), 1 of 116 (0.9%)                                   |
| H3: comparison b affirmed where true                                   | 12.8 (5.9 to 20.1); by line of "insufficient": first 30 of 80, second 0 of 75, last 0 of 80 |
| H4: errors of v1 on "insufficient" items (not testable here: under 30) | 11, all "intervention"                                                                  |
| H5: sequential, v3m                                                    | 144 of 144; sequential minus fresh 0.0; evidence-blind answer 56.9                      |
| Sequential, v1 (reported)                                              | BSRA 66.1 (58.2 to 73.5); sequential minus fresh +4.2 (0.7 to 9.6)                      |
| Recognition                                                            | 30 of 30 changes and 6 of 6 controls recognised; kind 36 of 36                          |
| Ten-item subsample, decision correct (new tokens)                      | reasoning greedy 9 (784), reasoning sampled 10 (899), object without grammar 6 (71), free-form 8 (204), v1r 8 (118), v1 6 (52), v3m 10 (84) |

Two things in these estimates differ from the forecast and are stated so that the held-out result can be read
against them. v1 did better than forecast (61.8 against 45 to 60), because this sample has fewer patients above the
upper limit than the two kinds of scenario used earlier. And `p_out` is 31%, not far enough below one half for its
criterion to be safe: H2 may fail on that condition alone, in which case it is reported as not confirmed with its
three conditions shown separately.

No criterion, sample or prompt was changed after these numbers were seen. Changes made on the day of the rehearsal
(section 12, items 13 to 19) were all made before it started.

## 9. Procedure

**Freezing.** The status line is set to frozen with the date and the plan hash; the plan file and this document are
committed together; a ledger entry records the commit, that no file under `runs/` contains a held-out id or an id of
the second controlled set, and that the held-out cache file does not exist. The plan hash covers, for every stage,
every complete request that does not depend on a model output (messages, text written into the response, grammar,
token limits, decoding), the sequential requests built with reference answers in place of the model's own, the
SHA-256 of every source file that builds a prompt or analyses a result (all of `src/clinrevise/`, the four
experiment files the run uses, the two analysis files), the SHA-256 of the frozen benchmark file, against which the
sampled scenarios are checked, and the model file, server build and context size. The run recomputes the hash and
refuses to start if it differs, or if the server reports another build or context size. A change to any of these
after freezing therefore stops the run; it cannot pass unnoticed.

**Order.** For the main model: items, sweep, controlled intervals (the three confirmatory stages), then probes,
sequential, recognition, reasoning subsample. Then, for each of the two other models, after a short run on
development material to check that it answers in the expected form: v1 probes, controlled intervals in the
benchmark's wording. Expected model time about 30 hours for the main model and 4 for the others, on a machine whose
speed varies; every stage resumes after an interruption, and a stored answer is reused only for
the identical request.

**Completeness.** The run starts within 48 hours of freezing. The analysis is not run, and no held-out output is
opened, until every planned call of the three confirmatory stages is present; the analysis checks this against the
stored plan and otherwise prints "not evaluable". If the confirmatory stages are not complete 7 days after freezing,
what exists is reported as an incomplete run and no hypothesis is evaluated. The other stages are reported as far as
they got, with their counts.

**Lengths.** No prompt may be truncated. Before any call the plan bounds the length of every prompt from its
character count (2.6 characters per token; the smallest ratio among 288 development prompts is 2.79) and the run
does not start if a prompt could exceed the room left by its token limit. The longest bounded lengths in the
held-out plan are 1,554 tokens (fresh), 3,119 (sequential) and 1,419 (reasoning, room 1,676).

**Defects.** A row is regenerated only if it fails a machine check fixed here: its request hash is not the one the
plan implies, its prompt and answer together reached the context size, or the server returned an error. The
original rows are kept and are primary; a second analysis with the regenerated rows is reported beside it. A fix to
the analysis after the held-out outputs have been opened is admissible only if the fixed file reproduces the
archived rehearsal output exactly; both versions are kept and the change is recorded in the ledger before the fixed
analysis is run. No prompt, format, sample or criterion changes after freezing. Anything done after the confirmatory
analysis is labelled exploratory.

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
`eb73af1b…`), complete in all six stages, analysed once. Between the start of the rehearsal and its analysis the
analysis file gained three descriptive tables (what became of the model's own earlier decision, results by distance
from a decision boundary, and whether the changed studies were named) and was made to run on a sample without both
roles; none of this enters a criterion. The four wording arms were run on the first controlled set only as a smoke
test of the code (143 probes each).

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

**Open before freezing.** The check of v3m in free generation on the 288 development items; the rehearsal and
section 8; the number of rehearsals; the plan hash.
