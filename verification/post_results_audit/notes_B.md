# Notes B: audit of paper/manuscript.md lines 250 to 630 (sections 4, 5 and 6) against the confirmatory reports

Auditor B, 2026-12-11. Read-only on the repository; this file is the only one written.

Sources read in full: `results/confirm_heldout_report_medgemma2-e4b-q4km.txt` (288 lines, "main report" below),
`results/confirm_heldout_report_medgemma2-e4b-udq4kxl.txt` and `results/confirm_heldout_report_gemma4-e4b-udq4kxl.txt`
(48 lines each), `LEDGER.md` lines 988 to 1062 (freeze, start) and 1165 to 1392 (three restarts, end and analysis),
`docs/PROTOCOL.md` (all), `paper/tables_heldout.md` (all), `paper/manuscript.md` sections 4, 5, 6 and 7 and lines 1 to 76.

**Line numbers.** They are those of the task: section 4 begins at line 250 and section 6.9 ends at line 629. The
manuscript was edited by someone else while this audit ran (a longer draft note at 00:14, then the introduction at
00:22), which moved sections 4 to 6 down by 2 and then by 16 lines without changing their text. Find each passage by
its quote, not by its number. Quotes keep the manuscript's own line breaks so that an exact multi-line search finds them.

Categories: 1 conflicts with a report; 2 superseded; 3 states as established what the run did not confirm or did not
test; 4 incomplete without a confirmatory result.

Findings are in order of importance.

## B1. Section 6.9, lines 619 to 629. Category 2. Importance: high

Quote (the whole section):

```text
### 6.9 What the development material does not establish

- Anything on held-out topics, or on a second set of controlled values. Both are in the confirmatory protocol.
- That the default format's failure is specific to statistics or to medicine. An answer-first object under a
  grammar is a weak configuration in general (section 2). The neutral-name control of section 6.5 and the wording
  arms of the controlled intervals speak to this in part; the base model is probed in the confirmatory run.
- What the earlier evidence and the model's own earlier answer do when they are in the context, beyond one
  rehearsal on 144 patients (section 6.8). Every other result above is from prompts that show one version of the
  evidence.
- Why. Sections 6.3 to 6.5 describe what the answer depends on, not how the model computes it.
- That the pattern holds at full precision or in the larger checkpoint.
```

Reason: three of the five points speak of the held-out topics, the second controlled set, the base model's probes
and the history in context as still to come, and the last speaks of "the pattern" as a settled thing, while the main
report now prints "criterion ... MET" for H1 to H5 (lines 34, 129, 133, 65, 148), "NOT replicated" for the second
controlled set (line 186) and the verdict 'no conclusion' (line 264; line 47 of each of the two other reports).

Replacement:

```text
### 6.9 What the development material does not establish

- Anything on held-out topics, or on a second set of controlled values. Both were run once under the frozen
  protocol and are reported in section 7. On held-out topics the primary hypothesis and the four secondary
  hypotheses were met (sections 7.2 to 7.4).
- The functional form of section 6.3 on any numbers but those of the first controlled set. The pre-specified
  replication on the second set was not met (section 7.5): the slope of the change point on the point estimate
  was 0.81, 0.71 and 1.00 in the three orders of the rule's lines, where at least 0.8 in each was needed, and the
  gate held at lower limits at and below zero and at 0.3 and 1.5 and failed at 3 and 5 (3 of 12 and 4 of 6 probes
  affirmed). A change point that follows the point estimate one for one in every order, and a gate that is all or
  nothing for every lower limit above zero, are therefore not confirmed. What the confirmatory run supports about
  the first comparison is H2 as registered, on real evidence (section 7.3).
- That the default format's failure is specific to statistics or to medicine. An answer-first object under a
  grammar is a weak configuration in general (section 2). The neutral-name control of section 6.5 and the wording
  arms of the controlled intervals speak to this in part. The base model and a second conversion of the medical
  model were probed in the confirmatory run, and by the protocol's definition the verdict for each of them, as for
  the main model, is "no conclusion" (section 7.6): nothing is said here about what another model does.
- What the earlier evidence and the model's own earlier answer do when they are in the context, beyond one
  rehearsal on 144 patients (section 6.8). Every other result above is from prompts that show one version of the
  evidence. The confirmatory counterpart is H5 (section 7.4), for one update in one context window.
- Why. Sections 6.3 to 6.5 describe what the answer depends on, not how the model computes it, and the
  confirmatory run does not change that.
- Anything at full precision, in the larger checkpoint or about clinical use. Every result in this section and
  in section 7 is for one small model in one 4-bit conversion, under one rule, with hypothetical patients.
```

