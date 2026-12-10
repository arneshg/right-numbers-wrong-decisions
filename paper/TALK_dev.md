# Five-minute talk: Revising the right decisions when the evidence changes: a frozen-protocol test of a medical foundation model

**Trial on development topics: not a confirmatory result.**

## Slide 1. The question

- What a medical foundation model with unchanged weights does with a patient's decision when the evidence behind it changes
- [Name], [affiliation]
- Independent research; not affiliated with, endorsed by or conducted with Google or Google DeepMind.

> Notes (about 20 seconds): One question: when a study is added, withdrawn or corrected, does the model change exactly the decisions it should, and keep the others? I will show where the default answer goes wrong and what a change of answer format does, measured on one laptop under a protocol frozen before the test.

## Slide 2. One patient panel, one update

- Figure: `figures/out/fig_case_T20-withdraw_hi.png`
- A development scenario
- After the change: default format 2 of 4 decisions correct, written-condition format 4 of 4

> Notes (about 50 seconds): Patient P1 (baseline risk 30%, requires 22.2 points): the rule gives comparator before and insufficient after, so the decision should change. Default format after the change: insufficient (correct; it wrote lower 1.7, required 22.2, "lower_meets_required": false). Written-condition format: insufficient (correct; it wrote "1.7 >= 22.2", "lower_meets_required": false). Patient P2 (baseline risk 15%, requires 0.7 points): the rule gives intervention before and intervention after, so the decision should stay. Default format after the change: intervention (correct; it wrote lower 1.0, required 0.7, "lower_meets_required": true). Written-condition format: intervention (correct; it wrote "1.0 >= 0.7", "lower_meets_required": true).

## Slide 3. Task, rule, score

- Studies → pooled estimate with 95% interval → absolute risk reduction at the patient's risk → rule → decision
- Rule: intervention if lower limit ≥ required benefit; comparator if upper limit < it; else insufficient
- BSRA: mean of correct changes and correct non-changes; never changing scores 50; best answer that needs no model here (always insufficient): 59.4

> Notes (about 35 seconds): Each decision is a computation with a deterministic answer, recomputed independently in R, so nothing needs a judge model. The model writes a small derivation in JSON: the numbers it read, the two checks as booleans, the decision. Every field has an objective label, so I can see which link breaks.

## Slide 4. Design

- 195 questions from published meta-analyses; 2,082 evidence-change scenarios
- MedGemma 2 E4B, 4-bit, local, weights unchanged; JSON under a grammar, reasoning off
- Developed on 36 topics; protocol, code and every request then frozen by one hash; 144 patient decisions from 30 evidence clusters on development topics (a rehearsal, not a confirmatory result)
- Reviewed before the freeze by language-model agents briefed by the author (not independent experts)

> Notes (about 30 seconds): Everything was developed on a small set of topics. Then the hypotheses, the code and every prompt were bound by one hash, and the other topics were run once. The analysis checks that hash before it reads any output.

## Slide 5. Where the default format goes wrong

- Requirement between the lower limit and the point estimate, lower limit above zero: default format 3 of 14 correct
- Requirement above the upper limit: default format 1 of 47 correct
- H2 not tested; H3 criterion met on development topics; H4 not tested; replication on new controlled numbers: no result

> Notes (about 45 seconds): In the default format the numbers were read correctly in 100.0% of the answers and the decision followed from the model's own two checks in 100.0%. In the default format the upper-limit check (“upper limit < requirement”) was affirmed for fewer than half of the requirements above the upper limit, where it is true (12.8%). Not confirmed, or not tested: H2 (the lower-limit check on real evidence): not tested (fewer than 20 units in one of the three groups of requirements); H4 (errors on items with insufficient evidence leaning to the intervention): not tested (fewer than 30 such errors); the replication of the functional form on new controlled numbers: no result in the summary.

## Slide 6. The written-condition format and its controls

- default format: BSRA 61.8, 86 new tokens per correct decision
- reasoning field before the answer: BSRA 70.8, 171 new tokens per correct decision
- same numbers, no condition: BSRA 79.5, 109 new tokens per correct decision
- each condition written: BSRA 100.0, 84 new tokens per correct decision
- H1 (written-condition format minus default): criterion met on development topics
- On a subsample: the model's reasoning mode, greedy: 9 of 10 correct at 784 new tokens; reasoning mode with the model card's sampler: 10 of 10 correct at 899 new tokens; the written-condition format on the same items: 10 of 10 correct at 84 new tokens

> Notes (about 45 seconds): In prompts showing one version of the evidence, writing each condition of the rule with its numbers (for example “8.0 >= 9.5”) before evaluating it raised BSRA from 61.8 to 100.0 (difference 38.2 points; 95% interval 30.0 to 47.2 by evidence cluster, 29.0 to 47.4 by source review). It was more accurate than a reasoning field before the answer (70.8) and than the same numbers placed side by side without the condition (79.5), so writing the condition is what helps. Not licensed: that more than 90% of decisions follow the rule under the written-condition format: criterion not met.

## Slide 7. History in context, and other models

- H5 criterion not met on development topics (earlier evidence, own earlier answer and the notice in context)
- Pattern in this model: no conclusion; a second 4-bit conversion of MedGemma 2 E4B: result missing; the Gemma 4 E4B base model: result missing
- Asked what a notice changes, the model recognised 30 of 30 notices that changed the evidence and 6 of 6 that did not.

> Notes (about 30 seconds): With the earlier evidence, its own earlier answer and the update notice in context, the written-condition format scored a BSRA of 100.0; the difference from a prompt without that history was 0.0 points. Verdict on H5: criterion not met on development topics, because a loss of 5 points of BSRA could not be excluded (too few units contribute to decide it). The two other models were not part of the rehearsal.

## Slide 8. Limits, and what I would ask

- One small model in one 4-bit conversion, one rule, hypothetical patients; mostly controlled perturbations of real evidence
- No clinician or statistician has reviewed it; the reviews so far were by language-model agents
- Next: the same probes at full precision and on the 26B checkpoint (script written, never run), other rules

> Notes (about 25 seconds): This measures one small model under one rule, and one change of format that helped it; it is not a clinical evaluation. What I would do next needs more memory than a laptop has: the same probes on the full-precision weights and the larger checkpoint. Everything, including every model output, is in the repository.

## Slide B (backup). Inside the model (development material, descriptive)

- A linear read-out at the answer position separates “true by the rule” from “true otherwise” from the middle layers on; it may be reading the strength of the answer
- Patching: what decides the answer reaches that position between layers 18 and 30
- The strength of “true” follows the rule's comparison (no overlap), but does not cross one half

> Notes (about 35 seconds): With open weights one can look inside. On controlled prompts from development, the strength of the model's answer moves with the rule's comparison by a large amount and still does not flip the answer. This is descriptive: a read-out shows that information is available, not that it is used.
