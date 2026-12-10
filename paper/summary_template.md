# <!-- TITLE -->

**What a medical foundation model with unchanged weights does with a patient-level decision when the evidence behind
it changes.** Summary. Arnesh Gade, All India Institute of Medical Sciences (AIIMS), New Delhi, India. Independent
research on one laptop; not affiliated with, endorsed by or conducted with Google or Google DeepMind.

<!-- STATUS -->

<!-- LEAD -->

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

<!-- CASE -->

## What was found

<!-- RESULTS -->

## How the default format fails

<!-- FAILURE -->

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