## B2. Section 6.3, lines 469 to 473 (the end of the section). Category 3. Importance: high

Quote:

```text
In this wording the model's answer to "is the lower limit at or
above the requirement" is, to within a few probes, "the interval excludes zero and the requirement is below the
point estimate" (figure 2). Showing only the interval, with no point estimate anywhere in the prompt, keeps the gate
at zero and does not move the change of answer to the lower limit; it then follows something between the middle and
the upper part of the interval, not consistently.
```

Reason: the first sentence states the functional form in the present tense and for the wording as a whole, and the
section ends there, while the replication of exactly this form on the second set reads "slope on the point estimate
at least 0.8 in each order: NOT met", "gate: ... NOT met" and "NOT replicated" (main report lines 179 to 186).

Replacement (the two sentences limited to the first set, then a new closing paragraph of section 6.3):

```text
On this first set of controlled intervals, in this wording, the model's answer to "is the lower limit at or above the requirement" was, to within a few probes, "the interval excludes zero and the requirement is below the point estimate" (figure 2). Showing only the interval, with no point estimate anywhere in the prompt, kept the gate at zero and did not move the change of answer to the lower limit; it then followed something between the middle and the upper part of the interval, not consistently.

_On new controlled numbers._ The protocol fixed four conditions for a replication of this form on a second set of controlled intervals, and the replication was not met (section 7.5). The slope of the change point on the point estimate was 0.81, 0.71 and 1.00 in the three orders of the rule's lines, where at least 0.8 in each was needed. The gate held at lower limits at and below zero, where no probe was affirmed, and at 0.3 and 1.5 (21 of 21 and 18 of 18 probes affirmed), and failed at 3 and 5 (3 of 12 and 4 of 6). The two other conditions were met: the slope on the upper limit was -0.09, -0.13 and -0.10, and the mean distance of the change point from the point estimate 0.98 points. The one-for-one slope in every order and the all-or-nothing gate for every lower limit above zero are therefore findings on the first set of numbers and are not confirmed. What the confirmatory run supports about this comparison is H2 on real evidence (section 7.3): it is wrongly affirmed at 75.5% of the requirements between the lower limit and the point estimate when the lower limit is above zero, at 30.4% of those between the point estimate and the upper limit, and at 0.2% of the first kind when the lower limit is not above zero.
```

## B3. Section 5, paragraph "Model", lines 316 to 317. Category 3. Importance: high

Quote:

```text
They separate what belongs to one conversion file, and what belongs to the medical tuning,
from what belongs to the architecture; no comparison made here can exclude 4-bit conversion as such.
```

Reason: "They separate" states as done what the run did not deliver: the verdict printed for each of the two other
models is 'no conclusion' with 'replication_conditions_hold': False (line 47 of the second conversion's report and of
the Gemma 4 report), and protocol section 2 allows a reading only for "same pattern" or "applies the rule".

Replacement:

```text
They were included to separate what belongs to one conversion file, and what belongs to the medical tuning, from what belongs to the architecture, by verdicts that the protocol defined before the run. The verdict for each of them is "no conclusion" (section 7.6), so they separate none of these, and no comparison made here can exclude 4-bit conversion as such.
```

## B4. Section 6.8, "Two controls on the remedy's parts", lines 616 to 617. Category 2. Importance: high

Quote:

```text
If the second controlled set bears that out, the two failures
have different sources: the first belongs to the form of the task, the second to its clinical wording.
```

Reason: the sentence waits for the second controlled set, which has been run, and its numbers are printed as
"reported" with no verdict of this kind: wording arm neutral, comparison b "affirmed where true [404, 480]" and slope
on the point estimate "{0: 0.17, 1: 0.17, 2: 0.21}" with "the four conditions do not all hold here" (main report
lines 168 to 176), against "[13, 480]" in the benchmark's wording (line 187).

Replacement:

```text
The second controlled set has since been run (section 7.5; these numbers are reported without a test). In the manufacturing frame the second comparison is affirmed where it is true at 404 of 480 probes, against 13 of 480 in the benchmark's wording, 0 of 480 with the first boolean renamed, 0 of 480 with its definition written with ">=" and 114 of 480 with the two booleans asked in the other order. The first comparison is wrongly affirmed in the manufacturing frame as well when the lower limit is above zero (21 of 21, 18 of 18, 3 of 12 and 6 of 6 probes at lower limits 0.3, 1.5, 3 and 5, and none at or below zero), but its change point does not follow the point estimate there (slope 0.17, 0.17 and 0.21 in the three orders of the rule's lines). That the two failures have different sources, the first in the form of the task and the second in its clinical wording, remains a reading of descriptive numbers and is not a confirmed result.
```

