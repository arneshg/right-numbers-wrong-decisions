# Five-minute talk: Revising the right decisions when the evidence changes: a frozen-protocol test of a medical foundation model

## Slide 1. The question

- What a medical foundation model with unchanged weights does with a patient's decision when the evidence behind it changes
- Arnesh Gade, All India Institute of Medical Sciences (AIIMS), New Delhi, India
- Independent research; not affiliated with, endorsed by or conducted with Google or Google DeepMind.

> Notes (about 20 seconds): One question: when a study is added, withdrawn or corrected, does the model change exactly the decisions it should, and keep the others? I will show where the default answer goes wrong and what a change of answer format does, measured on one laptop under a protocol frozen before the test.

## Slide 2. One patient panel, one update

- Figure: `figures/out/fig_case_T138-withdraw_hi.png`
- Scenario chosen by a rule on reference values before any output was opened
- After the change: default format 1 of 4 decisions correct, written-condition format 4 of 4

> Notes (about 50 seconds): Patient P2 (baseline risk 50%, requires 16.3 points): the rule gives insufficient before and comparator after, so the decision should change. Default format after the change: insufficient (wrong; it wrote upper 15.6, required 16.3, "upper_below_required": false). Written-condition format: comparator (correct; it wrote "15.6 < 16.3", "upper_below_required": true). Patient P1 (baseline risk 30%, requires 16.5 points): the rule gives comparator before and comparator after, so the decision should stay. Default format after the change: insufficient (wrong; it wrote upper 11.7, required 16.5, "upper_below_required": false). Written-condition format: comparator (correct; it wrote "11.7 < 16.5", "upper_below_required": true).

## Slide 3. Task, rule, score

- Studies → pooled estimate with 95% interval → absolute risk reduction at the patient's risk → rule → decision
- Rule: intervention if lower limit ≥ required benefit; comparator if upper limit < it; else insufficient
- BSRA: mean of correct changes and correct non-changes; never changing scores 50; best answer that needs no model here (always insufficient): 56.3

> Notes (about 35 seconds): Each decision is a computation with a deterministic answer, recomputed independently in R, so nothing needs a judge model. The model writes a small derivation in JSON: the numbers it read, the two checks as booleans, the decision. Every field has an objective label, so I can see which link breaks.

## Slide 4. Design

- 195 questions from published meta-analyses; 2,082 evidence-change scenarios
- MedGemma 2 E4B, 4-bit, local, weights unchanged; JSON under a grammar, reasoning off
- Developed on 36 topics; protocol, code and every request then frozen by one hash; 632 held-out patient decisions from 101 evidence clusters (topics that share studies count as one cluster), run once under a protocol frozen beforehand
- Reviewed before the freeze by language-model agents briefed by the author (not independent experts)

> Notes (about 30 seconds): Everything was developed on a small set of topics. Then the hypotheses, the code and every prompt were bound by one hash, and the other topics were run once. The analysis checks that hash before it reads any output.

## Slide 5. Where the default format goes wrong

- Requirement between the lower limit and the point estimate, lower limit above zero: default format 14 of 60 correct
- Requirement above the upper limit: default format 36 of 229 correct
- H2 confirmed; H3 confirmed; H4 confirmed; replication on new controlled numbers: not replicated

> Notes (about 45 seconds): In the default format the numbers were read correctly in 99.5% of the answers and the decision followed from the model's own two checks in 99.8%. In the default format, on the real evidence of held-out topics, the lower-limit check (“lower limit ≥ requirement”) was wrongly affirmed for most requirements between the lower limit and the point estimate when the interval excluded zero (75.5%), for fewer than half of those above the point estimate (30.4%), and less often when the interval included zero (0.2%). In the default format the upper-limit check (“upper limit < requirement”) was affirmed for fewer than half of the requirements above the upper limit, where it is true (11.7%). Where the default format erred on an item whose evidence is insufficient, it erred towards the intervention (52 of 52). Not confirmed, or not tested: the replication of the functional form on new controlled numbers: not replicated.

## Slide 6. The written-condition format and its controls

- default format: BSRA 63.0, 85 new tokens per correct decision
- reasoning field before the answer: BSRA 64.9, 195 new tokens per correct decision
- same numbers, no condition: BSRA 79.8, 113 new tokens per correct decision
- each condition written: BSRA 99.8, 84 new tokens per correct decision
- H1 (written-condition format minus default): confirmed
- On a subsample: the model's reasoning mode, greedy: 51 of 60 correct at 1013 new tokens; reasoning mode with the model card's sampler: 60 of 60 correct at 828 new tokens; the written-condition format on the same items: 60 of 60 correct at 83 new tokens

> Notes (about 45 seconds): In prompts showing one version of the evidence, writing each condition of the rule with its numbers (for example “8.0 >= 9.5”) before evaluating it raised BSRA from 63.0 to 99.8 (difference 36.8 points; 95% interval 32.6 to 41.6 by evidence cluster, 32.2 to 41.4 by source review). It was more accurate than a reasoning field before the answer (64.9) and than the same numbers placed side by side without the condition (79.8), so writing the condition is what helps. Under it more than 90% of the decisions followed the stated rule, among those that should change and among those that should not.

