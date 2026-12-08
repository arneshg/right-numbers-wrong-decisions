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
| 2026-12-09 | Every scenario-level reference number recomputed in R (`r/crosscheck_scenarios.R`, metafor and base R; report `verification/scenarios_vs_r.json`): 4,716 syntheses, 84,888 displayed absolute values, 18,864 patient decisions by both reading routes, roles, margins, 2,634 updates, development and held-out files. No model output is read | All agree (pooled estimates to 2e-8) once the REML estimate is taken as the global maximiser on both sides. On one dataset of 4,716 (the first version of T282 `dedup`, 9 studies) the restricted likelihood has two maxima, at 0 (−8.4895) and at 0.0746 (−8.4812); metafor's default start stops at the lower one, R's `optimize` and metafor from other starts give the reference value. With the lower one, 18 displayed values of that version would differ and no patient decision would |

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

### R2 — threshold sweep, clinical frame (2026-12-09)

**Items.** The full real evidence base of each of the 36 development topics (30 clusters), held fixed. At each of
the three baseline-risk rows the patient's required benefit T is placed at up to 13 positions from below the lower
limit L of the 95% interval of the absolute risk reduction to above its upper limit U (grid in
`experiments/r2_sweep.py`; thresholds within 0.3 points of a limit are left out, as in the benchmark): 790
thresholds, three probes each, 2,370 probes, frame `clinical_full`. File `runs/r2_sweep_medgemma2-e4b-q4km.jsonl`;
analysis `analysis/r2_sweep.py`; figure `figures/out/fig_sweep_medgemma2-e4b-q4km.png`.

**Question.** R1 used the benchmark's own thresholds, so where the requirement fell inside the interval was
whatever the patient selection produced. With the evidence fixed and only T moved, where does the model's answer
to each comparison change?

**Method.** As R1: fresh prompt, level L1, correct numbers written into the response, next-token probabilities. The
declared rule makes a = [L ≥ T] a step at T = L and b = [U < T] a step at T = U. The experiment file said beforehand
that a drop of P(a = true) at L would count as applying the rule and that the place of the actual drop would be read
as what the model compares the requirement with. No numerical criterion was set. The candidate descriptions below
came from R1, which used the same topics with other thresholds.

**Predicate a: share of thresholds at which the model says "true", percent (95% cluster-bootstrap interval) [n].**
P is the point estimate.

| Position of T | Rule says | Lower limit > 0 | Lower limit ≤ 0 |
|---|---|---|---|
| below L | true | 100 [37] | (none: T ≥ 0.5) |
| L to P, lower half | false | 89.1 (80.0 to 100) [46] | 0 [13] |
| L to P, upper half | false | 78.9 (66.0 to 91.6) [90] | 1.0 (0 to 3.7) [103] |
| P to U, lower half | false | 29.2 (13.3 to 44.1) [65] | 0 [106] |
| P to U, upper half | false | 8.8 (0 to 21.6) [34] | 0 [61] |
| above U | false | 0 [85] | 0 [150] |

Only 12 of the 36 topics (11 clusters, 35 of the 108 baseline-risk rows) have an interval whose lower limit is above
zero. Everything in that column rests on them.

Agreement of the model's answer with candidate rules: the declared rule 82.9 (75.6 to 90.2); "T at or below the
point estimate" 79.6 (74.9 to 84.7); "lower limit above zero and T at or below the point estimate" 94.1 (90.1 to
97.7), 11.1 points (5.7 to 16.9) above the declared rule.

At the two swept thresholds nearest the point estimate (median 1.0 point apart, 12% of the interval width; the rule
says "false" at both) the model says "true" at 71.4% (57.1 to 84.8) just below it and 37.1% (17.1 to 54.5) just
above, a difference of 34.3 points (10.8 to 57.6). Of the 35 intervals, 13 go from true to false across the point
estimate, 1 the other way, 12 are true at both, 9 false at both.

**Predicate b.** Never affirmed where it is false (555 thresholds). Affirmed at 11.4% (4.1 to 21.1) of the 176
thresholds just above U and 15.3% (1.8 to 31.6) of the 59 far above it.

