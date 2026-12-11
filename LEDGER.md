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
| 2026-12-10 | The reference re-derived from the written documents alone: a reviewing agent given `FRAMEWORK.md`, `DATA.md`, `PROTOCOL.md`, the manifest and the development file, and forbidden to open the code, wrote its own implementation (`verification/fresh_eyes/`) | Every stored value of the development file reproduced (882 syntheses, 26,460 displayed numbers, 3,528 decisions, 1,560 transitions, roles and margin classes; largest difference in a log value 8e-9), but only after trying alternatives where the documents were silent: 27 points of documentation, none an error in a stored value. The definitions it had to find are now in `DATA.md` ("Exact definitions of the reference"). Two of its points concern the benchmark and not only its wording: the restricted likelihood has two local maxima in 2 of 336 development evidence sets (the reference takes the global one, as documented), and in 5 development scenarios the study to withdraw was chosen between studies of equal displayed influence by the last bit of a floating-point sum. It also showed that the two-by-two patient panel is a target and not a fact: the documents and the manuscript now give the counts (1,342 of 1,694 changing scenarios have two affected patients, 44 one, 308 none). The agent shares the author's model family and was briefed by the author; the held-out file was not read by it |
| 2026-12-10 | The 31 works cited in the manuscript's related-work section read in full by two reading agents, one record per work with a verdict on each sentence the manuscript said about it (`docs/literature/fulltext/`) | 29 read in full, two GRADE articles from their abstracts. The manuscript's sentences were marked "not supported" in 10 places and "needs rewording" in 23, and section 2 was rewritten from the corrected sentences. No work shows a model substituting a significance-style reading for a stated threshold rule; the nearest are named in the manuscript. Two things changed the framing: a supplied complete rule is applied almost without error by larger models (He et al.), and a reasoning field first is not an agreed remedy for an answer-first object (Kumar et al. against Tam et al. and Lee et al.). The agents were cut off by a usage limit after the last record and before their summaries; no new search was made |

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

**Corrections to R1, 2026-12-09, after an independent review of this entry** (three reviewers and three verifiers
recomputed it from the run file; the original text above is left as written).

1. *A reference line was wrong.* "Always insufficient 54.3" is the value over every two-version scenario of the
   whole benchmark, not over the 288 items analysed here. On these items: never change 50.0; always "comparator"
   49.4; always "insufficient" 41.0; always "intervention" 9.6. So 46.6 (40.8 to 52.3) is below "never change" and
   below the best constant answer, with both inside its interval, and above "always insufficient". The words "below
   both model-free reference lines" are withdrawn. Reference lines are now computed by the analysis on the rows it
   scores.
2. *The conditional result that `docs/FRAMEWORK.md` section 5 requires was missing.* With a correct chain at the
   earlier version (170 items): revision 17.1 (7.8 to 28.4), 14 of 82; preservation 86.4 (76.4 to 93.9), 76 of 88;
   BSRA 51.7 (45.4 to 57.9). Of the 55 correct answers on affected items, 41 follow a wrong chain at the earlier
   version (32 C→N, 9 N→I) and are right from a wrong start, not revisions; 4 of the 80 on unaffected items are
   corrections of an earlier error. "Towards the intervention 100%" is 48 of 48, of which 7 had a correct chain
   before; "away 9.3%" is 7 of 75, all 75 with a correct chain before.
3. *The cut-off sentence misleads.* "One cut-off raises a from 91.8% to 97.6%" holds only for a cut-off of 0.999999,
   the rounding limit of the stored probabilities. At 0.9, 0.99 and 0.999 accuracy is 92.2%, 92.7% and 92.9%. The
   wrong affirmations are held with near certainty (12 of the 47 are stored as 1.000000), so recalibration does not
   repair this comparison. The corresponding figure for b (74.5%) has no committed code and is withdrawn.
4. *Denominators that were not stated.* The 89.8% of 49 items has an interval of 79.5 to 97.9 and comes from 14
   topics in 14 clusters. Decisions on "comparator" items by rule order: N-C-I 100.0 [36], N-I-C 85.1 [47], C-N-I
   58.3 [48], I-N-C 21.1 [57], C-I-N 3.8 [26], I-C-N 21.2 [33] (I, C, N: the lines for intervention, comparator,
   insufficient, in the order listed). b is affirmed in 25.0% [36] and 29.8% [47] with "insufficient" first.
5. *Two statements under "Shown" went beyond this run.* R1 has no reading probe: "reading is not the problem" rested
   on R0d's 48 of 48, which was not stored, and is supported later by R3 (numbers read correctly in 40 of 40 free
   generations). "Replaced by something that tracks the point estimate" is not shown by R1; R2 says why.
6. *Code.* Several figures of this entry had been computed outside the file it cites. `analysis/r1_probes.py` now
   prints every number quoted here, and the reviewers' independent recomputation agrees with all of them.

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

**Additions to R2, 2026-12-09, after the same review.**

1. *One order of the rule's lines per topic.* In this run the order is fixed by a hash of the topic id, so 17 of the
   36 topics have "insufficient" as the first line. The pooled figures for b and for the decision depend on that
   draw. b affirmed where true, by order: N-C-I 18 of 56, N-I-C 11 of 59, none of 120 under the other four; pooled
   12.3%, orders weighted equally 8.5%. Decision correct on "comparator" items: N-C-I 92.9 [56], N-I-C 74.6 [59],
   C-N-I 42.9 [21], I-N-C 18.8 [32], C-I-N 20.7 [29], I-C-N 44.7 [38]; pooled 57.0%, orders weighted equally
   49.1%. Both balanced values lie inside the intervals given above. For comparison a, R1 (order varies by scenario)
   shows no order effect on the comparable items, but inside R2 order and topic cannot be separated.
2. *Agreement where the candidate rules can differ.* The rules can only disagree where the lower limit is above
   zero. On those 357 thresholds (12 topics, 11 clusters): the declared rule 62.5%, "T at or below the point
   estimate" 87.1%. A description that ignores the point estimate, "true while T lies in the lower 67% of the
   interval" (the best such cut, chosen on these data), reaches 86.6%. These data do not prefer the point estimate
   to a fixed position in the interval, which is the reason for R6.
3. *Intervals resting on 11 clusters* (the "lower limit > 0" column and the comparison either side of the point
   estimate) are percentile bootstrap intervals and are too narrow with so few clusters: about 89% rather than 95%
   coverage in a simulation by one reviewer.
4. *Figure.* Its footnote gave the topic and cluster counts of all thresholds under a curve that rests on 12
   topics. It now states the support of each series.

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

**Corrections to R3, 2026-12-09, after the same review.** "Median time 10 s against 79 s" mixed two measures: by
wall clock the medians are 10.1 s and 84.7 s (8.4 times); by generation time alone 4.7 s and 79.2 s (17 times). The
gain of reasoning mode is carried by 16 items in strata A and C, from 13 topics; "the model applies the declared
rule" should be read with that count.

### R4 — development revision 1 of the intervention: the comparison written out (2026-12-09)

**Change.** Response format v2 (`src/clinrevise/formats.py`): before each boolean the model writes the two numbers
with an operator between them, `"lower_vs_required": "2.0 < 3.6"` and `"upper_vs_required": "34.7 >= 3.6"`. Nothing
else in the prompt changes. About 36 more tokens per answer.

**Items.** Stage P: the 576 items of R1, probed at five points (2,880 probes). Stage G: free generation on the 40
stratified items of R3, for a paired comparison of three ways of answering. Files
`runs/r4_explicit_probes_medgemma2-e4b-q4km.jsonl`, `runs/r4_explicit_gen_medgemma2-e4b-q4km.jsonl`; analyses
`analysis/r4_probes.py`, `analysis/r3_modes.py`.

**Criterion, fixed in the experiment file before the run.** Both written operators at least 95% accurate; both
booleans at least 95% accurate given correct written comparisons, each with the lower end of its interval above the
v1 estimate.

**Stage P, percent (95% cluster-bootstrap interval), each step with everything before it written correctly.**

| Step | v2 | v1 on the same items (R1) |
|---|---|---|
| written operator, lower limit against requirement | 98.3 (96.9 to 99.4) | |
| a: lower ≥ required | 100 | 91.8 (86.9 to 96.0) |
| written operator, upper limit against requirement | 99.7 (99.2 to 100) | |
| b: upper < required | 100 | 61.1 (54.6 to 67.4) |
| decision | 99.1 (98.4 to 99.8) | 78.5 (73.6 to 83.3) |
| every step correct | 97.4 (95.9 to 98.8) | 53.0 (48.1 to 56.9) |
| BSRA at the revised version, from the probe chain (288 items) | 96.8 (94.3 to 98.7) | 46.6 (40.8 to 52.3) |

The criterion is met. "Comparator" items: every step 100% (247 items), where v1 had b at 9.3% and the decision at
50.2%. What is left is in one stratum, the requirement between the lower limit and the point estimate with the
lower limit above zero (49 items): the written operator is right in 85.7% and the decision, with both correct
comparisons written, in 89.8% (5 errors, all "intervention", all with "insufficient" as the first line of the
rule). Of the ten operator errors on the lower limit, seven are in this stratum and three have a negative lower
limit ("−23.9 ≥ 1.8"). All ten write "≥" and both errors on the upper limit write "<": in every case the operator
of the rule's own condition.

**Stage G, decision correct in free generation, the same 40 items.**

| Way of answering | Correct | New tokens (mean) | Seconds (median) |
|---|---|---|---|
| structured default (v1) | 65.0% (50.0 to 79.5) | 52 | 10 |
| reasoning mode | 92.5% (83.3 to 100); 3 unfinished | 851 | 79 |
| comparison written out (v2) | 97.5% (91.9 to 100) | 88 | 9 |

v2 minus v1, paired: 32.5 points (18.9 to 46.3). v2's one error is a stratum-A item answered "intervention" after
two booleans it had itself written as false.

**An observation that changes how the operator step should be read.** In three of the 40 free generations the model
wrote a false comparison (`"5.2 >= 7.8"`, `"-0.2 >= 2.9"`, `"8.0 >= 9.5"`) and then the correct boolean (`false`)
each time. It seems to write the rule's condition with the numbers filled in and then evaluate it, rather than
assert which relation holds. All twelve operator errors of stage P have that form too. Under that reading these
are not errors of comparison, the probe's "operator accuracy" understates the format, and the probe chain (which
counts them as failures) is a lower bound on free generation.
The instruction for the field ("written as lower, then < or >=, then required") allows both readings.

**What this does and does not show.**

* Shown, on development items: putting the two numbers side by side immediately before each boolean removes most of
  the v1 failure, including the near-total failure on "comparator" items, at 1.7 times the tokens of v1 and a tenth
  of the tokens of reasoning mode.
* Not shown: why it works (copying a written relation, or evaluating a written condition; the three generations
  above favour the second); performance in free generation beyond 40 items (queued: 288 items in v2); anything on
  held-out topics; that the residual in stratum A can be removed without reasoning.
* Consequence: revision 2 will make the field unambiguous (the rule's own condition with the numbers filled in,
  operator fixed, then the boolean) and will be judged in free generation, not by operator accuracy.

**Corrections to R4, 2026-12-09, after the same review.** In the stage G table the 79 seconds for reasoning mode is
generation time; by wall clock, like the two figures beside it, it is 85. At the operator step the two candidate
tokens do not hold all the probability (minimum 0.82): the rest is on "<=", which the grammar forbids; every
accuracy in this entry is by the more probable of the two allowed tokens and is unaffected.

### R6 — controlled intervals: what the comparisons depend on (2026-12-09)

**Items.** No clinical topic and nothing held out: the benchmark's minimal prompt (rule, one baseline-risk row of
30%, patient) with the lower limit L, the point estimate P and the upper limit U of the absolute risk reduction set
by hand, and the required benefit T swept over 22 values from 0.5 to 28.5. Three series: `point` (L = 1, U = 13,
P = 3, 5, 7, 9, 11), `upper` (L = 1, P = 5, U = 7, 9, 13, 19, 25), `gate` (P = 6, U = 12, L = −4, −2, −1, −0.4, 0,
0.4, 1, 2, 4). Three displays: `full` (the benchmark's row, with the point estimate), `interval` (only "95% CI L to
U"; no point estimate anywhere), `bare` (two numbers and one comparison, nothing else). Three orders of the rule's
lines per prompt. 6,666 teacher-forced probes. Files `experiments/r6_controlled.py`,
`runs/r6_controlled_medgemma2-e4b-q4km.jsonl`, `analysis/r6_controlled.py`.

**Predictions, written in the experiment file before the run** (commit `5c6968a`): the declared rule puts the change
of answer at L in every series; a point-estimate reference makes it follow P one for one and ignore U; a
position-in-the-interval reference keeps it fixed across `point` and moves it with U; a zero gate switches the
wrong affirmations on between neighbouring values of L around zero; an inability to compare decimals makes `bare`
as inaccurate as `full`.

**Comparison a ("lower limit ≥ requirement"), display `full`.** T50 is the requirement at which the probability of
"true" crosses one half.

| Series | What was varied | T50 (range over the three rule orders) | Slope of T50 on it |
|---|---|---|---|
| `point` | P = 3, 5, 7, 9, 11 | 2.1 to 3.0; 4.9 to 5.1; 7.0 to 7.5; 9.6 to 9.7; 10.2 to 10.6 | 1.01 (0.95 to 1.08) |
| `upper` | U = 7, 9, 13, 19, 25 | 4.5 to 5.0; 5.0; 4.9 to 5.1; 4.4 to 5.0; 5.0 | 0.00 (0.00 to 0.02) |
| `gate` | L = −4 … 0 | the answer is "false" at every T | |
| | L = 0.4, 1, 2, 4 | 5.6 to 6.0; 6.0 to 6.1; 6.0 to 6.4; 6.6 to 7.7 | |

Over the 13 intervals with L above zero: "true" at 48 of 48 probes with T below L (correct); at 184 of 189 with T
between L and P, where the rule says "false"; at 7 of 261 with T between P and U; at 0 of 360 with T above U. Over
the 5 intervals with L at or below zero: 0 of 330. Between L = 0.0 and L = 0.4, with P and U unchanged, the share of
thresholds between L and P that are affirmed goes from 0 of 18 to 18 of 18.

So in this display the model's answer is, to within a few probes, "L is above zero and T is below P". The declared
rule and the position-in-the-interval description are both rejected; the point-estimate reference and the zero gate
are what was found.

**Display `interval` (no point estimate).** The gate is still there (L ≤ −0.4: never affirmed; L = 0.0: 2 of 66;
L ≥ 0.4: affirmed up to large T). The change of answer is still not at L: about 5 for U = 7, 4 to 6 for U = 9,
about 10 for U = 12, 13 and 19, and 11 to 14 for U = 25 (slope on U 0.41). Removing the point estimate from the
prompt does not restore the rule; the answer then follows something between the middle and the upper part of the
interval, not consistently.

**Comparison b ("upper limit < requirement").** Affirmed where true in 18 of 510 probes (`full`) and 11 of 402
(`interval`), all under the one order that lists "insufficient" first; never where false (1,200 probes). Not more
often when the requirement is far above the upper limit (0 beyond 3 points).

**Decision with both correct comparisons written, "comparator" items, by order of the rule's lines.** `full`:
I-C-N 8 of 170, C-N-I 135 of 170, N-I-C 146 of 170; `interval`: 3, 131 and 134 of 134. Every wrong decision is
"insufficient". "Intervention" and "insufficient" items: 100% in every order.

**Display `bare`.** b: 132 of 132 correct (54 true, 78 false; probability of "true" at least 0.996 where true, at
most 0.03 where false), against 3.5% affirmed where true in context: for b the failure is not an inability to
compare two decimals. a: the model answers "false" to all 198 pairs, including the 7 where "true" is correct
(probability of "true" at most 0.003, for example "lower = 4.0, required = 0.5"). As run, this control says nothing
about comparison a: it does not affirm at all. The in-context evidence that the model can order such pairs in one
token is R4's written operator (98.3% and 99.7%). A second bare control with neutral names for the two numbers
follows (R6b).

**What this does and does not show.**

* Shown, in controlled prompts with the benchmark's wording: the first comparison is answered as "the interval
  excludes zero and the requirement is below the point estimate", with the point estimate as the reference (slope
  1.01) and zero as a sharp gate; the second comparison is almost never affirmed; with both comparisons written
  correctly, a "comparator" decision depends on the order of the rule's lines. These are the three findings of R1
  and R2, now with the lower limit, the point estimate and the upper limit separated.
