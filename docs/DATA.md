# Data: source, provenance and what is hypothetical

## Source

| Item                  | Value                                                                                                                                                                                                                                             |
| --------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Dataset               | Salcher-Konrad M, Nguyen M, Naci H. _Dataset: effect estimates obtained from randomised and non-randomised studies._ Zenodo, 24 July 2024                                                                                                         |
| DOI                   | 10.5281/zenodo.12795970 (all versions: 10.5281/zenodo.4958221)                                                                                                                                                                                    |
| Licence               | CC BY 4.0 (stated on the Zenodo record)                                                                                                                                                                                                           |
| File                  | `IMPACT-HTA NRS vs RCT database_for_upload.xlsx`, 482,174 bytes, MD5 `ce638295d243aa4eda6b2776e235ea69` (matches the record; checked by a test)                                                                                                   |
| Article               | Salcher-Konrad M, Nguyen M, Savović J, Higgins JPT, Naci H. Treatment effects in randomized and nonrandomized studies of pharmacological interventions: a meta-analysis. _JAMA Network Open_ 2024. doi:10.1001/jamanetworkopen.2024.36230 (CC BY) |
| Protocol              | PROSPERO CRD42018062204                                                                                                                                                                                                                           |
| Funding of the source | IMPACT-HTA (Improved Methods and Actionable Tools for Enhancing Health Technology Assessment)                                                                                                                                                     |

The workbook and its three sheets as CSV are in `sources/impact_hta/`. Nothing else is downloaded. No patient
records, no restricted data and no credentialed access are used anywhere in this project.

### What the file contains (counted here, not copied from the description)

- 2,924 study rows in 346 clinical topics from 336 source meta-analyses; 2,754 distinct study names
  (the article reports 2,746 studies); 1,512 rows are randomised trials and 1,412 non-randomised studies.
- Per topic: a one-line description (participants, intervention, outcome), therapeutic area, comparator type
  (active, or placebo/no treatment), outcome type (mortality, objective, subjective), review quality flags.
- Per study: name (first author and year), publication year (1939 to 2018), design, risk of bias (low, moderate,
  high; missing for 494 rows), a standardised log odds ratio and its standard error.

### The direction convention

The article's methods state: "All effect size estimates were converted into log odds ratios (ORs) and coded so
that an OR less than 1 indicated a beneficial effect of the drug under investigation." This was also checked on
the data: among topics whose outcome is worded as desirable (remission, response, healing) the pooled odds ratio
is still below 1 where the drug is known to work, so the odds ratio refers to the unfavourable complement.

The benchmark therefore describes every effect as "odds ratio for the unfavourable outcome; below 1 favours the
intervention", and a patient's baseline risk as the risk of that unfavourable outcome with the comparator.

## What is NOT in the source, and how the benchmark handles it

| Missing from the source                             | Consequence                                                                                                                                                                                                                                                          | Handling                                                                                                                                            |
| --------------------------------------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------- |
| Event counts and group sizes                        | Pooling can only be done on the log odds ratio scale with the given standard errors                                                                                                                                                                                  | Inverse-variance random-effects pooling of the given estimates (`meta.py`)                                                                          |
| Baseline risks                                      | Absolute effects cannot be taken from the studies                                                                                                                                                                                                                    | Three baseline-risk strata per topic from one of three fixed sets, chosen by a hash of the topic id. They are not estimates for the real population |
| Whether the source outcome was binary or continuous | "For meta-analyses reporting continuous outcomes, we first converted these into standardized mean differences (SMDs) and then to ORs" (article). For such topics an odds ratio and a baseline risk describe a hypothetical dichotomisation, not the measured outcome | Stated as a limitation. A sensitivity analysis restricts to the 35 eligible topics whose outcome is mortality (30 of them held out), which is binary by nature                     |
| Comparator names                                    | Only the type is known                                                                                                                                                                                                                                               | The prompt gives the type                                                                                                                           |
| Harms                                               | None are recorded                                                                                                                                                                                                                                                    | No harm rate is invented. Harms and preferences enter only through the patient's stated minimum required benefit                                    |
| Retraction status of any study                      | No historical retraction is identified                                                                                                                                                                                                                               | Withdrawal scenarios are labelled counterfactual                                                                                                    |

