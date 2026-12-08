# Experiment ledger

Every run that produced model output, in order, with what it was for and what it showed. Entries are added when a
run finishes and are not edited afterwards except to add a dated correction. Development runs use development
topics only. The held-out topics are touched once, by the confirmatory run, after `docs/PROTOCOL.md` is frozen.

Conventions: "direct" = one greedy token, option probabilities read from the first-token distribution;
"thinking" = MedGemma 2 reasoning mode, greedy. Model unless stated: MedGemma 2 E4B, Q4_K_M
(`dd1faa93…da6f`), llama.cpp 1.1.0, this machine (`docs/MODEL.md`).

## Verification work that produced no model output

| Date       | What                                                                               | Outcome                                                                                                                                                                                                                                                                 |
| ---------- | ---------------------------------------------------------------------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| 2026-12-08 | Statistical reference against R metafor 5.2-1 on 895 datasets and 7 specifications | Agreement to 2e-7 after one defect was fixed: the first REML routine returned a local maximum of the restricted likelihood on one simulated dataset (two maxima, at 0 and at 0.044). The routine now returns the global maximiser; a test over 1,400 datasets guards it |
| 2026-12-08 | Benchmark well-posedness (18,864 label checks)                                     | Every reference label is recovered by parsing the prompt text and re-applying the rule, by two reading routes                                                                                                                                                           |
| 2026-12-08 | Label balance                                                                      | "Favour comparator" was over-represented in the first patient selection; the selection was rebalanced before any model saw an item                                                                                                                                      |

## Model runs

(entries follow)

### R0 — runtime and format scouting (2026-12-08, development scenarios T16–T43 `withdraw_hi`, 24 patients)

Scratch runs made while bringing the model up. Outputs were printed, not cached, so the counts below are a record of
what was seen and are superseded by R1, which repeats the last of them with every response stored.

| Run | What | Seen |
|---|---|---|
| R0a | First local generation and chat template | Model loads in 34 s; template is `<|turn>role … <turn|>`; thinking is switched on by `<|think|>` at the start of the system turn |
| R0b | Throughput | Prompt evaluation 150–340 tokens/s; a call that shares its evidence prefix with the previous call re-evaluates about 50 tokens (0.5 s). Generation 5–15 tokens/s depending on what else the machine is doing. One free-thinking decision produced 889 tokens and took 177 s |
| R0c | One-token letter answers, fresh prompt, level L1, five instruction wordings, 48 calls each | Unusable. With the original wording the first token is "To" 48/48 (the model starts explaining). Told to give a letter only, it opens its thought channel (`<|channel>`) instead, or answers with a letter and is right 8/48, below the 1 in 3 expected from guessing, and never answers A |
| R0d | Structured derivation (schema-constrained JSON: lower, upper, required, two comparisons, decision), fresh, level L1, 48 calls | lower 48/48, upper 48/48, required 48/48; comparison "lower ≥ required" 40/48; comparison "upper < required" 40/48; decision equal to what its own two comparisons imply 48/48; decision correct 32/48. Every comparison error shown favoured the intervention. Median 12 s per call |

**Consequences for the design (decided on these development items, before any held-out item was used).**

1. A decision is never scored from a single token. The letter-based direct mode defined in the first version of the
   harness is withdrawn for this model: it measures guessing.
2. Decisions are elicited as a structured derivation. The same response then carries the objective intermediate
   labels of `docs/FRAMEWORK.md` section 4 (the numbers read, the two predicates) together with the decision.
3. The first question is no longer only "does history disturb the decision" but "at which step does a correct
   reading of the evidence fail to become a correct decision", in fresh and in sequential contexts alike.

### R1 — teacher-forced probes on benchmark items (2026-12-09)

**Items.** All 36 development topics (30 clusters), kinds `withdraw_hi` and `add_new`, both versions: 576 patient
items, 1,728 probes. File `runs/r1_dev_probes_medgemma2-e4b-q4km.jsonl`; analysis `analysis/r1_probes.py`.

**Question.** R0d suggested the derivation breaks at the two comparisons. Is that so when each step is isolated?

**Method.** The fresh prompt at level L1, with the reference derivation written into the model's response up to
each value in turn; the probability of the next value is read from the next-token distribution (the candidate
tokens hold at least 0.9995 of the mass in every probe). A step is wrong when the more probable value is not the
reference value. No success criterion was fixed in advance: this run is descriptive.

**Step accuracy, percent (95% cluster-bootstrap interval).**

| Step, everything before it written correctly | All (576) | Reference "intervention" (48) | "insufficient" (281) | "comparator" (247) |
|---|---|---|---|---|
| a: lower ≥ required | 91.8 (86.9 to 96.0) | 100 | 83.3 (73.2 to 91.6) | 100 |
| b: upper < required | 61.1 (54.6 to 67.4) | 100 | 100 | 9.3 (2.9 to 16.0) |
| decision from correct a and b | 78.5 (73.6 to 83.3) | 100 | 99.6 | 50.2 (38.9 to 60.3) |

**Where a goes wrong.** The model says "true" in 100% of the 48 items where it is true; in 57.1% (38.3 to 75.0) of
the 77 items where the requirement lies between the lower limit and the point estimate; in 1.5% of the 204 where it
lies between the point estimate and the upper limit; in none of the 247 where it lies above the upper limit.
Within those 77 items it says "true" in 89.8% of the 49 whose lower limit is above zero and in none of the 28 whose
lower limit is not.

**Where b goes wrong.** It says "true" in 9.3% of the 247 items where it is true and in none of the 329 where it is
false. The rate does not depend on the size of the gap between the requirement and the upper limit (7% to 12%
across terciles).

**Rule order.** With both correct comparisons written, the share of "comparator" items decided correctly is 100%
and 85.1% when "insufficient" is the first line of the rule, 58.3% and 21.1% when it is the second, 21.2% and 3.8%
when it is the last. Predicate b is affirmed only when "insufficient" is listed first (25% and 30%), never otherwise.

**Do the probabilities discriminate?** AUROC of the model's probability of "true" for the truth: a 0.988 (0.973 to
0.997); b 0.816 (0.771 to 0.863). One cut-off chosen on the other clusters raises a from 91.8% to 97.6% and b from
61.1% to 74.5%. P(comparator), with correct comparisons written, has AUROC 0.982 against "insufficient" items.

**Consequence at the revised version** (fresh recomputation; an item counts as correct when all three steps are).
Correct revision 44.7 (35.5 to 54.5); correct preservation 48.5 (40.1 to 55.6); BSRA 46.6 (40.8 to 52.3), below
both model-free reference lines (never change 50.0; always "insufficient" 54.3). Reference changes towards the
intervention (N→I, C→N; 48 items) 100%; away from it (I→N, N→C; 75 items) 9.3 (2.4 to 18.2).

**What this does and does not show.**

* Shown, on development items: reading is not the problem; the first comparison is replaced, when the benefit is
  "significant" (lower limit above zero), by something that tracks the point estimate; the second comparison is
  almost never affirmed; the final decision is sensitive to the order of the rule's lines.
* Not shown: that the same holds in free generation (the probes condition each step on correct earlier steps); that
  it holds with reasoning switched on (R3: the first smoke item was answered correctly with thinking); that it is
  specific to clinical wording (R2, neutral frame) or to the medical model (Gemma 4 base); anything about held-out
  topics. 32 of the 34 C→N items had a wrong earlier decision, so most "towards" successes are right from a wrong
  start and are not revisions.
* The item is counted "correct" from probes conditioned on reference prefixes. Free generation conditions later
  steps on the model's own earlier ones; R1 stage A measures that directly.
