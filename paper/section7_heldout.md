## 7. Confirmatory results

### 7.1 The run

632 patients in 101 evidence clusters and 156 source reviews (the split from which they were sampled has 101 and 157); the confirmatory stages were complete. Stages started between 2026-12-09 21:48:14 and 2026-12-10 13:35:18 under plan `473ab47de7cb92ea…`. Invalid answers at the revised version: default format (v1) 0, written-condition format (v3m) 0, same numbers side by side (v3mn) 0, reasoning field first (v1r) 0 (an invalid answer counts as wrong). The analysis confirmed before reading any output that every file and input the plan hashed was unchanged.

### 7.2 The primary hypothesis and the sentences it licenses

| Format | Decisions correct | Revision (95%) | Preservation (95%) | BSRA (95%, by cluster; by review) | New tokens per correct decision |
| --- | --- | --- | --- | --- | --- |
| v1, default | 387 of 632 | 67.8 (59.9 to 76.5) | 58.1 (51.7 to 61.8) | 63.0 (58.0 to 67.1); by review 63.0 (58.4 to 67.5) | 85 |
| v1r, reasoning field first | 402 of 632 | 68.3 (60.4 to 75.5) | 61.4 (56.2 to 67.4) | 64.9 (60.4 to 69.7); by review 64.9 (59.9 to 70.0) | 195 |
| v3mn, numbers side by side | 493 of 632 | 84.7 (79.2 to 91.4) | 74.9 (69.5 to 78.8) | 79.8 (76.2 to 83.8); by review 79.8 (75.5 to 83.7) | 113 |
| v3m, each condition written | 630 of 632 | 100.0 | 99.5 (98.6 to 100.0) | 99.8 (99.3 to 100.0); by review 99.8 (99.4 to 100.0) | 84 |

The best answer that needs no model, on the same items, is "always insufficient" with a BSRA of 56.3.

**H1.** BSRA under v3m minus BSRA under the default format: 36.8 (32.6 to 41.6); by review 36.8 (32.2 to 41.4) (95%). Confirmed.

The three further sentences, in their fixed order (each licensed only if every one before it was):

- “format v3m is more accurate than a generic reasoning field”: licensed.
- “writing the condition is what helps”: licensed.
- “under format v3m more than 90% of the decisions follow the stated rule, among those that should change and among those that should not”: licensed.

The differences behind them (95%): v3m minus v1r 34.9 (29.8 to 39.4); by review 34.9 (29.7 to 39.9); v3m minus v3mn 20.0 (15.9 to 23.6); by review 20.0 (16.0 to 24.3).  How each level of the third sentence was decided: revision: the rate is exactly 100%; exact bound 0.9^75 = 0.00037 by cluster, 0.9^104 = 1.7e-05 by review, needed at most 0.025; preservation: lower end of the interval 98.59 by cluster, 98.83 by review, needed above 90.00; bsra: lower end of the interval 99.30 by cluster, 99.42 by review, needed above 90.00; bsra above the best answer that needs no model: lower end of the interval 99.30 by cluster, 99.42 by review, needed above 56.33.

### 7.3 Where the default format goes wrong, against the forecast

| Position of the requirement | n | v1 correct | v3m correct |
| --- | --- | --- | --- |
| E: at or below the lower limit | 63 | 63 (100.0%; forecast 95 to 100%) | 63 (100.0%; forecast 95 to 100%) |
| A: between the lower limit and the point estimate, lower limit above zero | 60 | 14 (23.3%; forecast 0 to 25%) | 59 (98.3%; forecast 90 to 100%) |
| B: the same, lower limit not above zero | 38 | 38 (100.0%; forecast 95 to 100%) | 38 (100.0%; forecast 95 to 100%) |
| D: between the point estimate and the upper limit | 242 | 236 (97.5%; forecast 95 to 100%) | 241 (99.6%; forecast 95 to 100%) |
| C: above the upper limit | 229 | 36 (15.7%; forecast 0 to 25%) | 229 (100.0%; forecast 90 to 100%) |

The BSRA of the default format is 63.0, inside the range of 54 to 68 on which protocol section 8 decides (its table implies 53.8 to 67.5). For format v3m the same table implies a BSRA of at least 92.8; it is 99.8. Every position is inside its forecast range for both formats.

**H2** (comparison a, “lower limit ≥ requirement”, on real evidence; 98.75% intervals). The share of requirements at which comparison a is wrongly affirmed with the lower limit above zero and the requirement at or below the point estimate (p_in): 75.5 (68.8 to 81.8); by review 75.5 (68.9 to 81.6); with the requirement above the point estimate (p_out): 30.4 (23.5 to 35.9); by review 30.4 (24.1 to 37.0); as p_in but with the lower limit not above zero (p_gate): 0.2 (0.0 to 1.1); by review 0.2 (0.0 to 1.0). Conditions: p_in above one half: met; p_out below one half: met; p_in above the same share without the gate: met. How each was decided: p_in above one half: lower end of the interval 68.82 by cluster, 68.86 by review, needed above 50.00; p_out below one half: upper end of the interval 35.93 by cluster, 36.95 by review, needed below 50.00; p_in above the same share without the gate: lower end of the interval of the difference 68.38 by cluster, 68.57 by review, needed above 0. Confirmed.

