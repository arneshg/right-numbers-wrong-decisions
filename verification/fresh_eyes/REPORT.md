<!-- The report of a reviewing agent (a language model in a fresh context, briefed by the author) that was given
the three documents, the manifest and the development benchmark file, and was forbidden to open the code. It is
kept as returned, except that paths were made relative to this directory. 2026-12-10. The exploratory scripts it
names besides fresh_eyes_check.py were scratch work and are not kept. -->

# Fresh-eyes check of the ClinRevise written specification (development split)

## Verdict

- **The three documents alone are not sufficient.** They fix the model class (inverse-variance random effects), the 95% level, the three-state rule, the 0.3-point margin rule and the kinds of update. They do not name the τ² estimator, the interval method or the heterogeneity statistic. They give no formula for odds ratio to absolute risk, no rounding convention, and no definition of `margins_pp`, `margin_class`, `influence_pp` or the `transition` format.
- **PROTOCOL.md does not contain what the brief says it does.** It has the decision rule (§1) and the positions A to E (§8), but no rounding or display conventions and no definition of margins. The estimator is named only by one string in MANIFEST.json (`"reference_synthesis": "RE/REML/HKSJ-adhoc"`).
- **With that string, the MANIFEST constants and trial of alternatives, every stored value in the development file is reproduced: 0 disagreements.** Where the documents state a rule, the stored values agree with it. The exceptions are wording (items 8, 21 and 23 below).
- **Two findings touch reference labels, not just wording.**
  - REML has two local maxima in 2 of 336 distinct evidence sets. The reference stores the global one; an ordinary Fisher-scoring REML ends at the other and flips one reference decision in each (item 2).
  - The study withdrawn in 5 scenarios is decided by binary floating-point noise between studies with equal displayed influence (item 14).

No forbidden file was opened.

## 1. Specification as reconstructed

Source tags: [doc] is written in one of the three documents, [manifest] is only in MANIFEST.json, [trial] had to be found by trying alternatives.

1. **Direction.** The odds ratio is for the unfavourable outcome and below 1 favours the intervention; p0 is the risk with the comparator. [doc: DATA.md "The direction convention"]
2. **Pooling.** μ = Σwy/Σw with w = 1/(se² + τ²). [doc: DATA.md "What is NOT in the source" row 1; FRAMEWORK.md §1 table]
3. **τ².** REML [manifest], taken as the global maximiser of the restricted likelihood on τ² ≥ 0 [trial].
4. **Interval.** 95% [doc: FRAMEWORK.md §1, PROTOCOL.md §1]. Form: μ ± t(k−1; 0.975)·sqrt(max(1, q)/Σw), q = Σw(y−μ)²/(k−1) [manifest "HKSJ-adhoc"; form by trial].
5. **I².** 100·τ²/(τ² + s²), s² = (k−1)Σ(1/v)/((Σ1/v)² − Σ1/v²), nearest integer. [trial; FRAMEWORK.md §1 says only "heterogeneity"]
6. **Displayed odds ratio and limits.** exp() rounded to 2 decimals. [trial]
7. **Absolute effects.** p1 = OR·p0/(1 − p0 + OR·p0), ARR = p0 − p1, in points, 1 decimal. `arr_low_pp` comes from the upper OR limit and `arr_high_pp` from the lower. Computed from unrounded pooled values. [trial; FRAMEWORK.md §1 and §3 only name the step; "unrounded" is implied by FRAMEWORK.md §5 and addendum 5]
8. **Second route.** `arr_*_from_displayed_or` is the same formula on the 2-decimal OR limits, 1 decimal. [doc for its existence: FRAMEWORK.md §5, DATA.md "Patients"; details by trial]
9. **Decision.** I if L ≥ T, C if U < T, else N. [doc: FRAMEWORK.md §1, PROTOCOL.md §1]
10. **`transition`.** Decision letters of all versions joined by ">". [trial; MANIFEST shows only two-letter keys]
11. **`role`.** Affected if the decision differs between any two consecutive versions. [doc: FRAMEWORK.md §2 and addendum 1, which names chains only]
12. **`margins_pp[v]`.** round(min(|T−L|, |T−U|, |T−L′|, |T−U′|), 1), where L′, U′ are the limits of item 8. Every value is at least 0.3. [doc for 0.3: FRAMEWORK.md §5, DATA.md "Patients"; definition by trial]
13. **`margin_class`.** Near if the smallest margin over the versions after the first is ≤ 0.6; otherwise far if the smallest over all versions is ≥ 1.5; otherwise mid. A reversal is classified on its first two versions. [manifest for 0.6 and 1.5; rule by trial]
14. **`influence_pp`.** round(|L1−L0| + |U1−U0|, 1) on displayed limits, middle baseline risk, version 0 to version 1. [trial]
15. **Kinds of update.** As in DATA.md "Evidence changes" [doc]. Found by trial:
    - a chain has min(4, k−4) updates, none at k = 5;
    - criteria kinds exist only if at least 3 studies remain;
    - the study of `withdraw_hi`, `uncertainty`, `correct`, `dedup` (and `withdraw_lo`) is the first in file order with the largest (smallest) unrounded floating-point value of item 14's sum;
    - `reversal` uses the study of `withdraw_hi`.