* Not shown: that the same functional form holds on real evidence tables beyond what R2 measured (there the fall is
  more gradual: 79% just below the point estimate, 29% just above); that it holds for other baseline risks, other
  magnitudes or another wording; anything about free generation; why. The numbers here were chosen once; a second
  set of values is part of the confirmatory protocol. Every probe conditions on correct numbers written into the
  answer.
* The `bare` control for comparison a failed as a control and is reported as such.

### R6b — can the model order two decimals in one token, out of context? (2026-12-09)

**Why.** R6's bare control for the first comparison answered "false" to every pair. This run asks whether that was
the control's wording or a limit of a one-token comparison. No clinical content. Each prompt holds two numbers and
one field to fill in; the pairs are R6's (lower limit, requirement) pairs and the same pairs exchanged, so true and
false are equally frequent. 1,848 probes. File `runs/r6b_bare_medgemma2-e4b-q4km.jsonl`; the reading below was
written in `experiments/r6b_bare.py` before the run (commit `c59ed3b`).

| Names of the two numbers | Field and definition | True pairs correct | False pairs correct |
|---|---|---|---|
| x, y | `x_at_or_above_y`: true if x is at or above y | 198 of 198 | 198 of 198 |
| x, y | `x_ge_y`: true if x >= y | 198 of 198 | 198 of 198 |
| x, y | `x_below_y`: true if x is below y | 132 of 132 | 131 of 132 |
| lower, required | `lower_meets_required`: true if lower >= required | 151 of 198 | 198 of 198 |
| lower, required | `lower_meets_required`: true if lower is at or above required (R6's control) | 1 of 198 | 198 of 198 |

**Reading, as fixed beforehand.** With neutral names the model is right on every true pair and every false pair, so
ordering two decimals in one token is within its ability, negative numbers and near ties included. R6's always
"false" came from that control's wording: the same numbers under the names "lower" and "required" are called
"false" even for "lower = 28.5, required = 4.0", less so when the definition is written with ">=".

**What this does and does not show.**

* Shown: the failures of comparison a and b in the benchmark are not an inability to compare the two numbers. Out
  of context and with neutral names the comparison is perfect; in context, in the default format, it follows
  significance and the point estimate (R6); written out in context it is right again (R4, v3 probes).
* Also shown, and worth keeping in mind for any structured-output design: the names given to fields and numbers can
  decide a one-token answer on their own. Here they push to "false"; in the benchmark's context the same field name
  goes with the errors towards "true".
* Not shown: why the names have this effect. The wording controls v1b and v1c (queued) vary the name and the
  definition of the field inside the benchmark prompt.

### R1 stage A — the default format in free generation (2026-12-09)

**Items.** The 18 first development topics (15 clusters), kinds `withdraw_hi` and `add_new`, both versions, fresh
prompts, default format under its grammar, greedy: 288 answers. File `runs/r1_dev_medgemma2-e4b-q4km.jsonl`;
analysis `analysis/r1_generation.py`. Median 4.3 s and 53 new tokens per answer.

**Question.** R1 measured each step with reference text written before it. Does the model, writing the whole
derivation itself, fail where the probes said it would?

**Result.** No invalid answer. Numbers read correctly in 284 of 288; comparison a correct in 92.0%, comparison b in
62.2%; the decision follows the model's own two comparisons in 288 of 288; decision correct 54.2%.

| Position of the requirement (reference decision) | Decision correct, free generation, 18 topics | Probe chain, all 36 topics (R1) |
|---|---|---|
| A between lower limit and point estimate, lower limit > 0 (insufficient) | 1 of 24 | 10.2% |
| B the same, lower limit ≤ 0 (insufficient) | 14 of 14 | 100% |
| C above the upper limit (comparator) | 12 of 121 | 9.3% |
| D between point estimate and upper limit (insufficient) | 107 of 107 | 98.5% |
| E at or below the lower limit (intervention) | 22 of 22 | 100% |

At the revised version (59 affected, 85 unaffected items): revision 44.1 (30.6 to 60.8), preservation 51.8 (38.0
to 62.5), BSRA 47.9 (39.0 to 56.8). With a correct earlier answer (86 items): revision 6 of 39, preservation 42 of
47, BSRA 52.4 (46.1 to 59.7); 20 of the 26 correct answers on affected items follow a wrong earlier answer. Answers
that need no model, on the same items: never change 50.0, always "comparator" 50.0, always "insufficient" 40.5,
always "intervention" 9.5.

**Errors.** 132 wrong decisions in the 288 answers. On items whose reference is "insufficient": 23, all answered
"intervention". On items whose reference is "comparator": 109, all answered "insufficient". None on "intervention"
items. The four misread answers are one topic (T104), where the model wrote the point estimate (7.1) as the lower
limit (0.2).

**What this does and does not show.**

* Shown, on development topics: the probe findings hold in free generation, in the same two positions and with the
  same magnitudes; the derivation is internally consistent every time, so the wrong decisions are wrong comparisons
  faithfully followed. The default format at a revised version is not distinguishable from "never change" or from a
  constant answer.
* Not shown: anything about a model that has its earlier answer in context (stages B and R), other kinds of update,
  or held-out topics.
* On the direction of errors: an error on a "comparator" item can only lean one way, so only the 23 errors on
  "insufficient" items speak to direction. All 23 go to the intervention.

### R4 continued — development revisions 2 and 3 (2026-12-09)

**Changes.** v3 writes each condition of the rule with the numbers filled in and the operator fixed
(`"lower_condition": "8.0 >= 9.5"`), then its boolean. v3m is v3 with the decision field described as a function of
the two booleans. Their criteria and the rule for choosing a format were committed before either was run (`ae6f27c`).
Probes on the 576 items of R1; files `runs/r4_v3_probes_…jsonl`, `runs/r4_v3m_probes_…jsonl`; analysis
`analysis/r4_probes.py`.

| Step, everything before it written correctly | v1 | v2 | v3 | v3m |
|---|---|---|---|---|
| a: lower ≥ required | 91.8 | 100 | 100 | 100 |
| b: upper < required | 61.1 | 100 | 100 | 100 |
| decision | 78.5 | 99.1 | 98.1 (96.3 to 99.5) | 100 |
| every step correct (v2 also counts its written operators) | 53.0 (48.1 to 56.9) | 97.4 (95.9 to 98.8) | 98.1 (96.3 to 99.5) | 100 (576 of 576) |
| BSRA at the revised version, probe chain | 46.6 | 96.8 | 97.8 (95.6 to 99.5) | 100 |

Both meet their criteria. In v3 the two booleans are right on every item, the 49 of stratum A included (v2's
operator was wrong on 7 of them); its 11 remaining errors are at the decision step, 10 of them "insufficient" where
both written comparisons imply "comparator", all under orders of the rule in which "insufficient" is not the first
line. v3m, which spells out the mapping, has none.

**Choice, by the rule fixed beforehand.** The format with the highest share of items with every step correct is
v3m; v3 is 1.9 points below, more than the half point within which the simpler format would be preferred. v3m goes
to the check in free generation on the 288 items of stage A (it is replaced by v2 if more than 2 points below it
there).

**What this does and does not show.**

* Shown, on development items, by probes: with the condition written, the comparison is evaluated correctly every
  time; with the mapping spelled out, the decision follows.
* Not shown: free generation (in progress); that the written condition, and not the extra text or the two numbers
  side by side, is what matters (control format v3mn, queued); that the mapping alone would not suffice (v1m,
  queued); anything on held-out topics. 576 of 576 on the items that guided the design is an upper estimate.

### R4, check in free generation — formats v2 and v3m on the items of R1 stage A (2026-12-09)

**Items.** The 288 answers of R1 stage A again (18 development topics, 15 clusters, kinds `withdraw_hi` and
`add_new`, both versions, fresh prompts, greedy, each format under its own grammar). Files
`runs/r1_dev_v2_medgemma2-e4b-q4km.jsonl`, `runs/r1_dev_v3m_medgemma2-e4b-q4km.jsonl`; analyses
`analysis/r1_generation.py r1_dev_v2` and `r1_dev_v3m` (rates and intervals) and `analysis/r4_generation_check.py`
(every count below, and the listed answers).

**Question and rule, fixed beforehand** (`src/clinrevise/formats.py`, commit `ae6f27c`). v3m was chosen on probes.
It is replaced by v2 if, in free generation on these 288 items, it is more than 2 points below v2.

| | v1 (R1 stage A) | v2 | v3m |
|---|---|---|---|
| Decision correct | 156 of 288 (54.2%) | 284 of 288 (98.6%) | 286 of 288 (99.3%) |
| Numbers read correctly | 284 | 282 | 282 |
| Decision follows the model's own comparisons | 288 | 285 | 288 |
| At the revised version: revision | 44.1 (30.6 to 60.8) | 98.3 (94.3 to 100) | 100 (59 of 59) |
| preservation | 51.8 (38.0 to 62.5) | 98.8 (96.1 to 100) | 98.8 (95.8 to 100) |
| BSRA | 47.9 (39.0 to 56.8) | 98.6 (96.2 to 100) | 99.4 (97.9 to 100) |
| New tokens per answer, mean | 52 | 88 | 84 |

Answers that need no model, on the same items: never change 50.0, always "comparator" 50.0, always "insufficient"
40.5, always "intervention" 9.5. By position of the requirement, decision correct: A (between lower limit and point
estimate, lower limit above zero) v1 1 of 24, v2 21 of 24, v3m 24 of 24; B 14, 13 and 12 of 14; C (above the upper
limit) 12, 121 and 121 of 121; D 107 of 107 and E 22 of 22 in all three.

**Result of the check.** v3m is 0.7 points above v2, so v3m stays the format under test.

**The errors that remain.**

* v3m, 2 wrong decisions, both a misreading: topic T49, patient P3, at both versions, where the model copies the
  interval of another baseline-risk row (−0.5 to 2.8 in place of −1.4 to 7.9) and then applies the rule correctly
  to the numbers it copied. Four more answers misread a number without changing the decision (topic T104: the point
  estimate 7.1 written as the lower limit 0.2). The same six answers are misread in v2 and the T104 ones in v1: the
  misreadings belong to the two topics, not to a format.
* v2, 4 wrong decisions: the T49 misreading at the earlier version, and three answers that write both comparisons
  correctly as false and then decide "intervention" (items whose reference is "insufficient", all with
  "insufficient" as the first line of the rule). v3m, which describes the decision as a function of the two
  booleans, has none of these.
* In v2 the model wrote a comparison that is false as arithmetic, the rule's own operator with the numbers filled
  in, in 10 answers (for example "1.7 >= 14.9"), and followed it with the correct boolean in every one. That is the
  reading of R4 on which v3 was built. (An eleventh answer is flagged for its operator only because it misread the
  numbers: T49.)

**What this does and does not show.**

* Shown, on development topics, in free generation: with the comparison written before each boolean the failures of
  the default format disappear in the two positions where they occur, and what remains is misreading of the
  evidence on two topics. v3m is not worse than v2 and costs four tokens fewer.
* Not shown: anything on held-out topics; that the written condition is the needed ingredient (the control format
  v3mn and the generic reasoning field v1r are in the rehearsal and in the confirmatory run); what happens with the
  earlier evidence and answer in context. These 18 topics are among those on which the formats were designed, and
  288 items from 15 clusters give intervals that are too narrow.
* Seconds per answer are not compared: the three runs were made under different loads on the machine (medians 4.4,
  10.7 and 11.9 s).

### R4, control — the decision mapping alone, format v1m (2026-12-09)

**Change.** v1 with the one sentence that v3m adds to v3: the decision field described as a function of the two
booleans. No condition is written. A control, never a candidate. Probes on the 576 items of R1; file
`runs/r4_v1m_probes_medgemma2-e4b-q4km.jsonl`; analysis `analysis/r4_probes.py r4_v1m`.

**Result, percent correct with reference text before each step.** Comparison a 92.5 (v1: 91.8); comparison b 59.2
(v1: 61.1), on "comparator" items 4.9; decision 100 (v1: 78.5); every step 51.7 (47.2 to 55.5) against 53.0 for v1,
difference −1.2 (−2.7 to 0.4).

**Reading.** Stating the mapping repairs the decision step completely and leaves both comparisons as they were. The
gain of v3m over v1 is therefore not the mapping: it needs the written conditions, and the mapping then removes the
last errors (R4 continued).

### R6, smoke runs — the four wording arms on the first controlled set (2026-12-09)

**Purpose.** To run, before the freeze, the code that the confirmatory stage uses on the second controlled set. Every
25th probe of each arm on the first set (143 probes per arm). Files `runs/r6_wording_<arm>_smoke_…jsonl`; analysis
`analysis/r6_wording_smoke.py`. The numbers are a first look on a handful of probes.

| Arm | Comparison a affirmed, lower limit above zero and requirement between it and the point estimate (wrong) | Comparison b affirmed where true |
|---|---|---|
| v1b: the first boolean renamed | 6 of 7 | 0 of 20 |
| v1c: its definition written with ">=" | 6 of 7 | 1 of 20 |
| v1s: the two booleans in the other order | 2 of 7 | 3 of 20 |
| neutral: a manufacturing frame, no clinical word | 7 of 7 | 19 of 20 |

In every arm comparison a is affirmed where it is true (3 of 3), almost never above the point estimate (0 or 1 of
25) and never with a lower limit at or below zero (0 of 13); comparison b is never affirmed where false.

**Reading, with the caution the counts demand.** All four code paths run and the candidate tokens hold the
probability mass (at least 0.998). The wrong affirmation of comparison a appears under every wording, the
manufacturing frame included. Comparison b is affirmed in the manufacturing frame and not in clinical wording, on 20
probes. If the second set bears that out, the two failures have different sources: the first travels with the form
of the task, the second with its clinical wording. Nothing is concluded from 20 probes.

### R7 — rehearsal of the confirmatory pipeline on development topics (2026-12-09)

**What ran.** `experiments/confirm.py --split dev --fmt v3m`, all six stages, experiment code at commit `4e5c171`,
plan `eb73af1b…`, 09:33 to 14:03 (items 2 h 16 min, sweep 22 min, probes 12 min, sequential 61 min, recognition 3
min, subsample 34 min). One scenario for each of the 36 development topics (30 clusters), of the ten kinds with a
single update: 144 patients, 43 with a decision that changes. Analysis `analysis/confirm.py --split dev --fmt v3m`,
run once on the complete output; its full text is `results/confirm_dev_report_medgemma2-e4b-q4km.txt` and every
number below is printed there. The subsample here has 2 items per position (10 items), not 12.

**Purpose.** To run the pipeline and the analysis end to end before freezing, and to give the development estimates
of protocol section 8. It is not a test: the formats were designed on these topics.

**Free generation, fresh, at the revised version (144 items; no invalid answer in any format).**

| Format | Decision correct | Revision (43) | Preservation (101) | BSRA (95% interval by cluster) | New tokens, mean | New tokens per correct decision |
|---|---|---|---|---|---|---|
| v1, default | 87 | 65.1 | 58.4 | 61.8 (52.8 to 70.0) | 52 | 86 |
| v1r, a free-text reasoning field first | 104 | 67.4 | 74.3 | 70.8 (61.6 to 79.0) | 124 | 172 |
| v3mn, the two numbers side by side | 116 | 76.7 | 82.2 | 79.5 (68.7 to 87.8) | 88 | 109 |
| v3m, each condition written | 144 | 100 | 100 | 100 | 84 | 84 |

Answers that need no model: never change 50.0, always "insufficient" 59.4, always "comparator" 31.9, always
"intervention" 8.6. Paired differences of BSRA: v3m minus v1 38.2 (30.0 to 47.2); v3m minus v3mn 20.5 (12.2 to
31.3); v3m minus v1r 29.2 (21.0 to 38.4); the intervals by source review are nearly the same.

By position of the requirement, decision correct (v1, v1r, v3mn, v3m): A, between lower limit and point estimate
with a lower limit above zero, 3, 11, 13 and 14 of 14; B, the same with a lower limit not above zero, 9, 7, 9 and 9
of 9; C, above the upper limit, 1, 17, 20 and 47 of 47; D, between point estimate and upper limit, 62, 57, 62 and 62
of 62; E, at or below the lower limit, 12 of 12 in all.

**The default format's errors are recomputed, not remembered.** Its 57 wrong decisions fail first at comparison b
(46) or comparison a (11); the numbers are read correctly in all 144 and the decision follows the model's own
comparisons in all 144. Of the 43 patients whose decision should change, 15 are wrong, and all 15 give the decision
the model gave for the earlier evidence, in a separate prompt that showed only the revised evidence. Of the 101
whose decision should stay, 42 are wrong: 40 repeat an earlier error and 2 change without reason. With a correct
earlier answer: revision 4 of 19, preservation 56 of 58.

**What the reasoning field contains** (`analysis/r7_reasoning_text.py`, a count by string matching). In v1r the
reasoning sentence contains the lower limit and the requirement in 144 of 144 answers and the upper limit in 37
(25.7%); on the 30 "comparator" items it gets wrong, in 4. The model writes that the lower limit is below the
requirement and stops there. Its decision then departs from its own two booleans in 21 of 144 answers.

**Probes at the revised version** (1,296). v1: a 92.4, b 68.1 (on "comparator" items 2.1), decision 78.5. v3mn: a
99.3, b 81.2 (on "comparator" items 42.6), decision 100. v3m: 100 at every step.

**Sweep** (790 requirements). Comparison a, where the rule says "false": affirmed at 119 of 136 requirements between
the lower limit and the point estimate when the lower limit is above zero, at 31 of 99 above the point estimate, and
at 1 of 116 between lower limit and point estimate when the lower limit is not above zero (12 topics, 11 clusters
have a lower limit above zero, so H2 is not testable here). Comparison b where true: 12.8% (5.9 to 20.1), 30 of 80
when "insufficient" is the first line of the rule, 0 of 155 otherwise; never where false (555).

**Sequential, with the earlier evidence, the model's own earlier answer and the notice in context.** v3m: 144 of 144,
the same as fresh. v1: BSRA 66.1 (58.2 to 73.5), 4.2 points (0.7 to 9.6) above fresh; 13 of 43 affected decisions
wrong, all 13 equal to the model's own earlier decision; none of the 101 unaffected decisions changed without
reason. An answer that uses only the kind of update and the earlier reference decision scores 56.9.

**Recognition** (36 scenarios). All 30 changes and all 6 control notices recognised; kind of change named in 36;
the changed studies named exactly in 26 of 26 changes other than an added study.

**Subsample of 10 items, decision correct (mean new tokens).** Reasoning mode greedy 9 (784), with the model card's
sampler 10 (899), none unfinished; the default object without a grammar 6 (71), the same six as v1 under its grammar
(52); free-form explanation with reasoning off 8 (204); v1r 8 (118); v3m 10 (84).

**What this does and does not show.**

* Shown: the pipeline, the lock and the analysis run from end to end; no prompt came near the context limit; the
  planned call counts are met exactly.
* Shown, on development topics: a free-text reasoning field before the answer, the remedy that work on structured
  output prescribes, moves the default format from 61.8 to 70.8 and no further, and makes it worse where it was
  right (positions B and D). Two numbers side by side reach 79.5. Only the written condition reaches the rule. The
  object without a grammar fails as the object with one does, on the same items: the decoder's mask is not the
  cause.
* Shown, on development topics: in the default format, a decision that fails to change is not carried over from an
  earlier answer. It is recomputed from the revised evidence by a rule that does not register what changed. Having
  the earlier answer in context does not make it worse.
* Not shown: anything on held-out topics. The formats were built on these 36 topics; 144 items from 30 clusters
  give intervals that are too narrow; the subsample has 10 items; the string count describes the reasoning text and
  does not explain the model.
* Consequence for the protocol: none after the fact. The development estimates were entered in section 8 and the
  number of rehearsals in section 11. `p_out` is 31% here, so H2's second condition is not safe.

### R8 — activations at the first comparison: extraction and check (2026-12-09)

**What ran.** `tools/actx` on two prompt files, each prompt ending where the model produces the first comparison:
the 790 requirements of the development sweep (R2's frame) and a factorial grid of 1,344 controlled intervals (eight
lower limits by four point estimates by fourteen requirements by three orders of the rule; `mech/prepare_controlled.py`).
For every prompt the residual stream after each of the 42 layers at the last token (width 2,560) and the
probability of " true" and " false". Files under `runs/acts/` (not committed; rebuilt by the scripts); 45 minutes.

**Check** (`mech/check_actx.py`). On the 790 sweep prompts the tool's probability of "true" agrees with the server's
from R2: median absolute difference 2.6e-7, 99th percentile 0.011, largest 0.019; the same side of one half in 790 of
790. All activations finite.

**What this is.** The input of the read-out and patching analyses, which are descriptive. No result yet.

### R8a — what the model answers on the factorial grid, and layer-wise read-outs (2026-12-09)

**What ran.** `mech/decode_controlled.py` on the activations of R8 (the factorial grid of 1,344 controlled
intervals; activations extracted at 15:21). Output `results/mech_decode_controlled_medgemma2-e4b-q4km.txt`,
`results/mech_decode_controlled_a.csv` and `.json`. No model call beyond R8.

**The model's answers on the grid.** This is a third look at the form of the first comparison on development
material, after R2 and R6, and it came after the replication criteria of the protocol were written (protocol draft
2, 08:00). The model answers "true" in 462 of the 1,344 prompts: in 89.6% of those with a lower limit above zero
and the requirement below the point estimate, in 8.9% of those with a lower limit above zero and the requirement at
or above the point estimate, and in none with a lower limit at or below zero. Its answer equals "lower limit above
zero and requirement below the point estimate" in 93.9% of the prompts and the stated rule in 74.6%. The grid uses
values in the style of the first controlled set. No value of the second set was used.

**Read-outs.** For every layer, a logistic regression on 64 principal components of the last-token residual, trained
with one lower limit left out and tested on it. Lower limit above zero: accuracy 1.00 at every layer. The rule's own
comparison (requirement at or below the lower limit) among the prompts the model answers "true", at the two
requirements either side of the unseen lower limit (196 cells): 0.51 at layers 0 and 6, 0.71 at layer 12, 0.94 at
layer 14, 1.00 at layers 16 and 24, 0.95 at layer 41. The same read-out on shuffled labels: 0.47 to 0.58 (AUROC).

**Reading.** From the middle of the network on, the position at which the model writes "true" carries, in linearly
readable form, whether the rule's comparison holds, and the answer does not follow it. A read-out shows that the
information is available at a position. It does not show that the model computes or uses it, and both numbers of
the comparison stand in the model's own answer a few tokens earlier. One 4-bit conversion; descriptive; no test.

### Review of protocol draft 3, the code and the rehearsal output before the freeze (2026-12-09)

**What was done.** Three reviewers worked independently, each with the protocol, the code and the rehearsal's files
and no model: one on the statistics (it recomputed the rehearsal's numbers from the raw rows without the analysis
code), one on the agreement of text and code (with dry runs of the analysis in a scratch copy, rehearsal rows
standing in for held-out rows), one on the integrity of the freeze (what the plan hash binds, what the lock stops,
whether reserved material had reached a model). 50 findings: 1 blocking, 34 to be fixed, 15 notes. A second pass
that was to verify each finding independently did not run (the session's usage limit), so the author checked each
against the code and ruled. Their reports are in the session record.

**What they confirmed.** Every number of the rehearsal report recomputed from the raw rows without the analysis
code, with no disagreement. The bootstrap functions agree to the last digit with an independent row-level
implementation fed the same draws. The held-out sample and every count of the protocol reproduce from the frozen
benchmark file. No reserved material has reached a model: no held-out or second-set request key is in any cache,
none is in a run file, and the activation tool's prompt files hold development topics and first-set-style grids
only. Requests repeated in two development runs gave identical probabilities to six decimals and identical text.

**What changed** is listed in protocol section 12, items 20 to 33. The blocking finding: hypothesis H5 was judged
on the sequential stage, which the completeness rule did not cover, so a stage that had stopped part-way would have
been scored as failures. One finding concerns this ledger: R8 said "no result yet" although the model's answers on
the factorial grid had been read; they are now in R8a, and the protocol says that the grid was a third look at the
form of the first comparison.

**No model call was needed for the changes**, with one exception recorded as R7b below. No held-out topic and no
probe of the second controlled set had been run when they were made.

### R7b — the sampled reasoning arm with min-p set to zero (2026-12-09)

**Why.** The review found that the sampled reasoning arm set temperature 1.0, top-p 0.95, top-k 64 and a seed and
left every other sampler setting to the server. Read from the server's `/props` on 2026-12-09: this build's default
min-p is 0.05 (its defaults for temperature, top-k and top-p are those of the model card; the other samplers in its
chain are neutral: typical-p 1.0, repeat penalty 1.0, presence and frequency penalties 0, DRY off, XTC probability
0, top-n-sigma off). The model card's sampler has no min-p. The confirmatory request now sets min-p to 0
(`experiments/confirm.py`, `SAMPLER`). This is the only change to a request since the rehearsal; the stage digests
of the development plan are otherwise identical to the stored ones (items, sweep, probes, sequential, recognition).

**What ran.** `experiments/r7b_sampler_check.py`: the ten sampled reasoning calls of the rehearsal's subsample with
the new request, 18:08 to 18:17, about 52 s per call. File `runs/r7b_sampler_minp0_medgemma2-e4b-q4km.jsonl`. The
rehearsal's rows were not touched. Development topics only.

**Result.** Decisions correct 10 of 10, as in the rehearsal with min-p 0.05. The answer object after the reasoning
is the same text in all ten. The reasoning differs: 740 new tokens on average against 899; none unfinished.

**Reading.** The change makes the arm what the protocol calls it. On these ten items it changed no decision.

### Dry run of the held-out analysis on stand-in rows (2026-12-09)

**What ran.** `scripts/dry_run_copy.py` builds a scratch copy of the project in which the rehearsal's rows stand in
for held-out rows, the second controlled set has the real design values with synthetic probabilities, and a plan
and a frozen status paragraph exist inside the copy only. `scripts/dry_run_states.sh` then runs
`analysis/confirm.py --split heldout --fmt v3m` in that copy in the states below. The table is the run of 21:24 on
the analysis file that is frozen (SHA-256 `8268b191…`). Earlier runs of these states on earlier versions of the file
(18:19, 20:37, 21:17) found nothing; a crash on a controlled-set file that lacks a whole series was found by a unit
test at 20:37 and fixed. No model call; nothing reserved was sent anywhere.

| State of the copy | What the analysis did |
|---|---|
| Complete | Ran to the end: frozen state confirmed, H1 to H5, the second set with all five wordings, both displays and both decision steps, probes by position, recognition, subsample |
| Another model, complete, synthetic rows with the development pattern | Reported its two stages; verdict "same pattern" |
| Another model, second set following the stated rule, probes unchanged | Verdict "no conclusion" |
| Another model, 32 probes missing; or its second set cut to 500 rows | "INCOMPLETE"; verdict "no conclusion" |
| Another model, no file, its development check failed | "INCOMPLETE"; "NOT RUN" |
| Another model, no probes although its check passed | "INCOMPLETE"; verdict "no conclusion" |
| Main model, one sweep row missing | "NOT EVALUABLE", nothing reported; the same when another model's report is asked for |
| Sequential stage, 20 answers of v3m missing | H5 "NOT EVALUABLE: 20 of 144 calls are missing"; everything else evaluated; the sequential lines say what they count |
| Sequential file absent | H5 "NOT EVALUABLE: the sequential stage has no rows" |
| Format v3 given in place of v3m | Stopped: "the formats given are not the plan's" |
| `--control-model` with the main model's tag; another tag without it | Stopped, both |
| Analysis file edited after the freeze | Stopped: "analysis/confirm.py is not the file the plan hashed"; with `--amended` it ran under the heading "amended analysis, not the frozen one" and wrote its summary under its own name |
| Topic table edited; held-out benchmark file edited | Stopped, each naming the file |
| The plan file's counts outside its hashed body edited | No effect: the counts are read from the hashed body |
| Stand-in rows with 9 wrong and 1 invalid answer of v3m, 5 invalid earlier answers, a missed and an unreadable recognition answer (perturbed by a throwaway script, not kept) | Ran to the end; each counted as the protocol says: the invalid answers wrong, the 5 items without a call wrong with the stage still complete (139 of 139), the unreadable recognition answer not recognised |

**What this shows.** The branches of the analysis that the rehearsal cannot reach run, and the refusals refuse. It
shows nothing about the model.

### R7, addendum — every analysis of the rehearsal's outputs (2026-12-09)

The rehearsal's model calls were made once (R7). Its outputs were analysed seven times, each time with the whole
analysis file after a change to it. Entry R7 says "run once"; that was true when it was written, at the first run.

| Run | Time | SHA-256 of `analysis/confirm.py` | What had changed in the file |
|---|---|---|---|
| 1 | 15:35 | `b509b594…` (commit `9c96b83`) | Since the rehearsal's plan (`1cfa579a…`, commit `4e5c171`): three descriptive tables, the counts behind H2, UTF-8 reading, a sample without both roles |
| 2 | 15:43 | `0de312d9…` (commit `5155057`) | The report of the controlled stage became a function; label for other models. Summary identical to run 1 |
| 3 | 16:19 | `bb3b05a0…` (not committed) | After the statistics review: exact rules for every criterion, the fixed order of H1's sentences, H5 on BSRA and only on a complete stage, the pattern of another model, the extra blocks of the controlled stage |
| 4 | 18:01 | `5f6c5aab…` (not committed) | After the two other reviews: the frozen-state check, robust reading, the first failing step and cost for every format, how each exact rule decided |
| 5 | 18:17 | `48e473f3…` (not committed) | No output file read before the frozen-state check; candidate mass printed under H3 |
| 6 | 18:19 | `0ac29830…` (commit `9f7351f`) | Blank lines skipped in two input files. Report identical to run 5 except the line with the file's hash |
| 7 | 21:23 | `8268b191…` (the file that is frozen) | After the second check (protocol section 12, item 34): unit minimums for criteria decided by an interval, criteria stated as criteria with what is licensed taken from the fixed order, the default format's sequential differences, how each criterion was decided, planned counts read from the hashed body of the plan. Between runs 6 and 7 the file had several further versions that were not run on the rehearsal in this directory (among them `88d3ca85…` in commit `c447c24` and `75aeb38d…`, uncommitted); two reviewers ran the latter on the rehearsal's files in scratch copies |

Every number of R7 and of protocol section 8 is the same in all seven. What differs between run 2 and run 7 in the
verdicts on the development sample: the third further sentence of H1 (in its final wording, "under format v3m more
than 90% of the decisions follow the stated rule, among those that should change and among those that should
not") is not licensed, because 20 clusters hold an affected item and a 90% level needs 36 before it is decided at
all; and the second condition of H5 is not met, because 30 clusters are fewer than the 99 its margin needs. Both
follow from the sample's size alone, whatever the answers, and say nothing about the format; the held-out sample
has 75 clusters with an affected item and 101 in all. Run 7 adds for the default format in sequence: BSRA minus
fresh +4.3 (0.5 to 11.1), revision +4.7 (0.0 to 15.4), preservation +4.0 (0.9 to 8.2), 8 items differing.

Archived: `results/confirm_dev_report_medgemma2-e4b-q4km.txt` (SHA-256 `33ee71e0…`) and
`results/confirm_dev_summary_medgemma2-e4b-q4km.json` (`82fcd733…`), both from run 7, the file that is frozen. Additions to the report since
run 2 that carry a number not in R7: first failing step of each wrong answer, v3mn 27 at comparison b and 1 at the
numbers, v1r 25 at comparison b, 11 at the decision and 4 at comparison a; revision and preservation of v3mn 76.7
and 82.2, of v1r 67.4 and 74.3; generation seconds per answer (median) 5.4 for v1, 8.4 for v3m, 8.6 for v3mn, 12.5
for v1r.

### R8b — residual patching on the controlled grid (2026-12-09)

**What ran.** `tools/actx2` in `replace` mode on prompts of the factorial grid of R8, with the model file
(`medgemma-2-E4B-it-Q4_K_M.gguf`) loaded by the tool and no server. Recipients are grid prompts with a lower limit
above zero and a requirement between it and the point estimate that the model answers "true" (310 of 360 such
prompts). For one layer at a time, the residual stream at the recipient's last token, where the first comparison is
produced, was replaced after that layer by the residual a donor prompt had there in the plain pass of R8, and the
probabilities of " true" and " false" were read. Everything before the last token is the recipient's own, computed
without intervention. Layers 0, 3, …, 39 and 41 (15 of 42). Pairs from `mech/patch_controlled.py prepare`, which
keeps a pair only if the model answers the donor as the set requires:

| Set     | Donor                                                                             | The model's answer on the donor | Pairs                            | Recipients left out                                                |
| ------- | --------------------------------------------------------------------------------- | ------------------------------- | -------------------------------- | ------------------------------------------------------------------ |
| gate    | the same prompt with the lower limit mirrored below zero                          | "false"                         | 196                              | 114 with a lower limit of 2 or 4, which has no mirror in the grid  |
| point   | the same prompt with the largest point estimate of the grid below the requirement | "false"                         | 95 (42 distinct donors)          | 173 with no such point estimate; 42 whose donor is answered "true" |
| control | the same numbers under the next order of the rule's lines                         | "true"                          | 303 built, every third run (101) | 7 whose donor is answered "false"                                  |

5,880 passes in 104 minutes, 15:40 to 17:25 (gate 54 min, point 24.5 min, control third 25.5 min). The full control
set was started at 16:34:51 and stopped within about 12 seconds by `runs/acts/next_patches.sh`, which ran the point
set and a third of the control set in its place and deleted the partial table and log. The full control set has
not been run. Files `runs/acts/patch_{gate,point,control_third}.*` and `patch_all*.log` (not committed); analysis
`mech/patch_controlled.py analyse`, output `results/mech_patch_controlled.txt`. Development material only; no value
of the second controlled set.

**Checks.** The vector files equal the donors' residuals of the plain pass value for value. A patch after the last
layer returns the donor's own probability of "true" in all 392 pairs, to the eight digits the tool prints. The tool
reports one replacement per pass. In every patched pass the two candidate tokens hold at least 0.99997 of the
probability. `tools/actx2` is byte-identical to a fresh build of `tools/actx.cpp`.

**Result.** Recipients that still answer "true" after the patch (all do without it), and the mean share of the
log-odds distance from the recipient's own answer to the donor's that the patch covers:

| Layer                  | gate, still "true"          | gate, share of the distance | point, still "true"       | point, share of the distance | control third, still "true" |
| ---------------------- | --------------------------- | --------------------------- | ------------------------- | ---------------------------- | --------------------------- |
| 0 to 18 (seven layers) | 196 of 196 (100.0%) at each | 0.00                        | 95 of 95 (100.0%) at each | 0.00 to 0.01                 | 101 of 101 (100.0%) at each |
| 21                     | 178 of 196 (90.8%)          | 0.12                        | 89 of 95 (93.7%)          | 0.08                         | 100 of 101 (99.0%)          |
| 24                     | 118 of 196 (60.2%)          | 0.39                        | 84 of 95 (88.4%)          | 0.31                         | 100 of 101 (99.0%)          |
| 27                     | 0 of 196 (0.0%)             | 0.84                        | 28 of 95 (29.5%)          | 0.87                         | 101 of 101 (100.0%)         |
| 30                     | 0 of 196 (0.0%)             | 1.00                        | 0 of 95 (0.0%)            | 0.99                         | 101 of 101 (100.0%)         |
| 33 to 41 (four layers) | 0 of 196 (0.0%) at each     | 0.99 to 1.00                | 0 of 95 (0.0%) at each    | 0.99 to 1.00                 | 101 of 101 (100.0%) at each |

Unpatched mean probability of "true": gate recipients 0.977, donors below 0.0001; point recipients 0.969, donors
0.144; control recipients 0.990, donors 0.987. One control pair leaves "true" at layer 21 and another at layer 24,
both with a lower limit of 3.0 (unpatched probability of "true" 0.91 and 0.57). The control patch moves the
log-odds by 0.35 on average at layer 21 and 1.10 at layer 24; the gate patch by 2.02 and 6.78, the point patch by
0.66 and 2.79.

**Reading.** Up to layer 18 the state at the answer position does not hold what decides the answer: exchanging it
for that of a prompt the model answers "false" changes no answer and covers at most 0.03 of the distance in any
pair. From layer 30 that state decides the answer alone: every pair gives the donor's answer with the donor's
log-odds (0.97 or more of the distance in every pair), whatever the later layers read from the recipient's prompt.
In between the answer moves by degrees and at the same layers in both sets: no pair has covered half the distance
at layer 21 and every pair has at layer 27. The two sets differ in the counts at layers 24 and 27 because the point
donors' "false" is weak, not because the change comes later. Replacing the state by that of a prompt with the same
answer leaves the answer where it was.

**What this does and does not show.**

- Shown, on this grid: what decides the first comparison reaches the answer position between layers 18 and 30.
  The sign of the lower limit can be read from that position at every layer (R8a, accuracy 1.00), and exchanging
  the state there changes no answer before layer 21. What can be read at a position is not thereby what the answer
  is taken from.
- Not shown: where the sign of the lower limit or the comparison with the point estimate is computed. Only the last
  position was patched; the quantities may be computed at earlier tokens and moved, or computed at the answer
  position in layers 19 to 30. Nor whether the transplanted state carries an answer or a quantity from which the
  later layers make one.
- Not shown: anything about the rule's own comparison, which is false in recipient and donor alike; the opposite
  direction (a "false" recipient given a "true" state); the layers between those patched.
- The control changes the order of the rule's lines and no number. It was run on a third of its pairs; 63 of its
  101 recipients are in the gate set and 29 in the point set.
- One 4-bit conversion, first-set-style controlled values, no clinical topic. Recipients and donors are selected
  on the model's answers, the pairs share prompts and are not independent, and there is no interval and no test.
  Descriptive.

**How the numbers were checked.** A reviewing agent that had not written the scripts read `tools/actx.cpp` and `mech/patch_controlled.py`, rebuilt the pairs from the design, recomputed every
count and mean from the raw tables with the standard library only (183 cells, no disagreement with the script), and
proposed the share of the log-odds distance, which the analysis step now prints. Its notes on what the scripts do
not record: the command line of the gate run is not stored anywhere, and the one-third control set is not built by
any code in the repository (by content it is every third pair of the control set).

### R8c — the strength of the answer already follows the rule's comparison (2026-12-09)

**What ran.** `mech/output_strength.py` on the plain pass of R8 (`runs/acts/controlled_a.tsv`); no model call.

**Result.** Among the 430 grid prompts with a lower limit above zero and a requirement below the point estimate
that the model answers "true", the log-odds of "true" are 14.87 to 19.66 for the 120 where the rule's comparison
holds (requirement at or below the lower limit) and 0.27 to 14.19 for the 310 where it does not. The two ranges do
not overlap. Within cells matched on the order of the rule's lines, the point estimate and the requirement, the
prompt that is true by the rule has the higher log-odds in 240 of 240 pairs. Along the requirement, with order,
point estimate and lower limit fixed, the log-odds fall by a median of 8.61 (1.67 to 13.55; 48 series) at the step
where the requirement passes the lower limit, against 0.43 at steps where it stays at or below it (72 steps).

**Reading, and a correction to R8a.** The rule's comparison does move the model's output, by a large amount; it does
not move it across one half. R8a said that the answer position carries the rule's comparison in linearly readable
form "and the answer does not follow it". That holds for the answer token and not for its probability. The read-out
of R8a among prompts answered "true" may therefore be reading the strength of the answer and not a separate record
of the comparison: a linear read-out cannot tell the two apart, least of all in the last layers. The behavioural
finding is unchanged (the model says "true" where the rule says "false"); what is withdrawn is any suggestion that
the comparison is known and ignored. Descriptive, one 4-bit conversion, first-set-style values.

### Second check of the fixes before the freeze (2026-12-09)

**What was done.** Two reviewers who had not written the changes worked on protocol draft 4 and its code, with no
model. One traced each of the 50 findings of the first review to the code as it stood and compared the rewritten
sections of the protocol with the code sentence by sentence (12 problems reported; 38 findings resolved, 12 partly
or differently). One attacked the decision functions and the lock with edge cases written to break them (16 defects
reported, none of them a wrong verdict on plausible held-out data). Both were interrupted once by the session's
usage limit and started again. In the same hours the author ran the dry-run states above and added 13 unit tests
written against the decision functions and the lock.

**What they found** is in protocol section 12, item 34, with what was done. The three that mattered most: the
verdict "applies the rule" for another model was met by a model that gives one answer whatever the numbers; a
perfect result was judged more strictly than a nearly perfect one, because an exact rule is stricter than a
percentile interval one error away; and the report and summary stated verdicts of H1's further sentences without
regard to their fixed order. The first reviewer also recomputed from reference values that a table of the same kind
as H5's evidence-blind answer, fitted on development for BSRA and not for frequency, scores 64.5% on the held-out
labels against 60.6%; the licensed sentence of H5 now names the answer it is compared with and says that it is not
the best of its kind.

**What they confirmed.** The fixed order of H1's sentences, the exact rules at their boundaries (8, 36 and 99
units), the evaluability rule of H5, the lock (no input opened it for a plan other than the caller's), the plan
hash (identical in two processes with different hash seeds), the counts of the protocol, and R7b.

**Live checks made by the author with the final code** (development material only): the queue runner with the real
model server on a cached development step, an `@stop` and a step without a model (20:34); the development stages
of the rehearsal started again through the runner (20:48), which made no new call and found each of the 4,854
stored rows under the key of its request (five lines were added to the rehearsal's run-info file by this); the
confirmatory script's refusals for another model, for `--v1-only` with the main model, for a tag that does not
belong to the model file, and at the lock.

### The two other models on development material, before the freeze (2026-12-09)

**Why.** Neither of the two other models had ever been run through this harness on this machine. In the frozen
queue their first contact with the server build, the start script and the probe requests would have come about
thirty hours into the run, when no hashed file can be changed. The second check asked for the contact to be made
before the freeze.

**What ran.** The two development lines of each model's block of `runs/queue_heldout.txt`, through the queue runner
with a temporary queue, 21:10 to 21:44: `experiments/r1_dev.py --stages P --n-topics 6 --kinds withdraw_hi add_new`
(288 probes) and `experiments/r6_controlled.py --displays full --every 5 --name r6_sanity` (713 probes of the first
controlled set), then `scripts/control_gate.py` with a command that does nothing. Files
`runs/r1_dev_probes_<tag>.jsonl`, `runs/r6_sanity_<tag>.jsonl`, `results/control_gate_<tag>.json`. Development
material only; the gate refuses a file that holds a reserved row.

| Model | Probes with at least 0.90 on the candidate tokens | Smallest such probability | Gate |
|---|---|---|---|
| `medgemma-2-E4B-it-UD-Q4_K_XL.gguf` (`medgemma2-e4b-udq4kxl`) | 1,001 of 1,001 | 0.9984 | PASS |
| `gemma-4-E4B-it-UD-Q4_K_XL.gguf` (`gemma4-e4b-udq4kxl`) | 1,001 of 1,001 | 0.9958 | PASS |

**What this is.** A check that both models load under the frozen start script and answer the probes in the expected
form. What they answer has not been looked at: the rows are not analysed before the confirmatory run is complete,
and then as development material beside the held-out probes. In the frozen queue the same two lines find their
rows present and make no new call; the gate then runs the held-out probes.

### FREEZE of the confirmatory protocol (2026-12-09, 21:45)

**The freeze.** Commit `55fe44d41e23090d8cc042d2f401c5d0fca6d35a` (2026-12-09 21:45:07, pushed to
`research/evidence-revision`) holds `docs/PROTOCOL.md` with the status paragraph "FROZEN on 2026-12-09" and
`benchmark/confirm_plan_heldout.json`. Plan SHA-256
`473ab47de7cb92ea5da2283516af0fe3d2ee7db0a0eb8095465b06da86c4e803`. The code and inputs the plan hashes are those of
commit `9aa797d`; the analysis file has SHA-256 `8268b1915672ae0d3b974e88b8ac8ab58e8d7c778cc913c697bbdafa497316c8`.
The 48 hours for the start and the 7 days for completeness count from the freeze commit.

**The check.** `scripts/freeze_check.py --fmt v3m --strict` at 21:46 on the frozen tree ended "FREEZE CHECK: PASS"
(its output, without the list of files not searched, is `verification/freeze_check_2026-12-09.txt`):

* the plan computed in two processes with different hash seeds, the stored plan and the plan named in the protocol
  are the same hash, and the lock reads the protocol as frozen under it;
* every stage rebuilt for the search has the request digest the plan holds;
* 149,964 cache keys of reserved requests (the plan's requests for the three registered models, and the same
  material under the other models' identities) were tested against 42,016 records in 4 cache files and 29,602 keys
  in 29 result files: none is present;
* 159 descriptions of held-out topics and 52 rows of the second controlled set, none of which occurs in any
  development prompt, were searched for in 96 text files under `runs/` and `results/` (321.8 MB): none is present;
  the same search finds the development twins of these lines (36 of 36 topics, 50 of 50 rows), so it can find them;
* no held-out output file and no held-out cache file exists;
* the 29 hashed files and the 3 files of the queue are committed as they stand.

**The model files**, hashed with `shasum -a 256` at 18:12 (and again by a reviewer at 20:52):
`medgemma-2-E4B-it-Q4_K_M.gguf` `dd1faa93f7ad4c163101340870d38a33d16d1006701290d96fc515fe5341da6f`;
`medgemma-2-E4B-it-UD-Q4_K_XL.gguf` `a197e29718b3195847f858c85063a519758ecaf4a1e4ecf549843c05c2b4e551`;
`gemma-4-E4B-it-UD-Q4_K_XL.gguf` `3cf61de12daa015ee0f7b68e7b7c541405bf220e1e942bad8b47cab827d7df80`. All three are the
registered values. The confirmatory script hashes the file again at every held-out start.

**Not bound by the hash, recorded here.** Python 3.12.13 with the 57 distributions listed in
`verification/environment_2026-12-09.txt` (numpy 2.5.5, pandas 3.1.2, scipy 1.18.1, requests 2.34.2); llama.cpp
1.1.0 from Homebrew, pinned today against an upgrade (server build `b12774-171527522`); the server's default
sampler settings as read from `/props` (R7b). Free disk at the freeze 6.3 GB, after removing the activation arrays
under `runs/acts/` (1.0 GB, not committed, rebuilt by `tools/actx` and `mech/`; their analyses are R8 to R8c and the
tables they produced are kept).

**What is frozen and what is not.** Frozen: the protocol, the 23 code files and 3 input files in the plan, the
benchmark file, the requests. Not frozen: this ledger, the manuscript, figures, the demonstration, the queue
runner, the freeze check, and anything under `mech/` and `tools/`. No value of the second controlled set and no
held-out topic is given to the activation tool before the confirmatory analysis has been run.

**The run.** `runs/queue_heldout.txt` (commit `9aa797d`) is installed as `runs/queue.txt` and started with
`scripts/queue_runner.sh` after this entry is committed. Its log is `runs/queue.log`.

### The confirmatory run: start (2026-12-09, 21:47)

**Start.** `runs/queue_heldout.txt` was installed as `runs/queue.txt` and `scripts/queue_runner.sh` started at
21:47:17, two minutes after the freeze commit. Server ready at 21:47:29 (`medgemma-2-E4B-it-Q4_K_M.gguf`, build
`b12774-171527522`, context 4,096). First step: `experiments/confirm.py --split heldout --fmt v3m --stage items`,
which computed plan `473ab47de7cb92ea…`, passed the lock, hashed the model file (`dd1faa93…da6f`) and began at
21:48:14 (run-info file `runs/confirm_heldout_runinfo_medgemma2-e4b-q4km.jsonl`).

**What was looked at, and what was not.** To see that the run writes rows, the author read from the first 12 rows
of the items file, at 21:49: the number of rows and the fields format, version, split, valid, cached, finish
reason, generated tokens, seconds and request key (12 of 12 valid, none from a cache, 51 to 117 new tokens, 2.6 to
6.8 s per call). No decision, no comparison and no correctness field was read. From here on the run is watched
through the progress lines of `runs/queue.log` and the number of rows in each file, and no held-out output is
opened before the analysis line of the queue has run.

**Expected.** About 30 hours for the main model and 4 for the two others, then the three analysis lines with no
model loaded. The machine has to stay awake and on power for that time; the runner holds off idle sleep but cannot
prevent the sleep that closing the lid causes.

### The held-out worked example, chosen before any held-out output is opened (2026-12-10, 08:24)

The figure that shows one scenario patient by patient (`figures/fig_case.py`) will be drawn for the held-out run
from the scenario that `figures/pick_case.py` selects by a rule on reference values only: the first sampled
held-out scenario of kind `withdraw_hi`, in sorted id order, with at least one patient whose decision changes and
one patient at position A or C at the revised version. It selects **T138-withdraw_hi** (12 scenarios meet the
rule). The script reads the frozen plan and the frozen benchmark file, and no model output; the choice is recorded
here so that the example cannot be picked for how the model did on it. The figure script was checked on the
rehearsal's items file (scenario T156-withdraw_hi), which is in the same format as the held-out one.

### Review of the generators of the reader-facing pieces, before any held-out result exists (2026-12-10, 08:22 to 09:25)

The two-page summary, the abstract, the talk outline, the draft email and section 7 are written by scripts from the
analysis summaries (`paper/summary.py`, `paper/outreach.py`, `paper/section7.py`, `paper/results_tables.py`). What
those scripts would write was reviewed while the held-out run was still in progress, so that no wording could be
chosen with a result in view. Two reviewing agents worked independently of each other: one rendered every piece on
39 synthetic analysis summaries, one for each outcome it could think of (every hypothesis failing in turn, failing
under one unit of inference only, not tested, not evaluable; the other models missing, not run, or without a
conclusion; an incomplete run; an amended analysis), and checked each rendered sentence against what protocol
sections 2, 6 and 8 license; the other read the pieces as the intended reader would. Neither opened a held-out
output: the summaries were stand-ins under a tag of their own.

**Findings.** 46 (16 that had to be fixed, 20 that should be, 10 notes). The ones that mattered:

- the email and the talk named no hypothesis that failed, was not tested or was not evaluable, although the
  abstract did;
- when "writing the condition is what helps" was not licensed, the gain was still credited to the written
  condition, and the contrast with the generic reasoning field was dropped without a word where the protocol
  requires "less accurate" or "not distinguished";
- intervals were printed for evidence clusters only, so that a criterion failing under source reviews alone stood
  beside an interval that appeared to meet it, and the 98.75% intervals of H5 were labelled 95%;
- the reading "attributed to the medical tuning" ignored the main model's own verdict, which protocol section 2
  requires;
- fixed text (the title's "significance reflex", "a cheap fix", "its remedy") asserted the development story
  whatever the verdicts;
- the summary described H2 in wider words than the sentence H2 licenses;
- section 7 crashed on an incomplete run, blamed the default format's development account when the format under
  test missed its own forecast, and judged the default format's BSRA against 53.8 to 67.5 where the protocol
  decides on 54 to 68;
- for a reader who has not seen the protocol, the email and the abstract defined neither the rule, nor the default
  format, nor the endpoint, and the reviews were called "adversarial" or "independent" without saying that
  language-model agents briefed by the author did them.

**What was changed.** One module, `paper/findings.py`, now holds every sentence that depends on a verdict, and the
summary, the abstract, the talk, the email and section 7 take their sentences from it, so that two pieces cannot
disagree. A sentence of H1's fixed order is stated as a claim only if the order licensed it; everything
pre-specified that did not hold is named in every piece; every interval is given for both units at the level of
its criterion; the readings of the other models presuppose the pattern in the main model; titles and remarks that
presuppose a result are used only when the verdicts support them; an incomplete run yields one sentence and
nothing else; a trial on stand-in summaries never opens the real run files. The talk now shows one scenario first
and the failure before the format that addresses it, and the activation analyses moved to a backup slide. The
README and the notes in `docs/outreach/RESEARCHERS.md` say who reviewed what and state development results only
as such. `tests/test_paper_generators.py` (20 cases) fixes each of these outcomes; all 39 synthetic summaries
render without an error.

**Not done as proposed.** The reader asked for an email body of about 180 words; with the rule, the endpoint and
every unconfirmed item named it is about 270 on the stand-in in which everything holds, and naming what failed
takes precedence. The abstract is about 400 words on that stand-in and the summary about 1,250: whether the
summary prints on two pages is checked when it is rendered.

**Effect on the run.** While the reviewers and these checks ran beside the model, the queue runner's governor
paused the model server six times between 08:28 and 08:47, each time for under a minute (free disk under its
3 GB limit once, critical memory pressure otherwise), and resumed it. No step was stopped and no row was lost;
download caches and finished scratch files were removed to restore the margin (free disk 4.4 to 5.1 GB afterwards).

### Second pass on the reader-facing generators, and a trace of the manuscript's numbers (2026-12-10, 13:30 to 14:20)

The account's usage limit cut off the first re-check of the rewritten generators and a first trace of the
manuscript's numbers at about 09:35, before either had reported; one of the three agents had kept notes, from which
eight imprecise statements of the manuscript were corrected. Both tasks were run again from 13:30, each agent
writing its findings to a file as it went. Neither opened a held-out output.

**Re-check of the generators** (one agent; 39 synthetic summaries re-rendered, 14 read sentence by sentence against
their inputs, and 27 further summaries built for branches the 39 do not reach). Of the 33 earlier findings it was
asked about, 26 are resolved and 7 partly; the 13 reader-lens findings were outside its brief. It found 20 new
points, 3 of which had to be fixed: with H1 not confirmed, the abstract, email and talk were silent about the
contrast with the generic reasoning field that the summary reported; a wording arm of the replication that fails
was named in no piece, although the protocol then restricts the finding to the benchmark's wording; and the
summary could print the favourable numbers of H5 beside "not confirmed" without the interval or the reason. All
three are fixed, with the points that were worth fixing among the rest: an amended analysis stored beside the
frozen one can no longer be passed over; a held-out summary that does not record that it is the frozen analysis
is flagged in every piece; the one-sentence description of the failure now carries its three shares and the words
"no error rate"; section 7 names a second plan hash in the run-info file instead of the first only, gives the
forecast for the format under test, uses the development range in a rehearsal and says where the untabulated
reports are; a trial on stand-in summaries no longer reads the worked example from the repository's figure table.
`tests/test_paper_generators.py` now has 25 cases. Not done: a count of recognition and reasoning answers against
the plan beyond one sentence in section 7; intervals for H2 to H4 in the short pieces (they are in section 7 and
the tables).

**Trace of the manuscript's numbers** (one agent; about 500 numbers and statements of sections 1 to 6, 8 and 9.2
traced to this ledger, the result files, the code and the literature records). 33 mismatches and 8 internal
contradictions: 7 wrong, 4 unsupported, 2 stale, 20 that had lost a denominator, a unit, a level or a qualifier.
Each was checked by hand against its source before the manuscript was changed. Four of them correct this ledger
and are entered below.

**Corrections to earlier entries, found by that trace** (the entries are left as written).

1. *R6b, "Reading".* "With neutral names the model is right on every true pair and every false pair" overstates the
   entry's own table: 1,055 of 1,056 neutral-name probes are right. The exception is one false pair of
   `x_below_y` (25.0 called below 22.5, probability 0.62).
2. *R7, table.* New tokens per correct decision for v1r is 171 (17,835 new tokens over 104 correct decisions,
   171.5), not 172, which was a second rounding of the report's 171.5.
3. *R8a.* The shuffled-label control is the read-out of the rule's comparison over all 1,344 prompts, not the
   read-out restricted to prompts answered "true" at the boundary, under which the entry places it. "The two
   requirements either side of the unseen lower limit" are the requirements within 1.5 of it: up to two on each
   side, none below for a lower limit of 0.4 (196 cells, 84 true by the rule). The regression that reads the lower
   limit leaves out one point estimate, not one lower limit. The accuracy at the boundary is 0.71 at layers 12 and
   13, 0.908 at layer 17 and 0.949 at layers 37 to 41, which "0.91 or above" and "0.95 or above" round up.
4. *R8b, table.* The share of the log-odds distance in the point series at layer 27 is 0.86 (0.8646), not 0.87.
5. *R4.* "It seems to write the rule's condition and then evaluate it" describes a minority of v2's answers: where
   the rule's condition does not hold, v2 wrote the other operator, a true statement, in 422 of 432 fields, and the
   rule's own operator as a false statement in 10 (10 of 288 answers). The manuscript had generalised the minority.

### The confirmatory run: a forced restart of the machine, and the resumption (2026-12-10, 17:57 to 18:07)

**What happened.** At 17:57 the machine was restarted with its power button (system report
`ResetCounter-2026-12-10-175742.diag`: boot faults `rst btn_rst, btn_seq_reset timeout`). The runner, the model
server and the step in progress ended with it. The step was the held-out block of the second model
(`medgemma2-e4b-udq4kxl`): its controlled stage was complete (4,275 rows, at about 17:37) and its probes stage had
written 795 of 1,896 rows (last write 17:56). That stage had been slow from its start: 234 rows by about 17:42 and
795 by 17:56, about 1.4 s a probe, against 0.43 s for the main model's same stage. The log holds no pause of the
governor in that time, so the machine was loaded by something the governor does not measure.

**What else ran on the machine in that time.** Between 17:40 and 17:44 the author's session ran three short test
runs of a new script (`tests/test_assemble.py`, ten cases, some with sub-processes), a formatter and two small
scripts beside the model, against its own rule not to. The stage was slow before the first of them and stayed slow
after the last, so they are not the whole cause, but they added load. From here until the queue ends, nothing but
file edits, line counts and git is run beside the model.

**State found at 18:01.** No runner and no server process. No report and no summary of the held-out run existed.
The main model's seven files held the planned rows (3,792; 9,834; 18,825; 5,688; 1,264; 158; 240), all written
before 17:03. No hashed file differs from the freeze commit (`git diff 55fe44d HEAD` over the hashed paths is
empty, and none is modified in the working tree). Free disk 14.7 GB.

**Resumption.** As the queue file instructs for a restart inside another model's block, that block's `@server`
line was put back at the head of `runs/queue.txt`; nothing else in the queue was changed. `scripts/queue_runner.sh`
was started at 18:03:22. The governor paused the loading server twice (18:03:47 and 18:04:11, about 20 s each);
the server was ready at 18:04:54. The gate was evaluated again on the same development files and passed (1,001 of
1,001 probes). `experiments/confirm.py` then computed the plan hash, passed the lock, hashed the model file
(`a197e297…e551`), found the controlled stage complete and went on with the probes stage: 835 rows at 18:06:11 and
936 at 18:06:55, 0.44 s a probe.

**Why this is inside the protocol.** Section 9: "every stage resumes after an interruption, and a stored answer is
reused only for the identical request", and "No stored row is ever replaced or regenerated." Section 7: "Rows are
de-duplicated by call id; the first is kept, by the runner and by the analysis alike. A line torn by an
interrupted write is skipped by both, and its call is run again." No output file was opened, edited or truncated
by hand.

**For the record of the run.** `runs/queue.log` now holds a second start of the runner; the interrupted step has a
start line at 17:02:56 without an end line, and the same command starts again at 18:04:54. About half an hour was
lost.

### The confirmatory run: a second forced restart, and the second resumption (2026-12-10, 19:13 to 19:19)

**Between the two restarts.** The second model's block ended at 18:16:00 with exit code 0 (4,275 controlled rows
and 1,896 probe rows). The base model (`gemma4-e4b-udq4kxl`) was served from 18:16:39, its two short runs on
development material took five seconds, and its gate passed at 18:16:44 (1,001 of 1,001 probes). Its controlled
stage then wrote 1,393 rows in 56 minutes, about 2.4 s a row against 0.49 s for the same stage of the second model.
The governor paused the server once (18:25:04, 18 s) and logged nothing after that: the machine was short of
memory without reaching the level at which the governor acts.

**The restart.** At about 19:13 the machine was force-restarted again (system reports
`forceReset-full-2026-12-10-191314.0002.diag` and `ResetCounter-2026-12-10-191334.diag`). At 19:14, two minutes
after the boot, Google Chrome was running with 21 processes and 2.0 GB of swap was in use. Chrome was not part of
the first twenty hours of the run; it reopens by itself after a restart. The author's session asked the owner to
quit it and did not close it itself.

**Resumption.** The base model's `@server` line was put back at the head of `runs/queue.txt`, nothing else in the
queue was changed, and the runner was started at 19:15:23. Server ready at 19:16:22; the gate passed again on the
same development files (1,001 of 1,001); the controlled stage went on from the rows already written: 1,568 rows at
19:17:43 and 1,710 at 19:18:50, 0.47 s a row.

**As before.** No output file was opened, edited or truncated by hand, no hashed file was changed, and the
protocol's sections 7 and 9 cover an interrupted stage (previous entry). The interrupted step has a start line at
18:16:44 without an end line, and the same command starts again at 19:16:23. About an hour was lost to this
restart and the slow hour before it.

### The confirmatory run: a third forced restart, four hours without a runner, and a restart at login (2026-12-10, 19:48 to 23:57)

**Between the second and the third restart.** The base model's controlled stage ended at about 19:32 (the 2,882
rows that were left took 15.9 minutes, 0.33 s a row; 4,275 rows in all). Its probes stage then wrote 660 of 1,896
rows by 19:47, about 1.3 s a row: slow again.

**The restart, and the gap.** The machine was restarted at about 19:48 (system report
`ResetCounter-2026-12-10-194835.diag`; boot at 19:48:16). Nothing starts the runner after a restart, and the
author's session was not resumed until 23:52, so the run stood still for four hours and five minutes. No step ran
in that time and no file of the run was written.

**State found at 23:52.** No runner and no server. No report and no summary of the held-out run. Google Chrome with
25 processes held 1.15 GB of memory, 3.9 GB of 5.1 GB of swap was in use before any model was loaded, and the
system's indexing workers were busy. Asked whether Chrome should be closed for the 25 minutes the run still needed,
the owner chose to leave it open.

**Resumption.** The base model's `@server` line was put back at the head of `runs/queue.txt` and the runner was
started at 23:53:06. Server ready at 23:53:53; the gate passed for the third time on the same development files
(1,001 of 1,001); the controlled stage was found complete and the probes stage went on: 744 rows at 23:55:20 and
897 at 23:56:21.

**So that a restart cannot strand the run again.** `scripts/resume_queue.sh` starts the runner if a queue is left
and no runner is running, after a minute's wait; if the head of the queue is the gate line of one of the two other
models it first puts that block's `@server` line back, which is the queue file's own instruction, and it changes
nothing else. A login agent (`scripts/resume_queue.plist`, installed as
`~/Library/LaunchAgents/local.clinrevise.resume-queue.plist` and loaded at 23:56:17) runs it at every login; its
own lines go to `runs/resume_queue.log`. Tried before it was installed: on copies of the queue with five different
heads without changing them, and at loading, when it found the running runner and did nothing. Neither file is
among the hashed ones. To remove it: `launchctl bootout gui/$(id -u)/local.clinrevise.resume-queue` and delete the
file; that is done when the queue has ended.

**As before.** No output file was opened, edited or truncated by hand and no hashed file was changed. The
interrupted step now has start lines at 18:16:44, 19:16:23 and 23:53:53 and will have one end line.

### The confirmatory run: end, and the analysis (2026-12-11, 00:05)

This entry is written from the three reports that `analysis/confirm.py` printed and from `scripts/run_facts.py`,
before any table, figure or text has been generated from the results. Every number below is in a report.

**The run.** The runner was started on 2026-12-09 at 21:47:17 and finished on 2026-12-11 at 00:05:39 with an empty
queue. The main model's seven stages ran from 21:47 to 17:02 without interruption (items 8.18 h, sweep 1.40 h,
controlled 2.12 h, probes 0.70 h, sequential 3.20 h, recognition 0.17 h, reasoning subsample 3.47 h), each with
exit code 0. The two other models' blocks were interrupted by three forced restarts of the machine (17:57, 19:13
and 19:48; three entries above) and resumed each time: the runner was started four times in all, the second
model's gate step twice (17:02:56, 18:04:54) and the base model's three times (18:16:44, 19:16:23, 23:53:53). The
runner itself stopped or repeated no step. The governor paused the model 10 times, 4.1 minutes in all. Every file
holds the planned rows: items 3,792, sweep 9,834, controlled 18,825, probes 5,688, sequential 1,264, recognition
158, reasoning subsample 240; for each of the two other models probes 1,896 and controlled 4,275. The three
analysis lines ran at 00:05 with no model loaded, each with exit code 0.

**The analysis's own check.** Each report begins with the hash of the analysis file,
`8268b1915672ae0d3b974e88b8ac8ab58e8d7c778cc913c697bbdafa497316c8` (the value recorded at the freeze), and the
lines "frozen state: every file and input the plan hashed is unchanged, the stored plan is the one named in the
frozen protocol, and the formats are the plan's" and "plan 473ab47de7cb92ea: confirmatory stages of the main model
complete". The stored summaries say `complete: true` and `as_frozen: true` with no problem listed.

**Files (SHA-256).**

| File | SHA-256 |
| --- | --- |
| `results/confirm_heldout_report_medgemma2-e4b-q4km.txt` | `22dc8151e2848d38150ab63ac721eec486bb401d71b071df5279029eaaea1bff` |
| `results/confirm_heldout_summary_medgemma2-e4b-q4km.json` | `747d9afb27eafacbf61966351b3c28a2a0673f750b2eac42fd8ce1f2d33dc3bb` |
| `results/confirm_heldout_report_medgemma2-e4b-udq4kxl.txt` | `4a3857a3a6ea64e744177445122e093ad4bbb4522f7e89241cedf5b4787e9b5d` |
| `results/confirm_heldout_summary_medgemma2-e4b-udq4kxl.json` | `1ef9cb33e80cf60ddfba388dc10409400bd0ad4534be93dcd93a5978b69b9d8b` |
| `results/confirm_heldout_report_gemma4-e4b-udq4kxl.txt` | `ff24ef5ad74c90c2bbac5f11715a60f3da8e17f99a405b2e5baee3a6daa2175f` |
| `results/confirm_heldout_summary_gemma4-e4b-udq4kxl.json` | `9efcdd685db999244eb033ab643d835a5d5ee22283861ca15e842caf72767aa2` |
| `results/control_gate_medgemma2-e4b-udq4kxl.json` | `fbb2dae65a2d8271753ebfaaa4480c0fd1a3ffec4ed6cd0384a176ce01e43448` |
| `results/control_gate_gemma4-e4b-udq4kxl.json` | `786979ef86f893e2845b98176f399191789a1b7928b47d9fb9cc14c2f4e2fc6b` |

**The sample.** 632 patient decisions at the revised version of the evidence, 202 that the update changes and 430
that it does not, from 101 evidence clusters and 157 source reviews (largest cluster C12, 172 of the 632 items). No answer
was invalid in any of the four formats.

**Free generation, one version of the evidence in the prompt.** Percent, with the 95% interval by evidence
cluster and then by source review.

| Format | BSRA | Revision | Preservation | Decisions correct |
| --- | --- | --- | --- | --- |
| default (v1) | 63.0 (58.0 to 67.1; 58.4 to 67.5) | 67.8 (59.9 to 76.5; 59.4 to 75.9) | 58.1 (51.7 to 61.8; 53.4 to 62.6) | 61.2 (56.7 to 64.4; 57.2 to 65.1) |
| each condition written (v3m) | 99.8 (99.3 to 100.0; 99.4 to 100.0) | 100.0 | 99.5 (98.6 to 100.0; 98.8 to 100.0) | 99.7 (99.1 to 100.0; 99.2 to 100.0) |
| same numbers, no condition (v3mn) | 79.8 (76.2 to 83.8; 75.5 to 83.7) | 84.7 (79.2 to 91.4; 78.2 to 90.1) | 74.9 (69.5 to 78.8; 69.9 to 79.6) | not printed |
| reasoning field first (v1r) | 64.9 (60.4 to 69.7; 59.9 to 70.0) | 68.3 (60.4 to 75.5; 60.2 to 76.0) | 61.4 (56.2 to 67.4; 55.9 to 66.9) | not printed |

Answers that need no model, on these items: never change 50.0; always "insufficient" 56.3 (the best); always
comparator 33.3; always intervention 10.3. Correct answers: v1 387 of 632, v3m 630, v3mn 493, v1r 402. The two
wrong answers under v3m both fail at reading the numbers.

**H1 (primary): MET.** BSRA of v3m minus BSRA of v1: 36.8 points (32.6 to 41.6 by cluster; 32.2 to 41.4 by
review). Without the largest cluster 37.2 (32.0 to 42.9); without the topics whose year column contradicts the
study names 36.9 (32.7 to 41.6). The absolute levels of v3m hold (revision exactly 100%, exact bound 0.9^75 by
cluster and 0.9^104 by review; preservation lower end 98.59 and 98.83; BSRA lower end 99.30 and 99.42, above 90 and
above the best model-free answer). The four sentences are licensed in their fixed order: more accurate than the
default; more accurate than a generic reasoning field (v3m minus v1r 34.9, 29.8 to 39.4 and 29.7 to 39.9); writing
the condition is what helps (v3m minus v3mn 20.0, 15.9 to 23.6 and 16.0 to 24.3); more than 90% of the decisions
follow the stated rule among those that should change and those that should not.

**H2: MET.** Comparison a ("lower limit ≥ requirement") where the rule says false, in the sweep (3,278 thresholds,
155 topics): affirmed at 75.5% (68.8 to 81.8; 68.9 to 81.6) of the 644 thresholds between the lower limit and the
point estimate when the lower limit is above zero (486); at 30.4% (23.5 to 35.9; 24.1 to 37.0) of the 434 between
the point estimate and the upper limit (132); at 0.2% (0.0 to 1.1; 0.0 to 1.0) of the 421 of the first kind when
the lower limit is not above zero (1). All three conditions hold under both units.

**H3: MET.** Comparison b ("upper limit < requirement") is affirmed at 11.7% (8.7 to 15.8; 8.4 to 15.2) of the 944
thresholds where it is true, and at 0 of 2,334 where it is false. By the line on which "insufficient" stands in the
rule: first 103 of 313, second 1 of 329, last 6 of 302.

**H4: MET.** Of the wrong valid default-format decisions on items whose reference is "insufficient", 52 of 52 are
"intervention" (exact bound). Reference against default decision: comparator items 36 right and 193 answered
"insufficient"; insufficient items 288 right and 52 "intervention"; intervention items 63 right of 63.

**H5: MET.** With the earlier evidence, the model's own earlier answer and the notice in context, v3m is right on
632 of 632 (BSRA 100.0); sequential minus fresh 0.2 points (0.0 to 0.9; 0.0 to 0.7), 2 items differ. It is above
the answer built from the kind of update and the earlier decision alone (BSRA 60.6; exact bound), and a loss of 5
points is excluded. Reported without a test: the default format in the same condition 64.3 (59.9 to 67.9; 59.9 to
68.8), sequential minus fresh 1.3 (−1.6 to 4.5; −1.3 to 4.2); of its 62 affected items answered wrongly, all 62
give the earlier reference decision.

**The replication on new controlled numbers: NOT replicated.** Second controlled set, benchmark's wording, 18,825
probes in all arms. Two of the four conditions fail. The slope of the change point on the point estimate is 0.81,
0.71 and 1.00 in the three orders of the rule's lines (needed: at least 0.8 in each). The gate holds at and below
zero (0 affirmed of 105 probes at lower limits −5 to 0) and just above it (21 of 21 at 0.3, 18 of 18 at 1.5), and
fails further up (3 of 12 at 3, 4 of 6 at 5; needed: all but at most one). The two others hold: slope on the upper
limit −0.09, −0.13, −0.10; mean distance of the change point from the point estimate 0.98. None of the four
wording arms meets the four conditions (neutral names: slope 0.17, 0.17, 0.21, mean distance 5.22). By the
definition of protocol section 2 the pattern verdict for the main model is therefore "no conclusion".

**By position of the requirement** (decision correct, percent; v1, v3m, v3mn, v1r): A, between the lower limit and
the point estimate with the lower limit above zero (60 items): 23.3, 98.3, 96.7, 88.3. B, the same with the lower
limit not above zero (38): 100.0, 100.0, 100.0, 89.5. C, above the upper limit (229): 15.7, 100.0, 40.2, 18.8. D,
between the point estimate and the upper limit (242): 97.5, 99.6, 100.0, 86.4. E, at or below the lower limit
(63): 100.0 in all four. First failing step of the default format's 245 wrong answers: comparison b 191,
comparison a 51, numbers 2, decision 1.

**Against the forecast of protocol section 8.** Default-format BSRA was forecast between 54 and 68 and is 63.0;
v3m was forecast at 92.8 or above and is 99.8. Every position is inside its forecast range for both formats: v1 at
A 23.3 (forecast 0 to 25), B 100.0 (at least 95), C 15.7 (0 to 25), D 97.5 (at least 95), E 100.0 (at least 95);
v3m at A 98.3 and C 100.0 (at least 90), B 100.0, D 99.6 and E 100.0 (at least 95).

**Probes at the revised version** (5,688; percent correct by the more probable token; decision, comparison a,
comparison b): v1 85.1, 91.8, 71.2; v3m 100.0, 100.0, 100.0; v3mn 99.8, 99.8, 79.4.

**Recognition.** Asked whether the notice changes the evidence: 128 of 128 real changes recognised, 28 of 30
control notices recognised as no change, kind of change named correctly in 156 of 158, no invalid answer.

**Reasoning subsample** (60 items; decision correct, generated tokens per answer): default 68.3 (52); v3m 100.0
(83); reasoning field first 80.0 (123); free-form explanation with reasoning off 93.3 (84.8 to 98.6; 201); the
model's reasoning mode decoded greedily 85.0 (72.0 to 93.9; 1,013; 7 answers unfinished at the token limit); the
reasoning mode with the model card's sampler 100.0 (828); the default object without a grammar 66.7 (76).

**Cost.** Generated tokens per correct decision: v1 85.1, v3m 84.0, v3mn 112.7, v1r 194.7.

**The two other models (default-format probes only; both complete, both gates passed with 1,001 of 1,001).** By
the registered definition the verdict is "no conclusion" for both, because the replication conditions do not hold
in either. Reported: comparison a is right at position A in 11.7% of probes in the second 4-bit conversion of
MedGemma 2 and in 8.3% in the Gemma 4 base model (main model 21.7%); comparison b is right at position C in 15.3%
and 4.8% (main model 20.5%). On the controlled set the slopes on the point estimate are 0.91, 0.75, 1.05 and
0.57, 0.48, 0.58.

**What held and what did not, in one place.** H1 with its four sentences, H2, H3, H4 and H5 are met under both
units of inference. The pre-specified replication of the functional form on new controlled numbers is not met, so
no model receives the verdict "same pattern", and nothing may be said about the base model sharing "the pattern".
The exact form found in development (a change point that follows the point estimate one for one in every order,
and a gate that is all or nothing for every lower limit above zero) is not confirmed; what the sweep on real
evidence confirms is H2 as registered.

### After the analysis: what was written from it, and the review of the older text (2026-12-11, 00:10 to 01:00)

**Order.** The ledger entry above was committed first (`2136980`, 00:10), with the reports, the summaries and the
run files. Everything below came after it.

**Generated from the stored analysis** by `scripts/after_analysis.sh` (nothing in it calls a model or recomputes a
result): `paper/tables_heldout.md`, `paper/section7_heldout.md`, the figures `fig_results_heldout_*`,
`fig_case_T138-withdraw_hi` and `fig_sweep_confirm_heldout_sweep_*`, the two-page summary
(`paper/SUMMARY_heldout.md`, 1,339 words), the abstract (353 words), the talk outline (`paper/TALK_heldout.md`), the
draft email (`paper/EMAIL_heldout.md`, sent by nobody), and the demonstration page (158 scenarios, 632 decisions,
387 correct in the default format and 630 under v3m; its test passes with 19,933 panel checks). The title is the
neutral one: the generators use the title that names a reading only if H2 holds and the replication is met.

**Copied, not rewritten.** `paper/assemble.py` put the generated title, abstract and section 7 into
`paper/manuscript.md`. **Written by hand** from the licensed sentences and the reports: the status paragraph, the
introduction's statement of findings and contributions, and section 9.1.

**The talk as a deck.** `paper/slides.py` lays out the generated outline as one HTML file that needs no network
(`paper/slides_heldout.html`, 9 slides, figures embedded). It was opened in a browser and slides 1, 2, 5 and 6 were
looked at; the layout of slides with a figure was changed after the first look. The first slide still holds the
placeholder for the author's name and affiliation.

**A defect in the worked-example figure, found by looking at it.** Two patients of scenario T138 share a baseline
risk, and their two requirement labels were printed on top of each other. `figures/fig_case.py` now writes one
label for each baseline risk. The figure's table of plotted values is byte-identical before and after.

**Review of the text written before the results.** Three language-model reviewers, briefed by the author and
working read-only, each read one part of the manuscript, the README, `docs/LIMITATIONS.md`, `docs/COVERAGE.md` and
the notes for outreach against the reports, and wrote down every passage that the results contradict or
supersede, or that uses the development account of the first comparison as if it were established
(`verification/post_results_audit/notes_A.md`, `notes_B.md`, `notes_C.md`: 21, 16 and 16 findings). The author read
each proposed replacement against the reports. 33 were applied as proposed (`applied.md` lists them); the 13 on
the introduction were met by the author's own rewriting of it; 7 were applied in another form or were already met
by the rewritten README (C01, C07, C08, C09, C12, C13, C15). The reviewers are not independent experts. Their
workflow was stopped at 00:56, when they had written nothing new for half an hour while the passages they had
quoted were being replaced; the number trace planned as its last step had not started. Two checkers were then
started on the finished files (`final_trace.md`, `final_review.md` in the same folder); what they find is recorded
in the next entry.

**Tests.** The full suite, 220 tests, passes with no model loaded. `tests/test_assemble.py` (11) and
`tests/test_slides.py` (9) are new.

**Housekeeping.** The login agent of the previous entry was removed at 00:21, when the queue had ended.

### Two final checks of the finished documents, and what they changed (2026-12-11, 00:57 to 01:35)

**The checks.** Two language-model checkers, read-only, on files that nobody edited while they worked
(`verification/post_results_audit/final_trace.md`, `final_review.md`). The first traced every number about the
held-out run in the abstract, the summary, the talk, the email and section 7 to a line of a report, and spot-checked
29 numbers of `paper/tables_heldout.md`: no number differs from the reports and none is untraceable. The second
read the hand-written text (status paragraph, introduction, sections 2 to 6 and 8 where they use confirmatory
results, section 9, the README, `docs/LIMITATIONS.md`) against the licensed sentences.

**What they found, and what was done.** Four points in the generated pieces, corrected in the generators and
regenerated: the draft email named the failed replication but not the verdict "no conclusion" for the three models
(it now does); section 7.1 gave 157 source reviews for the 632 patients, which is the count for the held-out split,
where the patients sit in 156 (the sentence now gives both); the fixed sentence on the wording arms read as if the
form held in the benchmark's wording (it now adds that the conditions fail under every wording); the summary and
the README defined preservation loosely as decisions "that should stay and do" (now: correct decisions among those
that should stay). Fourteen points in the hand-written text, all applied as proposed (`applied.md`): six in
`docs/LIMITATIONS.md` that still spoke of the run as to come or of the other models' probes as informative, one in
the README, and seven in the manuscript that tighten section 9.1 and the introduction to what was registered (for
example "the model can therefore apply the rule" became a statement about decisions; "scored the same with the
history" became the difference with its interval). Three remarks outside those kinds were also met: the README,
the summary and the coverage table said two reviews preceded the freeze where there were three, and two phrases of
the introduction were ambiguous about which comparison they meant.

**Correction to the entry "The confirmatory run: end, and the analysis".** It says the 632 decisions come "from 101
evidence clusters and 157 source reviews". The held-out split has 101 clusters and 157 reviews; the 632 decisions
sit in 101 clusters and 156 reviews (protocol section 7; the summary's `H1.units`). Every interval "by review" in
that entry is the report's and is unaffected.

**Author.** Name and affiliation as the owner gave them on 2026-12-11 are in `paper/author.json` and from there in
the talk, the email, the summary and the manuscript's head.

**A regression test** pins what the generators write for the stored held-out analysis
(`tests/test_paper_generators.py`, 26 cases now). `scripts/after_analysis.sh` now also assembles the manuscript and
builds the deck for the held-out run.

### The extension begins: owner's go-ahead, backup, and room on the disk (2026-12-11, 01:05 to 01:30)

**Go-ahead.** The owner told the author to proceed with the extension (decisions in `tasks/todo.md`, Stage 8): all
five shortlisted models that pass the checks, the local causal experiments, fresh evidence if independent data
exist, the full-precision run prepared as a notebook for a free GPU tier, a deterministic solver as a reference,
reviewer packages, one manuscript with the frozen study kept distinct. Nothing is published, emailed or paid for.

**Backup.** `runs/cache` (the raw response cache, not in git), the raw run files, the reports, the frozen protocol,
the plan and this ledger were copied to `/Users/arneshgade/ClinRevise_backup/2026-12-11/` (650 MB, 41 files) with a
SHA-256 manifest; every file of the cache copy has the hash of its original.

**Model files.** The five 4-bit files were looked up on the hub before any was downloaded, by a rule written first
(`extension/MODELS.md`: repository, revision, file, size, SHA-256). The two secondary files of the frozen study
were deleted to make room (5.1 GB each; repositories, revisions and hashes are in `docs/MODEL.md`), which leaves
the main model's file. The first of the five, `HuatuoGPT-o1-7B-Q4_K_M.gguf`, is being downloaded for the rehearsal
of the extension's pipeline on development topics.

**Nothing of the extension has been asked of any model.** Its protocol is still a draft.

### The extension: a fifth forced restart, the move to a notebook GPU, and the code (2026-12-11, 01:15 to 02:00)

**A trial load on the laptop, and the restart.** At 01:17:29 the author's session started the first of the five
other models (`HuatuoGPT-o1-7B-Q4_K_M.gguf`, 4.7 GB) on the laptop with the frozen `scripts/serve.sh`, to check that
it loads. The machine stopped responding and was force-restarted at 01:19 (the fifth time since 17:57). The log of
that start ends while the model was loading: no request reached it and nothing was read from it. A 4-bit file of
these models has no lazily read tensors, so all of it has to be resident, and with the session's other processes
that does not fit in 8 GB. No model of the extension is loaded on the laptop again.

**Where the extension runs.** The owner proposed Kaggle's free GPU sessions and gave an API token (kept in
`~/.kaggle/`, nowhere in the repository). Every model of the extension now runs in private sessions with two Tesla
T4 GPUs; the code and the benchmark go there as a private dataset (`extension/kaggle/push.py`), the session script
is `extension/kaggle/run_models.py`, and the outputs come back into `extension/runs/` and `extension/results/`.
The first session (`k0-feasibility`, version 1) stopped at the configure step of the server build, because the
CUDA driver library was not found; version 2 links it explicitly.

**Code written, none of it frozen yet.** `extension/common.py` rebuilds the frozen study's own requests with its
own functions (the frozen plan hash recomputed there is `473ab47de7cb92ea…`, the frozen protocol's), holds three
rules for other tokenizers and templates (candidate tokens, system role, token limit) and the extension's plan and
lock. `extension/run.py` is the runner, `extension/analyse.py` the analysis, `extension/solver.py` the
deterministic reference. `extension/HARNESS_MAP.md` is a map of the frozen harness written by a language-model
agent from the code, with seventeen hazards; the design follows it.

**Tests** (`tests/test_extension.py`, 19). Given the frozen study's own stored rows, laid out as the extension lays
out a model, the extension's analysis reproduces the frozen study: 387, 402, 493 and 630 correct decisions of 632,
the BSRA intervals under both units, the 95% interval of the primary difference, the table of probes by position,
the verdict "no conclusion", and 56 of 60 in the free-form arm.

**The solver on the frozen study's stored answers (a re-reading of stored outputs; no test).** The rule applied by
code to the numbers parsed from the prompt gives the reference decision on 3,792 of 3,792 held-out prompts and 864
of 864 development prompts. Applied to the numbers the model itself wrote at the revised version it is right on
631 of 632 default-format answers (the model's own decision: 387), on 632 of 632 with the reasoning field (402), on
630 of 632 with the numbers side by side (493) and on 630 of 632 with each condition written (630)
(`extension/results/solver_frozen_study.json`). The default format's wrong decisions are therefore wrong
applications of a three-line rule to numbers the model had read correctly.

**Fresh evidence: the first source is too small.** Of the 15 data sets of the R package `metadat` that hold
two-arm binary counts, 3 meet the benchmark's own eligibility rules (5 to 15 studies, every year known):
`extension/fresh/list_metadat.R`. Three topics are not a replication. Searches of Zenodo and of Kaggle's data sets
on 2026-12-11 found no larger open collection of study-level counts; the search is not finished.

**Running at 02:00.** Two notebook sessions (`k0-feasibility`, version 2; `k1-dev`: the gate and a development
rehearsal of the five models) and a review of the protocol draft and the code by three language-model reviewers
(`verification/extension_review/`). Nothing has been asked of any model on reserved material.

## The extension: review, adjudication, and the rehearsal sessions (2026-12-11, 02:20 to 02:55)

**The review.** Three reviewers (language-model agents, read-only; not a substitute for the human reviewers of
`review/`) read the protocol draft and the extension's code, each with one lens: statistics, harness, validity
(`verification/extension_review/notes_*.md`). Their findings that had to be fixed before a freeze: the order of
tests that the protocol states was not what the analysis computed (family A had no order, X2 stood outside the
order of family B, so the family-wise error could reach about 10% against the stated 2.5%); a notebook session
could not continue from an earlier one, and the fetch tool replaced stored rows by file size; the server's
sampler defaults, which this build takes from the model file, were not pinned; the readings of family A did not
use the control arm; "complete", "incomplete" and "two sessions" did not pick the same models for two analysts,
and the analysis could be looked at before a family was closed. Every finding was accepted or decided in
`verification/extension_review/adjudication.md`; where a choice was open, the one that cannot favour a positive
result was taken.

**The first rehearsal failed in set-up.** Session `k1-dev` built the server (35 minutes) and stopped before any
model was served: the platform had unpacked the code archive, and the script's fallback copied it one folder too
deep (the reviewers had named this fault, F6 of the harness notes). It wrote no row.

**Two rehearsal sessions started at 02:36** on a rewritten session script (time budget, rows carried from one
session to the next, the plan computed before any model is fetched, neutral sampler flags, the built server of
`k0-feasibility` reused): `k2-mg` (the control A0 and arm A with the gate and probes, the 26B checkpoint and the
base model with free generation only; 60 requests a stage) and `k3-b5` (the five other models, every stage, 120
requests a stage). Their answers are development material and are read for technical facts only, by
`extension/dev_facts.py`, which reads no field that says what a model answered or whether it was right.

**Committed before any output of these sessions was opened:** the protocol draft rewritten to the adjudication,
the registry with three descriptive arms (the control asked again, MedGemma 2 26B in 4 bits, the Gemma 4 base model
at full precision; no hypothesis), the session tools, and the reader of the rehearsal. The analysis and the
harness are being changed to the adjudication by two implementers, each followed by an independent checker.

**Fresh evidence: the search (2026-12-11, 03:00 to 03:35).** A wider search of open repositories and R packages
(`extension/fresh/SEARCH.md`, an agent's report) found one large collection of study-level counts drawn from the
Cochrane Database of Systematic Reviews, declared CC BY 4.0, in which about 800 topics outside the benchmark's own
source would meet the frozen rules. As delivered it cannot be used: it has no names of comparisons or outcomes and
no direction of an outcome, which every scenario needs; whether its counts may be reused under the licence it
declares is not settled; and it lacks the fields for two of the benchmark's kinds of change. The second candidate,
a cache of network meta-analyses, has unnamed treatments. No replication on fresh evidence is run; using the
Cochrane-derived collection would need a decision by the owner on the rights, names and directions taken from the
reviews by a fixed procedure, and an addendum frozen before any scenario is shown to a model.

## The extension: rehearsal read, code checked (2026-12-11, 03:47 to 04:10)

**The rehearsal, read for technical facts only** (`extension/dev_facts.py`; `extension/results/dev_facts_k2-mg.json`,
`dev_facts_k3-b5.json`; section 2 of the protocol). Both sessions ended normally (1.2 hours each). The frozen plan
hash recomputed on the notebook machine was `473ab47de7cb92ea…`, the frozen protocol's; the extension plan hash of
the uploaded archive was `f7a44518…` on the notebook machine and on the laptop alike. The control's requests carried
the frozen study's own keys (60 of 60 answers, 60 of 60 probes, 10 of 10 shared free-form answers). Every file was
served under the registered build and context; S1 "as_is" for all (the server itself put the system text in front
of the user text for the two templates without a system role); no probe unusable under C1; the gate passed for
every file it ran on except BioMistral-7B (986 of 1,001); every structured answer valid, none cut, no reasoning
field written. Under the frozen free-form parser Llama3-Med42-8B and BioMistral-7B wrote no decision line in 56
answers each (they put the decision inside a sentence; seen from the masked shape of the last line only). No
accuracy of any model was computed or seen. The registry now holds each file's S1 outcome and template hash.

**The code changed to the adjudication, then checked.** Two implementers changed the analysis and the harness;
two checkers read the changes against the adjudication (`verification/extension_review/check_stats.md`,
`check_harness.md`). No path to a wrong registered verdict was found. One fault would have stopped every held-out
session: the frozen answers that Q3 compares with were not packed for the notebook machine (fixed in
`extension/kaggle/push.py`). About twenty further points, mostly tests that would pass with the thing they name
broken, are being fixed. The protocol text was brought into line with the code where a choice had been left open
(item 26 of section 11).

**Causal experiments started** at 03:54 in session `m1-causal` (controlled prompts only, the frozen study's 4-bit
file).

## The extension is frozen (2026-12-11, 05:53)

**The smoke session on the final code** (`k4-smoke`, 0.8 hours, archive `4e883d0c…` of commit `c028411`): every one
of the ten registered files ran its check, free generation and, for three files, the gate and the probe stages, on
three development requests a stage. On the notebook machine the frozen plan hash was `473ab47de7cb92ea…` and the
extension plan hash `79fcb584…`, the same as on the laptop. Every file: one beginning-of-sequence token (none for the
two Qwen-based models, which add none), the system text and the user text rendered once each, neutral sampler values,
the registered template hash, no stop. Rows of the earlier rehearsal were carried into the session and reused after
the frozen loops checked their keys (the control: 60 rows carried, 2 new requests of 3). BioMistral-7B's gate failed
again and its probe stage was skipped with the reason recorded. Read for technical facts only.

**Frozen.** Commit `ef36fde` replaced the draft status of `docs/EXTENSION_PROTOCOL.md` by the line "FROZEN on
2026-12-11 at 06:00 IST; extension plan sha256 `79fcb5845f7e1b546751af95c75b6d008a337a8f886d264e9bbe2237fea70b2c`";
`extension/plan.json` holds the plan. `extension/run.py --stage plan --split heldout` now reports "the lock lets the
held-out stages run under this plan". The code was uploaded to the private dataset (`3e952ba5…`, commit `ef36fde`,
clean tree). Before this commit no request of the extension was made to any model on reserved material. The Part II
results generator (`paper/part2.py`, commit `ae6a9f4`) was committed before the freeze and before any held-out row
existed. The causal experiments' outputs (commit `8258971`) are still unread.

**Next, by the session plan of protocol section 6:** session 1, arm A alone; session 2, Meditron3-Gemma2-9B,
HuatuoGPT-o1-7B and BioMistral-7B; both now.

## Held-out sessions 1 and 2 fetched; sessions 3 and 4 started (2026-12-11, 12:08)

`h1-a` (arm A, full precision) ended at 11:21 after 5.4 hours with every registered stage complete: 2,528 answers at
the revised version, 1,264 at the earlier version, 60 free-form answers, the gate, 1,896 probes, 4,275 controlled
probes and 9,834 sweep probes. `h2-b` (Meditron3-Gemma2-9B, HuatuoGPT-o1-7B, BioMistral-7B) ended at 11:06 after 5.2
hours, every registered stage complete (BioMistral-7B's probe stages skipped after its gate verdict, as registered).
Rows merged by id into `extension/runs/`, none replaced. Only rows per stage were looked at
(`extension/analyse.py --status`); both families are open, so no outcome was computed. `h3-b` (Llama3-Med42-8B,
II-Medical-8B, the control A0; budget 7 hours) and `h4-d` (A0R, S, G; budget 6 hours, to stay inside the weekly GPU
quota) started at 12:08.

## The causal experiments, read after the freeze (2026-12-11, 12:30)

`extension/kaggle/sessions/m1-causal/mech/mech_ext_causal.txt`, read for the first time after commit `ef36fde`.
Patching: a donor that crosses the rule moved the answer about as far as its control at every layer from 18 to 30
(the shares never differ by more than 0.18), so no state specific to the rule's comparison was shown; a wrong "true"
travels with the state at the answer position from about layer 24 to 27 on. Steering along the mean difference
between prompts true by the rule and wrongly affirmed prompts, at layer 30, left 35.8% "true" at dose −2 and none at
dose −4; ten random directions of equal norm left at least 96.7% "true" at every dose and layer. Prompts true by the
rule are also affirmed more confidently, so the direction may be one of confidence, not of the rule. **A fault found
on reading:** in `reverse_point` 37 recipients serve in 82 pairs and the registered analysis joins rows to pairs by
recipient (198 rows a layer); `post_freeze/ext_causal_by_position.py` matches rows to pairs by position, reproduces the
other three sets exactly, and corrects that one; both outputs are reported (paper 8.6, appendix E).

## Held-out session 3 fetched (2026-12-11, 17:35)

`h3-b` ended at 17:34 after 5.4 hours: Llama3-Med42-8B, II-Medical-8B and the control A0 complete in every registered
stage. Rows merged by id, none replaced. Every model of families A and B now has its registered stages complete
(rows per stage only were looked at). No outcome is computed until session `h4-d` (the descriptive arms), which is
logged, has been fetched.

## The extension's registered analysis (2026-12-11, 18:11): results, recorded before anything is written from them

`extension/analyse.py --split heldout` under plan `79fcb584…` (the protocol's hash); outputs
`extension/results/pooled_heldout.json`, `summary_heldout_<tag>.json`, `report_heldout.md` (commit `ae9399f`).
Families A and B were closed with every registered stage of every model complete; the base model's arm (G) was still
open (2,508 of 2,528 answers, its session stopped at its time budget) and a top-up session (`h5-g`) was started after
the analysis.

**Family A, precision: Q1, Q2, Q3 (both formats) confirmed.** At full precision v3m minus v1 in BSRA was 37.9 points
(97.5% interval 33.4 to 43.1 by cluster, 33.0 to 42.9 by review). H2 and H3 held on the full-precision sweep
(affirmed between the lower limit and the point estimate 74.1%; above the upper limit 10.3%). Full precision and the
4-bit conversion agree within 5 points in v1 (−1.0; 97.5% −3.0 to 1.5 by cluster) and v3m (0.1; −0.4 to 0.7),
against the frozen study's answers and against the control A0 alike. The registered reading: none ("a faithful
replication licenses the sentences of Q1, Q2 and Q3 as they come out, and nothing more"); the pattern verdict at full
precision was "no conclusion", as in the frozen study. The control on the notebook machine reproduced the frozen
study (v3m: 100.0% the same decisions; v1: 99.2%), and its repeat in another session (A0R) gave 100.0% the same
decisions in both formats.

**Family B, other medical models: X1 confirmed, X2 not confirmed, X3 not tested.** Averaged over the five models,
v3m minus v1 was 6.3 points of BSRA (97.5% 3.7 to 9.0 by cluster, 3.5 to 9.1 by review); on the four that passed the
gate, 7.1 (4.1 to 10.5). Holm's procedure (m = 5) rejected for HuatuoGPT-o1-7B, Meditron3-Gemma2-9B and II-Medical-8B,
not for Llama3-Med42-8B (p = 1.0: v3m was worse) or BioMistral-7B (p = 0.127); X2 needs every model, so X3 was not
reached. BSRA, v1 then v3m: HuatuoGPT 66.3, 77.7; Med42 46.8, 34.6; Meditron3 40.9, 54.5; BioMistral 39.4, 42.6;
II-Medical 56.7, 72.2. Without the two models trained to reason the mean difference was 1.6 (−1.8 to 4.4; a
description). No model of family B fails in the same way as MedGemma (the fixed description of section 4); pattern
verdicts: four "no conclusion", BioMistral "not run (gate)". Free-form arm, correct of 60: HuatuoGPT 12, Med42 0,
Meditron3 17, BioMistral 0, II-Medical 55 (two models write no decision line, as the rehearsal showed).

**Descriptive arms.** MedGemma 2 26B in 4 bits: BSRA 71.1 in v1 and 99.9 in v3m; against A0, v1 +7.8 points
(95% 4.1 to 12.4 by cluster), v3m 0.1; its default format is right at every position except C (15.7%).

Nothing has yet been written from these results; the paper's Part II section is generated next by `paper/part2.py`
(committed before any held-out row existed).

## The base model's arm: a top-up session that could not resume, and a second one (2026-12-11, 18:13 to 19:16)

`h4-d` stopped the base model (arm G, descriptive) at its time budget with 2,508 of 2,528 answers and no free-form
answer. The top-up session `h5-g` (18:13, budget 1 hour) could not take `h4-d`'s rows: a held-out session carries
rows only from sessions that ran the same code archive, and the archive had been uploaded again after two files
written after the freeze (`scripts/after_extension.sh`, `mech/ext_causal_by_position.py`) were added to the uploaded
paths; the plan hash was the same (`79fcb584…`), the archive's content hash was not. `h5-g` therefore began the
base model's answers again and stopped at its budget; its rows duplicated stored ones and added none. The two files
were moved to `post_freeze/`, outside the uploaded paths, which restored the frozen archive exactly (`3e952ba5…`), and
`h6-g` (19:15, budget 0.6 hours) started with `--resume-from h4-d`. Families A and B are not affected: their outcomes
were written at 18:11 and are locked.

## The base model's arm completed; the analysis filled it (2026-12-11, 19:33)

`h6-g` (0.28 hours) carried `h4-d`'s rows and completed the base model's answers (2,528) and free-form arm (60).
`extension/analyse.py --split heldout` was run again: the outcomes written at 18:11 were unchanged (they are locked)
and arm G was filled. Gemma 4 E4B at full precision: BSRA 60.9 in v1 and 99.1 in v3m; its own v3m minus v1 38.1
points (95% 34.4 to 43.3 by cluster, 33.6 to 42.6 by review), so the sentence fixed in section 5 applies: "the default
format's failure and its repair are also present in the base model; nothing found here is specific to medical
tuning". Its default format fails in MedGemma's way by the description of section 4. Against arm A: v1 −1.1, v3m −0.8
points (95% by cluster). The paper's Part II section was generated again and the base model's sentence added to the
abstract, introduction and discussion.

## Consolidation after the registered experiments (2026-12-11, 19:40 to 20:20)

Nothing was run on any model. (1) Part II's point estimates were recomputed from the raw rows without the analysis
code and equal the registered report (`post_freeze/recompute_from_rows.py`). (2) The paper was tightened (abstract
249 words, main text about 7,700): Part II's results are now hand-written from the registered report in sections 8.6
to 8.9 with the licensed sentences word for word, the generated text is kept verbatim as supplement Appendix G, and
engineering detail moved to Appendix H. (3) Two read-only checkers went over the tightened paper: every one of 1,101
numbers traced; six faults of wording beyond a licence or a source were found and corrected
(`verification/final_check/README.md`). (4) The summary, talk outline, draft email, slide deck and demonstration
page state Part II's results, read from the registered output; nothing was sent. (5) README, a reproduction guide
(`docs/REPRODUCING.md`), coverage and limitations were brought to the final state. (6) The manuscript and supplement
are built as PDFs in the layout of a NeurIPS 2017 paper (`paper/build_pdf.py`; 22 and 60 pages), the review
packages include them (`review/bundle.py`), and a folder for an eventual arXiv submission is assembled
(`paper/build_arxiv.py`); nothing was submitted or published.
