# Result tables, held-out topics

Written by `paper/results_tables.py` from `results/confirm_heldout_summary_medgemma2-e4b-q4km.json`. Model medgemma2-e4b-q4km; 101 evidence clusters, 157 source reviews; 632 patients at the revised version; invalid answers {'v1': 0, 'F': 0, 'K': 0, 'R': 0}.

## Free generation, one version of the evidence per prompt, at the revised version

| Format | Decision correct | Revision (95%) | Preservation (95%) | BSRA (95%, by cluster; by review) | New tokens | New tokens per correct decision |
| --- | --- | --- | --- | --- | --- | --- |
| v1, default | 387 of 632 | 67.8 (59.9 to 76.5) | 58.1 (51.7 to 61.8) | 63.0 (58.0 to 67.1); by review 63.0 (58.4 to 67.5) | 52 | 85 |
| v1r, a free-text reasoning field in front | 402 of 632 | 68.3 (60.4 to 75.5) | 61.4 (56.2 to 67.4) | 64.9 (60.4 to 69.7); by review 64.9 (59.9 to 70.0) | 124 | 195 |
| v3mn, the two numbers side by side | 493 of 632 | 84.7 (79.2 to 91.4) | 74.9 (69.5 to 78.8) | 79.8 (76.2 to 83.8); by review 79.8 (75.5 to 83.7) | 88 | 113 |
| v3m, each condition written | 630 of 632 | 100.0 | 99.5 (98.6 to 100.0) | 99.8 (99.3 to 100.0); by review 99.8 (99.4 to 100.0) | 84 | 84 |

Answers that need no model, BSRA: never change 50.0; always comparator 33.3; always insufficient 56.3; always intervention 10.3.

## Hypotheses and pre-specified contrasts

|  | Quantity | Estimate (95% or 98.75% interval as the criterion states) | Criterion | Verdict |
| --- | --- | --- | --- | --- |
| H1 (primary) | BSRA, v3m minus v1 | 36.8 (32.6 to 41.6); by review 36.8 (32.2 to 41.4) | lower end above 0 (95%) | met |
| H1, sentence 1: more accurate than a generic reasoning field | BSRA, v3m minus v1r | 34.9 (29.8 to 39.4); by review 34.9 (29.7 to 39.9) | lower end above 0 (95%) | criterion met; licensed |
| H1, sentence 2: writing the condition is what helps | BSRA, v3m minus v3mn | 20.0 (15.9 to 23.6); by review 20.0 (16.0 to 24.3) | lower end above 0 (95%) | criterion met; licensed |
| H1, sentence 3: more than 90% of decisions follow the rule, among those that should change and among those that should not | BSRA; revision; preservation under v3m | 99.8 (99.3 to 100.0); 100.0; 99.5 (98.6 to 100.0) | all lower ends above 90% and BSRA above 56.3; revision: the rate is exactly 100%; exact bound 0.9^75 = 0.00037 by cluster, 0.9^104 = 1.7e-05 by review, needed at most 0.025; preservation: lower end of the interval 98.59 by cluster, 98.83 by review, needed above 90.00; bsra: lower end of the interval 99.30 by cluster, 99.42 by review, needed above 90.00; bsra above the best answer that needs no model: lower end of the interval 99.30 by cluster, 99.42 by review, needed above 56.33 | criterion met; licensed |
| H2 | p_in; p_out; p_in minus the share without the gate (each by cluster; by review) | 75.5 (68.8 to 81.8); by review 75.5 (68.9 to 81.6) / 30.4 (23.5 to 35.9); by review 30.4 (24.1 to 37.0) / 75.2 (68.4 to 81.4); by review 75.2 (68.6 to 81.7) | p_in above 50%, p_out below 50%, difference above 0 (98.75%); p_in above one half: lower end of the interval 68.82 by cluster, 68.86 by review, needed above 50.00; p_out below one half: upper end of the interval 35.93 by cluster, 36.95 by review, needed below 50.00; p_in above the same share without the gate: lower end of the interval of the difference 68.38 by cluster, 68.57 by review, needed above 0 | met (p_in above one half: yes; p_out below one half: yes; p_in above the same share without the gate: yes) |
| H3 | comparison b affirmed where true | 11.7 (8.7 to 15.8); by review 11.7 (8.4 to 15.2) | upper end below 50% (98.75%); upper end of the interval 15.81 by cluster, 15.17 by review, needed below 50.00 | met |
| H4 | errors of v1 on 'insufficient' items answered 'intervention' | 52 of 52 | share above 50% (98.75%); at least 30 errors; the rate is exactly 100%; exact bound 0.5^26 = 1.5e-08 by cluster, 0.5^36 = 1.5e-11 by review, needed at most 0.00625 | met |
| H5 | sequential v3m: BSRA; sequential minus fresh (BSRA), each by cluster; by review | 100.0; by review 100.0 / 0.2 (0.0 to 0.9); by review 0.2 (0.0 to 0.7) | (i) BSRA above 60.6: all correct; exact bound 0.606^75 = 5.1e-17 by cluster, 0.606^104 = 2.5e-23 by review, needed at most 0.00625; (ii) a loss of 5 points or more excluded: lower end of the interval of the difference 0.00 by cluster, 0.00 by review, needed above -5.00 (98.75%) | met ((i) met; (ii) met) |
| Replication | slope on P by order; slope on U by order; mean distance from P | 0.81, 0.71, 1.00; -0.09, -0.13, -0.10; 0.98 | at least 0.8; at most 0.2; at most 1.5; gate with one miss | not replicated |
| Second set, comparison b (reported) | affirmed where true; where false | 13 of 480; 0 of 945 |  |  |
| Second set, display without the point estimate (reported) | slope of the change point on U by order | 0.44, 0.28, 0.30 |  |  |
| Wording arm neutral | slope on P by order; slope on U by order; mean distance from P | 0.17, 0.17, 0.21; -0.03, -0.03, -0.04; 5.22 | at least 0.8; at most 0.2; at most 1.5; gate with one miss | does not hold |
| Wording arm v1b | slope on P by order; slope on U by order; mean distance from P | 0.81, 0.57, 0.75; -0.12, -0.13, -0.14; 1.78 | at least 0.8; at most 0.2; at most 1.5; gate with one miss | does not hold |
| Wording arm v1c | slope on P by order; slope on U by order; mean distance from P | 0.83, 0.65, 0.79; -0.08, -0.07, -0.07; 1.66 | at least 0.8; at most 0.2; at most 1.5; gate with one miss | does not hold |
| Wording arm v1s | slope on P by order; slope on U by order; mean distance from P | 0.63, 0.58, 0.35; -0.06, -0.14, -0.05; 4.04 | at least 0.8; at most 0.2; at most 1.5; gate with one miss | does not hold |

