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
