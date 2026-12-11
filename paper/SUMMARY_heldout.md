# Revising the right decisions when the evidence changes: a frozen-protocol test of a medical foundation model

Summary. Arnesh Gade, All India Institute of Medical Sciences (AIIMS), New Delhi, India. Independent research on one
laptop; not affiliated with, endorsed by or conducted with Google or Google DeepMind.

**Part I.** Confirmatory result on held-out topics (632 patient decisions; 101 evidence clusters), protocol frozen before the run. **Part II**, a registered extension, follows.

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

**Worked example** ([figure](../figures/out/fig_case_T138-withdraw_hi.png); scenario `T138-withdraw_hi`, fixed in advance): after the change the default format decided 1 of 4 patients correctly, the written-condition format 4 of 4.


## What was found

| Response format | Correct | BSRA | Tokens per correct decision |
| --- | --- | --- | --- |
| Default (answer fields first) | 387 of 632 | 63.0 (58.0 to 67.1) | 85 |
| Reasoning field before the answer | 402 of 632 | 64.9 (60.4 to 69.7) | 195 |
| Same numbers side by side, no condition | 493 of 632 | 79.8 (76.2 to 83.8) | 113 |
| Each condition written out | 630 of 632 | 99.8 (99.3 to 100.0) | 84 |

95% intervals by evidence cluster; every criterion also had to hold by source review. The best answer that needs no model (always insufficient) scores 56.3.

**Primary hypothesis (H1).** BSRA, written-condition format minus default: 36.8 points (95% interval 32.6 to 41.6 by evidence cluster, 32.2 to 41.4 by source review). Confirmed.
Further sentences, in fixed order: “format v3m is more accurate than a generic reasoning field”, licensed; “writing the condition is what helps”, licensed; “under format v3m more than 90% of the decisions follow the stated rule, among those that should change and among those that should not”, licensed.

**Secondary hypotheses** (one-sided 0.625% each; H5: revision with the history in context): H2, H3, H4, H5 confirmed.

**Other models, probes only, by verdicts fixed in advance:** this model, no conclusion; second 4-bit conversion, no conclusion; Gemma 4 E4B base model, no conclusion.


## How the default format fails

In the default format, on the real evidence of held-out topics, the lower-limit check (“lower limit ≥ requirement”) was wrongly affirmed for most requirements between the lower limit and the point estimate when the interval excluded zero (75.5%), for fewer than half of those above the point estimate (30.4%), and less often when the interval included zero (0.2%). In the default format the upper-limit check (“upper limit < requirement”) was affirmed for fewer than half of the requirements above the upper limit, where it is true (11.7%). Where the default format erred on an item whose evidence is insufficient, it erred towards the intervention (52 of 52).

**Not confirmed, or not tested:** the replication on new controlled numbers: not replicated.


## Part II: a registered extension, designed after Part I and frozen before its own held-out run

With the official weights at full precision, Q1 was confirmed (format v3m more accurate than the default by 37.9 points; 97.5% interval 33.4 to 43.1 by evidence cluster, 33.0 to 42.9 by source review), and Q2 and Q3 were confirmed (the frozen study's H2 and H3 hold; the 4-bit file agrees within 5 points of BSRA in both formats). In the 4-bit files of 5 other medical models, X1 was confirmed (format v3m more accurate than the default by 6.3 points on average over these 5 files; 97.5% interval 3.7 to 9.0 by evidence cluster, 3.5 to 9.1 by source review), but X2 was not confirmed: Holm's procedure rejected in 3 of the 5 models, and in Llama3-Med42-8B no resample favoured the written-condition format; X3 was not tested (not reached). In the base model, Gemma 4 E4B, the failure and its repair are also present (v3m minus v1 38.1 points; 95% interval 34.4 to 43.3 by evidence cluster, 33.6 to 42.6 by source review; a description), so by the sentence fixed in advance nothing found here is specific to medical tuning.

**Not confirmed, or not tested, in Part II:** X2 not confirmed; X3a and X3b not tested (not reached). Details: section 8 of `paper/paper.md`.

## What this does not show

Small models run locally, one rule, one family of prompts, hypothetical patients, mostly controlled perturbations of
real evidence. In the written-condition format the boolean may only evaluate an inequality the model has just written.
No clinician or statistician has reviewed the work; nothing here concerns clinical use.

## Where everything is

`docs/PROTOCOL.md`, `docs/EXTENSION_PROTOCOL.md`, `LEDGER.md`, `results/`, `extension/results/`, `paper/paper.md`,
`demo/index.html` (every recorded answer of Part I).