16. **Strata.** One of three fixed sets per topic. [doc: DATA.md; manifest `strata_sets`] Which set a topic gets is not reproducible (item 20).
17. **Study rows in update details.** exp(y) and exp(y ± z·se) with z the exact normal 0.975 quantile, 2 decimals. [trial]

## 2. Comparison (final reading)

Tolerance is 1e-6 absolute for τ² and the three log values. Displayed values and labels must be exactly equal; all 26,460 displayed numbers are in fact bitwise-equal floats.

| Quantity | Compared | Agreeing | Largest difference |
|---|---|---|---|
| `k` (per version) | 882 | 882 | 0 |
| `tau2` | 882 | 882 | 1.52e-08 |
| `log_or` | 882 | 882 | 5.46e-09 |
| `log_low` | 882 | 882 | 8.40e-09 |
| `log_high` | 882 | 882 | 2.52e-09 |
| `i2` | 882 | 882 | 0 |
| `or_`, `or_low`, `or_high` (each) | 882 | 882 | 0 |
| `p0_pct`, `p1_pct`, `p1_low_pct`, `p1_high_pct` (each, per version and stratum) | 2,646 | 2,646 | 0 |
| `arr_pp`, `arr_low_pp`, `arr_high_pp` (each) | 2,646 | 2,646 | 0 |
| `arr_low_pp_from_displayed_or`, `arr_high_pp_from_displayed_or` (each) | 2,646 | 2,646 | 0 |
| Decision per patient and version | 3,528 | 3,528 | exact |
| `transition` | 1,560 | 1,560 | exact |
| `role` | 1,560 | 1,560 | exact |
| `margins_pp` (single values; all 1,560 patients complete) | 3,528 | 3,528 | 0 |
| `margin_class` | 1,560 | 1,560 | exact |
| `influence_pp` | 390 | 390 | 0 |
| Versions, entries, update sids against the topic table, by kind | 390 | 390 | exact |
| `provenance`; `strata` is one of the three sets (each) | 390 | 390 | exact |
| Study OR and limits in update `detail` | 202 | 202 | exact |
| Study chosen: `withdraw_hi`, `withdraw_lo`, `uncertainty`, `correct`, `dedup` (each) | 36 | 36 | exact |
| `reversal` uses the study of `withdraw_hi` | 36 | 36 | exact |
| Chain has min(4, k−4) updates | 28 | 28 | exact |

- The 882 versions hold 336 distinct evidence sets.
- The four largest continuous differences are all at T24-dedup version 0. Without it they are 2.8e-12, 8.3e-13, 8.6e-12 and 9.4e-12.
- The decision is the same from table limits, from limits recomputed from the displayed OR, and from unrounded limits (3,528 of 3,528 each).

## 3. Disagreements

**Remaining under the final reading: none.**

Under the first reading, written before computing (REML by Fisher scoring from the Hedges start; margins from table limits; class from the plain minimum):

- **T38-uncertainty, version 0.**

  | | Mine | Stored |
  |---|---|---|
  | τ² | 0.472881 | 0.0 |
  | log OR | 0.065244 | 0.391075 |
  | Interval (log) | [−1.056501, 1.186989] | [−0.242850, 1.025001] |
  | I² | 65 | 0 |
  | OR | 1.07 [0.35, 3.28] | 1.48 [0.78, 2.79] |
  | P2 (p0 40%, T 14.5), version 0 | N | C |
  | P2 transition | N>N | C>N |
  | P2 role | unaffected | affected |

  All three absolute rows of that version also differ. Explanation: the restricted likelihood has two local maxima and the stored value is the global one (item 2).
