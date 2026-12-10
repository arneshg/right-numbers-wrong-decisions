# Post-results audit, part C: paper/manuscript.md lines 716 to 824 (section 8 and section 9.2), README.md, docs/LIMITATIONS.md, docs/COVERAGE.md, docs/outreach/RESEARCHERS.md, against the three held-out reports and the last entry of LEDGER.md

Sources read first: results/confirm_heldout_report_medgemma2-e4b-q4km.txt (288 lines, "main report" below), results/confirm_heldout_report_medgemma2-e4b-udq4kxl.txt and results/confirm_heldout_report_gemma4-e4b-udq4kxl.txt (48 lines each), LEDGER.md lines 1165 to 1392.
Categories: 1 conflicts with a report; 2 superseded; 3 states as established something the confirmatory run did not confirm or did not test; 4 incomplete without a confirmatory result.
Findings are appended below as they are made, most important first within each file as far as the order of reading allowed.

Note on line numbers. paper/manuscript.md was edited while this audit ran (section 9.1 was written at about 00:14 on 2026-12-11; the file then had 899 lines). Line numbers for the manuscript are those of that 899-line state: section 8 is lines 718 to 783 (716 to 781 in the task's numbering) and section 9.2 is lines 864 to 899 (789 to 824 in the task's numbering). Section 9.1 (lines 787 to 862) was read for consistency only and is not audited. Every quote keeps the file's own line breaks, so that it can be found by exact search.

Each finding: file and lines, category, importance, the quote, one sentence of reason, the proposed replacement.

## C01. README.md lines 10 to 15. Category 2. Importance high.

Quote:

```text
**Status (2026-12-09, 22:00).** Development is complete: findings on 36 development topics and on controlled prompts
are below. The confirmatory protocol was frozen at 21:45 (`docs/PROTOCOL.md`; commit `55fe44d`, plan
`473ab47de7cb92ea…`) after two rounds of adversarial review by language-model agents briefed by the author (not
independent experts), and the held-out run started at 21:47
(`runs/queue.log`). It takes about a day on this machine. Until its analysis has run, nothing below is a confirmed
result, and no held-out output is opened.
```

Reason: the run has ended and the analysis has run (main report line 4 "confirmatory stages of the main model complete" and line 34 "criterion (lower end above zero under both units): MET"; LEDGER.md lines 1268 to 1277), so the paragraph speaks of results as awaited.

Replacement:

```text
**Status (2026-12-11).** The confirmatory run has ended and its analysis has run. The protocol was frozen on 2026-12-09 at 21:45 (`docs/PROTOCOL.md`; commit `55fe44d`, plan `473ab47de7cb92ea…`) after two rounds of adversarial review by language-model agents briefed by the author (not independent experts). The held-out run started at 21:47 on 2026-12-09 and ended at 00:05 on 2026-12-11 (`runs/queue.log`). The main model's seven stages ran without interruption; the machine was then force-restarted three times while the two other models were probed, and the run resumed each time from the rows already stored (`LEDGER.md`). The primary hypothesis (H1) and the four secondary hypotheses (H2 to H5) are met. The pre-specified replication of the functional form of the first comparison on a second set of controlled intervals is not, so the pattern verdict is "no conclusion" for all three models. The confirmed results are in the next section and are printed in `results/confirm_heldout_report_medgemma2-e4b-q4km.txt`. The development findings after it are kept and labelled as development findings.
```

<!-- end C01 -->

## C02. README.md lines 25 to 28. Category 3. Importance high.

Quote:

```text
2. "Lower limit ≥ requirement" is answered as "the interval excludes zero and the requirement is below the point
   estimate". In controlled intervals the requirement at which the answer changes follows the point estimate one
   for one (slope 1.01), ignores the upper limit (slope 0.00), and the wrong affirmations appear only when the
   lower limit is above zero (184 of 189 probes against 0 of 330).
```

