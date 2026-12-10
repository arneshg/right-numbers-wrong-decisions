# Result tables, development topics (rehearsal; not a confirmed result)

Written by `paper/results_tables.py` from `results/confirm_dev_summary_medgemma2-e4b-q4km.json`. Model medgemma2-e4b-q4km; 30 evidence clusters, 36 source reviews; 144 patients at the revised version; invalid answers {'v1': 0, 'F': 0, 'K': 0, 'R': 0}.

## Free generation, one version of the evidence per prompt, at the revised version

| Format | Decision correct | Revision (95%) | Preservation (95%) | BSRA (95%, by cluster; by review) | New tokens | New tokens per correct decision |
| --- | --- | --- | --- | --- | --- | --- |
| v1, default | 87 of 144 | 65.1 (48.7 to 81.0) | 58.4 (52.0 to 64.2) | 61.8 (52.8 to 70.0); by review 61.8 (52.6 to 71.0) | 52 | 86 |
| v1r, a free-text reasoning field in front | 104 of 144 | 67.4 (52.3 to 82.2) | 74.3 (66.3 to 80.6) | 70.8 (61.6 to 79.0); by review 70.8 (61.2 to 79.8) | 124 | 171 |
| v3mn, the two numbers side by side | 116 of 144 | 76.7 (58.5 to 91.1) | 82.2 (74.7 to 87.9) | 79.5 (68.7 to 87.8); by review 79.5 (70.0 to 87.8) | 88 | 109 |
| v3m, each condition written | 144 of 144 | 100.0 | 100.0 | 100.0; by review 100.0 | 84 | 84 |

Answers that need no model, BSRA: never change 50.0; always comparator 31.9; always insufficient 59.4; always intervention 8.6.

## Hypotheses and pre-specified contrasts

|  | Quantity | Estimate (95% or 98.75% interval as the criterion states) | Criterion | Verdict |
| --- | --- | --- | --- | --- |
| H1 (primary) | BSRA, v3m minus v1 | 38.2 (30.0 to 47.2); by review 38.2 (29.0 to 47.4) | lower end above 0 (95%) | met |
| H1, sentence 1: more accurate than a generic reasoning field | BSRA, v3m minus v1r | 29.2 (21.0 to 38.4); by review 29.2 (20.2 to 38.8) | lower end above 0 (95%) | criterion met; licensed |
| H1, sentence 2: writing the condition is what helps | BSRA, v3m minus v3mn | 20.5 (12.2 to 31.3); by review 20.5 (12.2 to 30.0) | lower end above 0 (95%) | criterion met; licensed |
| H1, sentence 3: more than 90% of decisions follow the rule, among those that should change and among those that should not | BSRA; revision; preservation under v3m | 100.0; 100.0; 100.0 | all lower ends above 90% and BSRA above 59.4; revision: fewer than 36 units hold such an item under one of the two units of inference: not decided; preservation: fewer than 36 units hold such an item under one of the two units of inference: not decided; bsra: both components at exactly 100%: decided by them; bsra above the best answer that needs no model: BSRA is exactly 100%; exact bound 0.594^20 = 3e-05 by cluster, 0.594^23 = 6.4e-06 by review, needed at most 0.025 | criterion not met; not licensed |
| H2 | p_in; p_out; p_gate (counts) | 119 of 136; 31 of 99; 1 of 116 | see protocol | not tested: fewer than 20 units in one of the three groups of requirements |
| H3 | comparison b affirmed where true | 12.8 (5.9 to 20.1); by review 12.8 (6.7 to 19.4) | upper end below 50% (98.75%); upper end of the interval 20.08 by cluster, 19.37 by review, needed below 50.00 | met |
| H4 | errors of v1 on 'insufficient' items answered 'intervention' | 11 of 11 | share above 50% (98.75%); at least 30 errors | not tested (fewer than 30 such errors) |
| H5 | sequential v3m: BSRA; sequential minus fresh (BSRA), each by cluster; by review | 100.0; by review 100.0 / 0.0; by review 0.0 | (i) BSRA above 56.9: all correct; exact bound 0.569^20 = 1.3e-05 by cluster, 0.569^23 = 2.3e-06 by review, needed at most 0.00625; (ii) a loss of 5 points or more excluded: 30 clusters and 36 reviews: fewer than the 99 units a margin of 5 points needs; not decided (98.75%) | not met ((i) met; (ii) not met) |
| Replication | second controlled set, benchmark's wording | no result in the summary |  |  |