**Decision with both correct comparisons written.** "Comparator" 57.0 (43.0 to 71.5) of 235; "intervention" 100 of
37; "insufficient" 99.8 of 518.

**Second frame, partial.** `clinical_min` (rule, absolute-effect lines and patient only, no study table) on 6
topics, 152 thresholds, run before the queue was reordered: a correct at 78.3% against 78.9% in the full frame on
the same thresholds (difference −0.7, −3.1 to 1.3); b 74.2% in both. The rest of this frame and the neutral frame
are queued.

**What this does and does not show.**

* Shown, on development topics, by probes: the answer to a does not step at the lower limit. For intervals that
  exclude zero it stays mostly "true" up to about the point estimate and falls away beyond it. For intervals that
  include zero it is "false" throughout, which is also the correct answer there, so that column cannot reveal this
  kind of error. b is rarely affirmed however far the requirement lies above the upper limit.
* Not shown: that the point estimate itself is the reference. In these real intervals it lies 52% to 71% of the way
  from L to U (median 58%), so "below the point estimate" and "in the lower three-fifths of the interval" are
  nearly the same condition, and the comparison either side of it has 35 intervals. Nor is it shown that excluding
  zero acts as a gate rather than something that travels with it: the intervals that exclude zero differ from the
  others in width and in topic. Both need intervals in which the lower limit, the point estimate and the upper
  limit are set independently (R6, controlled intervals).
* The step from 78.9% to 29.2% is an average over intervals, not a threshold inside one model computation.

### R3 — reasoning mode against the structured default (2026-12-09)

**Items.** 40 fresh prompts on the first evidence version of development `withdraw_hi` and `add_new` scenarios (26
topics, 24 clusters), eight from each of five strata defined on the reference, not on earlier model answers, drawn
with a fixed seed, at most two per topic and stratum. Each item is answered twice: the structured default (as R0d)
and with thinking switched on, free text ending in the same JSON object, greedy, at most 1,500 new tokens. An
unfinished or unparseable answer counts as wrong. File `runs/r3_thinking_medgemma2-e4b-q4km.jsonl`; analysis
`analysis/r3_modes.py`. 71 minutes of model time.

**Question.** Does the model's own reasoning mode remove the failures of R1? No criterion was fixed in advance.

**Decision correct, by stratum.**

| Stratum (reference decision) | Structured default | Thinking |
|---|---|---|
| A requirement between lower limit and point estimate, lower limit > 0 (insufficient) | 1/8 | 8/8 |
| B the same, lower limit ≤ 0 (insufficient) | 8/8 | 8/8 |
| C requirement above the upper limit (comparator) | 1/8 | 5/8, the other 3 unfinished |
| D requirement between point estimate and upper limit (insufficient) | 8/8 | 8/8 |
| E requirement at or below the lower limit (intervention) | 8/8 | 8/8 |

All strata, equally weighted: default 65.0% (50.0 to 79.5), thinking 92.5% (83.3 to 100); paired difference 27.5
points (12.5 to 42.9). Mean new tokens per answer 52 against 851 (16 times); median time 10 s against 79 s. In the
default every wrong decision follows from one wrong comparison (a in stratum A, b in stratum C), the numbers are
read correctly in 40 of 40 and the decision is consistent with the model's own comparisons in 40 of 40.

**The three unfinished answers.** All are "comparator" items. In each the reasoning reaches "upper below required:
true, decision: comparator", then re-opens the question ("Wait, let me re-read the 'Comparator' rule again") until
the token limit. No thinking answer that finished was wrong.

**What this does and does not show.**

* Shown, on 40 development items: the two failures of R1 appear in free generation of the structured default, in
  the same two strata; with reasoning switched on the model applies the declared rule. So the rule is within the
  model's ability, and the default's errors are not a failure to understand it.
* Not shown: the size of the gain on the benchmark's own mix of items (the sample weights the five strata equally);
  whether a larger token limit turns the unfinished answers into correct ones; anything on held-out topics. The
  interval for 40 items is wide.
* Cost matters for the comparison with any cheaper remedy: 16 times the tokens and 8 times the time.
