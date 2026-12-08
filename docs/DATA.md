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

The narrative in an update notice ("the journal has retracted ... after an investigation") is a fixed template.
It asserts nothing about the real study, and the benchmark must not be read as saying any named study was
retracted, corrected or duplicated.

## Patients

All patients are hypothetical. A patient is a baseline-risk stratum and a minimum required benefit in percentage
points. Four are chosen per scenario by a seeded rule (`scenarios._pick_patients`): where the update changes any
decision, two patients whose reference decision changes and two whose decision does not, one of each near a
decision boundary and one far from it, and one unchanged patient with the same initial decision as a changed one.
No patient lies within 0.3 percentage points of a boundary in any version, and the reference decision must be the
same whether read from the absolute-effects table or recomputed from the displayed pooled odds ratio.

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