- **`margins_pp`.** 676 of 1,560 patients differ, for example T16-withdraw_hi P2: mine [0.7, 0.4], stored [0.6, 0.3]. Explanation: the stored margin also uses the limits recomputed from the displayed OR.
- **`margin_class`.** 56 of 1,560 differ with correct margins, for example T16-add_new P2 with margins [0.3, 0.7]: mine near, stored mid. Explanation: item 10.
- **`influence_pp`.** My written guess (largest change of either limit over the three strata) agrees in 82 of 390.

## 4. Ambiguities, omissions, contradictions

Each item gives where, what is unclear, the reading that reproduces, and a one-sentence fix.

**Affecting reference labels**

1. **Estimator and interval.**
   - Where: FRAMEWORK.md §1 (row S) and DATA.md ("What is NOT in the source") point to `meta.py`.
   - Unclear: no document names REML, Hartung-Knapp, the t quantile or its degrees of freedom.
   - Reproduces: items 3 and 4 of section 1. Other estimators fail: DerSimonian-Laird reproduces the displayed triple in 401 of 882 versions, Paule-Mandel 433, maximum likelihood 386.
   - Fix: "τ² is estimated by restricted maximum likelihood and the 95% interval is μ ± t(k−1; 0.975)·sqrt(max(1, q)/Σw), with q = Σw(y−μ)²/(k−1) and w = 1/(se² + τ²)."
2. **REML with two local maxima.**
   - Where: nowhere.
   - Unclear: which maximum is the estimate.
   - T38-uncertainty v0: maxima at 0 (restricted log-likelihood −4.2297) and 0.4729 (−4.2544); stored 0.
   - T24-dedup v0: maxima at 0.0232 (−5.8937) and 0.6360 (−5.5601); stored 0.6360485225, which is 1.5e-8 from the exact maximiser while every other set is within 3e-12.
   - Reproduces: the global maximiser. Fisher scoring from the Hedges start gives 881 of 882 versions and T38-uncertainty P2 v0 becomes N instead of C. From the DerSimonian-Laird start it gives 880, and T24-dedup P2 v0 also becomes C instead of N. Both patients are stored as affected and would be unaffected.
   - Fix: "τ² is the global maximiser of the restricted likelihood over τ² ≥ 0, boundary included; where there are several local maxima the one with the highest restricted likelihood is taken."
3. **"HKSJ-adhoc".**
   - Where: MANIFEST.json only.
   - Unclear: "ad hoc" has at least two published meanings.
   - Reproduces: a floor of 1 on q with the t quantile; the floor is active in 493 of 882 versions. "Wider of the classical z interval and the HKSJ interval" reproduces the displayed triple in 395 of 882 and would change 267 of 3,528 decisions.
   - Fix: add "(the variance factor q is never taken below 1)" to the sentence of item 1.

**Undefined quantities**

4. **I².**
   - Where: FRAMEWORK.md §1, "heterogeneity".
   - Unclear: which statistic.
   - Reproduces: item 5 of section 1 (882 of 882); max(0, (Q−df)/Q) gives 375 of 882.
   - Fix: "I² = 100·τ²/(τ² + s²) with s² = (k−1)Σ(1/v)/((Σ1/v)² − Σ1/v²), reported as the nearest integer."
5. **Odds ratio to absolute risk.**
   - Where: FRAMEWORK.md §1 and §3 (`absolute.py`).
   - Unclear: no formula; which OR limit gives which ARR limit; rounded or unrounded input.
   - Reproduces: item 7 of section 1. Computing the table from the 2-decimal OR reproduces 3,083 of 5,292 limit values.
   - Fix: "Risk with the intervention is p1 = OR·p0/(1 − p0 + OR·p0) and ARR = p0 − p1; L comes from the upper OR limit and U from the lower, all from unrounded pooled values."