Reason: the one-for-one slope and the all-or-nothing gate are the two conditions that failed on the second controlled set (main report lines 179 to 186: slope on the point estimate by order 0.81, 0.71, 1.0, "NOT met"; gate '3': [3, 12], '5': [4, 6], "NOT met"; "NOT replicated"), so this development finding is stated here as what the model does.

Replacement:

```text
2. In development, "lower limit ≥ requirement" was answered as if it read "the interval excludes zero and the requirement is below the point estimate". On the first set of controlled intervals the requirement at which the answer changed followed the point estimate with a slope of 1.01 and the upper limit with a slope of 0.00, and the wrong affirmations appeared only when the lower limit was above zero (184 of 189 probes against 0 of 330). The confirmatory run did not replicate this form on a second set of controlled intervals: the slope on the point estimate was 0.81, 0.71 and 1.00 by order of the rule's lines where at least 0.8 in each was needed, and the gate held at and below zero and just above it but failed at lower limits 3 and 5. It is therefore not offered as an account of what the model does. What the confirmatory run supports about this comparison is H2 as registered (above).
```

<!-- end C02 -->

## C03. paper/manuscript.md lines 893 to 895 (818 to 820 in the task's numbering), section 9.2. Category 2. Importance high.

Quote:

```text
The functional form of the first comparison is
tested for replication on a second set of the author's own numbers in the same wording; whatever its outcome, that
is not an independent confirmation.
```

Reason: the outcome is known, main report line 186 "NOT replicated" (lines 179 to 185 give the two failed conditions), so "whatever its outcome" speaks of a result as awaited and the limitation the result requires is missing.

Replacement:

```text
The functional form of the first comparison found in development was tested for replication on a second set of the author's own numbers in the same wording, and it was not replicated (section 7.5). The slope of the change point on the point estimate is 0.81, 0.71 and 1.00 in the three orders of the rule's lines where at least 0.8 in each was needed, and the gate fails at lower limits 3 and 5 (3 of 12 and 4 of 6 probes affirmed). The form is therefore a development finding and not a result, the pattern verdict is "no conclusion", and what is confirmed about the first comparison is H2 as registered. The conditions of the replication were fixed in advance without an error rate, and the gate condition rests on 12 and 6 probes at the two lower limits where it fails. None of the four wording arms meets the four conditions (with neutral names the slopes are 0.17, 0.17 and 0.21), so nothing here says how far the form depends on the numbers and the wording that were chosen. Had it been replicated, that would not have been an independent confirmation either.
```

<!-- end C03 -->

## C04. paper/manuscript.md lines 868 to 870 (793 to 795 in the task's numbering), section 9.2. Category 3. Importance high.

Quote:

```text
Probes of a second conversion and of the base model say whether a finding belongs to one
file or to the medical tuning; nothing here says what the official weights or the 26B checkpoint do, and no other
model family was run.
```

Reason: both other-model reports end with 'verdict': 'no conclusion', 'replication_conditions_hold': False (line 47 of results/confirm_heldout_report_medgemma2-e4b-udq4kxl.txt and of results/confirm_heldout_report_gemma4-e4b-udq4kxl.txt), and protocol section 2 draws no conclusion in that case, so the probes do not say what this sentence says they say.

Replacement:

```text
Probes of a second conversion and of the base model were meant to say whether a finding belongs to one file or to the medical tuning. They do not say it: by the protocol's definition the verdict for both is "no conclusion", because the replication conditions do not hold in either (section 7.6), and no statement that another model shows the same pattern is made. Both were probed in the default format only and generated no answer. Nothing here says what the official weights or the 26B checkpoint do, and no other model family was run.
```

<!-- end C04 -->

## C05. paper/manuscript.md lines 744 to 745 (742 to 743 in the task's numbering), section 8. Category 3. Importance high.

Quote:

```text
Among the prompts the model answers "true", some are true by
the rule (the requirement is at or below the lower limit) and the others are the significance reading.
```