## Decision correct by where the requirement lies

L, P, U: lower limit, point estimate and upper limit of the interval; T: the patient's requirement.

| Position | The rule gives | n | v1 | v1r | v3mn | v3m |
| --- | --- | --- | --- | --- | --- | --- |
| T ≤ L | intervention | 12 | 12 | 12 | 12 | 12 |
| L < T ≤ P, L > 0 | insufficient | 14 | 3 | 11 | 13 | 14 |
| L < T ≤ P, L ≤ 0 | insufficient | 9 | 9 | 7 | 9 | 9 |
| P < T ≤ U | insufficient | 62 | 62 | 57 | 62 | 62 |
| T > U | comparator | 47 | 1 | 17 | 20 | 47 |

## What became of the model's own earlier decision

| Condition | Format | Should change: correct | kept the earlier decision | changed to another wrong one | Should stay: correct | changed without reason | kept an earlier error |
| --- | --- | --- | --- | --- | --- | --- | --- |
| fresh, two separate prompts | v1 | 28 of 43 | 15 | 0 | 59 of 101 | 2 | 40 |
| fresh, two separate prompts | v3m | 43 of 43 | 0 | 0 | 101 of 101 | 0 | 0 |
| sequential, earlier answer in context | v1 | 30 of 43 | 13 | 0 | 63 of 101 | 0 | 38 |
| sequential, earlier answer in context | v3m | 43 of 43 | 0 | 0 | 101 of 101 | 0 | 0 |

## First failing step of each wrong answer

| Format | Wrong answers | no valid answer | numbers | comparison a | comparison b | decision |
| --- | --- | --- | --- | --- | --- | --- |
| v1 | 57 | 0 | 0 | 11 | 46 | 0 |
| v3m | 0 | 0 | 0 | 0 | 0 | 0 |
| v3mn | 28 | 0 | 1 | 0 | 27 | 0 |
| v1r | 40 | 0 | 0 | 4 | 25 | 11 |

## Sequential condition against fresh (differences are sequential minus fresh, paired)

Intervals by evidence cluster (the row of hypotheses above gives both units for H5). For v3m the two BSRA columns are 98.75% intervals, the level of H5; every other interval in this table is 95%.

| Format | BSRA, sequential | BSRA | Revision | Preservation | Decisions correct, all items | Items that differ |
| --- | --- | --- | --- | --- | --- | --- |
| v3m (H5) | 100.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0 |
| v1 (reported) | 66.1 (58.2 to 73.5) | 4.3 (0.5 to 11.1) | 4.7 (0.0 to 15.4) | 4.0 (0.9 to 8.2) | 4.2 (0.7 to 9.6) | 8 |

## Ways of answering on the subsample

| Way of answering | Decision correct | Unfinished | Invalid | New tokens, mean | Seconds to write the answer, median | New tokens per correct decision |
| --- | --- | --- | --- | --- | --- | --- |
| free-form explanation, reasoning off | 8 of 10 | 0 | 0 | 204 | 21.5 | 256 |
| reasoning | 9 of 10 | 0 | 0 | 784 | 73.1 | 872 |
| reasoning, model card sampler | 10 of 10 | 0 | 0 | 899 | 83.9 | 899 |
| unconstrained | 6 of 10 | 0 | 0 | 71 | 6.3 | 118 |
| same items, v1 | 6 of 10 |  |  | 52 | 5.3 | 87 |
| same items, v3m | 10 of 10 |  |  | 84 | 7.8 | 84 |
| same items, v1r | 8 of 10 |  |  | 118 | 11.1 | 148 |

## Probes at the revised version: percent correct (mean probability of the reference token)

| Format | comparison a | comparison b | decision |
| --- | --- | --- | --- |
| v1 | 92.4 (92.2) | 68.1 (67.9) | 78.5 (79.3) |
| v3m | 100.0 (100.0) | 100.0 (100.0) | 100.0 (100.0) |
| v3mn | 99.3 (99.3) | 81.2 (81.5) | 100.0 (100.0) |

## Recognition of the change

Changes recognised 30 of 30; control notices recognised 6 of 6; kind named 36 of 36; studies named exactly 26 of 26.