## B5. Section 6.8, "Staleness without memory", lines 601 to 605. Category 3. Importance: high

Quote:

```text
It is recomputed from the revised evidence
by a rule that does not register what changed: a withdrawal that moves the lower limit below the requirement while
the effect stays "significant" leaves the substitute rule's answer where it was. With the earlier evidence, the
model's own earlier answer and the update notice in one context the default format is not worse (BSRA 66.1 against
61.8; 13 of 43 wrong, again all equal to its earlier answer), and v3m is right on all 144, as it is fresh.
```

Reason: "the substitute rule" and an effect that "stays significant" are used as the established account of what
the model computes, and that account is the functional form whose replication reads "NOT replicated" (main report
line 186) with the pattern verdict 'no conclusion' (line 264); the held-out counterpart of the count is printed at
line 105 ("v1: affected {'n': 202, 'correct': 137, 'kept the earlier decision': 59, 'changed to another wrong
decision': 6").

Replacement:

```text
On the development account of section 6.3 it is recomputed from the revised evidence by a rule that does not register what changed: a withdrawal that moves the lower limit below the requirement while the interval still excludes zero would leave that rule's answer where it was. That account was not replicated on new controlled numbers (section 7.5), so it is an explanation offered for the development items and is not established. With the earlier evidence, the model's own earlier answer and the update notice in one context the default format is not worse on the development topics (BSRA 66.1 against 61.8; 13 of 43 wrong, again all equal to its earlier answer), and v3m is right on all 144, as it is fresh. On the held-out items, of the 202 decisions that should change the default format has 137 right from separate prompts, 59 equal to the decision it gave for the earlier evidence and 6 changed to another wrong decision (reported without a test; `paper/tables_heldout.md`); the result with the history in context is in section 7.4.
```

## B6. Section 6.7, last paragraph, lines 560 to 563. Category 4. Importance: medium

Quote:

```text
The
confirmatory run answers that with two controls on every held-out item, the same format with the numbers side by
side and no condition, and the default object with a free-text reasoning field in front, and with a free-form
answer and the model's reasoning mode on a subsample.
```

Reason: the paragraph poses the question of the active ingredient and says only that the run answers it; the
answer is printed: "v3m minus control: by cluster 20.0 (15.9 to 23.6) | by review 20.0 (16.0 to 24.3)", "v3m minus
generic: by cluster 34.9 (29.8 to 39.4) | by review 34.9 (29.7 to 39.9)" and both sentences "LICENSED" (main report
lines 47, 54, 59 and 60).

Replacement:

```text
The confirmatory run answered that with two controls on every held-out item, the same format with the numbers side by side and no condition, and the default object with a free-text reasoning field in front, and with a free-form answer and the model's reasoning mode on a subsample. On the 632 held-out items the BSRA is 99.8 under v3m, 79.8 with the numbers side by side, 64.9 with the reasoning field and 63.0 in the default format. The difference between v3m and the numbers side by side is 20.0 points (95% interval 15.9 to 23.6 by evidence cluster, 16.0 to 24.3 by source review), and between v3m and the reasoning field 34.9 points (29.8 to 39.4, 29.7 to 39.9). Both further sentences of H1 are licensed: format v3m is more accurate than a generic reasoning field, and writing the condition is what helps (section 7.2). The subsample is reported without a test in section 7.7.
```

## B7. Section 6, the note under the heading, line 386. Category 2. Importance: medium

Quote:

```text
They guided the design and are not confirmed.
```

Reason: written when no confirmatory result existed; the main report now prints "MET" for the criteria of H1 to H5
(lines 34, 129, 133, 65, 148) and "NOT replicated" for the controlled replication (line 186), so "are not confirmed"
is superseded in both directions and the section gives the reader no way to tell which findings were confirmed.

Replacement:

```text
They guided the design and are not themselves confirmatory results. The confirmatory run on held-out topics is reported in section 7: the primary hypothesis and the four secondary hypotheses were met, and the pre-specified replication of the functional form of section 6.3 on a second set of controlled intervals was not (section 7.5). The counterparts of sections 6.1 and 6.2 are in sections 7.2 and 7.3, of section 6.3 in sections 7.3 (H2) and 7.5, of section 6.4 in section 7.3 (H3), and of sections 6.6 to 6.8 in sections 7.2, 7.4, 7.5 and 7.7; section 6.5 has none. Where a statement here has a counterpart there, the counterpart is the result.
```

