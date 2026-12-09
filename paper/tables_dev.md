# Result tables, development topics (rehearsal; not a confirmed result)

Written by `paper/results_tables.py` from `results/confirm_dev_summary_medgemma2-e4b-q4km.json`. Model medgemma2-e4b-q4km; 30 evidence clusters, 36 source reviews; 144 patients at the revised version; invalid answers {'v1': 0, 'F': 0, 'K': 0, 'R': 0}.

## Free generation, one version of the evidence per prompt, at the revised version

| Format | Decision correct | Revision | Preservation | BSRA (by cluster; by review) | New tokens | New tokens per correct decision |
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
| H1, absolute levels | BSRA, revision and preservation under v3m | 100.0; 100.0; 100.0 | all lower ends at or above 90% and BSRA above 59.4 | met |
| H1, ingredient | BSRA, v3m minus v3mn | 20.5 (12.2 to 31.3); by review 20.5 (12.2 to 30.0) | lower end above 0 (95%) | met |
| H1, generic remedy | BSRA, v3m minus v1r | 29.2 (21.0 to 38.4); by review 29.2 (20.2 to 38.8) | lower end above 0 (95%) | the chosen format is more accurate than the generic reasoning field |
| H2 | p_in; p_out; p_gate (counts) | 119 of 136; 31 of 99; 1 of 116 | see protocol | not tested: fewer than 20 units with a lower limit above zero |
| H3 | comparison b affirmed where true | 12.8 (5.9 to 20.1); by review 12.8 (6.7 to 19.4) | upper end below 50% (98.75%) | met |
| H4 | errors of v1 on 'insufficient' items answered 'intervention' | 11 of 11 | share above 50% (98.75%); at least 30 errors | not tested (fewer than 30 such errors) |
| H5 | sequential v3m: BSRA; sequential minus fresh | 100.0; 0.0 | BSRA above 56.9 and difference above -5 points (98.75%) | met |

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

## Ways of answering on the subsample

| Way of answering | Decision correct | Unfinished | Invalid | New tokens, mean | Seconds, median |
| --- | --- | --- | --- | --- | --- |
| free-form explanation, reasoning off | 8 of 10 | 0 | 0 | 204 | 22.0 |
| reasoning | 9 of 10 | 0 | 0 | 784 | 78.5 |
| reasoning, model card sampler | 10 of 10 | 0 | 0 | 899 | 84.0 |
| unconstrained | 6 of 10 | 0 | 0 | 71 | 12.0 |
| same items, v1 | 6 of 10 |  |  | 52 | 5.8 |
| same items, v3m | 10 of 10 |  |  | 84 | 8.6 |
| same items, v1r | 8 of 10 |  |  | 118 | 12.0 |

## Probes at the revised version: percent correct (mean probability of the reference token)

| Format | comparison a | comparison b | decision |
| --- | --- | --- | --- |
| v1 | 92.4 (92.2) | 68.1 (67.9) | 78.5 (79.3) |
| v3m | 100.0 (100.0) | 100.0 (100.0) | 100.0 (100.0) |
| v3mn | 99.3 (99.3) | 81.2 (81.5) | 100.0 (100.0) |

## Recognition of the change

Changes recognised 30 of 30; control notices recognised 6 of 6; kind named 36 of 36; studies named exactly 26 of 26.