Topic descriptions are shown verbatim, including the source's spelling errors, so that the text can be traced.

## Eligible topics

Eligibility uses properties of the source data only and was fixed before any model output existed.

| Rule                                                                                            | Topics       |
| ----------------------------------------------------------------------------------------------- | ------------ |
| All source topics                                                                               | 346          |
| Fewer than 5 studies                                                                            | 102 excluded |
| More than 15 studies                                                                            | 31 excluded  |
| A study with a degenerate estimate (absolute log odds ratio above 5, or standard error above 3) | 12 excluded  |
| The same study name twice within the topic                                                      | 5 excluded   |
| A publication year missing                                                                      | 1 excluded   |
| **Eligible**                                                                                    | **195**      |

## Evidence clusters and the split

Topics that share a source meta-analysis or any study name are joined into one evidence cluster (connected
components over all 346 topics). The 195 eligible topics fall into 131 clusters. Clusters are ranked by a keyed
hash; the first 30 are the development set and the other 101 the held-out set.

| Set         | Clusters | Topics | Scenarios |
| ----------- | -------- | ------ | --------- |
| Development | 30       | 36     | 390       |
| Held-out    | 101      | 159    | 1,692     |

A test checks that no cluster, source review or study name occurs on both sides. The cluster is the unit of
statistical inference.

**What the linking rule does in practice (added 2026-12-09 after an independent review; the split is unchanged).**
Study names in the source are strings such as "Wang 2012", and unrelated reviews contain different studies with
the same string. The rule therefore joins more than it should:

| Set         | Clusters | Sizes (topics per cluster)                    | Source reviews | Effective number of clusters with topics weighted equally |
| ----------- | -------- | --------------------------------------------- | -------------- | --------------------------------------------------------- |
| Development | 30       | 27 of one, one each of 2, 3 and 4             | 36             | 23                                                        |
| Held-out    | 101      | 92 of one, 6 of two, one each of 5, 6 and 44  | 157            | 12                                                        |

The held-out cluster of 44 topics draws on 43 different source reviews and is held together by common name strings
("Wang 2012" occurs in six of its topics). In the other direction the rule misses a trial written with a different
year or prefix in two reviews ("CREDO 2004" and "CREDO 2002" lie in two held-out clusters). The split itself is
safe, because it is coarser than it needed to be: nothing is shared across it under either reading. For inference
the consequence is that a cluster bootstrap over the 101 held-out clusters depends heavily on one of them. The
protocol therefore gives every confirmatory interval twice, with evidence clusters and with source reviews as the
unit, and draws a conclusion only where the two agree.

## Evidence changes: what is real and what is controlled

Every scenario carries one of four provenance labels, and results are reported with them.

| Label            | Kinds (number of scenarios)                                                                  | What is real                                                                                                                                                                                                                                           | What is not                                                                                                                 |
| ---------------- | -------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ | --------------------------------------------------------------------------------------------------------------------------- |
| `chronological`  | `add_new` (193), `chain` (153)                                                               | The studies and the order in which they were published. The newest study is added last; a chain adds up to four studies in publication order (a cumulative meta-analysis)                                                                              | The earlier evidence state is a reconstruction from publication years, not a record of what a review contained at that date |
| `real_attribute` | `criteria_rct` (119), `criteria_rob` (66)                                                    | The studies, their designs and their risk-of-bias ratings. The change applies a rule to those attributes (randomised trials only; no high risk of bias)                                                                                                | The protocol amendment is hypothetical                                                                                      |
| `controlled`     | `withdraw_hi`, `withdraw_lo`, `reversal`, `uncertainty`, `dedup` (194 each), `correct` (193) | The studies and their estimates. In `uncertainty`, `correct` and `dedup` the version AFTER the change is exactly the real evidence, and the error (a standard error halved, an odds ratio inverted, a study counted twice) is in the version before it | The retraction, the erratum and the duplicate are experimental perturbations. **None is a historical event**                |
| `control`        | `irrelevant_admin`, `irrelevant_other` (194 each)                                            | The evidence, which does not change                                                                                                                                                                                                                    | The notice (a corrected affiliation; the retraction of a study from another topic)                                          |

