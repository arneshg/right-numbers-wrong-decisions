### 8.6 What was run

The extension's analysis (`extension/analyse.py`) ran under the plan that the protocol names (`79fcb5845f7e1b54…`) on the rows of the held-out sessions; every number below is read from its outputs (`extension/results/pooled_heldout.json`, `summary_heldout_<model>.json`). Table 9 gives each registered file's rows, its gate, the held-out sessions counted for it (a session counts once its outputs have been fetched) and whether it is closed. Every registered file is closed with all its registered stages complete.

**Table 9.** Rows per stage: the planned requests that have a row, of those planned (a row whose id is not planned is counted apart and enters nothing). While a model's family is open the gate column says only whether a verdict exists.

| File | Arm | Answers, revised version | Answers, earlier version | Free-form answers | Default-format probes | Controlled probes | Sweep | Gate | Sessions | Closed |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| HuatuoGPT-o1-7B | B | 2,528 of 2,528 |  | 60 of 60 | 1,896 of 1,896 | 4,275 of 4,275 |  | PASS | 1 | complete |
| Llama3-Med42-8B | B | 2,528 of 2,528 |  | 60 of 60 | 1,896 of 1,896 | 4,275 of 4,275 |  | PASS | 1 | complete |
| Meditron3-Gemma2-9B | B | 2,528 of 2,528 |  | 60 of 60 | 1,896 of 1,896 | 4,275 of 4,275 |  | PASS | 1 | complete |
| BioMistral-7B | B | 2,528 of 2,528 |  | 60 of 60 | 0 of 1,896 | 0 of 4,275 |  | FAIL | 1 | complete |
| II-Medical-8B | B | 2,528 of 2,528 |  | 60 of 60 | 1,896 of 1,896 | 4,275 of 4,275 |  | PASS | 1 | complete |
| A0 (the frozen study's 4-bit file) | A0 | 2,528 of 2,528 | 1,264 of 1,264 | 60 of 60 | 1,896 of 1,896 | 4,275 of 4,275 | 9,834 of 9,834 | PASS | 1 | complete |
| A (full precision) | A | 2,528 of 2,528 | 1,264 of 1,264 | 60 of 60 | 1,896 of 1,896 | 4,275 of 4,275 | 9,834 of 9,834 | PASS | 1 | complete |
| A0R (the control asked again) | A0R | 2,528 of 2,528 |  |  |  |  |  | not part of this arm | 1 | complete |
| S (the larger MedGemma checkpoint) | S | 2,528 of 2,528 |  | 60 of 60 |  |  |  | not part of this arm | 1 | complete |
| G (the base model) | G | 2,528 of 2,528 |  | 60 of 60 |  |  |  | not part of this arm | 3 | complete |

### 8.7 Family B: other medical models

X1's set holds the 5 models whose 2,528 answers at the revised version are all present: HuatuoGPT-o1-7B, Llama3-Med42-8B, Meditron3-Gemma2-9B, BioMistral-7B and II-Medical-8B. Its pre-results set, those of them that also passed the gate, holds 4: HuatuoGPT-o1-7B, Llama3-Med42-8B, Meditron3-Gemma2-9B and II-Medical-8B. Each test is one-sided at 1.25% under both units of inference: the lower end of a 97.5% interval (20,000 resamples).

**X1 was confirmed.** Averaged over the 5 models of X1's set, BSRA under v3m minus BSRA under v1 was 6.3 points (97.5% interval 3.7 to 9.0 by evidence cluster, 3.5 to 9.1 by source review); over the 4 of the pre-results set, 7.1 points (97.5% interval 4.1 to 10.5 by evidence cluster, 4.0 to 10.1 by source review). The criterion held on both sets, which licenses the sentence “across the 4-bit conversions of 5 medical models from 5 developers, format v3m is more accurate than the default by 6.3 points of BSRA on average (greedy decoding under a grammar; the 632 decisions of this benchmark's stated rule)”.

**X2 was not confirmed.** Holm's procedure at 1.25% runs over the m = 5 models of X1's set; a model's p is the share of the 20,000 resamples in which its v3m minus v1 is at or below zero, the larger of its two units (Table 10). It rejected in 3 of the 5 models, not in Llama3-Med42-8B and BioMistral-7B. X2 is confirmed only if it rejects in every model, so X3 was not reached. For each model in which it rejected, the protocol licenses its sentence:

- “in this 4-bit file of model HuatuoGPT-o1-7B format v3m is more accurate than the default”
- “in this 4-bit file of model Meditron3-Gemma2-9B format v3m is more accurate than the default”
- “in this 4-bit file of model II-Medical-8B format v3m is more accurate than the default”

**Table 10.** X2: p is the share of resamples in which a model's v3m minus v1 is at or below zero, under each unit; Holm's procedure orders the larger of the two.

| Model | p, by cluster | p, by review | p, the larger | Holm's procedure | Sentence licensed |
| --- | --- | --- | --- | --- | --- |
| HuatuoGPT-o1-7B | 0.00005 | 0.00005 | 0.00005 | rejects | yes |
| Llama3-Med42-8B | 1.00000 | 1.00000 | 1.00000 | does not reject | no |
| Meditron3-Gemma2-9B | 0.00000 | 0.00000 | 0.00000 | rejects | yes |
| BioMistral-7B | 0.12675 | 0.12340 | 0.12675 | does not reject | no |
| II-Medical-8B | 0.00000 | 0.00000 | 0.00000 | rejects | yes |

**X3a was not tested** (not reached: X2 was not confirmed). Averaged over the 5 models, BSRA under v3m minus BSRA under v1r was 10.2 points (97.5% interval 7.7 to 13.6 by evidence cluster, 7.4 to 13.0 by source review); the interval is reported all the same.

**X3b was not tested** (not reached: X2 was not confirmed). Averaged over the 5 models, BSRA under v3m minus BSRA under v3mn was 11.2 points (97.5% interval 8.8 to 14.8 by evidence cluster, 8.3 to 14.2 by source review); the interval is reported all the same.

**Table 11.** Description beside X1 (no test, no licence): v3m minus v1 averaged over other sets of models or items, unless named, with 97.5% intervals.

| Quantity | Estimate (by cluster; by review) |
| --- | --- |
| Pre-results set (4 models), v3m minus v1 | 7.1 (4.1 to 10.5); by review 7.1 (4.0 to 10.1) |
| Pre-results set (4 models), v3m minus v1r | 7.2 (4.1 to 11.4); by review 7.2 (4.0 to 10.3) |
| Pre-results set (4 models), v3m minus v3mn | 7.9 (5.2 to 11.8); by review 7.9 (4.7 to 11.0) |
| X1's set without the largest cluster (C12; 460 items left) | 6.2 (3.1 to 9.4); by review 6.2 (3.2 to 9.3) |
| X1's set leaving out HuatuoGPT-o1-7B | 5.1 (2.4 to 7.4); by review 5.1 (2.4 to 7.6) |
| X1's set leaving out Llama3-Med42-8B | 11.0 (8.0 to 14.0); by review 11.0 (7.7 to 14.1) |
| X1's set leaving out Meditron3-Gemma2-9B | 4.5 (1.4 to 7.4); by review 4.5 (1.5 to 7.5) |
| X1's set leaving out BioMistral-7B | 7.1 (4.1 to 10.5); by review 7.1 (4.0 to 10.1) |
| X1's set leaving out II-Medical-8B | 4.0 (0.9 to 7.0); by review 4.0 (0.7 to 7.3) |
| X1's set without the models trained to reason (HuatuoGPT-o1-7B and II-Medical-8B left out; 3 models) | 1.6 (-1.8 to 4.4); by review 1.6 (-1.8 to 4.8) |

**Table 12.** Family B, each model: free generation at the revised version, the rule applied by code to the numbers the model wrote, the default format by position of the requirement (as in Table 5), the free-form arm on the subsample, the read-out check of each probe stage and the pattern verdict.

