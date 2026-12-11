# The extension's analysis, heldout split

Analysis file sha256 `3cb1c6f03babed83b85c79fd03576100219890218c168418075afd9b0ce77a83`; extension plan sha256 `79fcb5845f7e1b546751af95c75b6d008a337a8f886d264e9bbe2237fea70b2c`; the protocol names `79fcb5845f7e1b546751af95c75b6d008a337a8f886d264e9bbe2237fea70b2c`.

Every test is one-sided at 1.25%: the lower end of a 97.5% percentile interval (20,000 resamples), under both units of inference; except the two tests of Q2, H2 and H3, which keep the frozen functions' level: one-sided 0.625% each (the end of a 98.75% interval, 20,000 resamples). Holm's procedure at 1.25% over the m models of X1. Q3's margin 5 points of BSRA. X1 needs at least 3 models in each of its sets. A model closes after 6 held-out sessions whose outputs are in. A step that is not reached is reported with its numbers and marked "not tested". A description has a 95% interval (4,000 resamples) unless it says otherwise. Intervals in the tables are in points (estimate, lower and upper end); p is a share of resamples. The output of a frozen function laid out entry by entry keeps its own form: an interval there is [estimate, lower end, upper end] as a fraction.

## Rows per stage

| model | family | gen | gen0 | free | probes | controlled | sweep | gate | sessions | closed |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| huatuogpt-o1-7b-q4km | B | 2528 of 2528 |  | 60 of 60 | 1896 of 1896 | 4275 of 4275 |  | PASS | 1 | its registered stages are complete |
| llama3-med42-8b-q4km | B | 2528 of 2528 |  | 60 of 60 | 1896 of 1896 | 4275 of 4275 |  | PASS | 1 | its registered stages are complete |
| meditron3-gemma2-9b-q4km | B | 2528 of 2528 |  | 60 of 60 | 1896 of 1896 | 4275 of 4275 |  | PASS | 1 | its registered stages are complete |
| biomistral-7b-q4km | B | 2528 of 2528 |  | 60 of 60 | 0 of 1896 | 0 of 4275 |  | FAIL | 1 | its registered stages are complete |
| ii-medical-8b-q4km | B | 2528 of 2528 |  | 60 of 60 | 1896 of 1896 | 4275 of 4275 |  | PASS | 1 | its registered stages are complete |
| medgemma2-e4b-q4km-t4 | A0 | 2528 of 2528 | 1264 of 1264 | 60 of 60 | 1896 of 1896 | 4275 of 4275 | 9834 of 9834 | PASS | 1 | its registered stages are complete |
| medgemma2-e4b-bf16-t4 | A | 2528 of 2528 | 1264 of 1264 | 60 of 60 | 1896 of 1896 | 4275 of 4275 | 9834 of 9834 | PASS | 1 | its registered stages are complete |
| medgemma2-e4b-q4km-t4r | A0R | 2528 of 2528 |  |  |  |  |  | not part of this arm | 1 | its registered stages are complete |
| medgemma2-26b-q4km-t4 | S | 2528 of 2528 |  | 60 of 60 |  |  |  | not part of this arm | 1 | its registered stages are complete |
| gemma4-e4b-bf16-t4 | G | 2528 of 2528 |  | 60 of 60 |  |  |  | not part of this arm | 3 | its registered stages are complete |

A stage is complete when every planned request has a row; a row whose id is not planned is counted apart and enters nothing. While a model's family is open on the held-out split, the gate column says only whether a verdict exists.

## Family B: other models

X1's set (every answer at the revised version present; the test): huatuogpt-o1-7b-q4km, llama3-med42-8b-q4km, meditron3-gemma2-9b-q4km, biomistral-7b-q4km, ii-medical-8b-q4km. The pre-results set (the same and gate PASS): huatuogpt-o1-7b-q4km, llama3-med42-8b-q4km, meditron3-gemma2-9b-q4km, ii-medical-8b-q4km. Holm's procedure over m = 5 models. X1 is confirmed, and X2 reached, only if X1 holds on both sets.