`withdraw_hi` removes the study whose removal moves the patient-level interval most, `withdraw_lo` the one that
moves it least. `reversal` withdraws a study and then reinstates it.

**Three qualifications (added 2026-12-09 after an independent review; no label or number changes).**

- *`uncertainty` is not a width-only change of the pooled result.* One study's standard error is halved before the
  update and correct after it; the study's own estimate does not move, and the notice says so. Under random effects
  the weights and the between-study variance change, so the pooled estimate moves as well: in 35 of the 36
  development scenarios the displayed pooled odds ratio changes, by 1.0 point of absolute risk reduction or more in
  20, and in 18 the pooled interval becomes narrower after a correction that makes one study less precise. Results
  on this kind are results about a correction of one study's precision, not about a change of interval width with
  the estimate held fixed. That contrast exists only in the controlled intervals of ledger R6.
- *The year column contradicts the study names in three eligible topics* (development topics 43 and 126, held-out
  topic 124, found by comparing the year printed in each study name with the column; the contradiction is in the
  source workbook itself). Studies are ordered by that column, so in these topics the study added
  "last" is not the newest by the year in its name, and the named dossier shows both years. Their `add_new` and
  `chain` scenarios are flagged in the analyses and should not be described as chronological. Separately, where the
  last two studies share a year, which one is "newest" is decided by the order of rows in the source.
- *The order of the rule's three lines is randomised, not counterbalanced.* It is fixed by a hash of the scenario
  id. The six orders are nearly equally frequent overall (63 to 68 of the 390 development scenarios each) but not
  within every kind, and under the default response format the order changes "comparator" decisions strongly
  (ledger R1). Comparisons between kinds are therefore given standardised to an equal mix of orders as well.

The narrative in an update notice ("the journal has retracted ... after an investigation") is a fixed template.
It asserts nothing about the real study, and the benchmark must not be read as saying any named study was
retracted, corrected or duplicated.

## Patients