## Decision correct by where the requirement lies

L, P, U: lower limit, point estimate and upper limit of the interval; T: the patient's requirement.

| Position | The rule gives | n | v1 | v1r | v3mn | v3m |
| --- | --- | --- | --- | --- | --- | --- |
| T ≤ L | intervention | 63 | 63 | 63 | 63 | 63 |
| L < T ≤ P, L > 0 | insufficient | 60 | 14 | 53 | 58 | 59 |
| L < T ≤ P, L ≤ 0 | insufficient | 38 | 38 | 34 | 38 | 38 |
| P < T ≤ U | insufficient | 242 | 236 | 209 | 242 | 241 |
| T > U | comparator | 229 | 36 | 43 | 92 | 229 |

## What became of the model's own earlier decision

| Condition | Format | Should change: correct | kept the earlier decision | changed to another wrong one | Should stay: correct | changed without reason | kept an earlier error |
| --- | --- | --- | --- | --- | --- | --- | --- |
| fresh, two separate prompts | v1 | 137 of 202 | 59 | 6 | 250 of 430 | 18 | 162 |
| fresh, two separate prompts | v3m | 202 of 202 | 0 | 0 | 428 of 430 | 1 | 1 |
| sequential, earlier answer in context | v1 | 140 of 202 | 59 | 3 | 255 of 430 | 12 | 163 |
| sequential, earlier answer in context | v3m | 202 of 202 | 0 | 0 | 430 of 430 | 0 | 0 |

## First failing step of each wrong answer

| Format | Wrong answers | no valid answer | numbers | comparison a | comparison b | decision |
| --- | --- | --- | --- | --- | --- | --- |
| v1 | 245 | 0 | 2 | 51 | 191 | 1 |
| v3m | 2 | 0 | 2 | 0 | 0 | 0 |
| v3mn | 139 | 0 | 3 | 1 | 135 | 0 |
| v1r | 230 | 0 | 0 | 48 | 154 | 28 |