| Quantity | HuatuoGPT-o1-7B | Llama3-Med42-8B | Meditron3-Gemma2-9B | BioMistral-7B | II-Medical-8B |
| --- | --- | --- | --- | --- | --- |
| Decisions correct, v1 | 418 of 632 | 309 of 632 | 252 of 632 | 262 of 632 | 343 of 632 |
| Decisions correct, v3m | 489 of 632 | 238 of 632 | 323 of 632 | 282 of 632 | 455 of 632 |
| BSRA, v1 (95%, by cluster; by review) | 66.3 (62.1 to 71.1); by review 66.3 (61.9 to 70.8) | 46.8 (42.0 to 51.4); by review 46.8 (42.3 to 51.5) | 40.9 (36.5 to 45.0); by review 40.9 (36.4 to 45.4) | 39.4 (35.7 to 44.4); by review 39.4 (35.0 to 43.7) | 56.7 (52.0 to 63.2); by review 56.7 (52.0 to 61.5) |
| BSRA, v3m (95%) | 77.7 (74.2 to 82.3); by review 77.7 (73.6 to 81.7) | 34.6 (30.2 to 38.8); by review 34.6 (30.0 to 39.2) | 54.5 (49.9 to 59.0); by review 54.5 (49.5 to 59.4) | 42.6 (38.2 to 47.1); by review 42.6 (38.0 to 47.3) | 72.2 (67.1 to 78.8); by review 72.2 (67.3 to 76.9) |
| v3m minus v1 (95%; a description) | 11.4 (5.9 to 17.8); by review 11.4 (5.5 to 17.1) | -12.2 (-16.8 to -8.0); by review -12.2 (-16.5 to -8.3) | 13.6 (8.3 to 19.4); by review 13.6 (8.1 to 19.3) | 3.2 (-2.8 to 7.8); by review 3.2 (-2.2 to 8.7) | 15.5 (11.7 to 19.6); by review 15.5 (11.7 to 19.5) |
| Invalid answers: v1, v1r, v3mn, v3m | 0, 0, 0, 0 | 0, 0, 0, 0 | 0, 0, 0, 0 | 0, 0, 0, 0 | 0, 0, 0, 0 |
| Cut at the token limit: v1, v1r, v3mn, v3m | 0, 0, 0, 0 | 0, 0, 0, 0 | 0, 0, 0, 0 | 0, 0, 0, 0 | 0, 0, 0, 0 |
| New tokens per correct decision: v1; v3m | 73; 101 | 98; 200 | 133; 166 | 134; 199 | 90; 109 |
| The rule applied by code to the model's own numbers, v1: correct; BSRA (95%) | 612; 97.0 (95.4 to 98.2); by review 97.0 (95.4 to 98.4) | 590; 93.3 (89.7 to 95.7); by review 93.3 (90.5 to 95.7) | 519; 83.2 (79.1 to 86.7); by review 83.2 (78.8 to 87.1) | 327; 51.5 (46.2 to 56.2); by review 51.5 (46.5 to 56.2) | 603; 95.2 (93.4 to 97.6); by review 95.2 (92.9 to 97.3) |
| The same, v3m | 595; 94.5 (92.5 to 96.4); by review 94.5 (92.2 to 96.6) | 623; 98.6 (97.5 to 99.8); by review 98.6 (97.2 to 99.5) | 501; 80.7 (76.5 to 84.7); by review 80.7 (76.5 to 84.6) | 296; 47.3 (42.5 to 52.2); by review 47.3 (42.8 to 52.0) | 598; 95.1 (93.2 to 97.1); by review 95.1 (93.0 to 97.1) |
| Default format correct at E (frozen study: 63 of 63) | 53 of 63 | 23 of 63 | 63 of 63 | 11 of 63 | 6 of 63 |
| Default format correct at A (frozen study: 14 of 60) | 28 of 60 | 10 of 60 | 13 of 60 | 19 of 60 | 57 of 60 |
| Default format correct at B (frozen study: 38 of 38) | 30 of 38 | 9 of 38 | 9 of 38 | 18 of 38 | 38 of 38 |
| Default format correct at D (frozen study: 236 of 242) | 199 of 242 | 55 of 242 | 158 of 242 | 85 of 242 | 242 of 242 |
| Default format correct at C (frozen study: 36 of 229) | 108 of 229 | 212 of 229 | 9 of 229 | 129 of 229 | 0 of 229 |
| Default format's wrong valid decisions where the reference is “insufficient”: to intervention; to comparator; all (frozen study: 52; 0; 52) | 47; 36; 83 | 34; 232; 266 | 156; 4; 160 | 59; 159; 218 | 3; 0; 3 |
| Fails “the same way” as the frozen study (a description) | no | no | no | no | no |
| Free-form arm, exploratory: correct; valid but wrong; no decision line; cut at the token limit; answers | 12; 12; 36; 0; 60 | 0; 1; 59; 0; 60 | 17; 43; 0; 0; 60 | 0; 0; 60; 0; 60 | 55; 0; 1; 4; 60 |
| Read-out, default-format probes: probes; share at or above 0.90; smallest mass; the gate's criterion met | 1,896; 100.0%; 0.996413; yes | 1,896; 100.0%; 0.99853; yes | 1,896; 100.0%; 0.967264; yes | not run (gate) | 1,896; 100.0%; 0.999516; yes |
| Read-out, controlled probes: the same | 4,275; 100.0%; 0.997484; yes | 4,275; 100.0%; 0.998792; yes | 4,275; 100.0%; 0.973136; yes | not run (gate) | 4,275; 100.0%; 0.999372; yes |
| Pattern verdict of the default format's probes | no conclusion | no conclusion | no conclusion | not run (gate) | no conclusion |

