## 7. Confirmatory results

_Trial of the generator on the development rehearsal. These are not confirmatory results._

### 7.1 The run

144 patients in 30 evidence clusters and 36 source reviews; the confirmatory stages were complete. Stages started between 2026-12-09 09:33:44 and 2026-12-09 20:48:43 under 2 DIFFERENT plans (`eb73af1bc82ec196…`, `c7df462146d9a3f9…`). Invalid answers at the revised version: default format (v1) 0, written-condition format (v3m) 0, same numbers side by side (v3mn) 0, reasoning field first (v1r) 0 (an invalid answer counts as wrong).

### 7.2 The primary hypothesis and the sentences it licenses

| Format | Decisions correct | Revision (95%) | Preservation (95%) | BSRA (95%, by cluster; by review) | New tokens per correct decision |
| --- | --- | --- | --- | --- | --- |
| v1, default | 87 of 144 | 65.1 (48.7 to 81.0) | 58.4 (52.0 to 64.2) | 61.8 (52.8 to 70.0); by review 61.8 (52.6 to 71.0) | 86 |
| v1r, reasoning field first | 104 of 144 | 67.4 (52.3 to 82.2) | 74.3 (66.3 to 80.6) | 70.8 (61.6 to 79.0); by review 70.8 (61.2 to 79.8) | 171 |
| v3mn, numbers side by side | 116 of 144 | 76.7 (58.5 to 91.1) | 82.2 (74.7 to 87.9) | 79.5 (68.7 to 87.8); by review 79.5 (70.0 to 87.8) | 109 |
| v3m, each condition written | 144 of 144 | 100.0 | 100.0 | 100.0; by review 100.0 | 84 |

The best answer that needs no model, on the same items, is "always insufficient" with a BSRA of 59.4.

**H1.** BSRA under v3m minus BSRA under the default format: 38.2 (30.0 to 47.2); by review 38.2 (29.0 to 47.4) (95%). Criterion met on development topics.

The three further sentences, in their fixed order (each licensed only if every one before it was):

- “format v3m is more accurate than a generic reasoning field”: licensed.
- “writing the condition is what helps”: licensed.
- “under format v3m more than 90% of the decisions follow the stated rule, among those that should change and among those that should not”: criterion not met.

The differences behind them (95%): v3m minus v1r 29.2 (21.0 to 38.4); by review 29.2 (20.2 to 38.8); v3m minus v3mn 20.5 (12.2 to 31.3); by review 20.5 (12.2 to 30.0).  How each level of the third sentence was decided: revision: fewer than 36 units hold such an item under one of the two units of inference: not decided; preservation: fewer than 36 units hold such an item under one of the two units of inference: not decided; bsra: both components at exactly 100%: decided by them; bsra above the best answer that needs no model: BSRA is exactly 100%; exact bound 0.594^20 = 3e-05 by cluster, 0.594^23 = 6.4e-06 by review, needed at most 0.025.

### 7.3 Where the default format goes wrong, against the forecast

| Position of the requirement | n | v1 correct | v3m correct |
| --- | --- | --- | --- |
| E: at or below the lower limit | 12 | 12 (100.0%; forecast 95 to 100%) | 12 (100.0%; forecast 95 to 100%) |
| A: between the lower limit and the point estimate, lower limit above zero | 14 | 3 (21.4%; forecast 0 to 25%) | 14 (100.0%; forecast 90 to 100%) |
| B: the same, lower limit not above zero | 9 | 9 (100.0%; forecast 95 to 100%) | 9 (100.0%; forecast 95 to 100%) |
| D: between the point estimate and the upper limit | 62 | 62 (100.0%; forecast 95 to 100%) | 62 (100.0%; forecast 95 to 100%) |
| C: above the upper limit | 47 | 1 (2.1%; forecast 0 to 25%) | 47 (100.0%; forecast 90 to 100%) |

The BSRA of the default format is 61.8, inside the range of 55.5 to 68.8 that the forecast table gives for the development sample (protocol section 8). Every position is inside its forecast range for both formats.

**H2** (comparison a, “lower limit ≥ requirement”, on real evidence). Not tested (fewer than 20 units in one of the three groups of requirements). Counts: the share of requirements at which comparison a is wrongly affirmed with the lower limit above zero and the requirement at or below the point estimate (p_in): 119 of 136; with the requirement above the point estimate (p_out): 31 of 99; as p_in but with the lower limit not above zero (p_gate): 1 of 116.

**H3** (comparison b, “upper limit < requirement”; 98.75% interval). Affirmed at 12.8% of the 235 requirements above the upper limit, where it is true (12.8 (5.9 to 20.1); by review 12.8 (6.7 to 19.4)); where it is false, at 0 of 555. Criterion met on development topics (upper end of the interval 20.08 by cluster, 19.37 by review, needed below 50.00).

**H4** (the direction of errors where both directions exist). Wrong valid default-format decisions on items whose reference is “insufficient”: 11, of which 11 “intervention” and 0 “comparator”. Not tested (fewer than 30 such errors).

First failing step of each wrong answer: v1: comparison b 46, comparison a 11; v3m: none; v3mn: comparison b 27, numbers 1; v1r: comparison b 25, decision 11, comparison a 4.

### 7.4 Revision with the history in context

**H5.** Under v3m, with the earlier evidence, the model's own earlier answer and the notice in context: BSRA 100.0; by review 100.0 (98.75%); sequential minus fresh 0.0; by review 0.0 (98.75%); beside it at 95%: revision 0.0, preservation 0.0, decisions correct over all items 0.0; 0 items differ. The answer built from the kind of update and the earlier decision alone scores 56.9. Criterion (i), BSRA above that answer: met (all correct; exact bound 0.569^20 = 1.3e-05 by cluster, 0.569^23 = 2.3e-06 by review, needed at most 0.00625). Criterion (ii), a loss of 5 points of BSRA excluded: not met (30 clusters and 36 reviews: fewer than the 99 units a margin of 5 points needs; not decided). Criterion not met on development topics.

For the default format (reported, no test; 95% intervals): BSRA 66.1 (58.2 to 73.5) in sequence; sequential minus fresh 4.3 (0.5 to 11.1) (revision 4.7 (0.0 to 15.4), preservation 4.0 (0.9 to 8.2)); 8 items differ.

### 7.5 The functional form on new numbers

The second controlled set is not part of a rehearsal.

### 7.6 Two other models (probes only)

The two other models are not part of a rehearsal.

### 7.7 Reported without a test

| On the reasoning subsample | Decisions correct | Unfinished | New tokens, mean |
| --- | --- | --- | --- |
| free-form explanation, reasoning off | 8 of 10 | 0 | 204 |
| reasoning | 9 of 10 | 0 | 784 |
| reasoning, model card sampler | 10 of 10 | 0 | 899 |
| unconstrained | 6 of 10 | 0 | 71 |
| same items, v1 | 6 of 10 |  | 52 |
| same items, v3m | 10 of 10 |  | 84 |
| same items, v1r | 8 of 10 |  | 118 |

Recognition of the change: notices that changed the evidence 30 of 30, control notices 6 of 6, kind 36 of 36; decisions a missed change would leave stale: 0.

Reported by the analysis and not tabulated here: results by kind of update and by position of the “insufficient” line, the steps of each format in free generation and in probes, the smallest probability the probes put on the candidate answers, and the further probes of the second controlled set. They are in `results/confirm_dev_report_medgemma2-e4b-q4km.txt` and `paper/tables_dev.md`.

