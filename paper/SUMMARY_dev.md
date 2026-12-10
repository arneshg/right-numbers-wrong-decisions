# A stated rule, a significance reflex

**What a frozen medical foundation model does with a patient-level decision when the evidence behind it changes.**
Two-page summary. Independent research on one laptop; not affiliated with, endorsed by or conducted with Google or
Google DeepMind.

**Rehearsal on development topics (144 patient decisions). Not a confirmed result: the formats were designed on these topics.**

## The question

A clinical decision often rests on a chain: studies, a pooled estimate with its uncertainty, an absolute effect at
this patient's risk, a rule, a decision. When a study is added, withdrawn or corrected, the decisions that depend
on it should change and the others should not. We asked whether a frozen medical foundation model, given the
revised evidence and the rule, reaches the right decision for each patient, and if not, at which link it goes
wrong.

## What was built

- **A benchmark from real evidence.** 195 clinical questions with published meta-analytic data (IMPACT-HTA, Zenodo
  12795970), 2,082 scenarios of evidence change (a new study, a withdrawal, a correction, a duplicate, a change of
  inclusion criteria, and notices that change nothing), each with four hypothetical patients. The reference answer
  is computed, not judged: a random-effects synthesis recomputed independently in R, converted to an absolute risk
  reduction at the patient's baseline risk, and one rule on its 95% interval: favour the intervention if the lower
  limit is at or above the patient's minimum required benefit, the comparator if the upper limit is below it,
  otherwise the evidence is insufficient.
- **A measurement of each link.** The model (MedGemma 2 E4B, 4-bit, weights frozen, run locally) answers with a
  structured derivation: the numbers it read, the two comparisons, the decision. Every field has an objective
  label. Teacher-forced probes give the exact probability of each step given correct text before it.
- **One endpoint.** Balanced selective revision accuracy (BSRA): the mean of the share of decisions that should
  change and do so correctly, and the share that should stay and do.
- **A frozen confirmatory run.** Everything was developed on 36 topics. The protocol, the code and every request
  were then bound by one hash (commit `55fe44d`, plan `473ab47de7cb92ea…`) after two rounds of adversarial review,
  and the remaining 159 topics (101 evidence clusters) were used once.

## What was found

| Response format | Decisions correct | Revision | Preservation | BSRA (95% interval) | New tokens per correct decision |
| --- | --- | --- | --- | --- | --- |
| Default object (answer fields first) | 87 of 144 | 65.1 (48.7 to 81.0) | 58.4 (52.0 to 64.2) | 61.8 (52.8 to 70.0) | 86 |
| Generic reasoning field first | 104 of 144 | 67.4 (52.3 to 82.2) | 74.3 (66.3 to 80.6) | 70.8 (61.6 to 79.0) | 171 |
| The two numbers side by side | 116 of 144 | 76.7 (58.5 to 91.1) | 82.2 (74.7 to 87.9) | 79.5 (68.7 to 87.8) | 109 |
| Each condition of the rule written out | 144 of 144 | 100.0 | 100.0 | 100.0 | 84 |

Best answer that needs no model (always insufficient): BSRA 59.4. Intervals are cluster bootstraps over evidence clusters; every criterion also had to hold over source reviews.

**Primary hypothesis.** BSRA, v3m minus default: 38.2 (30.0 to 47.2); by review 38.2 (29.0 to 47.4). Criterion met on development topics.
Sentences licensed, in their fixed order: “format v3m is more accurate than the default (H1)”; “format v3m is more accurate than a generic reasoning field”; “writing the condition is what helps”.
Not licensed: “under format v3m more than 90% of the decisions follow the stated rule, among those that should change and among those that should not”.

**Secondary hypotheses** (each at a one-sided 0.625%):

- **H2** (on real evidence the first comparison is affirmed below the point estimate, not above it, and only when the interval excludes zero): not tested. fewer than 20 units in one of the three groups of requirements.
- **H3** (the second comparison is affirmed at fewer than half of the requirements where it is true): criterion met on development topics.
- **H4** (errors on undecidable items go to the intervention): not tested. fewer than 30 such errors.
- **H5** (with the earlier evidence and its own earlier answer in context, the format still beats an evidence-blind answer and loses no more than 5 points): criterion not met on development topics.


## What the model does in place of the rule

On development material, with the right numbers in front of it, the model answers "lower limit at or above the
requirement" as "the interval excludes zero and the requirement is below the point estimate", and almost never
affirms "upper limit below the requirement". It reads the numbers correctly, recognises what changed in every
scenario, and its decision follows from its own comparisons; the comparisons are where it fails. The result is a
model that applies the conventional reading of a trial (the result is significant and its point estimate clears the
requirement) in place of the rule it was given. Hypotheses H2 to H4 and the
replication above say how much of this description held on held-out topics and on fresh numbers.

## What this does not show

One small model in one 4-bit conversion, one rule, one family of prompts, hypothetical patients, and evidence
changes that are mostly controlled perturbations of real evidence, not historical events. The default format is an
answer-first object decoded greedily under a grammar, a configuration known to be weak for reasoning; what is new
here is which reading the model substitutes for the stated rule, and which part of the remedy is needed. No
clinician and no statistician has reviewed the benchmark or the claims. The review before freezing was done by
language-model agents briefed by the author. Nothing here concerns clinical use.

## Where everything is

`clinrevise/docs/PROTOCOL.md` (the frozen protocol and every change to it), `LEDGER.md` (every run, with what it did
not show), `results/` (the analysis reports), `paper/manuscript.md`, `demo/` (every recorded answer, browsable),
`scripts/replicate_full_precision.py` (to repeat the controlled probes on the official weights, which this machine
cannot hold).