6. **Rounding.**
   - Where: nowhere.
   - Unclear: number of decimals and the tie rule.
   - Reproduces: 2 decimals for odds ratios, 1 for risks, ARR, margins and influence. The tie rule cannot be told: the one exact tie in the file (T83-uncertainty v0, p0 40%, OR limit 0.10, value 33.75, stored 33.8) is the same under half-even and half-up.
   - Fix: "Odds ratios are given to two decimals and risks, ARR limits, margins and requirements to one, rounded half to even."
7. **Which limits the rule reads.**
   - Where: FRAMEWORK.md §1.
   - Unclear: displayed or unrounded L and U.
   - Reproduces: all three routes give the same 3,528 decisions.
   - Fix: "The rule is applied to the displayed one-decimal L and U."
8. **Margin rule.**
   - Where: FRAMEWORK.md §5 and DATA.md "Patients" ("no patient is within 0.3 percentage points of a decision boundary").
   - Unclear: which limits, and whether 0.3 itself is allowed.
   - Reproduces: displayed limits of both routes, 0.3 allowed. 264 patients sit exactly 0.3 from a displayed limit. 96 are closer than 0.3 to an unrounded table limit; the smallest is 0.254 at T43-withdraw_hi P4.
   - Fix: "In every version the requirement is at least 0.3 points (0.3 allowed) from each of four displayed limits: L and U of the table and L and U recomputed from the two-decimal OR limits."
9. **`margins_pp`.**
   - Where: nowhere.
   - Reproduces: item 12 of section 1; table limits only gives 884 of 1,560 patients.
   - Fix: "`margins_pp[v]` is the smallest of those four distances in version v, to one decimal."
10. **`margin_class`.**
    - Where: DATA.md "Patients" says "near" and "far"; the class "mid" appears only in MANIFEST counts.
    - Reproduces: item 13 of section 1. The plain minimum over versions gives 1,504 of 1,560; without the special case for reversal 1,556; on unrounded limits 1,457.
    - Consequence: "near" ignores the earlier version. In two-version scenarios 46 patients within 0.6 of a limit before the update are labelled mid.
    - Fix: "`margin_class` is near if the smallest margin over the versions after the first is at most 0.6, otherwise far if the smallest margin over all versions is at least 1.5, otherwise mid; a reversal is classified on its first two versions."
11. **`transition`.**
    - Where: nowhere.
    - Unclear: the format for three or more versions.
    - Fix: "`transition` is the decision letters of all versions joined by '>', for example N>I>N."
12. **`role` in a reversal.**
    - Where: FRAMEWORK.md addendum 1 names chains only.
    - Reproduces: any consecutive change (1,560); "first and last differ" gives 1,491.
    - Fix: "In chains and reversals alike, `role` is affected if the decision changes at any update."
13. **`influence_pp` and "moves the patient-level interval most".**
    - Where: DATA.md "Evidence changes".
    - Unclear: stratum, norm, rounding, and which step of a chain.
    - Reproduces: item 14 of section 1. Unrounded limits give 257 of 390; first to last version 327; largest step 372.
    - Fix: "`influence_pp` is |L1−L0| + |U1−U0| on the displayed limits at the middle baseline risk between version 0 and version 1, to one decimal."
14. **Ties in the choice of study.**
    - Where: nowhere.
    - Unclear: studies with equal displayed influence are separated by the unrounded binary sum.
    - T246 `withdraw_hi`: S3 12.999999999999998, S6 13.0; S6 stored.
    - T322 `withdraw_hi`: S3 and S4 5.899999999999999, S6 5.900000000000003; S6 stored.
    - T16 `withdraw_lo`: S5 0.3000000000000007, S9 0.30000000000000027; S9 stored.
    - With T246-reversal and T322-reversal this is 5 scenarios.
    - Reproduces: item 15 of section 1. An exact decimal comparison with first-in-order gives 34 of 36 and 35 of 36; unrounded limits give 33 and 35.
    - Fix: "Ties in displayed influence are broken by study order", which would change those 5 scenarios in a later version; for v0.1, state the present behaviour.
15. **Which study is perturbed.**
    - Where: DATA.md says only "a standard error halved, an odds ratio inverted, a study counted twice".
    - Reproduces: the study that maximises the measure of item 13 (36 of 36 for each of the three kinds).
    - Fix: "In `uncertainty`, `correct` and `dedup` the perturbed study is the one whose perturbation gives the largest `influence_pp`."