## B8. Section 6.8, "The grammar is not the cause", line 597. Category 2. Importance: medium

Quote:

```text
Ten items settle nothing; the confirmatory run has sixty.
```

Reason: speaks of the sixty-item subsample as still to come; it is printed: "unconstrained decision correct 66.7
(56.0 to 77.0)", "the same items, structured formats: v1 68.3 (54.3 to 78.5)", free-form 93.3, reasoning 85.0 with 7
unfinished, model card sampler 100.0, and the counts 40, 41, 56, 51, 60 and 60 of 60 in the cost table (main report
lines 274 to 287).

Replacement:

```text
Ten items settle nothing. On the sixty items of the confirmatory subsample (section 7.7; reported without a test) the default object without a grammar is right on 40 and under its grammar on 41, the free-form explanation with reasoning mode off on 56, reasoning mode decoded greedily on 51 with 7 answers unfinished at the token limit, reasoning mode with the model card's sampler on 60, and v3m on 60.
```

## B9. Section 6.2, last sentence, lines 436 to 438. Category 2. Importance: medium

Quote:

```text
In
its default structured format, then, on these items the model recomputing a decision from revised evidence is not
distinguishable from one that never changes its decision.
```

Reason: a conclusion about the default format drawn from 144 development items (BSRA 47.9 beside 50.0 for never
changing) where the confirmatory number now exists and differs: "BSRA: by cluster 63.0 (58.0 to 67.1) | by review
63.0 (58.4 to 67.5)" beside "never change ... BSRA 50.0" and "always insufficient ... BSRA 56.3" (main report lines
9, 27 and 29); that comparison carries no test, so the replacement gives the numbers and draws no verdict.

Replacement:

```text
In its default structured format, then, on these 144 development items the model recomputing a decision from revised evidence is not distinguishable from one that never changes its decision. That is a statement about these items only. On the 632 held-out items the default format's BSRA is 63.0 (95% interval 58.0 to 67.1 by evidence cluster, 58.4 to 67.5 by source review), beside 50.0 for never changing and 56.3 for always answering "insufficient", the best answer that needs no model (section 7.2; reported without a test). Among the 363 held-out items whose earlier answer was correct, revision is 49 of 108 and preservation 237 of 255, and 88 of the 94 affected items whose earlier answer was wrong are right from a wrong start.
```

## B10. Section 6.6, last sentence, lines 513 to 514. Category 3. Importance: medium

Quote:

```text
The rule is within the model's ability; the default's errors are not a
failure to understand it.
```

Reason: a general conclusion from 40 development items, under a heading that says the reasoning mode "applies the
rule"; the confirmatory subsample is reported without a test and its greedy arm is weaker than in development:
"reasoning decision correct 85.0 (72.0 to 93.9); unfinished at the token limit 7; invalid 7; generated tokens per
answer 1013" and "reasoning, model card sampler decision correct 100.0 ... generated tokens per answer 828" (main
report lines 275 and 276).

Replacement:

```text
On these items the rule is within the model's ability, and the default's errors are not a failure to understand it. On the sixty items of the confirmatory subsample (section 7.7; reported without a test) reasoning mode decoded greedily is right on 51, with 7 answers unfinished at the token limit, and with the model card's sampler on 60, at 1,013 and 828 new tokens per answer against 52 for the default format, which is right on 41.
```

## B11. Section 6.4, first paragraph, line 479. Category 3. Importance: low

Quote:

```text
It is affirmed only under the orders that list "insufficient" first.
```

Reason: a general statement in the present tense; in the held-out sweep "only" does not recur: H3, "by line on
which 'insufficient' stands: {'first': '103/313', 'last': '6/302', 'second': '1/329'}" (main report line 134).

Replacement:

```text
On development material it is affirmed only under the orders that list "insufficient" first. In the held-out sweep (H3, section 7.3; the counts by line are in the report) it is affirmed at 103 of the 313 requirements where it is true and "insufficient" stands on the first line of the rule, at 1 of 329 where it stands on the second and at 6 of 302 where it stands on the last.
```

## B12. Section 6.8, "The model sees the change", lines 609 to 610. Category 2. Importance: low

Quote:

```text
What fails is
not noticing that the evidence changed, nor reading the revised numbers, but applying the rule to them.
```