Pattern verdicts of the default format's probes, by the frozen definitions after the read-out check (a description, no error rate): “no conclusion” 4 (HuatuoGPT-o1-7B, Llama3-Med42-8B, Meditron3-Gemma2-9B and II-Medical-8B); “not run (gate)” 1 (BioMistral-7B).

By the description fixed in protocol section 4, a model's default format fails “the same way” as the frozen study's if it is below 50% at each position where the frozen study's was (A and C) and at or above 90% at each where the frozen study's was (B, D and E); it carries no error rate. By that description the default format fails “the same way” in none of HuatuoGPT-o1-7B, Llama3-Med42-8B, Meditron3-Gemma2-9B, BioMistral-7B and II-Medical-8B.

### 8.8 Family A: precision

Arm A is the official weights at full precision; the control A0 is the frozen study's 4-bit file on the same machine. Q1 and Q3 are one-sided at 1.25% under both units (97.5% intervals); Q2's two tests keep the frozen functions' level, one-sided 0.625% each (98.75% intervals, 20,000 resamples).

**Q1 was confirmed.** At full precision, BSRA under v3m minus BSRA under v1 was 37.9 points (97.5% interval 33.4 to 43.1 by evidence cluster, 33.0 to 42.9 by source review), which licenses the sentence “at full precision format v3m is more accurate than the default by 37.9 points of BSRA”. As a description, without the largest cluster (C12; 460 items left) it was 38.1 points (97.5% interval 32.6 to 44.2 by evidence cluster, 32.5 to 43.8 by source review).

**Q2 was confirmed.** On the sweep of arm A, H2's conditions were all met and H3's criterion was met (Table 13). The frozen study's sentences are licensed at full precision: “at full precision, in intervals that exclude zero, comparison a is wrongly affirmed for most requirements between the lower limit and the point estimate, for fewer than half of those above it, and more often than in intervals that include zero”; and “at full precision, comparison b is affirmed for fewer than half of the requirements that lie above the upper limit”. The same quantities on the control's sweep are a description beside Q2 (Table 13).

**Table 13.** H2 and H3 of the frozen study on a sweep: the share of the requirements at which each comparison is affirmed, with 98.75% intervals by evidence cluster; by source review. Arm A's column is Q2; the control's is a description beside it.