## Sequential condition against fresh (differences are sequential minus fresh, paired)

Intervals by evidence cluster (the row of hypotheses above gives both units for H5). For v3m the two BSRA columns are 98.75% intervals, the level of H5; every other interval in this table is 95%.

| Format | BSRA, sequential | BSRA | Revision | Preservation | Decisions correct, all items | Items that differ |
| --- | --- | --- | --- | --- | --- | --- |
| v3m (H5) | 100.0 | 0.2 (0.0 to 0.9) | 0.0 | 0.5 (0.0 to 1.4) | 0.3 (0.0 to 0.9) | 2 |
| v1 (reported) | 64.3 (59.9 to 67.9) | 1.3 (-1.6 to 4.5) | 1.5 (-3.5 to 5.9) | 1.2 (-1.0 to 4.6) | 1.3 (-1.2 to 4.3) | 44 |

## Ways of answering on the subsample

| Way of answering | Decision correct | Unfinished | Invalid | New tokens, mean | Seconds to write the answer, median | New tokens per correct decision |
| --- | --- | --- | --- | --- | --- | --- |
| free-form explanation, reasoning off | 56 of 60 | 0 | 0 | 201 | 19.6 | 216 |
| reasoning | 51 of 60 | 7 | 7 | 1013 | 82.9 | 1191 |
| reasoning, model card sampler | 60 of 60 | 0 | 0 | 828 | 70.6 | 828 |
| unconstrained | 40 of 60 | 1 | 1 | 76 | 5.6 | 115 |
| same items, v1 | 41 of 60 |  |  | 52 | 4.2 | 76 |
| same items, v3m | 60 of 60 |  |  | 83 | 6.6 | 83 |
| same items, v1r | 48 of 60 |  |  | 123 | 10.3 | 153 |

## Probes at the revised version: percent correct (mean probability of the reference token)

| Format | comparison a | comparison b | decision |
| --- | --- | --- | --- |
| v1 | 91.8 (91.7) | 71.2 (71.1) | 85.1 (85.1) |
| v3m | 100.0 (100.0) | 100.0 (100.0) | 100.0 (100.0) |
| v3mn | 99.8 (99.7) | 79.4 (79.3) | 99.8 (99.9) |

## Recognition of the change

Changes recognised 128 of 128; control notices recognised 28 of 30; kind named 156 of 158; studies named exactly 112 of 112.

## This model: the verdict of protocol section 2 on its own default-format probes

no conclusion.

## Other model: medgemma2-e4b-udq4kxl (probes only)

| Quantity | Value |
| --- | --- |
| verdict of protocol section 2 | no conclusion |
| planned probes present | yes |
| check on development material | PASS: 1001 of 1001 probes have at least 0.90 on the candidate tokens, at least 99% |
| a correct at A | 0.117 |
| a correct at B and D | 0.971 |
| a correct at E | 1.000 |
| b correct at C | 0.153 |
| b correct elsewhere | 1.000 |
| mean distance of the change point from the lower limit | 7.630 |
| controlled intervals: slope on P; slope on U; distance from P; the four conditions | 0.91, 0.75, 1.05; -0.08, -0.13, -0.12; 0.86; do not all hold |
| comparison b affirmed where true; where false | 11 of 480; 0 of 945 |
| probes, format v1: percent correct for a, b, decision | 90.3; 69.3; 90.5 |

## Other model: gemma4-e4b-udq4kxl (probes only)

| Quantity | Value |
| --- | --- |
| verdict of protocol section 2 | no conclusion |
| planned probes present | yes |
| check on development material | PASS: 1001 of 1001 probes have at least 0.90 on the candidate tokens, at least 99% |
| a correct at A | 0.083 |
| a correct at B and D | 0.961 |
| a correct at E | 1.000 |
| b correct at C | 0.048 |
| b correct elsewhere | 0.995 |
| mean distance of the change point from the lower limit | 8.310 |
| controlled intervals: slope on P; slope on U; distance from P; the four conditions | 0.57, 0.48, 0.58; -0.04, -0.06, 0.03; 1.95; do not all hold |
| comparison b affirmed where true; where false | 0 of 480; 0 of 945 |
| probes, format v1: percent correct for a, b, decision | 89.6; 65.2; 92.2 |