Reason: a general conclusion from 36 development scenarios where the counterpart on 158 held-out scenarios is
printed: "real changes recognised 128 of 128; controls recognised as no change 28 of 30" and "kind of change named
correctly 156 of 158" (main report lines 268 and 271) and "v1: {'comparison b': 191, 'comparison a': 51, 'numbers':
2, 'decision': 1}" (line 109).

Replacement:

```text
What fails on these topics is not noticing that the evidence changed, nor reading the revised numbers, but applying the rule to them. The held-out counterpart is reported without a test (section 7.7): 128 of 128 real changes and 28 of 30 control notices are recognised and the kind of change is named in 156 of 158, and of the default format's wrong answers 191 fail first at comparison b, 51 at comparison a, 2 at the numbers and 1 at the decision (section 7.3).
```

## B13. Section 6.8, "A generic reasoning field is not the remedy here", lines 590 to 591. Category 2. Importance: low

Quote:

```text
The written condition,
which puts each condition of the rule with its numbers in the answer before it is evaluated, removes the failure.
```

Reason: a general statement from the 144 patients of the rehearsal where the confirmatory counterpart is two
licensed sentences: "format v3m is more accurate than a generic reasoning field: LICENSED" and "writing the condition
is what helps: LICENSED" (main report lines 59 and 60).

Replacement:

```text
On these items the written condition, which puts each condition of the rule with its numbers in the answer before it is evaluated, removes the failure. The held-out counterparts of both contrasts are licensed sentences of H1 (section 7.2): format v3m is more accurate than a generic reasoning field, and writing the condition is what helps.
```

## B14. Section 5, "Confirmatory design", lines 344 to 345. Category 4. Importance: low

Quote:

```text
The held-out topics (159 topics in 101 evidence clusters) were used once, under a protocol
frozen beforehand.
```

Reason: no sentence of sections 4 and 5 is contradicted by the restarts, but "used once" is the only description of
how the run went and it is silent on them: the closing ledger entry records that "the two other models' blocks were
interrupted by three forced restarts of the machine ... and resumed each time: the runner was started four times in
all" (LEDGER.md lines 1271 to 1274), and line 6 of each of the two other reports carries the gate time of a resumed
block (18:04:54 and 23:53:53). Section 7.1 does not mention the restarts either (outside this part).

Replacement:

```text
The held-out topics (159 topics in 101 evidence clusters) were used in one run, under a protocol frozen beforehand. Every stage resumes after an interruption from the rows already stored, and no stored row is replaced or regenerated. The run was interrupted in this way three times, by forced restarts of the machine during the probe stages of the two other models, and resumed each time; the main model's stages were complete before the first restart (ledger, entries of 2026-12-10).
```

## B15. Section 5, "Confirmatory design", lines 350 to 352. Category 1. Importance: low

Quote:

```text
on real
evidence the first comparison is wrongly affirmed for most requirements between the lower limit and the point
estimate, for fewer than half of those above it, and more often than when the interval includes zero (H2);
```

Reason: H2 is now confirmed, so this wording is read as the result, and it leaves out the condition under which the
first two shares are defined: "p_in: lower limit above zero, requirement between lower limit and point estimate" and
"p_out: lower limit above zero, ..." (main report lines 122 and 123); without it the first clause also covers the 421
thresholds of the gate group, of which 1 is affirmed (line 121). The licensed sentence of protocol section 6 begins
"in intervals that exclude zero".

Replacement:

```text
on real evidence, in intervals that exclude zero, the first comparison is wrongly affirmed for most requirements between the lower limit and the point estimate, for fewer than half of those above it, and more often than in intervals that include zero (H2);
```

## B16. Section 4, "Split", lines 295 to 297. Category 1. Importance: low

Quote:

```text
The split is safe for being too coarse,
but an interval that resamples such clusters depends heavily on one of them, so every confirmatory interval is
given twice, with clusters and with the 157 source reviews as the unit, and a conclusion requires both.
```

Reason: a matter of precision in a description of procedure: the main report gives two intervals for every quantity
that enters a criterion and one, by evidence cluster, for the conditional, sensitivity, standardised and subsample
quantities (lines 13, 40, 87 and 274), as protocol section 7 provides, so "every" says more than was done.

Replacement:

```text
The split is safe for being too coarse, but an interval that resamples such clusters depends heavily on one of them, so every interval that enters a confirmatory criterion, and every interval of a headline quantity, is given twice, with clusters and with the 157 source reviews as the unit, and a conclusion requires both. Sensitivity, conditional, standardised and subsample intervals are descriptive and are given by evidence cluster only.
```

<!-- end of notes B -->
