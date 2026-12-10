# Five-minute talk: A stated rule, a significance reflex: where a medical foundation model's decisions go wrong when the evidence changes

**Trial on development topics: not a confirmatory result.**

## Slide 1. A stated rule, a significance reflex

- What a frozen medical foundation model does with a patient's decision when the evidence changes
- [Name], [affiliation]
- Independent research; not affiliated with, endorsed by or conducted with Google or Google DeepMind.

> Notes (about 35 seconds): One question: when a study is added, withdrawn or corrected, does the model change exactly the decisions it should, and keep the others? I will show where it goes wrong, why, and a cheap fix, all measured on one laptop under a protocol frozen before the test.

## Slide 2. The task

- Evidence: pooled estimate, 95% interval, absolute risk reduction at the patient's risk
- Rule: intervention if lower limit ≥ requirement; comparator if upper limit < requirement; else insufficient
- Score each step: numbers read, the two comparisons, the decision
- Endpoint: BSRA = mean of correct revision and correct preservation

> Notes (about 35 seconds): Each decision is a computation with a deterministic answer, so nothing needs a judge model. The model writes a small derivation, and I can see exactly which link breaks. BSRA rewards a model only if it both changes the decisions that should change and keeps the ones that should not; never changing scores fifty.

## Slide 3. Design

- 195 questions from published meta-analyses; 2,082 evidence-change scenarios; reference recomputed in R
- MedGemma 2 E4B, 4-bit, local, weights frozen
- Developed on 36 topics; then protocol, code and every request frozen by one hash; 144 patient decisions from 30 evidence clusters on development topics (a rehearsal, not a confirmatory result)
- Two rounds of adversarial review before the freeze

> Notes (about 35 seconds): Everything was developed on a small set of topics. Then I froze the hypotheses, the code and every prompt with one hash and ran the held-out topics exactly once. The analysis refuses to run if a single hashed file changes.

## Slide 4. The fix and its controls

- default object: BSRA 61.8
- reasoning field first: BSRA 70.8
- numbers side by side: BSRA 79.5
- each condition written: BSRA 100.0
- Writing each condition of the rule with its numbers before evaluating it raised BSRA from 61.8 to 100.0 (difference 38.2 points, 95% CI 30.0 to 47.2). It also beat a generic reasoning field before the answer (70.8) and the same numbers placed side by side without the condition (79.5), so writing the condition is what helps.

> Notes (about 35 seconds): The default format asks for the answer fields directly. Writing each condition with its numbers before the boolean changes that. The two controls matter: a generic reasoning field and the same numbers side by side, so the effect is not just more tokens or proximity.

## Slide 5. What the model does instead of the rule

- The default format affirmed “upper limit below the requirement” at only 12.8% of the requirements where that is true.
- Requirement between lower limit and point estimate: default 3 of 14 correct
- Requirement above the upper limit: default 1 of 47 correct

> Notes (about 35 seconds): This is the interesting part. The model reads the numbers correctly and its decision follows its own comparisons; the comparisons are wrong in a specific way. On development topics it read the first comparison as 'significant, and the point estimate clears the requirement'; on held-out material that description was not confirmed in full, and the slide shows what was.

## Slide 6. Revision in context, and other models

- With the earlier evidence and its own earlier answer in context (BSRA 100.0; 0.0 points against a prompt without that history) the criterion was not met: excluding a loss of 5 points was not established.
- No other model was analysed.
- Changes recognised: 30 of 30

> Notes (about 35 seconds): With its own earlier answer in context, does the model anchor? And is this a property of one file or of the medical tuning? The other two models were only probed, and the readings were fixed before the run.

## Slide 7. Inside the model (development, descriptive)

- The rule's comparison is linearly readable at the answer position from the middle layers on
- Patching: the answer is fixed at that position between layers 18 and 30
- The strength of 'true' follows the rule's comparison (no overlap), but does not cross one half

> Notes (about 35 seconds): With open weights I can look inside. The model is not blind to the rule's comparison: the strength of its answer moves with it by a large amount. It just never moves far enough to flip the answer against the significance reading. Descriptive, on controlled prompts.

## Slide 8. Limits and next steps

- One 4-bit model, one rule, hypothetical patients; controlled evidence changes
- No clinician or statistician review yet
- Next: full-precision and 26B weights (script ready), other rules, review by a clinician and a statistician

> Notes (about 35 seconds): This is a measurement of one failure and its remedy, not a clinical evaluation. What I would do next needs more hardware than a laptop: the same probes on the full-precision weights and the larger checkpoint. Everything, including every model output, is in the repository.
