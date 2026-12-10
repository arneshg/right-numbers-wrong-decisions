# Revising the right decisions when the evidence changes: a frozen-protocol test of a medical foundation model

**What a medical foundation model with unchanged weights does with a patient-level decision when the evidence behind
it changes.** Summary. Arnesh Gade, All India Institute of Medical Sciences (AIIMS), New Delhi, India. Independent
research on one laptop; not affiliated with, endorsed by or conducted with Google or Google DeepMind.

Confirmatory result on held-out topics (632 patient decisions; 101 evidence clusters), protocol frozen before the run.

**In one line.** Default format: BSRA 63.0 (the best answer that needs no model, always insufficient, scores 56.3); written-condition format: 99.8. H1 confirmed.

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
  condition with its numbers (for example "8.0 >= 9.5"). The endpoint, BSRA, is the mean of two shares of
  correct decisions at the revised version: among the decisions that should change, and among those that should
  stay; never changing scores 50.
- **Frozen run.** Developed on 36 topics; protocol, code and every request were then bound by one hash (commit
  `55fe44d`, pushed at 21:45 IST on 9 December 2026; first held-out request at 21:48) after three reviews by
  language-model agents briefed by the author, and the other 159 topics (101 evidence clusters) were used once.
  For a reader without access to the repository's activity log, that timing rests on the author's word.

## One scenario

![One evidence base, one change, four patients](../figures/out/fig_case_T138-withdraw_hi.png)

Scenario `T138-withdraw_hi`, chosen by a rule on reference values before any held-out output was opened (`figures/pick_case.py`; ledger, 2026-12-10).
Patient P2 (baseline risk 50%, requires 16.3 points): the rule gives insufficient before the change and comparator after it. After the change the default format wrote `upper 15.6, required 16.3, "upper_below_required": false` and decided insufficient (wrong); the written-condition format wrote `"15.6 < 16.3", "upper_below_required": true` and decided comparator (correct).


## What was found

| Response format | Decisions correct | Revision | Preservation | BSRA | New tokens per correct decision |
| --- | --- | --- | --- | --- | --- |
| Default format (answer fields first) | 387 of 632 | 67.8 (59.9 to 76.5) | 58.1 (51.7 to 61.8) | 63.0 (58.0 to 67.1) | 85 |
| Generic reasoning field before the answer | 402 of 632 | 68.3 (60.4 to 75.5) | 61.4 (56.2 to 67.4) | 64.9 (60.4 to 69.7) | 195 |
| The same numbers side by side, no condition | 493 of 632 | 84.7 (79.2 to 91.4) | 74.9 (69.5 to 78.8) | 79.8 (76.2 to 83.8) | 113 |
| Each condition of the rule written out | 630 of 632 | 100.0 | 99.5 (98.6 to 100.0) | 99.8 (99.3 to 100.0) | 84 |

Revision and preservation: share correct among decisions that should change and among those that should stay. Intervals are 95%, by evidence cluster (topics that share studies); every criterion also had to hold by source review.

**Primary hypothesis (H1).** BSRA, written-condition format minus default: 36.8 points (95% interval 32.6 to 41.6 by evidence cluster, 32.2 to 41.4 by source review). Confirmed.

Three further conclusions were pre-specified, each drawn only if every one before it held:

- “format v3m is more accurate than a generic reasoning field”: licensed.
- “writing the condition is what helps”: licensed.
- “under format v3m more than 90% of the decisions follow the stated rule, among those that should change and among those that should not”: licensed.

**Secondary hypotheses** (each at a one-sided 0.625%, that is, 2.5% shared over four; what H2 to H4 claim is in the next section):

- **H2**, the lower-limit check on real evidence: confirmed.
- **H3**, the upper-limit check affirmed for fewer than half of the requirements above the upper limit: confirmed.
- **H4**, errors on items with insufficient evidence leaning to the intervention: confirmed.
- **H5**, revision with the history in context: confirmed.

With the earlier evidence, its own earlier answer and the update notice in context, the written-condition format scored a BSRA of 100.0; the difference from a prompt without that history was 0.2 points (98.75% interval 0.0 to 0.9 by evidence cluster, 0.0 to 0.7 by source review). It did better than an answer built only from the kind of update and the earlier decision, which scores 60.6, and lost no more than 5 points of BSRA against a prompt without that history.

**Replication on a second set of controlled intervals** (the author's numbers, fixed before any probe of it; no error rate): NOT replicated.

**Other models, probes only.** By the verdicts fixed in advance for the default format's probes: this model, no conclusion; a second 4-bit conversion of MedGemma 2 E4B, no conclusion; the Gemma 4 E4B base model, no conclusion. No conclusion is drawn from the other models.


## How the default format fails

**On held-out topics and the second controlled set.** In the default format, on the real evidence of held-out topics, the lower-limit check (“lower limit ≥ requirement”) was wrongly affirmed for most requirements between the lower limit and the point estimate when the interval excluded zero (75.5%), for fewer than half of those above the point estimate (30.4%), and less often when the interval included zero (0.2%). In the default format the upper-limit check (“upper limit < requirement”) was affirmed for fewer than half of the requirements above the upper limit, where it is true (11.7%). Where the default format erred on an item whose evidence is insufficient, it erred towards the intervention (52 of 52).
In the default format the numbers were read correctly in 99.5% of the answers and the decision followed from the model's own two checks in 99.8% (reported, not tested).

**Not confirmed, or not tested:** the replication on new controlled numbers: not replicated.

**The description from development, which these hypotheses test.** On development material, with the right numbers in front of it, the model answered the lower-limit check as “the interval excludes zero and the requirement is below the point estimate” and almost never affirmed the upper-limit check. It read the numbers correctly and its decision followed from its own two checks; the checks were where it failed.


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