## Slide 7. History in context, and other models

- H5 confirmed (earlier evidence, own earlier answer and the notice in context)
- Pattern in this model: no conclusion; a second 4-bit conversion of MedGemma 2 E4B: no conclusion; the Gemma 4 E4B base model: no conclusion
- Asked what a notice changes, the model recognised 128 of 128 notices that changed the evidence and 28 of 30 that did not.

> Notes (about 30 seconds): With the earlier evidence, its own earlier answer and the update notice in context, the written-condition format lost no more than 5 points of BSRA (difference 0.2 points; 98.75% interval 0.0 to 0.9 by evidence cluster, 0.0 to 0.7 by source review) and did better than an answer built only from the kind of update and the earlier decision (100.0 against 60.6). By the verdicts fixed in advance for the default format's probes: this model, no conclusion; a second 4-bit conversion of MedGemma 2 E4B, no conclusion; the Gemma 4 E4B base model, no conclusion. No conclusion is drawn from the other models.

## Slide 8. Part II: a registered extension

- Registered after Part I's results were known; frozen by hash before its own held-out run on the same decisions

| Part II | Status and numbers |
| --- | --- |
| Official weights, full precision (family A) | Q1 confirmed: v3m minus v1 37.9 points (97.5%: 33.4 to 43.1 by cluster, 33.0 to 42.9 by review); Q2 confirmed; Q3 for v1 confirmed; Q3 for v3m confirmed |
| 5 other medical models, 4-bit files (family B) | X1 confirmed: v3m minus v1 6.3 points (97.5%: 3.7 to 9.0 by cluster, 3.5 to 9.1 by review) on average; X2 not confirmed (Holm's procedure rejects in 3 of 5); X3a not tested (not reached); X3b not tested (not reached) |
| Base model Gemma 4 E4B, full precision (description) | v3m minus v1 38.1 points (95%: 34.4 to 43.3 by cluster, 33.6 to 42.6 by review); the sentence fixed in advance applies: nothing found is specific to medical tuning |

- Not confirmed, or not tested: X2 not confirmed; X3a not tested (not reached); X3b not tested (not reached)

> Notes (about 45 seconds): With the official weights at full precision, Q1 was confirmed (format v3m more accurate than the default by 37.9 points; 97.5% interval 33.4 to 43.1 by evidence cluster, 33.0 to 42.9 by source review), and Q2 and Q3 were confirmed (the frozen study's H2 and H3 hold; the 4-bit file agrees within 5 points of BSRA in both formats). In the 4-bit files of 5 other medical models, X1 was confirmed (format v3m more accurate than the default by 6.3 points on average over these 5 files; 97.5% interval 3.7 to 9.0 by evidence cluster, 3.5 to 9.1 by source review), but X2 was not confirmed: Holm's procedure rejected in 3 of the 5 models, and in Llama3-Med42-8B no resample favoured the written-condition format; X3 was not tested (not reached). In the base model, Gemma 4 E4B, the failure and its repair are also present (v3m minus v1 38.1 points; 95% interval 34.4 to 43.3 by evidence cluster, 33.6 to 42.6 by source review; a description), so by the sentence fixed in advance nothing found here is specific to medical tuning. The control asked again gave the same decision on 100.0% of items in format v1 and 100.0% of items in format v3m. The larger MedGemma 2 checkpoint (26B, 4-bit) minus the 4-bit E4B file: format v1, 7.8 points (95% interval 4.1 to 12.4 by evidence cluster, 4.1 to 11.7 by source review); format v3m, 0.1 points (95% interval -0.3 to 0.6 by evidence cluster, -0.2 to 0.5 by source review).

## Slide 9. Limits, and what I would ask

- Part I: one small model in one 4-bit conversion; Part II's other medical models: these 4-bit files as fixed, not medical models in general
- One rule, hypothetical patients; mostly controlled perturbations of real evidence
- No clinician or statistician has reviewed it; the reviews so far were by language-model agents
- Next: other rules and other prompts

> Notes (about 25 seconds): Part I measures one small model under one rule, and one change of format that helped it; it is not a clinical evaluation. Part II has since run the official weights at full precision, the 4-bit files of 5 other medical models, the larger checkpoint and the base model (previous slide). Everything, including every model output, is in the repository.

## Slide B (backup). Inside the model (development material, descriptive)

- A linear read-out at the answer position separates “true by the rule” from “true otherwise” from the middle layers on; it may be reading the strength of the answer
- Patching: what decides the answer reaches that position between layers 18 and 30
- The strength of “true” follows the rule's comparison (no overlap), but does not cross one half

> Notes (about 35 seconds): With open weights one can look inside. On controlled prompts from development, the strength of the model's answer moves with the rule's comparison by a large amount and still does not flip the answer. This is descriptive: a read-out shows that information is available, not that it is used.