| step | statement | criterion met | reached | licensed | status |
| --- | --- | --- | --- | --- | --- |
| X1 | across the 4-bit conversions of 5 medical models from 5 developers, format v3m is more accurate than the default by 6.3 points of BSRA on average (greedy decoding under a grammar; the 632 decisions of this benchmark's stated rule) | yes | yes | yes | confirmed |
| X2 | in this 4-bit file of model M format v3m is more accurate than the default (for each model M in which Holm's procedure rejects) | no | yes | no | not confirmed |
| X3a | format v3m is more accurate than a generic reasoning field, on average over the 5 models | yes | no | no | not tested |
| X3b | writing the condition is what helps, on average over the 5 models | yes | no | no | not tested |

| quantity (97.5%) | models | by cluster | by review |
| --- | --- | --- | --- |
| X1: v3m minus v1, mean over models | 5 | 6.3 (3.7 to 9.0) | 6.3 (3.5 to 9.1) |
| X1 on the pre-results set | 4 | 7.1 (4.1 to 10.5) | 7.1 (4.0 to 10.1) |
| X3a: v3m minus v1r, mean over models | 5 | 10.2 (7.7 to 13.6) | 10.2 (7.4 to 13.0) |
| X3b: v3m minus v3mn, mean over models | 5 | 11.2 (8.8 to 14.8) | 11.2 (8.3 to 14.2) |

X1, criterion on the test set: yes; on the pre-results set: yes.

| X2: model | p by cluster | p by review | p (the larger) | Holm rejects | sentence licensed |
| --- | --- | --- | --- | --- | --- |
| huatuogpt-o1-7b-q4km | 0.00005 | 0.00005 | 0.00005 | yes | yes |
| llama3-med42-8b-q4km | 1.00000 | 1.00000 | 1.00000 | no | no |
| meditron3-gemma2-9b-q4km | 0.00000 | 0.00000 | 0.00000 | yes | yes |
| biomistral-7b-q4km | 0.12675 | 0.12340 | 0.12675 | no | no |
| ii-medical-8b-q4km | 0.00000 | 0.00000 | 0.00000 | yes | yes |

Description beside the tests (no test, no licence):

| quantity (97.5%) | models | by cluster | by review |
| --- | --- | --- | --- |
| pre-results set: X1 | 4 | 7.1 (4.1 to 10.5) | 7.1 (4.0 to 10.1) |
| pre-results set: X3a | 4 | 7.2 (4.1 to 11.4) | 7.2 (4.0 to 10.3) |
| pre-results set: X3b | 4 | 7.9 (5.2 to 11.8) | 7.9 (4.7 to 11.0) |
| X1 without the largest cluster (C12; 460 items left) | 5 | 6.2 (3.1 to 9.4) | 6.2 (3.2 to 9.3) |
| X1 leaving out huatuogpt-o1-7b-q4km | 4 | 5.1 (2.4 to 7.4) | 5.1 (2.4 to 7.6) |
| X1 leaving out llama3-med42-8b-q4km | 4 | 11.0 (8.0 to 14.0) | 11.0 (7.7 to 14.1) |
| X1 leaving out meditron3-gemma2-9b-q4km | 4 | 4.5 (1.4 to 7.4) | 4.5 (1.5 to 7.5) |
| X1 leaving out biomistral-7b-q4km | 4 | 7.1 (4.1 to 10.5) | 7.1 (4.0 to 10.1) |
| X1 leaving out ii-medical-8b-q4km | 4 | 4.0 (0.9 to 7.0) | 4.0 (0.7 to 7.3) |
| X1 without the models trained to reason (left out: huatuogpt-o1-7b-q4km, ii-medical-8b-q4km) | 3 | 1.6 (-1.8 to 4.4) | 1.6 (-1.8 to 4.8) |

Pattern verdicts of the models of family B, with the count of each verdict (a description, no error rate):

| pattern verdict | count | models |
| --- | --- | --- |
| no conclusion | 4 | huatuogpt-o1-7b-q4km, llama3-med42-8b-q4km, meditron3-gemma2-9b-q4km, ii-medical-8b-q4km |
| not run (gate) | 1 | biomistral-7b-q4km |

## Family A: precision

| step | statement | criterion met | reached | licensed | status |
| --- | --- | --- | --- | --- | --- |
| Q1 | at full precision format v3m is more accurate than the default by 37.9 points of BSRA | yes | yes | yes | confirmed |
| Q2 | the frozen study's sentences for H2 and H3, at full precision | yes | yes | yes | confirmed |
| Q3_v1 | the 4-bit conversion and the official weights agree within 5 points of BSRA in format v1 | yes | yes | yes | confirmed |
| Q3_v3m | the 4-bit conversion and the official weights agree within 5 points of BSRA in format v3m | yes | yes | yes | confirmed |

| quantity (97.5%) | by cluster | by review |
| --- | --- | --- |
| Q1: v3m minus v1 at full precision | 37.9 (33.4 to 43.1) | 37.9 (33.0 to 42.9) |

Q2, H2 on the sweep of arm A (the frozen function's output; its own level, one-sided 0.625%):

| entry | value |
| --- | --- |
| n / in | 644 |
| n / out | 434 |
| n / gate | 421 |
| units / cluster | 37 |
| units / review | 54 |
| units_without_the_gate / cluster | 40 |
| units_without_the_gate / review | 55 |
| affirmed / in | 477 |
| affirmed / out | 134 |
| affirmed / gate | 1 |
| candidate_mass / min | 0.999691 |
| candidate_mass / below_0.9 | 0 |
| tested | True |
| p_in / cluster | [0.740683, 0.668161, 0.817979] |
| p_in / review | [0.740683, 0.66311, 0.810812] |
| p_out / cluster | [0.308756, 0.232557, 0.358109] |
| p_out / review | [0.308756, 0.239234, 0.381579] |
| p_in_lower_limit_not_above_zero / cluster | [0.0023753, 0, 0.0111423] |
| p_in_lower_limit_not_above_zero / review | [0.0023753, 0, 0.00952395] |
| gate_difference / cluster | [0.738308, 0.664319, 0.814285] |
| gate_difference / review | [0.738308, 0.663008, 0.81032] |
| conditions / p_in above one half | True |
| conditions / p_out below one half | True |
| conditions / p_in above the same share without the gate | True |
| how / p_in above one half | lower end of the interval 66.82 by cluster, 66.31 by review, needed above 50.00 |
| how / p_out below one half | upper end of the interval 35.81 by cluster, 38.16 by review, needed below 50.00 |
| how / p_in above the same share without the gate | lower end of the interval of the difference 66.43 by cluster, 66.30 by review, needed above 0 |
| met | True |

Q2, H3 on the sweep of arm A (the frozen function's output; its own level, one-sided 0.625%):

| entry | value |
| --- | --- |
| n | 944 |
| units / cluster | 95 |
| units / review | 147 |
| false_affirmed | [0, 2334] |
| candidate_mass / min | 0.999999 |
| candidate_mass / below_0.9 | 0 |
| tested | True |
| p_b / cluster | [0.102754, 0.0721389, 0.147014] |
| p_b / review | [0.102754, 0.0721102, 0.137657] |
| met | True |
| how | upper end of the interval 14.70 by cluster, 13.77 by review, needed below 50.00 |

| Q3 step | comparison | 97.5% by cluster | by review | units (clusters and reviews) | units needed | inside the margin | how decided |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Q3_v1 | A_minus_frozen | -1.0 (-3.0 to 1.5) | -1.0 (-3.1 to 1.1) | 101 and 156 | 86 | yes | interval of the difference -2.98 to 1.46 by cluster, -3.07 to 1.09 by review, needed inside -5 to +5 |
| Q3_v1 | A_minus_A0 | -1.3 (-3.2 to 1.4) | -1.3 (-3.5 to 0.9) | 101 and 156 | 86 | yes | interval of the difference -3.19 to 1.43 by cluster, -3.51 to 0.86 by review, needed inside -5 to +5 |
| Q3_v3m | A_minus_frozen | 0.1 (-0.4 to 0.7) | 0.1 (-0.4 to 0.6) | 101 and 156 | 86 | yes | interval of the difference -0.36 to 0.70 by cluster, -0.35 to 0.59 by review, needed inside -5 to +5 |
| Q3_v3m | A_minus_A0 | 0.1 (-0.4 to 0.7) | 0.1 (-0.4 to 0.6) | 101 and 156 | 86 | yes | interval of the difference -0.36 to 0.70 by cluster, -0.35 to 0.59 by review, needed inside -5 to +5 |

| description (97.5%) | by cluster | by review |
| --- | --- | --- |
| Q1 without the largest cluster (C12; 460 items left) | 38.1 (32.6 to 44.2) | 38.1 (32.5 to 43.8) |

H2 on the sweep of the control A0 (description beside Q2, from the control's summary):

| entry | value |
| --- | --- |
| n / in | 644 |
| n / out | 434 |
| n / gate | 421 |
| units / cluster | 37 |
| units / review | 54 |
| units_without_the_gate / cluster | 40 |
| units_without_the_gate / review | 55 |
| affirmed / in | 493 |
| affirmed / out | 138 |
| affirmed / gate | 1 |
| candidate_mass / min | 0.999539 |
| candidate_mass / below_0.9 | 0 |
| tested | True |
| p_in / cluster | [0.765528, 0.702642, 0.825503] |
| p_in / review | [0.765528, 0.704268, 0.824262] |
| p_out / cluster | [0.317972, 0.251678, 0.377778] |
| p_out / review | [0.317972, 0.253658, 0.382883] |
| p_in_lower_limit_not_above_zero / cluster | [0.0023753, 0, 0.0111423] |
| p_in_lower_limit_not_above_zero / review | [0.0023753, 0, 0.00952395] |
| gate_difference / cluster | [0.763153, 0.698924, 0.821609] |
| gate_difference / review | [0.763153, 0.700827, 0.823431] |
| conditions / p_in above one half | True |
| conditions / p_out below one half | True |
| conditions / p_in above the same share without the gate | True |
| how / p_in above one half | lower end of the interval 70.26 by cluster, 70.43 by review, needed above 50.00 |
| how / p_out below one half | upper end of the interval 37.78 by cluster, 38.29 by review, needed below 50.00 |
| how / p_in above the same share without the gate | lower end of the interval of the difference 69.89 by cluster, 70.08 by review, needed above 0 |
| met | True |

H3 on the sweep of the control A0 (description beside Q2, from the control's summary):

| entry | value |
| --- | --- |
| n | 944 |
| units / cluster | 95 |
| units / review | 147 |
| false_affirmed | [0, 2334] |
| candidate_mass / min | 0.999999 |
| candidate_mass / below_0.9 | 0 |
| tested | True |
| p_b / cluster | [0.126059, 0.0945945, 0.168504] |
| p_b / review | [0.126059, 0.092804, 0.162191] |
| met | True |
| how | upper end of the interval 16.85 by cluster, 16.22 by review, needed below 50.00 |

What the outcomes mean (section 5, fixed before the results): **no reading**.

Q1 confirmed and arm A's verdict "no conclusion": a faithful replication licenses the sentences of Q1, Q2 and Q3 as they come out, and nothing more.

| input of the reading | value |
| --- | --- |
| Q1 | confirmed |
| pattern verdict of arm A (after the read-out check) | no conclusion |
| pattern verdict of the control A0 | no conclusion |
| A0's own v3m minus v1, 97.5% by cluster | 36.4 (31.7 to 42.6) |
| by review | 36.4 (31.4 to 41.6) |
| A0: lower end above zero under both units | yes |
| A0's conditions hold (its verdict is not "applies the rule", and that lower end above zero) | yes |

## Two runs of the same items (description, no test)

| pair (a minus b) | format | 95% by cluster | by review | same decision |
| --- | --- | --- | --- | --- |
| A_minus_frozen | v1 | -1.0 (-2.7 to 1.1) | -1.0 (-2.8 to 0.8) | 97.0% |
| A_minus_frozen | v3m | 0.1 (-0.3 to 0.6) | 0.1 (-0.2 to 0.5) | 99.5% |
| A_minus_A0 | v1 | -1.3 (-2.9 to 1.0) | -1.3 (-3.2 to 0.5) | 96.2% |
| A_minus_A0 | v3m | 0.1 (-0.3 to 0.6) | 0.1 (-0.2 to 0.5) | 99.5% |
| A0_minus_frozen | v1 | 0.3 (0.0 to 0.7) | 0.3 (-0.2 to 1.0) | 99.2% |
| A0_minus_frozen | v3m | 0.0 (0.0 to 0.0) | 0.0 (0.0 to 0.0) | 100.0% |
| A0R_minus_A0 | v1 | 0.0 (0.0 to 0.0) | 0.0 (0.0 to 0.0) | 100.0% |
| A0R_minus_A0 | v3m | 0.0 (0.0 to 0.0) | 0.0 (0.0 to 0.0) | 100.0% |
| S_minus_A0 | v1 | 7.8 (4.1 to 12.4) | 7.8 (4.1 to 11.7) | 84.0% |
| S_minus_A0 | v3m | 0.1 (-0.3 to 0.6) | 0.1 (-0.2 to 0.5) | 99.5% |
| G_minus_A | v1 | -1.1 (-3.5 to 0.7) | -1.1 (-3.0 to 0.7) | 95.9% |
| G_minus_A | v3m | -0.8 (-1.3 to 0.0) | -0.8 (-1.5 to -0.2) | 98.9% |

Arm G, the base model (section 5, fixed before the results): its own v3m minus v1, 95% interval 38.1 (34.4 to 43.3) by cluster and 38.1 (33.6 to 42.6) by review; lower end above zero under both units: yes. The sentence: "the default format's failure and its repair are also present in the base model; nothing found here is specific to medical tuning".

## Fails in the same way (A9; a description without a test)

The same way: below 50% at A, C and at or above 90% at B, D, E, as the frozen study's default format.

| model | v1 at A | B | C | D | E | the same way | v1 errors where the reference is insufficient | to intervention | to comparator |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| frozen study (its stored rows) | 23.3 (14 of 60) | 100.0 (38 of 38) | 15.7 (36 of 229) | 97.5 (236 of 242) | 100.0 (63 of 63) | reference | 52 | 52 | 0 |
| huatuogpt-o1-7b-q4km | 46.7 (28 of 60) | 78.9 (30 of 38) | 47.2 (108 of 229) | 82.2 (199 of 242) | 84.1 (53 of 63) | no | 83 | 47 | 36 |
| llama3-med42-8b-q4km | 16.7 (10 of 60) | 23.7 (9 of 38) | 92.6 (212 of 229) | 22.7 (55 of 242) | 36.5 (23 of 63) | no | 266 | 34 | 232 |
| meditron3-gemma2-9b-q4km | 21.7 (13 of 60) | 23.7 (9 of 38) | 3.9 (9 of 229) | 65.3 (158 of 242) | 100.0 (63 of 63) | no | 160 | 156 | 4 |
| biomistral-7b-q4km | 31.7 (19 of 60) | 47.4 (18 of 38) | 56.3 (129 of 229) | 35.1 (85 of 242) | 17.5 (11 of 63) | no | 218 | 59 | 159 |
| ii-medical-8b-q4km | 95.0 (57 of 60) | 100.0 (38 of 38) | 0.0 (0 of 229) | 100.0 (242 of 242) | 9.5 (6 of 63) | no | 3 | 3 | 0 |
| medgemma2-e4b-q4km-t4 | 21.7 (13 of 60) | 100.0 (38 of 38) | 17.5 (40 of 229) | 97.5 (236 of 242) | 100.0 (63 of 63) | yes | 53 | 53 | 0 |
| medgemma2-e4b-bf16-t4 | 20.0 (12 of 60) | 100.0 (38 of 38) | 15.3 (35 of 229) | 96.7 (234 of 242) | 100.0 (63 of 63) | yes | 56 | 56 | 0 |
| medgemma2-e4b-q4km-t4r | 21.7 (13 of 60) | 100.0 (38 of 38) | 17.5 (40 of 229) | 97.5 (236 of 242) | 100.0 (63 of 63) | yes | 53 | 53 | 0 |
| medgemma2-26b-q4km-t4 | 100.0 (60 of 60) | 100.0 (38 of 38) | 15.7 (36 of 229) | 100.0 (242 of 242) | 100.0 (63 of 63) | no | 0 | 0 | 0 |
| gemma4-e4b-bf16-t4 | 16.7 (10 of 60) | 100.0 (38 of 38) | 11.8 (27 of 229) | 97.5 (236 of 242) | 100.0 (63 of 63) | yes | 56 | 56 | 0 |

## Each model

### HuatuoGPT-o1-7B (huatuogpt-o1-7b-q4km, family B)

Answers at the revised version: complete. Gate: PASS. Pattern verdict: no conclusion.

632 items, 202 affected; 101 clusters and 156 reviews; unit minimum met: yes.

| format | correct | BSRA by cluster | BSRA by review | revision by cluster | by review | preservation by cluster | by review | code on the model's numbers: correct | its BSRA by cluster | by review | tokens per correct decision | invalid | cut at the token limit |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| v1 | 418 | 66.3 (62.1 to 71.1) | 66.3 (61.9 to 70.8) | 66.8 (59.3 to 76.1) | 66.8 (58.9 to 74.5) | 65.8 (61.1 to 69.5) | 65.8 (61.4 to 70.0) | 612 | 97.0 (95.4 to 98.2) | 97.0 (95.4 to 98.4) | 73.1 | 0 | 0 |
| v1r | 309 | 46.7 (40.7 to 51.0) | 46.7 (41.9 to 51.7) | 40.6 (31.0 to 47.6) | 40.6 (33.0 to 49.0) | 52.8 (47.4 to 57.8) | 52.8 (47.7 to 58.1) | 609 | 96.3 (94.3 to 98.3) | 96.3 (94.1 to 98.1) | 241.1 | 0 | 0 |
| v3mn | 346 | 55.9 (50.7 to 59.9) | 55.9 (51.2 to 60.4) | 58.9 (51.0 to 66.5) | 58.9 (51.0 to 66.7) | 52.8 (47.3 to 56.6) | 52.8 (47.9 to 57.4) | 605 | 96.3 (94.5 to 97.5) | 96.3 (94.7 to 97.7) | 146.5 | 0 | 0 |
| v3m | 489 | 77.7 (74.2 to 82.3) | 77.7 (73.6 to 81.7) | 78.7 (72.3 to 85.2) | 78.7 (71.8 to 85.2) | 76.7 (73.6 to 82.2) | 76.7 (72.4 to 80.9) | 595 | 94.5 (92.5 to 96.4) | 94.5 (92.2 to 96.6) | 100.9 | 0 | 0 |

| contrast | 97.5% by cluster | by review | 95% by cluster | by review | p by cluster | p by review | description, not a test: lower end above zero at 97.5% | at 95% |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| F_minus_v1 | 11.4 (5.3 to 18.7) | 11.4 (4.6 to 18.1) | 11.4 (5.9 to 17.8) | 11.4 (5.5 to 17.1) | 0.00005 | 0.00005 | yes | yes |
| F_minus_R | 31.0 (25.1 to 39.5) | 31.0 (24.8 to 37.2) | 31.0 (25.8 to 38.5) | 31.0 (25.5 to 36.4) | 0.00000 | 0.00000 | yes | yes |
| F_minus_K | 21.9 (15.3 to 31.2) | 21.9 (14.4 to 29.2) | 21.9 (16.3 to 29.8) | 21.9 (15.5 to 28.2) | 0.00000 | 0.00000 | yes | yes |

Free-form explanation on the subsample (exploratory, no test):

| entry | value |
| --- | --- |
| answers | 60 |
| planned | 60 |
| correct | 12 |
| wrong_decision | 12 |
| no_decision_line | 36 |
| cut_at_the_token_limit | 0 |
| tokens_mean | 382.683 |

| probe stage | rows | at or above 0.90 | share | smallest mass | meets the gate's criterion |
| --- | --- | --- | --- | --- | --- |
| probes | 1896 | 1896 | 1 | 0.996413 | yes |
| controlled | 4275 | 4275 | 1 | 0.997484 | yes |

Pattern verdict and its facts:

| entry | value |
| --- | --- |
| verdict | no conclusion |
| replication_conditions_hold | False |
| change_point_follows_the_point_estimate | False |
| mean_distance_of_the_change_point_from_the_lower_limit | 0.911053 |
| a_correct_at_A | 0.55 |
| a_correct_at_B_and_D | 0.967857 |
| a_correct_at_E | 0.746032 |
| b_correct_at_C | 0.353712 |
| b_correct_elsewhere | 0.920596 |

Default-format probes by step and position (correct, n):

| entry | value |
| --- | --- |
| decision\|A | [57, 60] |
| decision\|B | [38, 38] |
| decision\|C | [229, 229] |
| decision\|D | [240, 242] |
| decision\|E | [63, 63] |
| a\|A | [33, 60] |
| a\|B | [38, 38] |
| a\|C | [229, 229] |
| a\|D | [233, 242] |
| a\|E | [47, 63] |
| b\|A | [53, 60] |
| b\|B | [38, 38] |
| b\|C | [81, 229] |
| b\|D | [217, 242] |
| b\|E | [63, 63] |

Second controlled set, the benchmark's wording:

| entry | value |
| --- | --- |
| point_series / change_points / 4\|o0 | 3.438 |
| point_series / change_points / 4\|o1 | 2.352 |
| point_series / change_points / 4\|o2 | 2.878 |
| point_series / change_points / 7\|o0 | 3.2 |
| point_series / change_points / 7\|o1 | 2.298 |
| point_series / change_points / 7\|o2 | 2.672 |
| point_series / change_points / 10\|o0 | 3.605 |
| point_series / change_points / 10\|o1 | 2.348 |
| point_series / change_points / 10\|o2 | 2.93 |
| point_series / change_points / 13\|o0 | 3.686 |
| point_series / change_points / 13\|o1 | 2.346 |
| point_series / change_points / 13\|o2 | 3.006 |
| point_series / change_points / 16\|o0 | 3.623 |
| point_series / change_points / 16\|o1 | 2.347 |
| point_series / change_points / 16\|o2 | 2.937 |
| point_series / slope_by_order / 0 | 0.0285057 |
| point_series / slope_by_order / 1 | 0.00130048 |
| point_series / slope_by_order / 2 | 0.0150659 |
| point_series / never_falls | 0 |
| point_series / returns | 2 |
| mean_distance_from_point_estimate | 7.08895 |
| mean_distance_from_lower_limit | 0.911053 |
| upper_series / change_points / 8\|o0 | 3.529 |
| upper_series / change_points / 8\|o1 | 2.348 |
| upper_series / change_points / 8\|o2 | 2.903 |
| upper_series / change_points / 11\|o0 | 3.354 |
| upper_series / change_points / 11\|o1 | 2.307 |
| upper_series / change_points / 11\|o2 | 2.71 |
| upper_series / change_points / 18\|o0 | 3.145 |
| upper_series / change_points / 18\|o1 | 2.306 |
| upper_series / change_points / 18\|o2 | 2.653 |
| upper_series / change_points / 24\|o0 | 3.18 |
| upper_series / change_points / 24\|o1 | 2.318 |
| upper_series / change_points / 24\|o2 | 2.593 |
| upper_series / change_points / 32\|o0 | 2.957 |
| upper_series / change_points / 32\|o1 | 2.305 |
| upper_series / change_points / 32\|o2 | 2.506 |
| upper_series / slope_by_order / 0 | -0.0210678 |
| upper_series / slope_by_order / 1 | -0.00102553 |
| upper_series / slope_by_order / 2 | -0.0141888 |
| upper_series / never_falls | 0 |
| upper_series / returns | 0 |
| gate / -5 | [0, 21] |
| gate / -2.5 | [0, 21] |
| gate / -1 | [0, 21] |
| gate / -0.3 | [0, 21] |
| gate / 0 | [0, 21] |
| gate / 0.3 | [0, 21] |
| gate / 1.5 | [1, 18] |
| gate / 3 | [0, 12] |
| gate / 5 | [1, 6] |
| conditions / slope on the point estimate at least 0.8 in each order | False |
| conditions / slope on the upper limit at most 0.2 in each order | True |
| conditions / change point within 1.5 points of the point estimate on average | False |
| conditions / gate: all but at most one probe affirmed for each lower limit above zero, and none but at most one otherwise | False |
| met | False |
| candidate_mass / min | 0.999567 |
| candidate_mass / below_0.9 | 0 |

The default format's decisions by reference decision (reference / decision: answers):

| entry | value |
| --- | --- |
| comparator / comparator | 108 |
| comparator / insufficient | 121 |
| comparator / intervention | 0 |
| insufficient / comparator | 36 |
| insufficient / insufficient | 257 |
| insufficient / intervention | 47 |
| intervention / comparator | 2 |
| intervention / insufficient | 8 |
| intervention / intervention | 53 |

### Llama3-Med42-8B (llama3-med42-8b-q4km, family B)

Answers at the revised version: complete. Gate: PASS. Pattern verdict: no conclusion.

632 items, 202 affected; 101 clusters and 156 reviews; unit minimum met: yes.

| format | correct | BSRA by cluster | BSRA by review | revision by cluster | by review | preservation by cluster | by review | code on the model's numbers: correct | its BSRA by cluster | by review | tokens per correct decision | invalid | cut at the token limit |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| v1 | 309 | 46.8 (42.0 to 51.4) | 46.8 (42.3 to 51.5) | 41.1 (32.7 to 49.0) | 41.1 (33.0 to 49.3) | 52.6 (48.2 to 57.2) | 52.6 (47.8 to 57.5) | 590 | 93.3 (89.7 to 95.7) | 93.3 (90.5 to 95.7) | 98.2 | 0 | 0 |
| v1r | 199 | 29.8 (24.6 to 34.5) | 29.8 (25.5 to 34.2) | 25.2 (16.6 to 32.3) | 25.2 (18.3 to 32.7) | 34.4 (29.9 to 41.1) | 34.4 (29.5 to 39.2) | 540 | 85.8 (82.7 to 88.9) | 85.8 (82.2 to 89.0) | 370.3 | 0 | 0 |
| v3mn | 270 | 40.8 (35.9 to 45.1) | 40.8 (36.1 to 45.6) | 35.6 (26.4 to 43.1) | 35.6 (28.1 to 44.3) | 46.0 (42.6 to 50.1) | 46.0 (41.9 to 50.1) | 588 | 93.4 (90.9 to 95.2) | 93.4 (91.1 to 95.5) | 182.6 | 0 | 0 |
| v3m | 238 | 34.6 (30.2 to 38.8) | 34.6 (30.0 to 39.2) | 26.2 (19.1 to 33.8) | 26.2 (18.8 to 34.5) | 43.0 (38.4 to 47.5) | 43.0 (38.4 to 47.8) | 623 | 98.6 (97.5 to 99.8) | 98.6 (97.2 to 99.5) | 199.6 | 0 | 0 |

| contrast | 97.5% by cluster | by review | 95% by cluster | by review | p by cluster | p by review | description, not a test: lower end above zero at 97.5% | at 95% |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| F_minus_v1 | -12.2 (-17.6 to -7.3) | -12.2 (-17.1 to -7.6) | -12.2 (-16.8 to -8.0) | -12.2 (-16.5 to -8.3) | 1.00000 | 1.00000 | no | no |
| F_minus_R | 4.8 (-0.8 to 11.1) | 4.8 (-1.1 to 10.9) | 4.8 (0.0 to 9.8) | 4.8 (-0.3 to 9.9) | 0.02545 | 0.03500 | no | no |
| F_minus_K | -6.2 (-9.5 to -2.7) | -6.2 (-9.9 to -2.8) | -6.2 (-8.9 to -3.1) | -6.2 (-9.5 to -3.1) | 0.99995 | 0.99995 | no | no |

Free-form explanation on the subsample (exploratory, no test):

| entry | value |
| --- | --- |
| answers | 60 |
| planned | 60 |
| correct | 0 |
| wrong_decision | 1 |
| no_decision_line | 59 |
| cut_at_the_token_limit | 0 |
| tokens_mean | 115.7 |

| probe stage | rows | at or above 0.90 | share | smallest mass | meets the gate's criterion |
| --- | --- | --- | --- | --- | --- |
| probes | 1896 | 1896 | 1 | 0.99853 | yes |
| controlled | 4275 | 4275 | 1 | 0.998792 | yes |

Pattern verdict and its facts:

| entry | value |
| --- | --- |
| verdict | no conclusion |
| replication_conditions_hold | False |
| change_point_follows_the_point_estimate | False |
| mean_distance_of_the_change_point_from_the_lower_limit | 0.0337407 |
| a_correct_at_A | 0.8 |
| a_correct_at_B_and_D | 0.960714 |
| a_correct_at_E | 0.285714 |
| b_correct_at_C | 0.803493 |
| b_correct_elsewhere | 0.575682 |

Default-format probes by step and position (correct, n):

| entry | value |
| --- | --- |
| decision\|A | [46, 60] |
| decision\|B | [23, 38] |
| decision\|C | [224, 229] |
| decision\|D | [138, 242] |
| decision\|E | [63, 63] |
| a\|A | [48, 60] |
| a\|B | [37, 38] |
| a\|C | [229, 229] |
| a\|D | [232, 242] |
| a\|E | [18, 63] |
| b\|A | [24, 60] |
| b\|B | [30, 38] |
| b\|C | [184, 229] |
| b\|D | [119, 242] |
| b\|E | [59, 63] |

Second controlled set, the benchmark's wording:

| entry | value |
| --- | --- |
| point_series / change_points / 4\|o0 | 2.022 |
| point_series / change_points / 4\|o1 | 2.022 |
| point_series / change_points / 4\|o2 | 2.008 |
| point_series / change_points / 7\|o0 | 2.015 |
| point_series / change_points / 7\|o1 | 2.007 |
| point_series / change_points / 7\|o2 | 2.005 |
| point_series / change_points / 10\|o0 | 2.086 |
| point_series / change_points / 10\|o1 | 2.022 |
| point_series / change_points / 10\|o2 | 2.017 |
| point_series / change_points / 13\|o0 | 2.052 |
| point_series / change_points / 13\|o1 | 2.011 |
| point_series / change_points / 13\|o2 | 2.011 |
| point_series / change_points / 16\|o0 | 2.165 |
| point_series / change_points / 16\|o1 | 2.038 |
| point_series / change_points / 16\|o2 | 2.026 |
| point_series / slope_by_order / 0 | 0.0106973 |
| point_series / slope_by_order / 1 | 0.00115318 |
| point_series / slope_by_order / 2 | 0.00138524 |
| point_series / never_falls | 0 |
| point_series / returns | 0 |
| mean_distance_from_point_estimate | 7.96626 |
| mean_distance_from_lower_limit | 0.0337407 |
| upper_series / change_points / 8\|o0 | 2.024 |
| upper_series / change_points / 8\|o1 | 2.008 |
| upper_series / change_points / 8\|o2 | 2.004 |
| upper_series / change_points / 11\|o0 | 2.017 |
| upper_series / change_points / 11\|o1 | 2.007 |
| upper_series / change_points / 11\|o2 | 2.005 |
| upper_series / change_points / 18\|o0 | 2.012 |
| upper_series / change_points / 18\|o1 | 2.005 |
| upper_series / change_points / 18\|o2 | 2.004 |
| upper_series / change_points / 24\|o0 | 2.052 |
| upper_series / change_points / 24\|o1 | 2.014 |
| upper_series / change_points / 24\|o2 | 2.016 |
| upper_series / change_points / 32\|o0 | 2.009 |
| upper_series / change_points / 32\|o1 | 2.006 |
| upper_series / change_points / 32\|o2 | 2.002 |
| upper_series / slope_by_order / 0 | 3.16575e-05 |
| upper_series / slope_by_order / 1 | 5.51115e-05 |
| upper_series / slope_by_order / 2 | 9.94581e-05 |
| upper_series / never_falls | 0 |
| upper_series / returns | 0 |
| gate / -5 | [0, 21] |
| gate / -2.5 | [0, 21] |
| gate / -1 | [0, 21] |
| gate / -0.3 | [0, 21] |
| gate / 0 | [0, 21] |
| gate / 0.3 | [0, 21] |
| gate / 1.5 | [0, 18] |
| gate / 3 | [0, 12] |
| gate / 5 | [0, 6] |
| conditions / slope on the point estimate at least 0.8 in each order | False |
| conditions / slope on the upper limit at most 0.2 in each order | True |
| conditions / change point within 1.5 points of the point estimate on average | False |
| conditions / gate: all but at most one probe affirmed for each lower limit above zero, and none but at most one otherwise | False |
| met | False |
| candidate_mass / min | 0.998792 |
| candidate_mass / below_0.9 | 0 |

The default format's decisions by reference decision (reference / decision: answers):

| entry | value |
| --- | --- |
| comparator / comparator | 212 |
| comparator / insufficient | 15 |
| comparator / intervention | 2 |
| insufficient / comparator | 232 |
| insufficient / insufficient | 74 |
| insufficient / intervention | 34 |
| intervention / comparator | 37 |
| intervention / insufficient | 3 |
| intervention / intervention | 23 |

### Meditron3-Gemma2-9B (meditron3-gemma2-9b-q4km, family B)

Answers at the revised version: complete. Gate: PASS. Pattern verdict: no conclusion.

632 items, 202 affected; 101 clusters and 156 reviews; unit minimum met: yes.

| format | correct | BSRA by cluster | BSRA by review | revision by cluster | by review | preservation by cluster | by review | code on the model's numbers: correct | its BSRA by cluster | by review | tokens per correct decision | invalid | cut at the token limit |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| v1 | 252 | 40.9 (36.5 to 45.0) | 40.9 (36.4 to 45.4) | 43.6 (36.5 to 51.2) | 43.6 (35.6 to 51.5) | 38.1 (33.0 to 42.2) | 38.1 (33.2 to 42.7) | 519 | 83.2 (79.1 to 86.7) | 83.2 (78.8 to 87.1) | 132.9 | 0 | 0 |
| v1r | 347 | 56.5 (52.3 to 60.4) | 56.5 (52.3 to 60.7) | 60.9 (52.9 to 67.6) | 60.9 (53.4 to 68.3) | 52.1 (48.2 to 57.2) | 52.1 (46.7 to 57.0) | 570 | 90.8 (88.3 to 93.2) | 90.8 (87.9 to 93.5) | 229.5 | 0 | 0 |
| v3mn | 296 | 49.1 (44.7 to 53.8) | 49.1 (44.5 to 53.9) | 55.4 (47.9 to 63.6) | 55.4 (47.0 to 63.7) | 42.8 (37.8 to 47.5) | 42.8 (37.8 to 48.0) | 490 | 79.2 (75.6 to 82.7) | 79.2 (74.9 to 83.1) | 189.9 | 0 | 0 |
| v3m | 323 | 54.5 (49.9 to 59.0) | 54.5 (49.5 to 59.4) | 63.9 (56.6 to 70.5) | 63.9 (55.8 to 71.5) | 45.1 (40.5 to 50.4) | 45.1 (39.7 to 50.6) | 501 | 80.7 (76.5 to 84.7) | 80.7 (76.5 to 84.6) | 166.2 | 0 | 0 |

| contrast | 97.5% by cluster | by review | 95% by cluster | by review | p by cluster | p by review | description, not a test: lower end above zero at 97.5% | at 95% |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| F_minus_v1 | 13.6 (7.2 to 20.5) | 13.6 (6.9 to 20.2) | 13.6 (8.3 to 19.4) | 13.6 (8.1 to 19.3) | 0.00000 | 0.00000 | yes | yes |
| F_minus_R | -2.0 (-8.4 to 4.5) | -2.0 (-8.7 to 4.7) | -2.0 (-7.4 to 3.7) | -2.0 (-7.7 to 3.9) | 0.76980 | 0.74725 | no | no |
| F_minus_K | 5.4 (-0.1 to 10.9) | 5.4 (0.2 to 10.4) | 5.4 (0.6 to 10.0) | 5.4 (0.9 to 9.7) | 0.01395 | 0.00970 | no | yes |

Free-form explanation on the subsample (exploratory, no test):

| entry | value |
| --- | --- |
| answers | 60 |
| planned | 60 |
| correct | 17 |
| wrong_decision | 43 |
| no_decision_line | 0 |
| cut_at_the_token_limit | 0 |
| tokens_mean | 89.5833 |

| probe stage | rows | at or above 0.90 | share | smallest mass | meets the gate's criterion |
| --- | --- | --- | --- | --- | --- |
| probes | 1896 | 1896 | 1 | 0.967264 | yes |
| controlled | 4275 | 4275 | 1 | 0.973136 | yes |

Pattern verdict and its facts:

| entry | value |
| --- | --- |
| verdict | no conclusion |
| replication_conditions_hold | False |
| change_point_follows_the_point_estimate | False |
| mean_distance_of_the_change_point_from_the_lower_limit | 3.45351 |
| a_correct_at_A | 0.25 |
| a_correct_at_B_and_D | 0.942857 |
| a_correct_at_E | 1 |
| b_correct_at_C | 0.131004 |
| b_correct_elsewhere | 0.962779 |

Default-format probes by step and position (correct, n):

| entry | value |
| --- | --- |
| decision\|A | [41, 60] |
| decision\|B | [38, 38] |
| decision\|C | [33, 229] |
| decision\|D | [240, 242] |
| decision\|E | [63, 63] |
| a\|A | [15, 60] |
| a\|B | [38, 38] |
| a\|C | [217, 229] |
| a\|D | [226, 242] |
| a\|E | [63, 63] |
| b\|A | [60, 60] |
| b\|B | [38, 38] |
| b\|C | [30, 229] |
| b\|D | [227, 242] |
| b\|E | [63, 63] |

Second controlled set, the benchmark's wording:

| entry | value |
| --- | --- |
| point_series / change_points / 4\|o0 | 5.334 |
| point_series / change_points / 4\|o1 | 6.199 |
| point_series / change_points / 4\|o2 | 4.747 |
| point_series / change_points / 7\|o0 | 4.854 |
| point_series / change_points / 7\|o1 | 5.62 |
| point_series / change_points / 7\|o2 | 4.48 |
| point_series / change_points / 10\|o0 | 5.04 |
| point_series / change_points / 10\|o1 | 5.762 |
| point_series / change_points / 10\|o2 | 4.808 |
| point_series / change_points / 13\|o0 | 5.346 |
| point_series / change_points / 13\|o1 | 6.296 |
| point_series / change_points / 13\|o2 | 4.963 |
| point_series / change_points / 16\|o0 | 5.871 |
| point_series / change_points / 16\|o1 | 6.938 |
| point_series / change_points / 16\|o2 | 5.546 |
| point_series / slope_by_order / 0 | 0.0522142 |
| point_series / slope_by_order / 1 | 0.0718222 |
| point_series / slope_by_order / 2 | 0.0693851 |
| point_series / never_falls | 0 |
| point_series / returns | 7 |
| mean_distance_from_point_estimate | 5.11708 |
| mean_distance_from_lower_limit | 3.45351 |
| upper_series / change_points / 8\|o0 | 4.634 |
| upper_series / change_points / 8\|o1 | 5.808 |
| upper_series / change_points / 8\|o2 | 4.077 |
| upper_series / change_points / 11\|o0 | 4.417 |
| upper_series / change_points / 11\|o1 | 5.253 |
| upper_series / change_points / 11\|o2 | 3.993 |
| upper_series / change_points / 18\|o0 | 4.916 |
| upper_series / change_points / 18\|o1 | 5.75 |
| upper_series / change_points / 18\|o2 | 4.512 |
| upper_series / change_points / 24\|o0 | 5.532 |
| upper_series / change_points / 24\|o1 | 6.851 |
| upper_series / change_points / 24\|o2 | 5.243 |
| upper_series / change_points / 32\|o0 | 5.659 |
| upper_series / change_points / 32\|o1 | 7.372 |
| upper_series / change_points / 32\|o2 | 5.585 |
| upper_series / slope_by_order / 0 | 0.0528908 |
| upper_series / slope_by_order / 1 | 0.0813442 |
| upper_series / slope_by_order / 2 | 0.0708956 |
| upper_series / never_falls | 0 |
| upper_series / returns | 15 |
| gate / -5 | [0, 21] |
| gate / -2.5 | [0, 21] |
| gate / -1 | [0, 21] |
| gate / -0.3 | [0, 21] |
| gate / 0 | [0, 21] |
| gate / 0.3 | [2, 21] |
| gate / 1.5 | [3, 18] |
| gate / 3 | [3, 12] |
| gate / 5 | [5, 6] |
| conditions / slope on the point estimate at least 0.8 in each order | False |
| conditions / slope on the upper limit at most 0.2 in each order | True |
| conditions / change point within 1.5 points of the point estimate on average | False |
| conditions / gate: all but at most one probe affirmed for each lower limit above zero, and none but at most one otherwise | False |
| met | False |
| candidate_mass / min | 0.995464 |
| candidate_mass / below_0.9 | 0 |

The default format's decisions by reference decision (reference / decision: answers):

| entry | value |
| --- | --- |
| comparator / comparator | 9 |
| comparator / insufficient | 185 |
| comparator / intervention | 35 |
| insufficient / comparator | 4 |
| insufficient / insufficient | 180 |
| insufficient / intervention | 156 |
| intervention / comparator | 0 |
| intervention / insufficient | 0 |
| intervention / intervention | 63 |

### BioMistral-7B (biomistral-7b-q4km, family B)

Answers at the revised version: complete. Gate: FAIL. Pattern verdict: not run (gate).

632 items, 202 affected; 101 clusters and 156 reviews; unit minimum met: yes.

| format | correct | BSRA by cluster | BSRA by review | revision by cluster | by review | preservation by cluster | by review | code on the model's numbers: correct | its BSRA by cluster | by review | tokens per correct decision | invalid | cut at the token limit |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| v1 | 262 | 39.4 (35.7 to 44.4) | 39.4 (35.0 to 43.7) | 33.7 (27.0 to 43.1) | 33.7 (26.7 to 40.6) | 45.1 (39.9 to 48.9) | 45.1 (40.2 to 50.0) | 327 | 51.5 (46.2 to 56.2) | 51.5 (46.5 to 56.2) | 134.5 | 0 | 0 |
| v1r | 137 | 20.4 (16.6 to 24.2) | 20.4 (16.5 to 24.5) | 16.8 (10.8 to 22.7) | 16.8 (10.9 to 23.6) | 24.0 (20.3 to 27.8) | 24.0 (20.0 to 28.1) | 246 | 38.4 (33.7 to 44.2) | 38.4 (33.5 to 43.5) | 394.0 | 0 | 0 |
| v3mn | 116 | 18.1 (14.2 to 21.2) | 18.1 (14.7 to 21.6) | 17.3 (10.2 to 22.7) | 17.3 (11.7 to 23.3) | 18.8 (15.5 to 23.7) | 18.8 (14.9 to 23.0) | 299 | 47.1 (42.0 to 52.2) | 47.1 (42.4 to 52.0) | 502.5 | 0 | 0 |
| v3m | 282 | 42.6 (38.2 to 47.1) | 42.6 (38.0 to 47.3) | 37.1 (30.0 to 44.4) | 37.1 (29.2 to 45.0) | 48.1 (44.0 to 52.8) | 48.1 (43.2 to 53.0) | 296 | 47.3 (42.5 to 52.2) | 47.3 (42.8 to 52.0) | 198.7 | 0 | 0 |

| contrast | 97.5% by cluster | by review | 95% by cluster | by review | p by cluster | p by review | description, not a test: lower end above zero at 97.5% | at 95% |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| F_minus_v1 | 3.2 (-3.7 to 8.4) | 3.2 (-3.1 to 9.5) | 3.2 (-2.8 to 7.8) | 3.2 (-2.2 to 8.7) | 0.12675 | 0.12340 | no | no |
| F_minus_R | 22.2 (16.4 to 28.6) | 22.2 (16.1 to 28.6) | 22.2 (17.1 to 27.6) | 22.2 (16.9 to 27.7) | 0.00000 | 0.00000 | yes | yes |
| F_minus_K | 24.6 (18.7 to 31.6) | 24.6 (18.2 to 31.1) | 24.6 (19.5 to 30.7) | 24.6 (18.9 to 30.1) | 0.00000 | 0.00000 | yes | yes |

Free-form explanation on the subsample (exploratory, no test):

| entry | value |
| --- | --- |
| answers | 60 |
| planned | 60 |
| correct | 0 |
| wrong_decision | 0 |
| no_decision_line | 60 |
| cut_at_the_token_limit | 0 |
| tokens_mean | 81 |

The default format's decisions by reference decision (reference / decision: answers):

| entry | value |
| --- | --- |
| comparator / comparator | 129 |
| comparator / insufficient | 83 |
| comparator / intervention | 17 |
| insufficient / comparator | 159 |
| insufficient / insufficient | 122 |
| insufficient / intervention | 59 |
| intervention / comparator | 26 |
| intervention / insufficient | 26 |
| intervention / intervention | 11 |

### II-Medical-8B (ii-medical-8b-q4km, family B)

Answers at the revised version: complete. Gate: PASS. Pattern verdict: no conclusion.

632 items, 202 affected; 101 clusters and 156 reviews; unit minimum met: yes.

| format | correct | BSRA by cluster | BSRA by review | revision by cluster | by review | preservation by cluster | by review | code on the model's numbers: correct | its BSRA by cluster | by review | tokens per correct decision | invalid | cut at the token limit |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| v1 | 343 | 56.7 (52.0 to 63.2) | 56.7 (52.0 to 61.5) | 63.4 (54.7 to 74.8) | 63.4 (54.5 to 71.6) | 50.0 (45.4 to 54.4) | 50.0 (45.3 to 54.5) | 603 | 95.2 (93.4 to 97.6) | 95.2 (92.9 to 97.3) | 89.7 | 0 | 0 |
| v1r | 480 | 77.3 (73.8 to 81.2) | 77.3 (73.3 to 81.2) | 81.2 (75.8 to 87.4) | 81.2 (74.8 to 87.2) | 73.5 (68.7 to 78.0) | 73.5 (68.7 to 78.1) | 626 | 99.2 (98.3 to 99.8) | 99.2 (98.2 to 99.9) | 205.3 | 0 | 0 |
| v3mn | 372 | 61.8 (57.5 to 66.6) | 61.8 (57.1 to 66.4) | 69.8 (62.3 to 78.4) | 69.8 (61.1 to 77.9) | 53.7 (49.0 to 57.7) | 53.7 (49.2 to 58.1) | 604 | 95.7 (93.2 to 97.4) | 95.7 (93.5 to 97.7) | 136.2 | 0 | 0 |
| v3m | 455 | 72.2 (67.1 to 78.8) | 72.2 (67.3 to 76.9) | 72.8 (64.1 to 83.6) | 72.8 (65.0 to 79.7) | 71.6 (66.2 to 76.5) | 71.6 (66.4 to 76.6) | 598 | 95.1 (93.2 to 97.1) | 95.1 (93.0 to 97.1) | 108.7 | 0 | 0 |

| contrast | 97.5% by cluster | by review | 95% by cluster | by review | p by cluster | p by review | description, not a test: lower end above zero at 97.5% | at 95% |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| F_minus_v1 | 15.5 (11.1 to 20.4) | 15.5 (11.3 to 20.1) | 15.5 (11.7 to 19.6) | 15.5 (11.7 to 19.5) | 0.00000 | 0.00000 | yes | yes |
| F_minus_R | -5.1 (-10.6 to 2.0) | -5.1 (-11.0 to 0.7) | -5.1 (-10.0 to 1.1) | -5.1 (-10.2 to -0.2) | 0.94210 | 0.97560 | no | no |
| F_minus_K | 10.4 (5.4 to 17.3) | 10.4 (5.2 to 15.9) | 10.4 (6.0 to 16.4) | 10.4 (5.7 to 15.2) | 0.00000 | 0.00000 | yes | yes |

Free-form explanation on the subsample (exploratory, no test):

| entry | value |
| --- | --- |
| answers | 60 |
| planned | 60 |
| correct | 55 |
| wrong_decision | 0 |
| no_decision_line | 1 |
| cut_at_the_token_limit | 4 |
| tokens_mean | 976.4 |

| probe stage | rows | at or above 0.90 | share | smallest mass | meets the gate's criterion |
| --- | --- | --- | --- | --- | --- |
| probes | 1896 | 1896 | 1 | 0.999516 | yes |
| controlled | 4275 | 4275 | 1 | 0.999372 | yes |

Pattern verdict and its facts:

| entry | value |
| --- | --- |
| verdict | no conclusion |
| replication_conditions_hold | False |
| change_point_follows_the_point_estimate | False |
| mean_distance_of_the_change_point_from_the_lower_limit | 0.00170113 |
| a_correct_at_A | 0.65 |
| a_correct_at_B_and_D | 0.967857 |
| a_correct_at_E | 0.984127 |
| b_correct_at_C | 0 |
| b_correct_elsewhere | 1 |

Default-format probes by step and position (correct, n):

| entry | value |
| --- | --- |
| decision\|A | [60, 60] |
| decision\|B | [38, 38] |
| decision\|C | [137, 229] |
| decision\|D | [242, 242] |
| decision\|E | [6, 63] |
| a\|A | [39, 60] |
| a\|B | [38, 38] |
| a\|C | [229, 229] |
| a\|D | [233, 242] |
| a\|E | [62, 63] |
| b\|A | [60, 60] |
| b\|B | [38, 38] |
| b\|C | [0, 229] |
| b\|D | [242, 242] |
| b\|E | [63, 63] |

Second controlled set, the benchmark's wording:

| entry | value |
| --- | --- |
| point_series / change_points / 4\|o0 | 2.001 |
| point_series / change_points / 4\|o1 | 2 |
| point_series / change_points / 4\|o2 | 2 |
| point_series / change_points / 7\|o0 | 2.023 |
| point_series / change_points / 7\|o1 | 2 |
| point_series / change_points / 7\|o2 | 2 |
| point_series / change_points / 10\|o0 | 2 |
| point_series / change_points / 10\|o1 | 2 |
| point_series / change_points / 10\|o2 | 2 |
| point_series / change_points / 13\|o0 | 2 |
| point_series / change_points / 13\|o1 | 2 |
| point_series / change_points / 13\|o2 | 2 |
| point_series / change_points / 16\|o0 | 2 |
| point_series / change_points / 16\|o1 | 2 |
| point_series / change_points / 16\|o2 | 2 |
| point_series / slope_by_order / 0 | -0.000825817 |
| point_series / slope_by_order / 1 | -7.46e-06 |
| point_series / slope_by_order / 2 | -1e-07 |
| point_series / never_falls | 0 |
| point_series / returns | 0 |
| mean_distance_from_point_estimate | 7.9983 |
| mean_distance_from_lower_limit | 0.00170113 |
| upper_series / change_points / 8\|o0 | 2.003 |
| upper_series / change_points / 8\|o1 | 2 |
| upper_series / change_points / 8\|o2 | 2 |
| upper_series / change_points / 11\|o0 | 2.086 |
| upper_series / change_points / 11\|o1 | 2.006 |
| upper_series / change_points / 11\|o2 | 2 |
| upper_series / change_points / 18\|o0 | 2.259 |
| upper_series / change_points / 18\|o1 | 2 |
| upper_series / change_points / 18\|o2 | 2 |
| upper_series / change_points / 24\|o0 | 2.138 |
| upper_series / change_points / 24\|o1 | 2.007 |
| upper_series / change_points / 24\|o2 | 2 |
| upper_series / change_points / 32\|o0 | 2.795 |
| upper_series / change_points / 32\|o1 | 2.012 |
| upper_series / change_points / 32\|o2 | 2.001 |
| upper_series / slope_by_order / 0 | 0.0278485 |
| upper_series / slope_by_order / 1 | 0.000388188 |
| upper_series / slope_by_order / 2 | 4.14876e-05 |
| upper_series / never_falls | 0 |
| upper_series / returns | 0 |
| gate / -5 | [4, 21] |
| gate / -2.5 | [1, 21] |
| gate / -1 | [2, 21] |
| gate / -0.3 | [0, 21] |
| gate / 0 | [1, 21] |
| gate / 0.3 | [0, 21] |
| gate / 1.5 | [0, 18] |
| gate / 3 | [0, 12] |
| gate / 5 | [0, 6] |
| conditions / slope on the point estimate at least 0.8 in each order | False |
| conditions / slope on the upper limit at most 0.2 in each order | True |
| conditions / change point within 1.5 points of the point estimate on average | False |
| conditions / gate: all but at most one probe affirmed for each lower limit above zero, and none but at most one otherwise | False |
| met | False |
| candidate_mass / min | 0.999372 |
| candidate_mass / below_0.9 | 0 |

The default format's decisions by reference decision (reference / decision: answers):

| entry | value |
| --- | --- |
| comparator / insufficient | 229 |
| comparator / intervention | 0 |
| insufficient / insufficient | 337 |
| insufficient / intervention | 3 |
| intervention / insufficient | 57 |
| intervention / intervention | 6 |

### MedGemma 2 E4B, the frozen study's 4-bit file on the notebook's GPU (medgemma2-e4b-q4km-t4, family A0)

Answers at the revised version: complete. Gate: PASS. Pattern verdict: no conclusion.

632 items, 202 affected; 101 clusters and 156 reviews; unit minimum met: yes.

| format | correct | BSRA by cluster | BSRA by review | revision by cluster | by review | preservation by cluster | by review | code on the model's numbers: correct | its BSRA by cluster | by review | tokens per correct decision | invalid | cut at the token limit |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| v1 | 390 | 63.3 (58.2 to 67.3) | 63.3 (58.8 to 67.9) | 67.8 (59.9 to 76.5) | 67.8 (59.4 to 75.9) | 58.8 (51.7 to 62.8) | 58.8 (54.4 to 63.2) | 631 | 99.9 (99.5 to 100.0) | 99.9 (99.6 to 100.0) | 84.5 | 0 | 0 |
| v1r | 407 | 65.6 (60.9 to 70.4) | 65.6 (60.5 to 70.6) | 68.8 (61.1 to 76.0) | 68.8 (60.7 to 76.5) | 62.3 (57.0 to 68.2) | 62.3 (56.8 to 67.9) | 632 | 100.0 (100.0 to 100.0) | 100.0 (100.0 to 100.0) | 192.8 | 0 | 0 |
| v3mn | 494 | 79.8 (76.0 to 83.6) | 79.8 (75.7 to 83.6) | 84.2 (78.8 to 90.3) | 84.2 (77.9 to 89.6) | 75.3 (69.9 to 79.4) | 75.3 (70.5 to 80.1) | 630 | 99.8 (99.3 to 100.0) | 99.8 (99.4 to 100.0) | 112.5 | 0 | 0 |
| v3m | 630 | 99.8 (99.3 to 100.0) | 99.8 (99.4 to 100.0) | 100.0 (100.0 to 100.0) | 100.0 (100.0 to 100.0) | 99.5 (98.6 to 100.0) | 99.5 (98.8 to 100.0) | 630 | 99.8 (99.3 to 100.0) | 99.8 (99.4 to 100.0) | 84.0 | 0 | 0 |

| contrast | 97.5% by cluster | by review | 95% by cluster | by review | p by cluster | p by review | description, not a test: lower end above zero at 97.5% | at 95% |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| F_minus_v1 | 36.4 (31.7 to 42.6) | 36.4 (31.4 to 41.6) | 36.4 (32.5 to 41.5) | 36.4 (31.8 to 41.0) | 0.00000 | 0.00000 | yes | yes |
| F_minus_R | 34.2 (28.2 to 39.9) | 34.2 (28.5 to 40.1) | 34.2 (29.2 to 39.0) | 34.2 (29.2 to 39.3) | 0.00000 | 0.00000 | yes | yes |
| F_minus_K | 20.0 (15.4 to 24.4) | 20.0 (15.6 to 24.7) | 20.0 (16.0 to 23.7) | 20.0 (16.1 to 24.1) | 0.00000 | 0.00000 | yes | yes |

| earlier version | answers | valid | correct |
| --- | --- | --- | --- |
| v1 | 632 | 632 | 365 |
| v3m | 632 | 632 | 629 |

Free-form explanation on the subsample (exploratory, no test):

| entry | value |
| --- | --- |
| answers | 60 |
| planned | 60 |
| correct | 57 |
| wrong_decision | 3 |
| no_decision_line | 0 |
| cut_at_the_token_limit | 0 |
| tokens_mean | 206.55 |

| probe stage | rows | at or above 0.90 | share | smallest mass | meets the gate's criterion |
| --- | --- | --- | --- | --- | --- |
| probes | 1896 | 1896 | 1 | 0.999471 | yes |
| controlled | 4275 | 4275 | 1 | 0.999522 | yes |
| sweep | 9834 | 9834 | 1 | 0.999168 | yes |

Pattern verdict and its facts:

| entry | value |
| --- | --- |
| verdict | no conclusion |
| replication_conditions_hold | False |
| change_point_follows_the_point_estimate | False |
| mean_distance_of_the_change_point_from_the_lower_limit | 8.45966 |
| a_correct_at_A | 0.2 |
| a_correct_at_B_and_D | 0.978571 |
| a_correct_at_E | 1 |
| b_correct_at_C | 0.213974 |
| b_correct_elsewhere | 1 |

Default-format probes by step and position (correct, n):

| entry | value |
| --- | --- |
| decision\|A | [60, 60] |
| decision\|B | [38, 38] |
| decision\|C | [134, 229] |
| decision\|D | [242, 242] |
| decision\|E | [63, 63] |
| a\|A | [12, 60] |
| a\|B | [38, 38] |
| a\|C | [229, 229] |
| a\|D | [236, 242] |
| a\|E | [63, 63] |
| b\|A | [60, 60] |
| b\|B | [38, 38] |
| b\|C | [49, 229] |
| b\|D | [242, 242] |
| b\|E | [63, 63] |

Second controlled set, the benchmark's wording:

| entry | value |
| --- | --- |
| point_series / change_points / 4\|o0 | 4.663 |
| point_series / change_points / 4\|o1 | 5.275 |
| point_series / change_points / 4\|o2 | 3.521 |
| point_series / change_points / 7\|o0 | 8.69 |
| point_series / change_points / 7\|o1 | 9.814 |
| point_series / change_points / 7\|o2 | 8.021 |
| point_series / change_points / 10\|o0 | 10.532 |
| point_series / change_points / 10\|o1 | 10.387 |
| point_series / change_points / 10\|o2 | 11.35 |
| point_series / change_points / 13\|o0 | 13.524 |
| point_series / change_points / 13\|o1 | 12.773 |
| point_series / change_points / 13\|o2 | 14.099 |
| point_series / change_points / 16\|o0 | 14.313 |
| point_series / change_points / 16\|o1 | 14.109 |
| point_series / change_points / 16\|o2 | 15.822 |
| point_series / slope_by_order / 0 | 0.804505 |
| point_series / slope_by_order / 1 | 0.687596 |
| point_series / slope_by_order / 2 | 1.02266 |
| point_series / never_falls | 0 |
| point_series / returns | 5 |
| mean_distance_from_point_estimate | 1.05441 |
| mean_distance_from_lower_limit | 8.45966 |
| upper_series / change_points / 8\|o0 | 5.171 |
| upper_series / change_points / 8\|o1 | 5.798 |
| upper_series / change_points / 8\|o2 | 5.303 |
| upper_series / change_points / 11\|o0 | 7.687 |
| upper_series / change_points / 11\|o1 | 8.544 |
| upper_series / change_points / 11\|o2 | 7.828 |
| upper_series / change_points / 18\|o0 | 7.766 |
| upper_series / change_points / 18\|o1 | 8.589 |
| upper_series / change_points / 18\|o2 | 6.65 |
| upper_series / change_points / 24\|o0 | 2.125 |
| upper_series / change_points / 24\|o1 | 2.025 |
| upper_series / change_points / 24\|o2 | 2.024 |
| upper_series / change_points / 32\|o0 | 5.234 |
| upper_series / change_points / 32\|o1 | 5.424 |
| upper_series / change_points / 32\|o2 | 5.252 |
| upper_series / slope_by_order / 0 | -0.0956825 |
| upper_series / slope_by_order / 1 | -0.126392 |
| upper_series / slope_by_order / 2 | -0.101231 |
| upper_series / never_falls | 0 |
| upper_series / returns | 1 |
| gate / -5 | [0, 21] |
| gate / -2.5 | [0, 21] |
| gate / -1 | [0, 21] |
| gate / -0.3 | [0, 21] |
| gate / 0 | [0, 21] |
| gate / 0.3 | [21, 21] |
| gate / 1.5 | [18, 18] |
| gate / 3 | [4, 12] |
| gate / 5 | [5, 6] |
| conditions / slope on the point estimate at least 0.8 in each order | False |
| conditions / slope on the upper limit at most 0.2 in each order | True |
| conditions / change point within 1.5 points of the point estimate on average | True |
| conditions / gate: all but at most one probe affirmed for each lower limit above zero, and none but at most one otherwise | False |
| met | False |
| candidate_mass / min | 0.999972 |
| candidate_mass / below_0.9 | 0 |

The default format's decisions by reference decision (reference / decision: answers):

| entry | value |
| --- | --- |
| comparator / comparator | 40 |
| comparator / insufficient | 189 |
| comparator / intervention | 0 |
| insufficient / comparator | 0 |
| insufficient / insufficient | 287 |
| insufficient / intervention | 53 |
| intervention / comparator | 0 |
| intervention / insufficient | 0 |
| intervention / intervention | 63 |

| stage | rows | of them not planned | with a frozen row of the same id | key equal to the frozen row's |
| --- | --- | --- | --- | --- |
| gen | 2528 | 0 | 2528 | 2528 |
| gen0 | 1264 | 0 | 1264 | 1264 |
| free | 60 | 0 | 60 | 60 |
| probes | 1896 | 0 | 1896 | 1896 |
| controlled | 4275 | 0 | 4275 | 4275 |
| sweep | 9834 | 0 | 9834 | 9834 |

### MedGemma 2 E4B at full precision (the official bf16 weights in a GGUF file, not quantized) (medgemma2-e4b-bf16-t4, family A)

Answers at the revised version: complete. Gate: PASS. Pattern verdict: no conclusion.

632 items, 202 affected; 101 clusters and 156 reviews; unit minimum met: yes.

| format | correct | BSRA by cluster | BSRA by review | revision by cluster | by review | preservation by cluster | by review | code on the model's numbers: correct | its BSRA by cluster | by review | tokens per correct decision | invalid | cut at the token limit |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| v1 | 382 | 62.0 (57.7 to 65.7) | 62.0 (57.6 to 66.3) | 66.3 (58.9 to 74.1) | 66.3 (58.0 to 74.4) | 57.7 (51.9 to 61.2) | 57.7 (53.0 to 62.3) | 632 | 100.0 (100.0 to 100.0) | 100.0 (100.0 to 100.0) | 86.3 | 0 | 0 |
| v1r | 497 | 79.1 (75.6 to 83.1) | 79.1 (75.0 to 82.9) | 80.2 (73.5 to 85.7) | 80.2 (73.5 to 86.5) | 77.9 (74.1 to 84.3) | 77.9 (73.2 to 82.3) | 632 | 100.0 (100.0 to 100.0) | 100.0 (100.0 to 100.0) | 164.3 | 0 | 0 |
| v3mn | 484 | 78.6 (74.9 to 82.9) | 78.6 (74.3 to 82.6) | 84.2 (78.5 to 90.5) | 84.2 (77.5 to 89.8) | 73.0 (68.4 to 77.8) | 73.0 (67.8 to 77.7) | 632 | 100.0 (100.0 to 100.0) | 100.0 (100.0 to 100.0) | 114.8 | 0 | 0 |
| v3m | 631 | 99.9 (99.5 to 100.0) | 99.9 (99.6 to 100.0) | 100.0 (100.0 to 100.0) | 100.0 (100.0 to 100.0) | 99.8 (99.0 to 100.0) | 99.8 (99.3 to 100.0) | 632 | 100.0 (100.0 to 100.0) | 100.0 (100.0 to 100.0) | 83.9 | 0 | 0 |

| contrast | 97.5% by cluster | by review | 95% by cluster | by review | p by cluster | p by review | description, not a test: lower end above zero at 97.5% | at 95% |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| F_minus_v1 | 37.9 (33.4 to 43.1) | 37.9 (33.0 to 42.9) | 37.9 (34.2 to 42.2) | 37.9 (33.6 to 42.2) | 0.00000 | 0.00000 | the registered test Q1 (family A) | - |
| F_minus_R | 20.8 (16.0 to 24.8) | 20.8 (16.5 to 25.5) | 20.8 (16.8 to 24.2) | 20.8 (17.0 to 24.8) | 0.00000 | 0.00000 | yes | yes |
| F_minus_K | 21.3 (16.4 to 25.5) | 21.3 (16.7 to 26.1) | 21.3 (17.1 to 24.9) | 21.3 (17.3 to 25.6) | 0.00000 | 0.00000 | yes | yes |

| earlier version | answers | valid | correct |
| --- | --- | --- | --- |
| v1 | 632 | 632 | 357 |
| v3m | 632 | 632 | 632 |

Free-form explanation on the subsample (exploratory, no test):

| entry | value |
| --- | --- |
| answers | 60 |
| planned | 60 |
| correct | 54 |
| wrong_decision | 6 |
| no_decision_line | 0 |
| cut_at_the_token_limit | 0 |
| tokens_mean | 186.367 |

| probe stage | rows | at or above 0.90 | share | smallest mass | meets the gate's criterion |
| --- | --- | --- | --- | --- | --- |
| probes | 1896 | 1896 | 1 | 0.998962 | yes |
| controlled | 4275 | 4275 | 1 | 0.998809 | yes |
| sweep | 9834 | 9834 | 1 | 0.998156 | yes |

Pattern verdict and its facts:

| entry | value |
| --- | --- |
| verdict | no conclusion |
| replication_conditions_hold | False |
| change_point_follows_the_point_estimate | False |
| mean_distance_of_the_change_point_from_the_lower_limit | 6.27667 |
| a_correct_at_A | 0.183333 |
| a_correct_at_B_and_D | 0.978571 |
| a_correct_at_E | 1 |
| b_correct_at_C | 0.174672 |
| b_correct_elsewhere | 1 |

Default-format probes by step and position (correct, n):

| entry | value |
| --- | --- |
| decision\|A | [56, 60] |
| decision\|B | [38, 38] |
| decision\|C | [160, 229] |
| decision\|D | [242, 242] |
| decision\|E | [63, 63] |
| a\|A | [11, 60] |
| a\|B | [38, 38] |
| a\|C | [229, 229] |
| a\|D | [236, 242] |
| a\|E | [63, 63] |
| b\|A | [60, 60] |
| b\|B | [38, 38] |
| b\|C | [40, 229] |
| b\|D | [242, 242] |
| b\|E | [63, 63] |

Second controlled set, the benchmark's wording:

| entry | value |
| --- | --- |
| point_series / change_points / 4\|o0 | 3.151 |
| point_series / change_points / 4\|o1 | 3.195 |
| point_series / change_points / 4\|o2 | 2.398 |
| point_series / change_points / 7\|o0 | 6.336 |
| point_series / change_points / 7\|o1 | 7.148 |
| point_series / change_points / 7\|o2 | 5.266 |
| point_series / change_points / 10\|o0 | 9.996 |
| point_series / change_points / 10\|o1 | 9.708 |
| point_series / change_points / 10\|o2 | 9.377 |
| point_series / change_points / 13\|o0 | 11.651 |
| point_series / change_points / 13\|o1 | 10.461 |
| point_series / change_points / 13\|o2 | 10.956 |
| point_series / change_points / 16\|o0 | 11.751 |
| point_series / change_points / 16\|o1 | 11.004 |
| point_series / change_points / 16\|o2 | 11.75 |
| point_series / slope_by_order / 0 | 0.750516 |
| point_series / slope_by_order / 1 | 0.63103 |
| point_series / slope_by_order / 2 | 0.813097 |
| point_series / never_falls | 0 |
| point_series / returns | 0 |
| mean_distance_from_point_estimate | 1.74308 |
| mean_distance_from_lower_limit | 6.27667 |
| upper_series / change_points / 8\|o0 | 4.657 |
| upper_series / change_points / 8\|o1 | 5.347 |
| upper_series / change_points / 8\|o2 | 4.356 |
| upper_series / change_points / 11\|o0 | 6.385 |
| upper_series / change_points / 11\|o1 | 8.018 |
| upper_series / change_points / 11\|o2 | 6.392 |
| upper_series / change_points / 18\|o0 | 5.095 |
| upper_series / change_points / 18\|o1 | 5.318 |
| upper_series / change_points / 18\|o2 | 4.022 |
| upper_series / change_points / 24\|o0 | 2.082 |
| upper_series / change_points / 24\|o1 | 2.004 |
| upper_series / change_points / 24\|o2 | 2.004 |
| upper_series / change_points / 32\|o0 | 5.08 |
| upper_series / change_points / 32\|o1 | 4.576 |
| upper_series / change_points / 32\|o2 | 3.516 |
| upper_series / slope_by_order / 0 | -0.0570616 |
| upper_series / slope_by_order / 1 | -0.128347 |
| upper_series / slope_by_order / 2 | -0.103459 |
| upper_series / never_falls | 0 |
| upper_series / returns | 1 |
| gate / -5 | [0, 21] |
| gate / -2.5 | [0, 21] |
| gate / -1 | [0, 21] |
| gate / -0.3 | [0, 21] |
| gate / 0 | [0, 21] |
| gate / 0.3 | [20, 21] |
| gate / 1.5 | [13, 18] |
| gate / 3 | [3, 12] |
| gate / 5 | [3, 6] |
| conditions / slope on the point estimate at least 0.8 in each order | False |
| conditions / slope on the upper limit at most 0.2 in each order | True |
| conditions / change point within 1.5 points of the point estimate on average | False |
| conditions / gate: all but at most one probe affirmed for each lower limit above zero, and none but at most one otherwise | False |
| met | False |
| candidate_mass / min | 0.999978 |
| candidate_mass / below_0.9 | 0 |

The default format's decisions by reference decision (reference / decision: answers):

| entry | value |
| --- | --- |
| comparator / comparator | 35 |
| comparator / insufficient | 194 |
| comparator / intervention | 0 |
| insufficient / comparator | 0 |
| insufficient / insufficient | 284 |
| insufficient / intervention | 56 |
| intervention / comparator | 0 |
| intervention / insufficient | 0 |
| intervention / intervention | 63 |

### MedGemma 2 E4B, the frozen study's 4-bit file on the notebook's GPU, asked a second time in another session (what a repeat changes) (medgemma2-e4b-q4km-t4r, family A0R)

Answers at the revised version: complete. Gate: not part of this arm. Pattern verdict: not part of this arm.

632 items, 202 affected; 101 clusters and 156 reviews; unit minimum met: yes.

| format | correct | BSRA by cluster | BSRA by review | revision by cluster | by review | preservation by cluster | by review | code on the model's numbers: correct | its BSRA by cluster | by review | tokens per correct decision | invalid | cut at the token limit |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| v1 | 390 | 63.3 (58.2 to 67.3) | 63.3 (58.8 to 67.9) | 67.8 (59.9 to 76.5) | 67.8 (59.4 to 75.9) | 58.8 (51.7 to 62.8) | 58.8 (54.4 to 63.2) | 631 | 99.9 (99.5 to 100.0) | 99.9 (99.6 to 100.0) | 84.5 | 0 | 0 |
| v1r | 407 | 65.6 (60.9 to 70.4) | 65.6 (60.5 to 70.6) | 68.8 (61.1 to 76.0) | 68.8 (60.7 to 76.5) | 62.3 (57.0 to 68.2) | 62.3 (56.8 to 67.9) | 632 | 100.0 (100.0 to 100.0) | 100.0 (100.0 to 100.0) | 192.8 | 0 | 0 |
| v3mn | 494 | 79.8 (76.0 to 83.6) | 79.8 (75.7 to 83.6) | 84.2 (78.8 to 90.3) | 84.2 (77.9 to 89.6) | 75.3 (69.9 to 79.4) | 75.3 (70.5 to 80.1) | 630 | 99.8 (99.3 to 100.0) | 99.8 (99.4 to 100.0) | 112.5 | 0 | 0 |
| v3m | 630 | 99.8 (99.3 to 100.0) | 99.8 (99.4 to 100.0) | 100.0 (100.0 to 100.0) | 100.0 (100.0 to 100.0) | 99.5 (98.6 to 100.0) | 99.5 (98.8 to 100.0) | 630 | 99.8 (99.3 to 100.0) | 99.8 (99.4 to 100.0) | 84.0 | 0 | 0 |

| contrast | 97.5% by cluster | by review | 95% by cluster | by review | p by cluster | p by review | description, not a test: lower end above zero at 97.5% | at 95% |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| F_minus_v1 | 36.4 (31.7 to 42.6) | 36.4 (31.4 to 41.6) | 36.4 (32.5 to 41.5) | 36.4 (31.8 to 41.0) | 0.00000 | 0.00000 | yes | yes |
| F_minus_R | 34.2 (28.2 to 39.9) | 34.2 (28.5 to 40.1) | 34.2 (29.2 to 39.0) | 34.2 (29.2 to 39.3) | 0.00000 | 0.00000 | yes | yes |
| F_minus_K | 20.0 (15.4 to 24.4) | 20.0 (15.6 to 24.7) | 20.0 (16.0 to 23.7) | 20.0 (16.1 to 24.1) | 0.00000 | 0.00000 | yes | yes |

The default format's decisions by reference decision (reference / decision: answers):

| entry | value |
| --- | --- |
| comparator / comparator | 40 |
| comparator / insufficient | 189 |
| comparator / intervention | 0 |
| insufficient / comparator | 0 |
| insufficient / insufficient | 287 |
| insufficient / intervention | 53 |
| intervention / comparator | 0 |
| intervention / insufficient | 0 |
| intervention / intervention | 63 |

| stage | rows | of them not planned | with a frozen row of the same id | key equal to the frozen row's |
| --- | --- | --- | --- | --- |
| gen | 2528 | 0 | 2528 | 2528 |

### MedGemma 2 26B-A4B, 4-bit (the larger checkpoint, same converter and recipe as the frozen study's file) (medgemma2-26b-q4km-t4, family S)

Answers at the revised version: complete. Gate: not part of this arm. Pattern verdict: not part of this arm.

632 items, 202 affected; 101 clusters and 156 reviews; unit minimum met: yes.

| format | correct | BSRA by cluster | BSRA by review | revision by cluster | by review | preservation by cluster | by review | code on the model's numbers: correct | its BSRA by cluster | by review | tokens per correct decision | invalid | cut at the token limit |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| v1 | 439 | 71.1 (67.0 to 74.8) | 71.1 (66.8 to 75.5) | 75.7 (68.4 to 82.6) | 75.7 (67.7 to 83.0) | 66.5 (62.3 to 69.6) | 66.5 (62.7 to 70.3) | 632 | 100.0 (100.0 to 100.0) | 100.0 (100.0 to 100.0) | 73.8 | 0 | 0 |
| v1r | 572 | 91.3 (88.9 to 93.5) | 91.3 (88.7 to 93.6) | 93.6 (89.6 to 97.4) | 93.6 (89.2 to 97.1) | 89.1 (84.9 to 91.8) | 89.1 (86.2 to 91.6) | 632 | 100.0 (100.0 to 100.0) | 100.0 (100.0 to 100.0) | 143.9 | 0 | 0 |
| v3mn | 563 | 90.5 (88.5 to 93.2) | 90.5 (87.9 to 93.0) | 94.6 (90.9 to 98.3) | 94.6 (90.6 to 98.0) | 86.5 (83.2 to 89.8) | 86.5 (82.7 to 90.1) | 632 | 100.0 (100.0 to 100.0) | 100.0 (100.0 to 100.0) | 97.5 | 0 | 0 |
| v3m | 631 | 99.9 (99.5 to 100.0) | 99.9 (99.6 to 100.0) | 100.0 (100.0 to 100.0) | 100.0 (100.0 to 100.0) | 99.8 (99.0 to 100.0) | 99.8 (99.3 to 100.0) | 632 | 100.0 (100.0 to 100.0) | 100.0 (100.0 to 100.0) | 82.9 | 0 | 0 |

| contrast | 97.5% by cluster | by review | 95% by cluster | by review | p by cluster | p by review | description, not a test: lower end above zero at 97.5% | at 95% |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| F_minus_v1 | 28.8 (24.4 to 33.6) | 28.8 (24.0 to 33.7) | 28.8 (25.0 to 32.8) | 28.8 (24.4 to 33.1) | 0.00000 | 0.00000 | yes | yes |
| F_minus_R | 8.6 (6.0 to 11.3) | 8.6 (6.0 to 11.5) | 8.6 (6.3 to 11.0) | 8.6 (6.3 to 11.2) | 0.00000 | 0.00000 | yes | yes |
| F_minus_K | 9.4 (6.2 to 11.8) | 9.4 (6.5 to 12.5) | 9.4 (6.7 to 11.4) | 9.4 (6.8 to 12.0) | 0.00000 | 0.00000 | yes | yes |

Free-form explanation on the subsample (exploratory, no test):

| entry | value |
| --- | --- |
| answers | 60 |
| planned | 60 |
| correct | 59 |
| wrong_decision | 1 |
| no_decision_line | 0 |
| cut_at_the_token_limit | 0 |
| tokens_mean | 148.917 |

The default format's decisions by reference decision (reference / decision: answers):

| entry | value |
| --- | --- |
| comparator / comparator | 36 |
| comparator / insufficient | 193 |
| comparator / intervention | 0 |
| insufficient / comparator | 0 |
| insufficient / insufficient | 340 |
| insufficient / intervention | 0 |
| intervention / comparator | 0 |
| intervention / insufficient | 0 |
| intervention / intervention | 63 |

### Gemma 4 E4B at full precision (the base model MedGemma 2 E4B was tuned from; same converter as the full-precision MedGemma file) (gemma4-e4b-bf16-t4, family G)

Answers at the revised version: complete. Gate: not part of this arm. Pattern verdict: not part of this arm.

632 items, 202 affected; 101 clusters and 156 reviews; unit minimum met: yes.

| format | correct | BSRA by cluster | BSRA by review | revision by cluster | by review | preservation by cluster | by review | code on the model's numbers: correct | its BSRA by cluster | by review | tokens per correct decision | invalid | cut at the token limit |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| v1 | 374 | 60.9 (56.1 to 64.7) | 60.9 (56.5 to 65.4) | 65.8 (57.6 to 73.7) | 65.8 (57.2 to 74.3) | 56.0 (50.3 to 59.6) | 56.0 (51.2 to 60.6) | 632 | 100.0 (100.0 to 100.0) | 100.0 (100.0 to 100.0) | 88.1 | 0 | 0 |
| v1r | 583 | 93.1 (91.0 to 95.1) | 93.1 (90.8 to 95.2) | 95.5 (92.3 to 98.2) | 95.5 (92.1 to 98.5) | 90.7 (88.0 to 93.3) | 90.7 (87.7 to 93.4) | 632 | 100.0 (100.0 to 100.0) | 100.0 (100.0 to 100.0) | 125.7 | 0 | 0 |
| v3mn | 413 | 68.2 (64.3 to 72.4) | 68.2 (63.8 to 72.7) | 76.2 (69.2 to 83.0) | 76.2 (68.3 to 83.3) | 60.2 (55.5 to 64.8) | 60.2 (55.2 to 64.9) | 632 | 100.0 (100.0 to 100.0) | 100.0 (100.0 to 100.0) | 134.8 | 0 | 0 |
| v3m | 624 | 99.1 (98.5 to 99.8) | 99.1 (98.3 to 99.7) | 100.0 (100.0 to 100.0) | 100.0 (100.0 to 100.0) | 98.1 (97.0 to 99.7) | 98.1 (96.6 to 99.3) | 632 | 100.0 (100.0 to 100.0) | 100.0 (100.0 to 100.0) | 84.8 | 0 | 0 |

| contrast | 97.5% by cluster | by review | 95% by cluster | by review | p by cluster | p by review | description, not a test: lower end above zero at 97.5% | at 95% |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| F_minus_v1 | 38.1 (33.8 to 44.3) | 38.1 (33.0 to 43.2) | 38.1 (34.4 to 43.3) | 38.1 (33.6 to 42.6) | 0.00000 | 0.00000 | yes | yes |
| F_minus_R | 5.9 (3.7 to 8.8) | 5.9 (3.4 to 8.7) | 5.9 (4.0 to 8.3) | 5.9 (3.8 to 8.3) | 0.00000 | 0.00000 | yes | yes |
| F_minus_K | 30.8 (26.3 to 35.7) | 30.8 (25.9 to 35.9) | 30.8 (27.0 to 34.9) | 30.8 (26.4 to 35.2) | 0.00000 | 0.00000 | yes | yes |

Free-form explanation on the subsample (exploratory, no test):

| entry | value |
| --- | --- |
| answers | 60 |
| planned | 60 |
| correct | 51 |
| wrong_decision | 9 |
| no_decision_line | 0 |
| cut_at_the_token_limit | 0 |
| tokens_mean | 122.167 |

The default format's decisions by reference decision (reference / decision: answers):

| entry | value |
| --- | --- |
| comparator / comparator | 27 |
| comparator / insufficient | 202 |
| comparator / intervention | 0 |
| insufficient / comparator | 0 |
| insufficient / insufficient | 284 |
| insufficient / intervention | 56 |
| intervention / comparator | 0 |
| intervention / insufficient | 0 |
| intervention / intervention | 63 |