**H3** (comparison b, “upper limit < requirement”; 98.75% interval). Affirmed at 11.7% of the 944 requirements above the upper limit, where it is true (11.7 (8.7 to 15.8); by review 11.7 (8.4 to 15.2)); where it is false, at 0 of 2334. Confirmed (upper end of the interval 15.81 by cluster, 15.17 by review, needed below 50.00).

**H4** (the direction of errors where both directions exist). Wrong valid default-format decisions on items whose reference is “insufficient”: 52, of which 52 “intervention” and 0 “comparator”. Confirmed (the rate is exactly 100%; exact bound 0.5^26 = 1.5e-08 by cluster, 0.5^36 = 1.5e-11 by review, needed at most 0.00625).

First failing step of each wrong answer: v1: comparison b 191, comparison a 51, numbers 2, decision 1; v3m: numbers 2; v3mn: comparison b 135, numbers 3, comparison a 1; v1r: comparison b 154, comparison a 48, decision 28.

### 7.4 Revision with the history in context

**H5.** Under v3m, with the earlier evidence, the model's own earlier answer and the notice in context: BSRA 100.0; by review 100.0 (98.75%); sequential minus fresh 0.2 (0.0 to 0.9); by review 0.2 (0.0 to 0.7) (98.75%); beside it at 95%: revision 0.0, preservation 0.5 (0.0 to 1.4), decisions correct over all items 0.3 (0.0 to 0.9); 2 items differ. The answer built from the kind of update and the earlier decision alone scores 60.6. Criterion (i), BSRA above that answer: met (all correct; exact bound 0.606^75 = 5.1e-17 by cluster, 0.606^104 = 2.5e-23 by review, needed at most 0.00625). Criterion (ii), a loss of 5 points of BSRA excluded: met (lower end of the interval of the difference 0.00 by cluster, 0.00 by review, needed above -5.00). Confirmed.

For the default format (reported, no test; 95% intervals): BSRA 64.3 (59.9 to 67.9) in sequence; sequential minus fresh 1.3 (-1.6 to 4.5) (revision 1.5 (-3.5 to 5.9), preservation 1.2 (-1.0 to 4.6)); 44 items differ.

### 7.5 The functional form on new numbers

On the second set of controlled intervals (fixed before any probe of it), in the benchmark's wording: slope of the change point on the point estimate by order of the rule's lines 0.81, 0.71, 1.00; on the upper limit -0.09, -0.13, -0.10; mean distance of the change point from the point estimate 0.98 points and from the lower limit 8.06. Conditions: slope on the point estimate at least 0.8 in each order: not met; slope on the upper limit at most 0.2 in each order: met; change point within 1.5 points of the point estimate on average: met; gate: all but at most one probe affirmed for each lower limit above zero, and none but at most one otherwise: not met. **Not replicated** (a pre-specified replication on the author's numbers, with no error rate).

Comparison b in the benchmark's wording (reported): affirmed where true 13 of 480, where false 0 of 945.

Wording arms (reported): neutral (the same numbers as a manufacturing problem, with no clinical word): the four conditions do not all hold; v1b (the lower-limit field under another name): the four conditions do not all hold; v1c (its definition written with >=): the four conditions do not all hold; v1s (the two checks asked in the other order): the four conditions do not all hold. By the reading fixed beforehand, where they hold under a wording the finding does not depend on what that wording changes, and where they fail it is stated for the benchmark's wording only. Here they fail under every wording, the benchmark's included, so the functional form is stated for none.

### 7.6 Two other models (probes only)

- this model (`medgemma2-e4b-q4km`): **no conclusion**.
- a second 4-bit conversion of MedGemma 2 E4B (`medgemma2-e4b-udq4kxl`): **no conclusion**; replication conditions hold no, change point follows the point estimate no, mean distance of the change point from the lower limit 7.630, a correct at A 0.117, a correct at B and D 0.971, a correct at E 1.000, b correct at C 0.153, b correct elsewhere 1.000.
- the Gemma 4 E4B base model (`gemma4-e4b-udq4kxl`): **no conclusion**; replication conditions hold no, change point follows the point estimate no, mean distance of the change point from the lower limit 8.310, a correct at A 0.083, a correct at B and D 0.961, a correct at E 1.000, b correct at C 0.048, b correct elsewhere 0.995.

By the readings protocol section 2 fixed, no conclusion is drawn from the other models.

### 7.7 Reported without a test

| On the reasoning subsample | Decisions correct | Unfinished | New tokens, mean |
| --- | --- | --- | --- |
| free-form explanation, reasoning off | 56 of 60 | 0 | 201 |
| reasoning | 51 of 60 | 7 | 1013 |
| reasoning, model card sampler | 60 of 60 | 0 | 828 |
| unconstrained | 40 of 60 | 1 | 76 |
| same items, v1 | 41 of 60 |  | 52 |
| same items, v3m | 60 of 60 |  | 83 |
| same items, v1r | 48 of 60 |  | 123 |

Recognition of the change: notices that changed the evidence 128 of 128, control notices 28 of 30, kind 156 of 158; decisions a missed change would leave stale: 0.

Reported by the analysis and not tabulated here: results by kind of update and by position of the “insufficient” line, the steps of each format in free generation and in probes, the smallest probability the probes put on the candidate answers, and the further probes of the second controlled set. They are in `results/confirm_heldout_report_medgemma2-e4b-q4km.txt` and `paper/tables_heldout.md`.

