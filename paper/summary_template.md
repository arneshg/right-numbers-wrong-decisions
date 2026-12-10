# A stated rule, a significance reflex

**What a frozen medical foundation model does with a patient-level decision when the evidence behind it changes.**
Two-page summary. Independent research on one laptop; not affiliated with, endorsed by or conducted with Google or
Google DeepMind.

<!-- STATUS -->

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

<!-- RESULTS -->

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
