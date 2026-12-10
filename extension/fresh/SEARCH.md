# Fresh evidence: is there an open, independent source of study-level binary data?

Searched and counted on 2026-12-11. Nothing here was shown to a model.

## Question

Is there a source of study-level counts (events and totals per arm, binary outcome, two arms) for many meta-analyses
(about 30 or more that pass the frozen eligibility rules), independent of the benchmark's source, openly downloadable
under a licence that permits research use, and machine-readable? If so, how many topics would qualify?

The benchmark's source is IMPACT-HTA (Zenodo 10.5281/zenodo.12795970): 346 topics from 336 source reviews published
2009 to 2018, 78 of them Cochrane reviews. The rules are those of `topics.eligibility_table`, applied in its order:
5 to 15 studies; no study with |log OR| > 5 or SE > 3; every year known; no study name twice. For count data the
log OR was computed from the counts with 0.5 added to every cell of a study with a zero cell; a study with no events
(or only events) in both arms is not estimable and is not counted (RevMan's odds-ratio convention); a meta-analysis
with any row lacking valid counts was dropped unless stated otherwise.

## What was searched (all on 2026-12-11; no personal or project information sent)

- **Zenodo** `/api/records?q=` (14): meta-analyses binary outcome study-level data · Cochrane meta-analyses dataset ·
  "2x2" meta-analysis collection · empirical meta-analysis database · meta-epidemiological study dataset Cochrane ·
  Cochrane Database of Systematic Reviews data RevMan · zero events meta-analyses dataset · dichotomous outcomes
  meta-analyses events totals · randomized trials meta-analyses collection odds ratio data · network meta-analysis
  database arm-level data · CDSR binary outcomes heterogeneity data · fragility index Cochrane meta-analyses data ·
  Cochrane reviews forest plot data extraction dataset · pairwise meta-analyses dataset randomised controlled trials
  events. Seven records opened.
- **OSF**: `api.osf.io/v2/search/` answers 404 (endpoint gone). Instead the SHARE index
  `share.osf.io/trove/index-card-search` (5): meta-analyses binary outcome study-level data · Cochrane meta-analyses
  dataset · Cochrane Database of Systematic Reviews data · empirical meta-analysis database · meta-epidemiological
  study data Cochrane; and `api.osf.io/v2/nodes/?filter[title][icontains]=` cochrane (123 public projects, all
  listed) · CDSR · treatment effects (75) · RevMan. Eleven projects opened with licence and file listing.
- **Figshare** `/v2/articles/search` (6): meta-analyses binary outcome study-level data · Cochrane meta-analyses
  dataset · empirical meta-analysis database · meta-epidemiological study dataset · Cochrane Database of Systematic
  Reviews data · network meta-analysis database.
- **Dryad** `/api/v2/search` (5) and **Harvard Dataverse** `/api/search` (7): meta-analyses binary outcome
  study-level data · Cochrane meta-analyses · empirical meta-analysis database · meta-epidemiological · network
  meta-analysis database; Dataverse also "Cochrane Database of Systematic Reviews" and "meta-analyses" AND
  "randomized" AND "Cochrane".
- **CRAN**: `PACKAGES.gz` and `packages.rds`; titles and descriptions searched for "cochrane", or "meta-analy" with
  "data sets / database / collection of" (41 packages). Source tarballs of 25 packages (the brief's list plus
  `fragility`, `tracenma`, `metabook`, `metabolic`, `multinma`, `gemtc`, `pcnetmeta`, `metaumbrella`, `psymetadata`,
  `ra4bayesmeta`, `PublicationBiasBenchmark`; `metafor` not downloaded, its data sets are in `metadat` and the
  installed `metafor` lists none) and of the archived `nmadb` 1.2.0; every `data/` file scanned with R. `nmadb` and
  `dmetar` are not on CRAN.
- **Europe PMC** REST search (10). Free text: "Cochrane Database of Systematic Reviews" AND "meta-analyses" AND
  "binary outcomes" AND (data available, publicly available, OSF or Zenodo) · "re-estimating" AND "treatment effects"
  AND "Cochrane" · "meta-epidemiological" AND "Cochrane" AND "dichotomous" AND (publicly available, OSF, Zenodo or
  figshare) · "zero events" AND "meta-analyses" AND "Cochrane" AND (dataset or database) · "database of" AND
  "meta-analyses" AND (2x2, two-by-two or event counts) · "network meta-analysis" AND "database" AND "456". Titles:
  Cochrane with meta-analyses, meta-epidemiological or empirical (abstract binary or dichotomous) · database with
  network meta-analyses · zero, rare or zero-cell events with meta-analyses (abstract Cochrane) · Cochrane Database of
  Systematic Reviews with re-analysis, reanalysis, re-estimating or large-scale. Data statements read in the open
  full texts of Schwab 2021 (BMJ Open), Liu 2023 (BMC Med) and Xing 2024 (BMC Med).
- **Crossref** `/works?query.bibliographic=` (4): empirical database of meta-analyses binary outcomes randomized
  trials · large empirical dataset meta-analyses adverse events · database of network meta-analyses published between
  1999 and 2015 · Cochrane meta-analyses dataset publicly available study-level data.
- **Hugging Face** `/api/datasets?search=` (3, not in the brief): cochrane · meta-analysis · meta_analysis.
- **GitHub**: not searched. A local hook refuses direct calls to `api.github.com` and requires the `gh` CLI, which
  would send the owner's token; the brief excluded tokens.

## Candidates

IMPACT-HTA itself appeared in the Zenodo hits and is not listed. "Topics" = meta-analyses that pass the frozen rules.

| #   | Candidate (where)                                                                                                                                                                   | What it holds                                                                                                                                                                                  | Size                                                                   | Licence, quoted                                                                                                                                                               | Independence from IMPACT-HTA                                                                         | Topics that plausibly qualify                                                              | Verdict                                    |
| --- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ---------------------------------------------------------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ---------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------ | ------------------------------------------ |
| 1   | CDSR re-estimation data, Schwab (OSF `xjv9g`)                                                                                                                                       | 411,984 study rows of 6,330 Cochrane reviews; events and totals per arm for 74,625 binary meta-analyses; study name, year, per-study intervention text; no outcome, comparison or review names | `CDSR.RData` 30.5 MB (`CochraneEffects.csv` 41.7 MB has z values only) | OSF licence: "CC-By Attribution 4.0 International"; wiki: "The dataset is under the Creative Commons Attribution (CC-BY) and required attribution by citing this repository." | Overlaps: holds the source reviews of at least 54 of the 78 Cochrane-sourced topics; removable       | 7,821 in 2,152 reviews; 7,511 in 2,085 reviews after removing overlap (822 one per review) | Best; with the conditions below            |
| 2   | Network meta-analysis database cache, Papakonstantinou et al. (Zenodo 10.5281/zenodo.4013894)                                                                                       | index of 453 NMAs (266 binary); 186 binary networks with per-arm counts, study label, year; treatments only as numeric codes                                                                   | zip 160 MB; the 14.9 MB needed fetched by byte range                   | record: `"license": {"id": "cc-by-4.0"}`                                                                                                                                      | Independent (NMAs 1999 to 2015); 1 eligible comparison shares 2 study names with an IMPACT-HTA topic | 111 direct comparisons in 60 networks                                                      | Second; unusable until the codes are named |
| 3   | SMART Safety (OSF `g3mdu`; data source of Xing et al. 2024, BMC Med)                                                                                                                | 151 reviews, 629 adverse-event meta-analyses, 10,069 trial rows: r1/n1/r2/n2, outcome, intervention, comparator                                                                                | xlsx 2.0 MB                                                            | none: no licence on the project (`node_license: null`)                                                                                                                        | Not checkable: no review citations, trials named by journal citation                                 | 76 in 41 reviews (115 in 55 if trials without counts are dropped)                          | Fails (3); harm outcomes                   |
| 4   | `metadat` 1.6-0 (CRAN)                                                                                                                                                              | 114 data files, a few with 2x2 counts                                                                                                                                                          | 1.2 MB                                                                 | "License: GPL (>= 2)"                                                                                                                                                         | Independent                                                                                          | 3 (protocol section 9)                                                                     | Too small                                  |
| 5   | `meta`, `netmeta`, `altmeta`, `bayesmeta`, `rmeta`, `metasens`, `ra4bayesmeta`, `multinma`, `gemtc`, `pcnetmeta`, `metabook` (CRAN)                                                 | 0 to 7 binary two-arm sets or networks each, several the same classic examples; most have over 15 studies or no years                                                                          | < 4 MB each                                                            | "License: GPL-2", "GPL-3" or "GPL (>= 2)"                                                                                                                                     | Independent                                                                                          | a handful in all                                                                           | Too small                                  |
| 6   | `MAd`, `mada`, `metaplus`, `robumeta`, `RoBMA`, `publipha`, `psymetadata`, `metaumbrella`, `metabolic`, `metabias`, `PublicationBiasBenchmark` (CRAN)                               | continuous, correlational, diagnostic (TP/FP/FN/TN), observational or simulated data, or none                                                                                                  | < 5 MB each                                                            | GPL, MIT or CC0                                                                                                                                                               | n/a                                                                                                  | 0                                                                                          | Not applicable                             |
| 7   | `fragility` 2.0, `dat.ns` (CRAN)                                                                                                                                                    | 564 binary meta-analyses (12,222 rows) from one Cochrane review (Feinberg 2017); `dat.ad`: 347 ungrouped trials of one NMA                                                                     | 93 KB                                                                  | "License: GPL (>= 2)"                                                                                                                                                         | one review, hence one evidence cluster                                                               | at most 1                                                                                  | No                                         |
| 8   | `tracenma` 0.1.1 (CRAN)                                                                                                                                                             | study characteristics of 217 NMAs, no outcome counts                                                                                                                                           | 0.6 MB                                                                 | "License: GPL (>= 3)"; "The database shall only be used for developing and appraising the methodology to assess the transitivity assumption quantitatively."                  | n/a                                                                                                  | 0                                                                                          | No                                         |
| 9   | `nmadb` 1.2.0 (CRAN archive; "Archived on 2025-01-23")                                                                                                                              | client for the REDCap database behind row 2; a token ships in the package                                                                                                                      | 6 KB                                                                   | "License: GPL-3" (code)                                                                                                                                                       | as row 2                                                                                             | as row 2                                                                                   | Not queried                                |
| 10  | Stanley et al., 67,308 Cochrane meta-analyses (OSF `q56fg`)                                                                                                                         | `rm5_data.csv` 475 MB, `CDSR67k.dta` 23.8 MB                                                                                                                                                   | 0.6 GB                                                                 | none on the project                                                                                                                                                           | CDSR, overlap as row 1                                                                               | not counted                                                                                | Not downloaded (size, no licence)          |
| 11  | Liu et al. 2023, normality in Cochrane meta-analyses (OSF `vzshp`)                                                                                                                  | per-analysis files                                                                                                                                                                             | 0.1 GB                                                                 | none on the project; article: "The data are available upon reasonable request from the corresponding author."                                                                 | CDSR                                                                                                 | not counted                                                                                | No                                         |
| 12  | Other CDSR projects on OSF: `zs3df` (continuous outcomes), `wj3nf` and `ez87c` (protocols only), `kpgqj` (small case studies), `z6ku9` (one RevMan file), `uv397` (protocol, GPL-3) |                                                                                                                                                                                                | small                                                                  | none, or GPL-3                                                                                                                                                                | CDSR                                                                                                 | 0                                                                                          | No                                         |
| 13  | MedMetaBench (Zenodo 10.5281/zenodo.21528335)                                                                                                                                       | 15 datasets for evidence-synthesis tasks (retrieval, screening, PICO and effect extraction, risk of bias)                                                                                      | 3.1 GB                                                                 | `cc-by-4.0`                                                                                                                                                                   | n/a                                                                                                  | 0 by its description                                                                       | No; not downloaded                         |
| 14  | Trial_Meta-Analysis (Hugging Face `araag2`)                                                                                                                                         | single-trial extraction items from PMC articles (183 binary)                                                                                                                                   | 8 MB                                                                   | tag "license:cc-by-sa-4.0"                                                                                                                                                    | n/a                                                                                                  | 0, not grouped into meta-analyses                                                          | No                                         |
| 15  | Cochrane DTA Reference Dataset (Zenodo 10.5281/zenodo.1303259)                                                                                                                      | diagnostic accuracy reviews                                                                                                                                                                    | 43 MB                                                                  | `cc-by-nc-4.0`                                                                                                                                                                | n/a                                                                                                  | 0                                                                                          | No                                         |
| 16  | metapsyData (Zenodo 10.5281/zenodo.5171880)                                                                                                                                         | package giving access to psychotherapy trial databases kept on GitHub                                                                                                                          | 19 KB                                                                  | `mit-license` (package)                                                                                                                                                       | n/a                                                                                                  | not a collection of meta-analyses                                                          | Not inspected                              |
| 17  | Single-review deposits on Zenodo, Figshare, Dryad, Dataverse                                                                                                                        | one review's extraction each                                                                                                                                                                   | small                                                                  | mostly CC BY or CC0                                                                                                                                                           | n/a                                                                                                  | about 1 each                                                                               | No                                         |
| 18  | Meta-epidemiological deposits on Zenodo: primary versus secondary outcomes (10.5281/zenodo.23583577); trial overlap case study (10.5281/zenodo.22868683)                            | data of one meta-epidemiological study each (from the descriptions)                                                                                                                            | 0.8 MB; 5.1 MB                                                         | `cc-by-4.0`                                                                                                                                                                   | n/a                                                                                                  | not counted                                                                                | Not inspected                              |

Papers found that use large CDSR collections without open data (statements not read where the full text is not open
in Europe PMC): Turner 2013 (PLoS One), Lin 2020 (BMJ EBM), Jia 2021 and Tsujimoto 2026 (J Clin Epidemiol),
Xing and Lin 2023 (J Eval Clin Pract), Tsujimoto 2024 (Res Synth Methods). The sources of rows 1 to 3 were found
through Schwab 2021 (BMJ Open), Petropoulou 2017 (J Clin Epidemiol) and Xing 2024 (BMC Med).

## Counts for the best candidates, and how

Each file went into its own new directory of the session scratchpad. MD5 matched the repository's for
`CDSR.RData` (dcbaaa6525d0038d058e832a5c86467f), `CochraneEffects.csv` and SMART Safety
(6af77bf9e9fe9a7b1eb81e14b4fba76b); the network files were read from byte ranges of the zip, whose member checksums
(CRC) passed. R 4.5.3, already
installed, loaded `.RData`/`.rds` into an empty environment or read `.xlsx` with readxl, and wrote CSV; the counts
were made by `uv run python -I` scripts kept in a separate directory, outside the repository. Overlap with IMPACT-HTA
was checked on study names as lower-case "Author Year" strings.

**1. CDSR (OSF `xjv9g`).** 411,984 rows; 6,330 reviews (CD000004 to CD013479); study years 1919 to 2019. A
meta-analysis is (review, comparison, outcome): 121,452 of any type; binary (`DICH`) 74,625 in 5,593 reviews,
261,396 of 261,402 rows with complete counts. No row has zero events in both arms: the depositor removed such
studies, and also unpublished ones (Schwab 2021). Excluded by rule: fewer than 5 studies 59,850; more than 15 2,101;
degenerate study 167; year missing 593; name twice 4,091. **Eligible: 7,821 meta-analyses in 2,152 reviews**; in 854
reviews the first outcome of the first comparison is eligible. By outcome group: efficacy 6,316, safety 1,130,
dropouts 271, "bias" 104. Median study year 2001; 17.6% of studies from 2010 on.
_Overlap._ 95 of the 346 IMPACT-HTA topics have at least half of their study names inside one CDSR review (72 of the
78 Cochrane-sourced topics, 23 of the 268 others); with at least 3 shared names and half, 68 topics (54
Cochrane-sourced) match 72 CDSR reviews, 49 of them among the 2,152. A further 180 eligible meta-analyses in 60
reviews share 2 or more names with one IMPACT-HTA topic. Removing both: **7,511 meta-analyses in 2,085 reviews; 822
if one per review (comparison 1, outcome 1)**. Strict variant (no study-name string shared with IMPACT-HTA at all):
5,550 in 1,606 reviews, 665 one per review.
_Missing for scenarios._ No outcome, comparison or review names, so neither the topic description nor whether an
event is favourable can be read from the file; no subgroups; the per-study intervention text is empty in 34,735 of
261,402 binary rows; there is no risk-of-bias field, the `RCT` flag marks only 42% of binary rows as randomised (so
it is not a design field), and `comparator` is only "placebo" or "other".

**2. Network meta-analysis cache (Zenodo 4013894).** Index: 453 NMAs (binary 266, continuous 134, rate 17,
survival 36; 278 verified). Computed networks: 257, 249 without error, 194 on the odds-ratio scale, 186 with
per-arm counts (6,077 pairwise rows). A topic is a direct comparison (network, treatment pair; a multi-arm trial
contributes its row for the pair): 1,935. Excluded: fewer than 5 studies 1,609; more than 15 36; degenerate 6; year
missing 149; name twice 24. **Eligible: 111 comparisons in 60 networks** (two-arm trials only: 105 in 61). Year
unusable in 2,476 of 6,077 rows ("", "?", "NR"; one "2088"). Overlap: 15 eligible comparisons share some study-name
string with IMPACT-HTA, 1 shares two names with one topic. Treatments are numeric codes; the index names only the
control, the primary outcome and whether it is harmful.

**3. SMART Safety (OSF `g3mdu`).** 10,069 rows, 151 reviews, 629 meta-analyses; 792 rows (in 289 meta-analyses) lack
event counts. Dropping those meta-analyses leaves 331; excluded: fewer than 5 studies 23; more than 15 61; degenerate
3; year missing 34; same trial citation twice 134; **eligible 76 in 41 reviews** (dropping only the rows: 115 in 55).

## Conclusion

**A suitable independent source exists, with conditions: the CDSR-derived dataset of Schwab (OSF `xjv9g`), declared
CC BY 4.0, in which 7,821 binary meta-analyses in 2,152 Cochrane reviews pass the frozen rules; after removing the
reviews that overlap IMPACT-HTA, 7,511 in 2,085 reviews remain, or 822 topics if each review contributes one fixed
meta-analysis (665 under the strict variant).** As delivered it is neither independent nor usable for scenarios.

Steps:

1. Settle the rights first (risk 1), in writing, before anything is built.
2. Fix the exclusion rule (above, or the strict variant) and the choice of one meta-analysis per review, and record
   the file hash.
3. Take the comparison and outcome names and the direction of each outcome from the reviews themselves, by a
   procedure fixed before any model output; code comparator type and outcome type (mortality, objective, subjective)
   the same way.
4. Rebuild evidence clusters and the split on the new set. The `criteria_rct` and `criteria_rob` kinds cannot be
   built from the file: it has no risk-of-bias field and no reliable design field.
5. Freeze the addendum that protocol section 9 requires before any scenario is shown to a model.

Risks:

1. Rights. The wiki says the dataset "does not contain any original data from the CDSR", yet it holds per-arm
   counts, study names and intervention text that Schwab et al. 2021 say were "downloaded from the Cochrane Library
   as an XML file". Whether the depositor could license these under CC BY was not checked.
2. Not the published analyses: unpublished and double-zero studies were removed by the depositor; subgroups are not
   recorded, so a pooled analysis may cross subgroups that the review kept apart; the snapshot ends with review
   CD013479 and study year 2019, and reviews may since have been updated or withdrawn.
3. The overlap check on name strings misses names written differently and over-matches common ones ("Wang 2012").
4. The evidence differs from the frozen study in more than its source: all Cochrane, binary by nature, mostly
   randomised trials, not limited to drugs. Study years end in 2019, so "fresh" means independent, not newer. Cochrane
   reviews are widely reproduced online, so exposure in model training cannot be excluded (true of the frozen source
   too).

The second candidate, the network meta-analysis cache (111 comparisons in 60 networks, independent, CC BY), becomes
usable only if the treatment codes are named, through the `nmadb` REDCap service (not queried) or the 60
publications. Everything else falls short: SMART Safety has no licence and its outcomes are harms, which the
benchmark's benefit decision does not fit; `metadat` gives 3 topics and the other R packages a handful; `fragility`
holds one review; `tracenma` has no outcomes and restricts use; `q56fg` has no licence; the remaining hits are task
datasets, single trials or single reviews.

## Not checked

- GitHub (hook; see above), hence `dmetar` and the Metapsy databases.
- Cochrane's own terms for reusing analysis data from the Cochrane Library, and whether the comparison and outcome
  names of the selected reviews can be obtained openly.
- The `nmadb` REDCap service and its treatment names.
- OSF `q56fg` (475 MB, beyond the download limit), MedMetaBench (3.1 GB), the files of OSF `vzshp` and Zenodo
  10.5281/zenodo.23583577 (judged from descriptions).
- Data statements of papers whose full text is not open in Europe PMC.
- OSF coverage: the SHARE index and title filters do not search file contents.
