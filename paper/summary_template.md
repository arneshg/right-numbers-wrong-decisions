# <!-- TITLE -->

Summary. Arnesh Gade, All India Institute of Medical Sciences (AIIMS), New Delhi, India. Independent research on one
laptop; not affiliated with, endorsed by or conducted with Google or Google DeepMind.

<!-- STATUS -->

## What was built

- **Benchmark.** 195 clinical questions with published meta-analytic data (IMPACT-HTA, Zenodo 12795970); 2,082
  scenarios of evidence change, four hypothetical patients each; reference answers computed, and recomputed in R.
- **Rule.** Intervention if the lower 95% limit of the absolute risk reduction is at or above the patient's required
  benefit, comparator if the upper limit is below it, otherwise insufficient.
- **Measurement.** MedGemma 2 E4B (4-bit, run locally) answers in JSON under a grammar: the numbers read, the rule's
  two checks, the decision (format v1, the default). Format v3m first writes each condition with its numbers ("8.0 >= 9.5").
  BSRA averages correct changes and correct non-changes; never changing scores 50.
- **Frozen run.** Developed on 36 topics; protocol, code and every request then bound by one hash (commit `55fe44d`,
  9 December 2026, a timing that rests on the author's word); the other 159 topics (101 evidence clusters) run once.
  Reviewed beforehand only by language-model agents.

<!-- CASE -->

## What was found

<!-- RESULTS -->

## How the default format fails

<!-- FAILURE -->

<!-- PART2 -->

## What this does not show

Small models run locally, one rule, one family of prompts, hypothetical patients, mostly controlled perturbations of
real evidence. In the written-condition format the boolean may only evaluate an inequality the model has just written.
No clinician or statistician has reviewed the work; nothing here concerns clinical use.

## Where everything is

`docs/PROTOCOL.md`, `docs/EXTENSION_PROTOCOL.md`, `LEDGER.md`, `results/`, `extension/results/`, `paper/paper.md`,
`demo/index.html` (every recorded answer of Part I).