16. **`reversal`.**
    - Where: DATA.md.
    - Unclear: which study is withdrawn and reinstated.
    - Reproduces: the study of `withdraw_hi` (36 of 36).
    - Fix: "`reversal` withdraws and reinstates the study of `withdraw_hi`."
17. **Chain shape.**
    - Where: DATA.md, "up to four studies".
    - Reproduces: min(4, k−4) additions; the 8 topics with k = 5 have none.
    - Fix: "A chain starts from the first k−n studies and adds n = min(4, k−4) one at a time; topics with five studies have no chain."
18. **Existence of criteria scenarios.**
    - Where: nowhere.
    - Reproduces: at least one study is removed and at least 3 remain; "not reported" risk of bias is kept. The smallest version has 3 studies.
    - Fix: "A criteria scenario exists only if the rule removes at least one study and leaves at least three; studies whose risk of bias is not reported are kept."
19. **Study rows.**
    - Where: nowhere.
    - Reproduces: the exact normal quantile (202 of 202); z = 1.96 gives 195 (T113-uncertainty S4: stored upper limit 14.55, with 1.96 it is 14.56).
    - Fix: "Study rows show exp(y) and exp(y ± 1.959964·se) to two decimals."

**Not reproducible from the documents**

20. **Hashes and seeds.**
    - Where: DATA.md (strata set "by a hash of the topic id", split "keyed hash", order of the rule's lines, patients "seeded rule"); also the study named in `irrelevant_admin` and the other topic in `irrelevant_other`.
    - Unclear: function, key and reduction. 1,008 obvious guesses for the strata set reach at most 22 of 36 topics.
    - Fix: "Each choice is sha256 of '<key>:<id>', first 8 bytes big-endian, modulo n", with the real function and keys.
21. **Patient composition.**
    - Where: DATA.md "Patients", stated as fact.
    - What holds in the 318 development scenarios whose evidence changes:
      - 254 have two affected patients, 10 have one (only one admissible exists), and 54 have none (none admissible).
      - Affected pairs are near+far in 126, near+mid in 101, near+near in 21, far+mid in 5, mid+mid in 1.
      - "One unchanged patient with the same initial decision as a changed one" holds in 253 of 264. In 10 none is admissible. In T118-criteria_rob 152 admissible C>C candidates exist and none was taken.
      - Every requirement is on a 0.1 grid from 0.5 to 30.0 and below the baseline risk (largest ratio 0.983: T43-add_new P3, 29.5 at 30%); the last is not stated.
    - Fix: "Up to two affected patients are chosen; near and far are targets, replaced by mid where none is admissible; requirements lie on a 0.1 grid from 0.5 to 30.0 and below the baseline risk."
22. **"Displayable range".**
    - Where: FRAMEWORK.md §5, last row.
    - Unclear: undefined. In the file, displayed pooled limits run from 0.01 to 21.55.
    - Fix: "A scenario is not constructed if a displayed pooled limit is below a or above b", with the numbers.

**Minor**

23. **Two counts for `uncertainty`.**
    - Where: DATA.md, first qualification.
    - Unclear: "by 1.0 point … in 20" does not name the stratum, and "narrower in 18" does not name the scale.
    - Reproduces: 20 is the displayed point ARR at the middle stratum (highest 22, lowest 8, unrounded middle 19). 18 is the width or_high − or_low; on the log scale it is 20.
    - Fix: "…the displayed point ARR at the middle baseline risk moves by 1.0 point or more in 20, and or_high − or_low is smaller after the correction in 18 (20 on the log scale)."
24. **Symbols.**
    - Where: FRAMEWORK.md §1.
    - Unclear: U is both the policy and the upper limit, T both the update operator and the requirement, A both the map to patient knowledge and the affected set, L both a knowledge level and the lower limit.
    - Fix: "The policy is written Π and the update operator τ; L, U and T denote only the limits and the requirement."
25. **Source review identity.**
    - Where: DATA.md, "share a source meta-analysis".
    - Unclear: which field. `source_ma_id` gives 36 reviews, the name gives 35: "Zhang 2017" is two reviews (topics 101 and 104, ids 784 and 789, clusters C81 and C20).
    - Fix: "A source review is identified by `source_ma_id`."
26. **Position when T equals P.**
    - Where: PROTOCOL.md §8 table, "between".
    - Unclear: the side of T = P; §6 H2 says "at or below P". It occurs in 5 patient-version pairs.
    - Fix: "A and B include T = P."
27. **No field dictionary.**
    - Where: DATA.md.
    - Unclear: for example `p1_low_pct` is the risk at the lower OR limit and pairs with `arr_high_pp`; `strata` are fractions and `p0_pct` is a percentage; the vocabulary of update `action` and `reason`.
    - Fix: "Add a table listing every field of a scenario record with unit and definition."

## 5. Statements of the documents confirmed on the development files

- SHA-256, line counts and byte sizes of `scenarios_dev.jsonl` and `topics.jsonl` equal MANIFEST.json and DATA.md.
- 390 scenarios, with counts by kind equal to MANIFEST.
- 36 topics in 30 clusters, sizes 27×1, 2, 3, 4; effective number 23.14.
- Eligibility rules hold for all 36 topics; studies are ordered by year, then source row.
- The year column contradicts the names exactly in topics 43 and 126.
- `uncertainty`: the displayed pooled OR changes in 35 of 36.
- The two routes differ by at most 0.4 points (4 limit values at 0.4), as FRAMEWORK.md addendum 5 says.
- All 36 `irrelevant_other` notices name a study of another development topic in another cluster.
- The PROTOCOL.md H5 table (most frequent revised decision per kind and earlier decision) has no tie on development.
- The decision rule read as L > T and U ≤ T gives the same 3,528 decisions; no requirement equals a displayed limit, so the strictness of the inequalities cannot be tested on this file.

For cross-checking totals: development two-version scenarios number 326, with 403 affected and 901 unaffected patients. Transitions are C>C 353, C>N 190, I>I 77, I>N 47, N>C 129, N>I 37, N>N 471.

## 6. Not checked

- **Held-out file and plan files.** Not opened; everything above is the development split only. Two multimodal evidence sets in 336 suggests several exist among the held-out versions; that is an extrapolation, not a count.
- **The R recomputation (PROTOCOL.md §2).** I did not run R and did not open `verification/`. It should be looked at for T38-uncertainty version 0 (stored τ² = 0, OR 1.48 [0.78, 2.79]). In my emulation of the Fisher-scoring iteration from the Hedges start, which I believe is what R metafor uses by default, the result there is τ² = 0.4729.
- **Totals over both splits.** MANIFEST `patients_two_version` and `trivial_policies_two_version`, the counts in DATA.md, and the eligibility funnel from 346 topics.
- **Every hash- or seed-based choice (item 20), and the rehearsal sample of PROTOCOL.md §8.**
- **How prompts print the numbers.** "Displayed" here means the stored two- and one-decimal numbers.
- **`role_step`.** FRAMEWORK.md addendum 1 names it; it is not in the file.
- **My multimodality scan.** It uses 800 log-spaced grid points per evidence set; a pair of maxima inside one 3.8% grid step would be missed.

## 7. Files opened

In the repository:
- `docs/FRAMEWORK.md`
- `docs/DATA.md`
- `docs/PROTOCOL.md`
- `benchmark/MANIFEST.json`
- `benchmark/scenarios_dev.jsonl`
- `benchmark/topics.jsonl`: the 36 development records were parsed. The 159 other lines were read as raw text only to test for the split marker, and the whole file was hashed with `shasum`; they were never parsed or displayed.

Nothing was written in the repository and no git command was run.

Script and working files, all in `verification/fresh_eyes/`:
- `verification/fresh_eyes/fresh_eyes_check.py` is the single self-contained script (about 15 s).
- `verification/fresh_eyes/final_output.txt` is its output.
- `verification/fresh_eyes/spec_before_computing.txt` is the specification as first read, written before any number was computed.
- `verification/fresh_eyes/run0_first_reading_as_written_before_computing.txt` is the comparison under the first reading.
- The other scripts in that folder are exploratory: `explore_*.py`, `reimpl.py` and the short one-off checks (`check_bits.py`, `margin_unrounded.py`, `first_guess_influence.py`, `z_example.py`, `h5_table.py`, `show_two.py`, `one_affected.py`, `inspect_*.py`).