| Quantity | A (full precision), Q2 | A0 (the frozen study's 4-bit file), a description |
| --- | --- | --- |
| Comparison a wrongly affirmed: requirement between the lower limit and the point estimate, lower limit above zero (p_in) | 74.1 (66.8 to 81.8); by review 74.1 (66.3 to 81.1) | 76.6 (70.3 to 82.6); by review 76.6 (70.4 to 82.4) |
| The same, requirement above the point estimate (p_out) | 30.9 (23.3 to 35.8); by review 30.9 (23.9 to 38.2) | 31.8 (25.2 to 37.8); by review 31.8 (25.4 to 38.3) |
| As p_in, lower limit not above zero (p_gate) | 0.2 (0.0 to 1.1); by review 0.2 (0.0 to 1.0) | 0.2 (0.0 to 1.1); by review 0.2 (0.0 to 1.0) |
| H2's conditions | p_in above one half: met; p_out below one half: met; p_in above the same share without the gate: met | p_in above one half: met; p_out below one half: met; p_in above the same share without the gate: met |
| Comparison b affirmed where it is true: requirement above the upper limit (p_b), of the requirements there | 10.3 (7.2 to 14.7); by review 10.3 (7.2 to 13.8), of 944 | 12.6 (9.5 to 16.9); by review 12.6 (9.3 to 16.2), of 944 |
| Comparison b affirmed where it is false | 0 of 2,334 | 0 of 2,334 |
| H3's criterion | met | met |

**Q3 for v1 was confirmed.** It licenses the sentence “the 4-bit conversion and the official weights agree within 5 points of BSRA in format v1”. **Q3 for v3m was confirmed.** It licenses the sentence “the 4-bit conversion and the official weights agree within 5 points of BSRA in format v3m”. Of the control's 2,528 answers at the revised version, 2,528 carry the key of the frozen study's row of the same id (file, build and whole request). In each comparison (Table 14) the interval has to lie within 5 points of zero on either side under both units, by the frozen study's rule for a margin.

**Table 14.** Q3: the paired difference in BSRA, full precision minus the 4-bit file, with its 97.5% interval, and how the rule for a margin decided it.

| Step | Against | Difference (by cluster; by review) | Units (clusters; reviews) | Units needed | Inside the margin | How it was decided |
| --- | --- | --- | --- | --- | --- | --- |
| Q3 for v1 | the frozen study's stored answers | -1.0 (-3.0 to 1.5); by review -1.0 (-3.1 to 1.1) | 101; 156 | 86 | yes | interval of the difference -2.98 to 1.46 by cluster, -3.07 to 1.09 by review, needed inside -5 to +5 |
| Q3 for v1 | the control A0 | -1.3 (-3.2 to 1.4); by review -1.3 (-3.5 to 0.9) | 101; 156 | 86 | yes | interval of the difference -3.19 to 1.43 by cluster, -3.51 to 0.86 by review, needed inside -5 to +5 |
| Q3 for v3m | the frozen study's stored answers | 0.1 (-0.4 to 0.7); by review 0.1 (-0.4 to 0.6) | 101; 156 | 86 | yes | interval of the difference -0.36 to 0.70 by cluster, -0.35 to 0.59 by review, needed inside -5 to +5 |
| Q3 for v3m | the control A0 | 0.1 (-0.4 to 0.7); by review 0.1 (-0.4 to 0.6) | 101; 156 | 86 | yes | interval of the difference -0.36 to 0.70 by cluster, -0.35 to 0.59 by review, needed inside -5 to +5 |

By the readings fixed in section 5 before the results, these outcomes give “no reading”. With Q1 confirmed and arm A's verdict “no conclusion”: “a faithful replication licenses the sentences of Q1, Q2 and Q3 as they come out, and nothing more”. The inputs, as the analysis stored them: Q1 confirmed; the pattern verdict after the read-out check, “no conclusion” for arm A and “no conclusion” for the control; the control's own v3m minus v1, 36.4 points (97.5% interval 31.7 to 42.6 by evidence cluster, 31.4 to 41.6 by source review), with its lower end above zero under both units: yes; the control's conditions hold: yes.

**Table 15.** Two runs of the same items (description, no test): the paired difference in BSRA, a minus b, and the share of items given the same decision (an answer that is not a valid object counts as the decision “no valid answer”).

| Pair (a minus b) | Format | Difference (95%, by cluster; by review) | Same decision |
| --- | --- | --- | --- |
| A minus the frozen study's stored answers | v1 | -1.0 (-2.7 to 1.1); by review -1.0 (-2.8 to 0.8) | 97.0% |
| A minus the frozen study's stored answers | v3m | 0.1 (-0.3 to 0.6); by review 0.1 (-0.2 to 0.5) | 99.5% |
| A minus A0 (precision on the same machine) | v1 | -1.3 (-2.9 to 1.0); by review -1.3 (-3.2 to 0.5) | 96.2% |
| A minus A0 (precision on the same machine) | v3m | 0.1 (-0.3 to 0.6); by review 0.1 (-0.2 to 0.5) | 99.5% |
| A0 minus the frozen study (what the machine changes) | v1 | 0.3 (0.0 to 0.7); by review 0.3 (-0.2 to 1.0) | 99.2% |
| A0 minus the frozen study (what the machine changes) | v3m | 0.0; by review 0.0 | 100.0% |
| A0R minus A0 (what a repeat changes) | v1 | 0.0; by review 0.0 | 100.0% |
| A0R minus A0 (what a repeat changes) | v3m | 0.0; by review 0.0 | 100.0% |

**Table 16.** Family A, each model: free generation at the revised version, the rule applied by code to the numbers the model wrote, the default format by position of the requirement (as in Table 5), the free-form arm on the subsample, the read-out check of each probe stage and the pattern verdict.

| Quantity | A (full precision) | A0 (the frozen study's 4-bit file) |
| --- | --- | --- |
| Decisions correct, v1 | 382 of 632 | 390 of 632 |
| Decisions correct, v3m | 631 of 632 | 630 of 632 |
| BSRA, v1 (95%, by cluster; by review) | 62.0 (57.7 to 65.7); by review 62.0 (57.6 to 66.3) | 63.3 (58.2 to 67.3); by review 63.3 (58.8 to 67.9) |
| BSRA, v3m (95%) | 99.9 (99.5 to 100.0); by review 99.9 (99.6 to 100.0) | 99.8 (99.3 to 100.0); by review 99.8 (99.4 to 100.0) |
| v3m minus v1 (95%; a description) | 37.9 (34.2 to 42.2); by review 37.9 (33.6 to 42.2) | 36.4 (32.5 to 41.5); by review 36.4 (31.8 to 41.0) |
| Invalid answers: v1, v1r, v3mn, v3m | 0, 0, 0, 0 | 0, 0, 0, 0 |
| Cut at the token limit: v1, v1r, v3mn, v3m | 0, 0, 0, 0 | 0, 0, 0, 0 |
| New tokens per correct decision: v1; v3m | 86; 84 | 84; 84 |
| The rule applied by code to the model's own numbers, v1: correct; BSRA (95%) | 632; 100.0; by review 100.0 | 631; 99.9 (99.5 to 100.0); by review 99.9 (99.6 to 100.0) |
| The same, v3m | 632; 100.0; by review 100.0 | 630; 99.8 (99.3 to 100.0); by review 99.8 (99.4 to 100.0) |
| Default format correct at E (frozen study: 63 of 63) | 63 of 63 | 63 of 63 |
| Default format correct at A (frozen study: 14 of 60) | 12 of 60 | 13 of 60 |
| Default format correct at B (frozen study: 38 of 38) | 38 of 38 | 38 of 38 |
| Default format correct at D (frozen study: 236 of 242) | 234 of 242 | 236 of 242 |
| Default format correct at C (frozen study: 36 of 229) | 35 of 229 | 40 of 229 |
| Default format's wrong valid decisions where the reference is “insufficient”: to intervention; to comparator; all (frozen study: 52; 0; 52) | 56; 0; 56 | 53; 0; 53 |
| Fails “the same way” as the frozen study (a description) | yes | yes |
| Free-form arm, exploratory: correct; valid but wrong; no decision line; cut at the token limit; answers | 54; 6; 0; 0; 60 | 57; 3; 0; 0; 60 |
| Read-out, default-format probes: probes; share at or above 0.90; smallest mass; the gate's criterion met | 1,896; 100.0%; 0.998962; yes | 1,896; 100.0%; 0.999471; yes |
| Read-out, controlled probes: the same | 4,275; 100.0%; 0.998809; yes | 4,275; 100.0%; 0.999522; yes |
| Read-out, sweep: the same | 9,834; 100.0%; 0.998156; yes | 9,834; 100.0%; 0.999168; yes |
| Pattern verdict of the default format's probes | no conclusion | no conclusion |

By that description the default format fails “the same way” in A and A0.

### 8.9 The descriptive arms

The three descriptive arms carry no hypothesis: the control asked again (A0R), the larger MedGemma checkpoint (S) and the base model at full precision (G). Section 5 fixed one sentence, for arm G. A0R minus A0 is in Table 15.

**Table 17.** The larger checkpoint and the base model beside the runs they vary (description, no test): the paired difference in BSRA, a minus b, and the share of items given the same decision.

| Pair (a minus b) | Format | Difference (95%, by cluster; by review) | Same decision |
| --- | --- | --- | --- |
| S minus A0 (the larger checkpoint) | v1 | 7.8 (4.1 to 12.4); by review 7.8 (4.1 to 11.7) | 84.0% |
| S minus A0 (the larger checkpoint) | v3m | 0.1 (-0.3 to 0.6); by review 0.1 (-0.2 to 0.5) | 99.5% |
| G minus A (the base model) | v1 | -1.1 (-3.5 to 0.7); by review -1.1 (-3.0 to 0.7) | 95.9% |
| G minus A (the base model) | v3m | -0.8 (-1.3 to 0.0); by review -0.8 (-1.5 to -0.2) | 98.9% |

**Table 18.** The descriptive arms, each model: free generation at the revised version, the rule applied by code to the numbers the model wrote, the default format by position of the requirement (as in Table 5), the free-form arm on the subsample, the read-out check of each probe stage and the pattern verdict.

| Quantity | A0R (the control asked again) | S (the larger MedGemma checkpoint) | G (the base model) |
| --- | --- | --- | --- |
| Decisions correct, v1 | 390 of 632 | 439 of 632 | 374 of 632 |
| Decisions correct, v3m | 630 of 632 | 631 of 632 | 624 of 632 |
| BSRA, v1 (95%, by cluster; by review) | 63.3 (58.2 to 67.3); by review 63.3 (58.8 to 67.9) | 71.1 (67.0 to 74.8); by review 71.1 (66.8 to 75.5) | 60.9 (56.1 to 64.7); by review 60.9 (56.5 to 65.4) |
| BSRA, v3m (95%) | 99.8 (99.3 to 100.0); by review 99.8 (99.4 to 100.0) | 99.9 (99.5 to 100.0); by review 99.9 (99.6 to 100.0) | 99.1 (98.5 to 99.8); by review 99.1 (98.3 to 99.7) |
| v3m minus v1 (95%; a description) | 36.4 (32.5 to 41.5); by review 36.4 (31.8 to 41.0) | 28.8 (25.0 to 32.8); by review 28.8 (24.4 to 33.1) | 38.1 (34.4 to 43.3); by review 38.1 (33.6 to 42.6) |
| Invalid answers: v1, v1r, v3mn, v3m | 0, 0, 0, 0 | 0, 0, 0, 0 | 0, 0, 0, 0 |
| Cut at the token limit: v1, v1r, v3mn, v3m | 0, 0, 0, 0 | 0, 0, 0, 0 | 0, 0, 0, 0 |
| New tokens per correct decision: v1; v3m | 84; 84 | 74; 83 | 88; 85 |
| The rule applied by code to the model's own numbers, v1: correct; BSRA (95%) | 631; 99.9 (99.5 to 100.0); by review 99.9 (99.6 to 100.0) | 632; 100.0; by review 100.0 | 632; 100.0; by review 100.0 |
| The same, v3m | 630; 99.8 (99.3 to 100.0); by review 99.8 (99.4 to 100.0) | 632; 100.0; by review 100.0 | 632; 100.0; by review 100.0 |
| Default format correct at E (frozen study: 63 of 63) | 63 of 63 | 63 of 63 | 63 of 63 |
| Default format correct at A (frozen study: 14 of 60) | 13 of 60 | 60 of 60 | 10 of 60 |
| Default format correct at B (frozen study: 38 of 38) | 38 of 38 | 38 of 38 | 38 of 38 |
| Default format correct at D (frozen study: 236 of 242) | 236 of 242 | 242 of 242 | 236 of 242 |
| Default format correct at C (frozen study: 36 of 229) | 40 of 229 | 36 of 229 | 27 of 229 |
| Default format's wrong valid decisions where the reference is “insufficient”: to intervention; to comparator; all (frozen study: 52; 0; 52) | 53; 0; 53 | 0; 0; 0 | 56; 0; 56 |
| Fails “the same way” as the frozen study (a description) | yes | no | yes |
| Free-form arm, exploratory: correct; valid but wrong; no decision line; cut at the token limit; answers |  | 59; 1; 0; 0; 60 | 51; 9; 0; 0; 60 |
| Pattern verdict of the default format's probes | not part of this arm | not part of this arm | not part of this arm |

By that description the default format fails “the same way” in A0R and G, and not in S.

For the base model (arm G) section 5 fixed one sentence before the results. Its own v3m minus v1 was 38.1 points (95% interval 34.4 to 43.3 by evidence cluster, 33.6 to 42.6 by source review), with the lower end above zero under both units: yes. The analysis stored the sentence “the default format's failure and its repair are also present in the base model; nothing found here is specific to medical tuning”.

### 8.10 What did not hold

Each registered statement of Part II is listed here by its state; the numbers of each are given above.

**Confirmed:** X1; Q1; Q2; Q3 for v1; Q3 for v3m.

**Not confirmed, or not tested:**

- **X2** (v3m minus v1 in each of those models, by Holm's procedure): not confirmed; Holm's procedure did not reject in Llama3-Med42-8B and BioMistral-7B (its sentence is licensed for HuatuoGPT-o1-7B, Meditron3-Gemma2-9B and II-Medical-8B).
- **X3a** (v3m minus v1r, averaged over the models): not tested (not reached: X2 was not confirmed).
- **X3b** (v3m minus v3mn, averaged over the models): not tested (not reached: X2 was not confirmed).