Reason: "the significance reading" names the development account as what the model's other answers are, and the confirmatory run did not replicate that account's functional form (main report line 186 "NOT replicated"; line 264 'verdict': 'no conclusion').

Replacement:

```text
Among the prompts the model answers "true", some are true by the rule (the requirement is at or below the lower limit) and the others are wrong affirmations (the requirement lies above the lower limit).
```

<!-- end C05 -->

## C06. docs/LIMITATIONS.md lines 72 to 78. Category 2. Importance high.

Quote:

```text
- **Controlled intervals are the author's numbers.** The functional form of the first comparison was found on one
  set of hand-chosen values and is checked on a second set fixed before it was run. That is a replication on other
  numbers by the same author in the same wording, not an independent confirmation. Before that replication the same
  form had been seen three times on development material: on real evidence, on the first controlled set, and on a
  factorial grid of 1,344 controlled intervals built for the activation analysis (93.9% of its prompts are answered
  as "lower limit above zero and requirement below the point estimate"). The third look came after the
  replication's conditions were written and did not change them.
```

Reason: the item speaks of the replication as still to come ("is checked", "Before that replication"), and its outcome is now printed: main report lines 179 to 186, "NOT replicated".

Replacement:

```text
- **The functional form found in development was not replicated.** The form of the first comparison (a change point that follows the point estimate one for one in every order of the rule's lines, behind a gate that is all or nothing for every lower limit above zero) was found on one set of hand-chosen values and checked on a second set fixed before it was run. On the second set two of the four conditions fail. The slope of the change point on the point estimate is 0.81, 0.71 and 1.00 in the three orders where at least 0.8 in each was needed. The gate holds at and below zero (0 of 105 probes affirmed) and just above it (21 of 21 at a lower limit of 0.3, 18 of 18 at 1.5) and fails at lower limits 3 and 5 (3 of 12 and 4 of 6). The two other conditions hold (slope on the upper limit -0.09, -0.13, -0.10; mean distance of the change point from the point estimate 0.98). None of the four wording arms meets the four conditions (with neutral names the slopes are 0.17, 0.17 and 0.21). By the protocol's definition the pattern verdict is therefore "no conclusion", and the form stays a development finding. What the confirmatory run supports about the first comparison is H2 as registered: on real evidence it is wrongly affirmed at 75.5% of the requirements between the lower limit and the point estimate when the lower limit is above zero, at 30.4% of those between the point estimate and the upper limit, and at 0.2% when the lower limit is not above zero. The replication was on other numbers by the same author in the same wording, with conditions fixed in advance and no error rate, and the gate condition rests on 12 and 6 probes at the two lower limits where it fails. Before it the same form had been seen three times on development material: on real evidence, on the first controlled set, and on a factorial grid of 1,344 controlled intervals built for the activation analysis (93.9% of its prompts are answered as "lower limit above zero and requirement below the point estimate"). Seeing it three times on development material did not make it hold on new numbers.
```

<!-- end C06 -->

## C07. README.md line 17 (the heading of the list of findings, lines 17 to 35). Category 4. Importance high.

Quote:

```text
## What has been found on development material
```

Reason: the README's only list of findings stops at development, while the main report now prints the confirmatory results (line 34 H1 "MET", line 129 H2 "MET", line 133 H3 "MET", line 65 H4 "MET", line 148 H5 "MET", line 186 "NOT replicated").

Replacement (a new section placed before this heading, and one sentence placed under this heading):

