# Revising the right decisions when the evidence changes: a frozen-protocol test of a medical foundation model

**What a medical foundation model with unchanged weights does with a patient-level decision when the evidence behind
it changes.** Two-page summary. Independent research on one laptop; not affiliated with, endorsed by or conducted
with Google or Google DeepMind.

**Rehearsal on development topics (144 patient decisions). Not a confirmed result: the formats were designed on these topics.**

**In one line.** Default format: BSRA 61.8 (the best answer that needs no model, always insufficient, scores 59.4); written-condition format: 100.0. H1 criterion met on development topics.

## The question

A clinical decision rests on a chain: studies, a pooled estimate with its uncertainty, an absolute effect at this
patient's risk, a rule, a decision. When a study is added, withdrawn or corrected, the decisions that depend on it
should change and the others should not. Does a medical foundation model, given the revised evidence and the rule,
reach the right decision for each patient, and if not, at which link does it go wrong?

## What was built

- **Benchmark.** 195 clinical questions with published meta-analytic data (IMPACT-HTA, Zenodo 12795970); 2,082
  scenarios of evidence change (a study added, withdrawn or corrected, a duplicate, changed inclusion criteria,
  notices that change nothing), four hypothetical patients each. Reference answers are computed, not judged, and
  were recomputed independently in R.
- **Rule.** Intervention if the lower limit of the 95% interval of the absolute risk reduction is at or above the
  patient's required benefit, comparator if the upper limit is below it, otherwise insufficient.
- **Measurement.** MedGemma 2 E4B (4-bit, weights unchanged, run locally) answers in JSON under a grammar: the
  numbers it read, the rule's two checks as booleans, the decision. The format under test first writes each
  condition with its numbers (for example "8.0 >= 9.5"). The endpoint, BSRA, is the mean of the share of decisions
  that should change and do and the share that should stay and do; never changing scores 50.
- **Frozen run.** Developed on 36 topics; protocol, code and every request were then bound by one hash (commit
  `55fe44d`, pushed at 21:45 IST on 9 December 2026; first held-out request at 21:48) after two rounds of review by
  language-model agents briefed by the author, and the other 159 topics (101 evidence clusters) were used once.
  For a reader without access to the repository's activity log, that timing rests on the author's word.

## One scenario

![One evidence base, one change, four patients](../figures/out/fig_case_T20-withdraw_hi.png)

Scenario `T20-withdraw_hi`, a development scenario.
Patient P1 (baseline risk 30%, requires 22.2 points): the rule gives comparator before the change and insufficient after it. After the change the default format wrote `lower 1.7, required 22.2, "lower_meets_required": false` and decided insufficient (correct); the written-condition format wrote `"1.7 >= 22.2", "lower_meets_required": false` and decided insufficient (correct).


## What was found

| Response format | Decisions correct | Revision | Preservation | BSRA | New tokens per correct decision |
| --- | --- | --- | --- | --- | --- |
| Default format (answer fields first) | 87 of 144 | 65.1 (48.7 to 81.0) | 58.4 (52.0 to 64.2) | 61.8 (52.8 to 70.0) | 86 |
| Generic reasoning field before the answer | 104 of 144 | 67.4 (52.3 to 82.2) | 74.3 (66.3 to 80.6) | 70.8 (61.6 to 79.0) | 171 |
| The same numbers side by side, no condition | 116 of 144 | 76.7 (58.5 to 91.1) | 82.2 (74.7 to 87.9) | 79.5 (68.7 to 87.8) | 109 |
| Each condition of the rule written out | 144 of 144 | 100.0 | 100.0 | 100.0 | 84 |

Revision and preservation: share correct among decisions that should change and among those that should stay. Intervals are 95%, by evidence cluster (topics that share studies); every criterion also had to hold by source review.

**Primary hypothesis (H1).** BSRA, written-condition format minus default: 38.2 points (95% interval 30.0 to 47.2 by evidence cluster, 29.0 to 47.4 by source review). Criterion met on development topics.

Three further conclusions were pre-specified, each drawn only if every one before it held:

- “format v3m is more accurate than a generic reasoning field”: licensed.
- “writing the condition is what helps”: licensed.
- “under format v3m more than 90% of the decisions follow the stated rule, among those that should change and among those that should not”: criterion not met.

**Secondary hypotheses** (each at a one-sided 0.625%, that is, 2.5% shared over four; what H2 to H4 claim is in the next section):

- **H2**, the lower-limit check on real evidence: not tested (fewer than 20 units in one of the three groups of requirements).
- **H3**, the upper-limit check affirmed for fewer than half of the requirements above the upper limit: criterion met on development topics.
- **H4**, errors on items with insufficient evidence leaning to the intervention: not tested (fewer than 30 such errors).
- **H5**, revision with the history in context: criterion not met on development topics.

With the earlier evidence, its own earlier answer and the update notice in context, the written-condition format scored a BSRA of 100.0; the difference from a prompt without that history was 0.0 points. Verdict on H5: criterion not met on development topics, because a loss of 5 points of BSRA could not be excluded (too few units contribute to decide it).

**Replication on a second set of controlled intervals** (the author's numbers, fixed before any probe of it; no error rate): no result in the summary.

**Other models, probes only.** The two other models were not part of the rehearsal.


## How the default format fails

On development material, with the right numbers in front of it, the model answered the lower-limit check as “the interval excludes zero and the requirement is below the point estimate” and almost never affirmed the upper-limit check. It read the numbers correctly and its decision followed from its own two checks; the checks were where it failed. The confirmatory run tests this description on held-out topics (H2 to H4) and on new controlled numbers (the replication).


## What this does not show

One small model in one 4-bit conversion, one rule, one family of prompts, hypothetical patients, and evidence
changes that are mostly controlled perturbations of real evidence, not historical events. The default format is an
answer-first object decoded greedily under a grammar, a configuration known to be weak for reasoning. Nor does this
show that the model applies the rule's comparison unaided: in the written-condition format the boolean follows an
inequality the model has just written, and may be no more than its evaluation. No clinician and no statistician
has reviewed the benchmark or the claims. Nothing here concerns clinical use.

## Where everything is

`docs/PROTOCOL.md` (frozen protocol), `LEDGER.md` (every run), `results/` (analysis reports), `paper/manuscript.md`,
`demo/index.html` (every recorded answer; download and open locally), `scripts/replicate_full_precision.py` (the
controlled probes for the official weights; written, never run).