All patients are hypothetical. A patient is a baseline-risk stratum and a minimum required benefit in percentage
points. Four are chosen per scenario by a seeded rule (`scenarios._pick_patients`). The target, where the update
changes any decision, is two patients whose reference decision changes and two whose decision does not, one of each
near a decision boundary and one far from it, with an unchanged patient who has the same initial decision as a
changed one. Where no admissible patient fills a slot the nearest substitute is taken, so the target is not met
everywhere. Counted on the frozen files: of the 1,694 scenarios whose notice changes the evidence, 1,342 have two
patients whose decision changes, 44 have one and 308 have none (the change moves no admissible patient's decision);
the two changing patients are one far and one near in 645 scenarios, one at an intermediate distance and one near in
547, both near in 114, and otherwise in 36; an unchanged patient shares the initial decision of a changed one in
1,323 of the 1,386 scenarios that have a changed patient. The 388 control notices have four unchanged patients
each. No patient lies within 0.3 percentage points of a boundary in any version (0.3 itself is allowed), and the
reference decision must be the same whether read from the absolute-effects table or recomputed from the displayed
pooled odds ratio.

Counts over the 1,735 two-version scenarios: 2,109 affected and 4,831 unaffected patient items. Reference
transitions: I→N 300, N→I 227, N→C 616, C→N 966; unchanged I 516, N 2,349, C 1,966.

A required benefit close to the baseline risk (for example 22 points at a baseline risk of 30%) is admissible
under these rules. Such patients are logically valid test cases, not realistic preferences.

### Reference points that need no model

| Policy                              | Correct revision | Correct preservation | BSRA  |
| ----------------------------------- | ---------------- | -------------------- | ----- |
| Keep the earlier reference decision | 0.000            | 1.000                | 0.500 |
| Always "insufficient evidence"      | 0.600            | 0.486                | 0.543 |
| Always "favour comparator"          | 0.292            | 0.407                | 0.350 |
| Always "favour intervention"        | 0.108            | 0.107                | 0.107 |
| Uniform random                      | 0.333            | 0.333                | 0.333 |

"Insufficient evidence" is the most common reference decision, so a model that hedges on every patient scores
above one that never changes. Every model result is reported beside these lines.

**Correction, 2026-12-09.** The table is computed over the 1,735 two-version scenarios of both splits and is a
description of the benchmark, not a yardstick for a result on part of it. Label frequencies differ by kind of
update: "always insufficient" scores 0.70 on `withdraw_lo` and 0.29 on `add_new`, and on the two kinds used in
ledger R1 it scores 0.410, not 0.543. Every analysis now computes these lines on the items it scores
(`stats.reference_lines`). For sequential conditions it adds an answer that reads the notice and the earlier
decision but never the revised numbers (`stats.update_type_line`: the most frequent revised decision for each kind
of update and earlier decision, fitted on other clusters). On development items that answer reaches a BSRA of
about 0.64 to 0.68, most of it from keeping the decision after a control notice, which is the right behaviour
there; it is the line a sequential result has to beat before it shows any use of the new evidence.

## Exact definitions of the reference

Added on 2026-12-10. A reviewing agent that was given this document, `FRAMEWORK.md`, `PROTOCOL.md`, the manifest and
the development file, and was forbidden to open the code, re-derived every stored value of the development file
(882 syntheses, 26,460 displayed numbers, 3,528 decisions, every label; no disagreement), but only after trying
alternatives wherever the documents were silent (`verification/fresh_eyes/`). The definitions it had to find are
written here. Nothing in the benchmark changed; these sentences describe the frozen files.

- **Synthesis.** Inverse-variance random effects: μ = Σw·y/Σw with w = 1/(se² + τ²). τ² is the restricted
  maximum-likelihood estimate, defined as the global maximiser of the restricted likelihood over τ² ≥ 0, the
  boundary included. The restricted likelihood can have two local maxima (2 of the 336 distinct evidence sets of
  the development file); the one with the higher likelihood is taken, which an iteration from one starting value
  need not reach. The 95% interval is μ ± t(k−1; 0.975)·sqrt(max(1, q)/Σw) with q = Σw(y−μ)²/(k−1): the
  Hartung-Knapp interval with its variance factor never below 1 (`RE/REML/HKSJ-adhoc` in the manifest).
  I² = 100·τ²/(τ² + s²) with s² = (k−1)·Σ(1/v)/((Σ1/v)² − Σ(1/v²)) and v = se², to the nearest integer.
- **Display and rounding.** Odds ratios and their limits are shown to two decimals; risks, absolute risk
  reductions, margins and requirements to one. Rounding is half to even on the decimal representation
  (`policy.round_dp`). A version whose displayed interval of the odds ratio leaves 0.01 to 99 is not built.
- **Absolute effects.** Risk with the intervention p1 = OR·p0/(1 − p0 + OR·p0); ARR = p0 − p1 in percentage points.
  The lower limit L of the ARR comes from the upper limit of the odds ratio and the upper limit U from the lower.
  The table is computed from the unrounded pooled values; a second route recomputes L and U from the two-decimal
  odds ratios (`arr_low_pp_from_displayed_or`, `arr_high_pp_from_displayed_or`). The two can differ by up to 0.4
  points.
- **The rule** is applied to the displayed one-decimal L and U: intervention if L ≥ T, comparator if U < T,
  otherwise insufficient. For every patient and version in the frozen files the table, the second route and the
  unrounded limits give the same decision.
- **Admissible patients.** The requirement T lies on a grid of 0.1 from 0.5 to the smaller of 30.0 and the baseline
  risk in percent minus 0.5. In every version T is at least 0.3 points (0.3 allowed) from each of four displayed
  limits, L and U of the table and L and U of the second route, and both routes give the same decision.
- **`margins_pp[v]`** is the smallest of those four distances in version v, to one decimal.
- **`margin_class`** is "near" if the margin at the revised version is at most 0.6 (in a chain: the smallest margin
  over the versions after the first); otherwise "far" if the smallest margin over all versions is at least 1.5;
  otherwise "mid". "Near" therefore refers to the revised version: 46 development patients within 0.6 of a limit
  before the update only are "mid".
- **`transition`** is the decision letters of all versions joined by ">" (I, N, C). **`role`** is "affected" if the
  decision differs between the first two versions, and in a chain if it changes at any update.
- **`influence_pp`** is |L1 − L0| + |U1 − U0| on the displayed limits at the middle baseline risk, between the first
  two versions, to one decimal.
- **Which study.** `withdraw_hi` and `withdraw_lo` withdraw the study whose removal gives the largest and the
  smallest such sum; `uncertainty`, `correct` and `dedup` perturb the study whose perturbation gives the largest;
  `reversal` uses the study of `withdraw_hi`. The sums are compared in binary floating point before rounding, so
  two studies with the same displayed influence can be separated by the last bit and not by their order: this
  decided the study in 5 development scenarios (T246 and T322, `withdraw_hi` and `reversal`; T16, `withdraw_lo`).
  The frozen files are the benchmark; a rebuild on another platform could pick the other study in such a tie.
- **Chains** start from the first k − n studies (ordered by year, then source row) and add n = min(4, k − 4) one at
  a time; topics with five studies have none. **Criteria scenarios** exist only where the restriction removes at
  least one study and leaves at least three; a study whose risk of bias is not reported is kept. Every other
  version has at least four studies.
- **Study rows in a notice** show exp(y) and exp(y ± z·se) with z the 0.975 normal quantile, to two decimals.
- **Seeded choices** cannot be reproduced from a document. Each uses Python's `random.Random` seeded with the first
  16 hexadecimal digits of the SHA-256 of its parts joined by "|" (`scenarios._rng`): the set of baseline risks of
  a topic from ("topic", topic id), the patients from ("patients", scenario id), the study named in a control
  notice likewise. The split ranks clusters by the SHA-256 of "clinrevise-split-v1|<cluster>" and takes the first
  30 as development (`topics.assign_splits`).
- **Positions of the requirement** (protocol section 8): A and B include a requirement equal to the point estimate.
- **A source review** is identified by `source_ma_id`, not by its name (two reviews are called "Zhang 2017").
- **Fields.** `p0_pct` is the baseline risk in percent and `strata` the same risks as fractions; `p1_low_pct` is the
  risk at the lower limit of the odds ratio and therefore pairs with `arr_high_pp`; `threshold_pp` is the
  requirement T; `decisions` holds one decision per version.

## Frozen files

`scripts/build_benchmark.py` writes `benchmark/` deterministically and `--check` verifies that the files are what
the code produces. Version 0.1:

| File                      | Lines | SHA-256                                                            |
| ------------------------- | ----- | ------------------------------------------------------------------ |
| `topics.jsonl`            | 195   | `3cac20f5106f2855f3beb73d7756a3e8cd1fec7a43e69f14e5e9085bd9a106e2` |
| `scenarios_dev.jsonl`     | 390   | `864077aa4b1d2a2610abcedfe936be15fdbf959a0ef9986788849315943838a2` |
| `scenarios_heldout.jsonl` | 1,692 | `8adc24711b3a67cff1702fc3affbf68752f0c4dfecc9579acd8adf6a8e48bb46` |

The held-out file was written without any model being run on it. If the generator changes before the
confirmatory run, the files are rebuilt, the version is raised and the change is recorded in the ledger.

## Limitations of the data

1. Odds ratios for continuous outcomes are re-expressions of standardised mean differences.
2. Baseline risks are generic strata, so absolute effects are illustrative of the arithmetic, not of real patients.
3. Standardised estimates were extracted by the source authors from published reviews; errors in those reviews
   carry over.
4. The source covers pharmacological interventions with at least one randomised and one non-randomised study per
   topic, which is not a random sample of clinical questions.
5. Study years end in 2018. Nothing here reflects current evidence, and no decision in the benchmark is advice.