```text
## What the confirmatory run found

One model (MedGemma 2 E4B in one 4-bit conversion, weights unchanged), one rule, hypothetical patients. 632 held-out patient decisions from 101 evidence clusters and 157 source reviews, 202 that the update changes and 430 that it does not. Intervals are 95%, by evidence cluster and then by source review.

1. H1 (primary) is met. BSRA is 63.0 in the default format (v1) and 99.8 in the format that writes each condition of the rule with its numbers before evaluating it (v3m): a difference of 36.8 points (32.6 to 41.6; 32.2 to 41.4). Correct decisions: 387 of 632 and 630 of 632. Its four sentences are licensed in their fixed order: v3m is more accurate than the default; it is more accurate than a generic reasoning field (v1r, 64.9); writing the condition is what helps (the same numbers side by side without the condition, v3mn, 79.8); under v3m more than 90% of the decisions follow the stated rule, among those that should change and among those that should not.
2. H2 is met. On real evidence the first comparison ("lower limit ≥ requirement") is wrongly affirmed at 75.5% of the requirements between the lower limit and the point estimate when the lower limit is above zero, at 30.4% of those between the point estimate and the upper limit, and at 0.2% when the lower limit is not above zero.
3. H3 is met. The second comparison ("upper limit < requirement") is affirmed at 11.7% of the 944 requirements where it is true, and at 0 of 2,334 where it is false.
4. H4 is met. Of the wrong default-format decisions on items whose reference is "insufficient", 52 of 52 are "intervention".
5. H5 is met. With the earlier evidence, the model's own earlier answer and the notice in context, v3m is right on 632 of 632 decisions.
6. The pre-specified replication of the functional form of the first comparison on a second set of controlled intervals is not met. The slope of the change point on the point estimate is 0.81, 0.71 and 1.00 by order of the rule's lines where at least 0.8 in each was needed, and the gate holds at and below zero and just above it but fails at lower limits 3 and 5. By the protocol's definition the pattern verdict is therefore "no conclusion" for the main model and for the two other models that were probed, and nothing is said here about another model showing the same pattern.
7. Reported without a test: in the default format the numbers are read correctly in 99.5% of the answers and the decision follows from the model's own two comparisons in 99.8%; of its 245 wrong answers the first failing step is the second comparison in 191 and the first comparison in 51. On a subsample of 60 items v3m is right on 60 of 60 at 83 generated tokens an answer, and the model's reasoning mode with the model card's sampler is also right on 60 of 60, at 828.

The numbers are those printed in `results/confirm_heldout_report_medgemma2-e4b-q4km.txt`; the last entry of `LEDGER.md` summarises the three reports. None of this is a statement about clinical use.

## What has been found on development material

These are the findings on 36 development topics and on controlled prompts, as they stood before the run. Where the confirmatory run tested one of them, the confirmed statement is in the section above. Item 2 was not replicated.
```

<!-- end C07 -->

## C08. README.md lines 37 to 40. Category 3. Importance high.

Quote:

```text
None of the general shapes here is new: a stated rule that loses to a familiar reading, an answer-first structured
format that fails, and a reasoning-first schema that repairs it are all described in earlier work
(`docs/NOVELTY.md`, section 4b). What this project offers is the instance: which rule a medical model applies in
place of the stated one, what that does to decisions when evidence changes, and which part of the remedy is needed.
```

Reason: "which rule a medical model applies in place of the stated one" presents the development account as established although its functional form was not replicated (main report line 186 "NOT replicated", line 264 'verdict': 'no conclusion'); "is needed" goes beyond the licensed sentence "writing the condition is what helps" (line 60), since the reasoning mode with the model card's sampler is also right on 60 of 60 (line 276); and the generic reasoning field placed first scored 64.9 against 63.0 (lines 51 and 9), so "a reasoning-first schema that repairs it" is not what was found for that field.

Replacement:

```text
None of the general shapes here is new. An answer-first structured format that fails, and a schema that puts the reasoning before the answer, are described in earlier work; so is a stated rule that loses to a familiar reading, which is the account development suggested and the confirmatory run did not establish (`docs/NOVELTY.md`, section 4b). What this project offers is the instance, for one small medical model in one 4-bit conversion under one rule with hypothetical patients: at which steps of the derivation the default format goes wrong (H2, H3, H4), what that does to decisions when evidence changes (H1, H5), and which part of the remedy helps. BSRA is 63.0 in the default format, 64.9 with a generic reasoning field before the answer, 79.8 with the numbers side by side without the condition, and 99.8 with each condition written.
```

<!-- end C08 -->

## C09. README.md lines 90 to 96 (the list "Limits that apply to everything here"). Category 4. Importance high.

Quote (the first item of the list; the new items go after the third item, line 94):

```text
- One model (MedGemma 2 E4B) in one 4-bit conversion; the 26B checkpoint could not be run on this hardware.
```

Reason: the list has no item for what the confirmatory run did not confirm or bounds: main report line 186 "NOT replicated" and line 264 'verdict': 'no conclusion' (the same verdict at line 47 of both other-model reports), line 276 (reasoning with the model card's sampler 100.0 at 828 tokens) beside line 278 (v3m 100.0 at 83 tokens), and LEDGER.md lines 1271 to 1273 (three forced restarts).

Replacement (three items added after "- One decision rule, one family of prompts, absolute effects displayed."):

```text
- The exact form of the first comparison found in development (item 2 of the development findings) was not replicated on new controlled numbers. No statement is made about which rule the model applies in place of the stated one, or about another model showing the same pattern: the verdict fixed in advance is "no conclusion" for the main model and for the two other models that were probed.
- The format that writes each condition is not the only way to a correct answer. On a subsample of 60 items the model's reasoning mode with the model card's sampler is also right on 60 of 60, at 828 generated tokens an answer against 83 (reported without a test). Under the format 630 of 632 answers are correct, not all.
- The confirmatory run was interrupted by three forced restarts of the machine while the two other models were probed, and it resumed each time from the rows already stored (`LEDGER.md`). The main model's stages had ended before the first restart.
```

<!-- end C09 -->

## C10. README.md line 32. Category 2. Importance medium.

Quote:

```text
5. With reasoning switched on the model applies the rule (92.5% against 65.0% on 40 items), at 16 times the tokens.
```

Reason: a development number stands where the confirmatory run now reports the same comparison on 60 held-out items, and the held-out numbers qualify "applies the rule" (main report line 275: reasoning decoded greedily 85.0 with 7 answers unfinished at the token limit, 1013 tokens; line 276: with the model card's sampler 100.0, 828 tokens; line 278: v1 68.3 at 52 tokens).

Replacement:

```text
5. In development, with reasoning switched on and greedy decoding the model applied the rule on 40 items (92.5% against 65.0%), at 16 times the tokens. On the held-out subsample of 60 items (reported without a test) the reasoning mode decoded greedily is right on 51 of 60 with 7 answers unfinished at the token limit, at 1,013 generated tokens an answer, and with the model card's sampler on 60 of 60 at 828, against 41 of 60 at 52 tokens for the default format.
```

<!-- end C10 -->

## C11. README.md lines 29 to 30. Category 2. Importance low.

Quote:

```text
3. "Upper limit < requirement" is almost never affirmed, however far the requirement lies above the upper limit,
   although the model answers the same comparison correctly out of context (396 of 396 with neutral names).
```

Reason: the confirmed statement is H3, affirmed for fewer than half of the requirements where it is true, and the held-out share is 11.7% of 944 with 103 of 313 when "insufficient" is the first line of the rule (main report lines 131 to 134), which "almost never" does not describe.

Replacement:

```text
3. In development, "upper limit < requirement" was almost never affirmed, however far the requirement lay above the upper limit, although the model answered the same comparison correctly out of context (396 of 396 with neutral names). On held-out evidence (H3, met) it is affirmed at 11.7% of the 944 requirements where it is true: 103 of 313 when "insufficient" is the first line of the rule, 1 of 329 when it is the second and 6 of 302 when it is the last.
```

<!-- end C11 -->

## C12. README.md line 62 (the layout table). Category 4. Importance low.

Quote (the text of the last cell of the table's last row):

```text
Raw outputs (JSON lines), one file per run; the response cache is not committed
```

Reason: the table names no place for the confirmatory reports, which are now the source of every confirmed number (main report line 1 and LEDGER.md lines 1287 to 1296 name the files).

Replacement (one row added to the table after the `runs/` row):

```text
| `results/` | What each analysis printed. The confirmatory analysis is in `results/confirm_heldout_report_medgemma2-e4b-q4km.txt` (main model) and in two further reports for the models that were only probed |
```

<!-- end C12 -->

## C13. paper/manuscript.md lines 720 to 721 (718 to 719 in the task's numbering), section 8. Category 4. Importance high.

Quote:

```text
_Descriptive, on controlled prompts with no clinical topic (ledger R8). A linear read-out shows that information is
available at a position, not that the model computes or uses it._
```

Reason: the note does not say that the section is development material or that the form the grid was built around failed its replication (main report lines 179 to 186, "NOT replicated"); this is the first place in section 8 where that limitation must now be stated.

Replacement:

```text
_Development material, descriptive. Every analysis in this section was made before the freeze on controlled prompts with no clinical topic (ledger R8), and none was part of the confirmatory run. A linear read-out shows that information is available at a position, not that the model computes or uses it. The grid was built around the form of the first comparison found in development (a lower limit above zero and a requirement below the point estimate). That form was not replicated on the second set of controlled intervals (section 7.5), so what follows describes the model's answers on this grid and is not an account of what the model does on other numbers._
```

<!-- end C13 -->

## C14. paper/manuscript.md lines 759 to 761 (757 to 759 in the task's numbering), section 8. Category 3. Importance medium.

Quote:

```text
One reading of this is
that the comparison contributes to the answer but the conventional reading alone already puts "true" far above
"false"; these data do not separate that account from others, and we do not claim it.
```

Reason: "the conventional reading" is used as the name of something the model has, which is the development account whose functional form was not replicated (main report line 186 "NOT replicated"); the sentence disclaims the reading of the log-odds but not the account it rests on.

Replacement:

```text
One reading of this is that the comparison contributes to the answer but something else in the prompt already puts "true" far above "false" on these cells (in development, a lower limit above zero together with a requirement below the point estimate). These data do not separate that account from others, the confirmatory run did not replicate the form it rests on (section 7.5), and we do not claim it.
```

<!-- end C14 -->

## C15. paper/manuscript.md lines 727 to 730 (725 to 728 in the task's numbering), section 8. Category 4. Importance medium.

Quote:

```text
On this grid the model answers "true" at 89.6% of the cells with a lower limit above zero and a requirement below
the point estimate, at 8.9% of those with the requirement at or above it, and at none with a lower limit at or
below zero; its answer equals "lower limit above zero and requirement below the point estimate" at 93.9% of the
cells and the stated rule at 74.6%.
```

Reason: these development shares describe the same functional form that the second controlled set did not replicate (main report line 179: slope on the point estimate {0: 0.81, 1: 0.71, 2: 1.0}; line 181: gate '3': [3, 12], '5': [4, 6]), and the paragraph does not say so; the numbers themselves stay.

Replacement (the sentence stays; this is added after it):

```text
These are shares on a development grid in the style of the first controlled set. On the second controlled set the same form did not meet its pre-specified conditions: the slope of the change point on the point estimate was 0.81, 0.71 and 1.00 by order of the rule's lines where at least 0.8 in each was needed, and at lower limits 3 and 5 the wrong affirmations were not complete (3 of 12 and 4 of 6 probes; section 7.5).
```

<!-- end C15 -->

## C16. paper/manuscript.md line 779 (777 in the task's numbering), section 8, the patching paragraph. Category 3. Importance low.

Quote:

```text
So what decides the answer reaches this position between layers 18 and 30.
```

Reason: the two donors differ from their recipients only in the two quantities of the development form (the sign of the lower limit, and the point estimate against the requirement), so "what decides the answer" takes that form as the account of the answer, and the form was not replicated (main report line 186 "NOT replicated").

Replacement:

```text
So on this grid, whatever makes these two kinds of donor answer "false" reaches this position between layers 18 and 30.
```

<!-- end C16 -->
