# Final review: hand-written text that states or uses confirmatory results

Scope: `paper/manuscript.md` status paragraph (lines 3 to 9), section 1, every sentence of sections 2 to 6 and 8 that
mentions held-out, confirmatory, "section 7", H1 to H5 or the replication, section 9 whole; `README.md` whole;
`docs/LIMITATIONS.md` whole. Section 7 and the abstract are generated and are not in this part.

Sources of truth read in full before any finding: `results/confirm_heldout_report_medgemma2-e4b-q4km.txt` (288 lines),
`results/confirm_heldout_report_medgemma2-e4b-udq4kxl.txt` (48 lines), `results/confirm_heldout_report_gemma4-e4b-udq4kxl.txt`
(48 lines). "Report" below means the main model's report unless a tag is given.

Kinds: 1 a held-out number no report prints; 2 a number that differs from the report; 3 a sentence that states as a
confirmed result something the reports do not license; 4 a statement of what was tested or how that contradicts the
report or `docs/PROTOCOL.md`.

Read-only review: nothing but this file was written.

## Problems (appended as found)

### F1. `docs/LIMITATIONS.md`, line 4. Kind 4. Importance high.

Quote:

```text
Status as of 2026-12-09: development complete, confirmatory run not yet made.
```

Reason: the main report's line 4 reads "confirmatory stages of the main model complete", and the same file reports the
run's results from line 72 on, so the status line still speaks of the run as pending.

Corrected:

```text
Status as of 2026-12-11: development complete; the confirmatory run was made once under the frozen protocol and
analysed by the frozen analysis. H1 to H5 were met; the pre-specified replication of the functional form was not.
```

### F2. `docs/LIMITATIONS.md`, lines 10 to 12. Kind 3. Importance high.

Quote:

```text
A
  second conversion of the same model and the base model are probed, which shows whether a finding depends on one
  conversion file or on the medical tuning; it does not show what full precision does.
```

Reason: the pattern line of all three reports gives the verdict 'no conclusion' (main report line 264, line 47 of each
of the two others), so the probes do not show whether a finding depends on one conversion file or on the medical
tuning; `paper/manuscript.md` lines 983 to 986 say so.

Corrected:

```text
A
  second conversion of the same model and the base model were probed in the default format, to show whether a finding
  depends on one conversion file or on the medical tuning. They do not show it: by the protocol's definition the
  verdict for both is "no conclusion", because the replication conditions hold in neither, and no statement that
  another model shows the same pattern is made. Nor do the probes show what full precision does.
```

### F3. `docs/LIMITATIONS.md`, lines 16 to 17. Kind 4. Importance low.

Quote:

```text
and reasoning mode, the recommended sampler,
  the unconstrained answer, a free-form answer and a generic reasoning field are measured on a subsample.
```

Reason: the generic reasoning field (v1r) was run on all 632 items and its contrast is the second licensed sentence of
H1 (main report lines 50 to 54 and 59; protocol section 4, "Fresh, generic remedy", 632 calls); only the four other
ways are on the 60-item subsample (line 273).

Corrected:

```text
and reasoning mode, the recommended sampler,
  the unconstrained answer and a free-form answer are measured on a subsample of 60 items (reported without a test);
  a generic reasoning field is measured on every item, with its contrast registered under H1.
```

### F4. `docs/LIMITATIONS.md`, lines 22 to 24. Kind 4. Importance low.

Quote:

```text
The findings are what it does
  instead of the rule and what removes it. How much of the failure belongs to the grammar, to the object or to the
  order of its fields rests on 60 held-out items per comparator, reported without a test.
```

Reason: the comparator for the order of fields (the reasoning field in front) and the control format were run on all
632 items with contrasts registered under H1 (main report lines 43 to 55; protocol section 10), only the unconstrained
and free-form answers rest on 60 items (line 273), and "what it does instead of the rule" reads as a substitute rule,
which line 186 ("NOT replicated") leaves unestablished.

Corrected:

```text
The findings are at which requirements
  its two comparisons fail (H2 to H4) and which change of format removes the failure (H1 and its further sentences).
  How much of the failure belongs to the grammar or to the object rests on 60 held-out items per comparator, reported
  without a test; the order of its fields (a reasoning field in front) and the written condition against the numbers
  alone were compared on all 632 items, each with a contrast registered under H1.
```

### F5. `docs/LIMITATIONS.md`, lines 42 to 44. Kind 4. Importance medium.

Quote:

```text
so chains of updates and reversals are evaluated only by recomputation at their
  final version, not as revision in context.
```

Reason: no run evaluated them at all: the main report's table by kind of update (lines 90 to 99) holds only the ten
kinds with a single update, protocol section 3 says "Scenarios with several updates are not part of this run", and
`docs/COVERAGE.md` row G says of the reversal scenarios "They are not run".

Corrected:

```text
so chains of updates and reversals were not run (protocol section 3: scenarios with several updates are not part of
  the run; `docs/COVERAGE.md`, row G).
```

### F6. `docs/LIMITATIONS.md`, lines 103 to 104. Kind 3. Importance medium.

Quote:

```text
- The findings are instances of known classes: a stated rule that loses to a familiar reading, an answer-first
  structured format that fails, a reasoning-first schema that repairs it.
```

Reason: "a stated rule that loses to a familiar reading" gives the substitute reading as a finding although the form
it rests on is "NOT replicated" (main report line 186), and "a reasoning-first schema that repairs it" is not what the
run found: the generic reasoning field scored 64.9 beside 63.0 for the default (lines 51 and 9) and the second
licensed sentence (line 59) is that the written condition is more accurate than it.

Corrected:

```text
- The findings are instances of known classes: an answer-first structured format that fails, and text written before
  the answer that repairs it. The generic member of the second class, a reasoning field before the object, did not
  repair it here (BSRA 64.9 beside 63.0 for the default); writing each condition did (99.8). A stated rule that loses
  to a familiar reading is a third known class; an instance of it is claimed only as far as H2 and H3 reach, because
  the exact reading found in development was not replicated.
```

### F7. `README.md`, lines 80 to 82. Kind 3. Importance low.

Quote:

```text
None of the general shapes here is new: a stated rule that loses to a familiar reading, an answer-first structured
format that fails, and a reasoning-first schema that repairs it are all described in earlier work
(`docs/NOVELTY.md`, section 4b).
```

Reason: the same two points as F6: the familiar-reading account is "NOT replicated" (main report line 186), and the
reasoning-first schema of the earlier work did not repair the format on held-out items (v1r 64.9 beside v1 63.0 and
v3m 99.8; lines 51, 9 and 18).

Corrected:

```text
None of the general shapes here is new: a stated rule that loses to a familiar reading, an answer-first structured
format that fails, and text written before the answer that repairs it are all described in earlier work
(`docs/NOVELTY.md`, section 4b). The first is claimed here only as far as H2 and H3 reach, since the exact reading
found in development was not replicated, and the generic reasoning-first schema of that work did not repair the
format here (BSRA 64.9 beside 63.0 for the default and 99.8 for the written condition).
```

### F8. `paper/manuscript.md`, line 946 (section 9.1, "What kind of remedy this is"). Kind 3. Importance medium.

Quote:

```text
The model can therefore apply the rule.
```

Reason: the sentence rests on the 60-item subsample, which the report gives without a test (lines 273 to 278), and on
the third licensed sentence (line 61), of which protocol section 6 says "It does not say that the model applies the
rule's own comparison: in v3m the boolean follows an inequality the model has just written".

Corrected:

```text
The model's decisions can therefore follow the rule: under the written-condition format more than 90% do, among those
that should change and among those that should not (the third licensed sentence), and so do all 60 sampled
reasoning-mode answers of the subsample (no test). This is a statement about decisions: it does not say that the model
applies the rule's own comparison, since in the written-condition format the boolean follows an inequality the model
has just written and may be no more than its evaluation (protocol section 6).
```

### F9. `paper/manuscript.md`, lines 946 to 947 (section 9.1, the next sentence). Kind 3. Importance low.

Quote:

```text
writing the condition elicits it at the default format's cost.
```

Reason: the cost table (main report lines 115 to 116, marked descriptive) supports this for generated tokens per
correct decision only (84.0 against 85.1); each answer has 83.7 generated tokens against 52.1 and a median of 7.4
seconds against 4.6.

Corrected:

```text
writing the condition does, at no more generated tokens per correct decision (84 against 85), though each answer is
longer (84 generated tokens against 52; descriptive).
```

### F10. `paper/manuscript.md`, lines 953 to 954 (section 9.1, "Revision in context"). Kind 3. Importance low.

Quote:

```text
The default format scored the same with the history in context as
without it (BSRA 64.3 and 63.0; reported, no test)
```

Reason: the report gives a paired difference of 1.3 points with a 95% interval of -1.6 to 4.5 by cluster and -1.3 to
4.2 by review, without a test (lines 150 to 152), which does not establish "the same".

Corrected:

```text
The default format's BSRA was 64.3 with the history in context and 63.0
without it (sequential minus fresh 1.3 points, 95% interval -1.6 to 4.5 by evidence cluster and -1.3 to 4.2 by source
review; reported, no test)
```

### F11. `paper/manuscript.md`, lines 956 to 957 (section 9.1, "Revision in context"). Kind 3. Importance medium.

Quote:

```text
In this setting, then, the errors arise at the comparison whether or not the history is shown; missing the change
is not what goes wrong.
```

Reason: the report gives the first failing step for the fresh condition only (line 109) and no step-level result for
the sequential condition (lines 137 to 164; nor do `paper/tables_heldout.md` or the stored summary), where all 62
wrong answers on affected items equal the earlier reference decision (line 157); the sentence is a reading of counts
reported without a test and is not marked as one.

Corrected:

```text
In this setting, then, the default format's wrong answers on decisions that should change look alike with and without
the history (reported, no test). In fresh prompts, where no earlier answer is shown, its wrong answers fail first at a
comparison in 242 of 245 cases (section 7.3), and asked directly the model recognised every notice that changed the
evidence. At which step the answers given with the history in context fail was not analysed, so that those errors too
arise at the comparison, and not from keeping the earlier answer, is a reading of these counts and not a result.
```

### F12. `paper/manuscript.md`, line 935 (section 9.1, "What was not confirmed"). Kind 3. Importance low.

Quote:

```text
Their probes are low at the same two steps (section 7.6).
```

Reason: both other reports give the verdict 'no conclusion' (line 47 of each) and protocol section 2 fixes that in
that case no conclusion is drawn, so a statement of likeness ("the same two steps") should be replaced by the reported
numbers; the sentence after it already calls it a description, so this is a matter of wording and a judgement call.

Corrected:

```text
Reported without a test (section 7.6): in their default-format probes of the held-out items comparison a is correct
at position A in 11.7% (second conversion) and 8.3% (base model), beside 21.7% for the main model, and comparison b
at position C in 15.3% and 4.8%, beside 20.5%.
```

### F13. `paper/manuscript.md`, lines 36 to 38 (section 1). Kind 3. Importance medium.

Quote:

```text
MedGemma 2, the open-weight
medical model released in December 2026, reads the revised numbers correctly and applies the rule faithfully to its
own intermediate results. What it gets wrong, in a default structured format, is the comparison in between.
```

Reason: the finding is stated of "MedGemma 2" although every answer in the report comes from one 4-bit conversion of
the E4B size (line 1, model medgemma2-e4b-q4km), and the introduction names neither the size nor the conversion
anywhere; the two step statements are the descriptive rates of line 107 (numbers read 99.5, decision follows own
comparisons 99.8), which the protocol reports without a test, yet the sentence follows "tested once on held-out
topics".

Corrected:

```text
MedGemma 2, the open-weight
medical model released in December 2026, was run here in its E4B size in one 4-bit conversion. In a default structured
format it reads the revised numbers correctly in 99.5% of its held-out answers, and its decision follows from its own
two comparisons in 99.8% (both reported without a test). What it gets wrong is the comparison in between.
```

### F14. `paper/manuscript.md`, lines 73 to 74 (section 1, contribution 2). Kind 3. Importance low.

Quote:

```text
The numbers are read correctly and the decision follows from the model's own
   comparisons;
```

Reason: the item is headed "A finding, confirmed on held-out topics", but these two statements are step measures that
the report gives without a criterion (line 107: 99.5 and 99.8); only the comparisons have hypotheses (H2 to H4, lines
121 to 133 and 63 to 65), and protocol section 1 lists this finding (F1) as "reported".

Corrected:

```text
The numbers are read correctly and the decision follows from the model's own
   comparisons (99.5% and 99.8% of the default format's held-out answers; reported without a test);
```

## Checked and found consistent

**Numbers about the held-out run traced to a report line** (rounding to the shown precision, and counts that follow by
exact arithmetic, allowed): about 225 in `paper/manuscript.md` (status paragraph 0; section 1: 28; section 2: 19;
section 3: 1; section 4: 4; section 5: 10; section 6: 90; section 8: 5; section 9.1: 58; section 9.2: 12), about 50
in `README.md`, about 27 in `docs/LIMITATIONS.md`. None is untraceable (kind 1) and none differs from a report
(kind 2). Derived counts checked by arithmetic: 242 of 245 (191 + 51 of 632 - 387), 59 of 65 and 59 of 62 (202 - 137,
202 - 140), 0 of 105 (five lower limits of 21 probes), "about ten times the tokens" (828 against 83), "two of its four
conditions".

**Interval levels, units and test or no test** (kind 4), against protocol sections 6 and 7: every interval quoted in
this part is a 95% interval of H1 or of a headline quantity and is given by evidence cluster and by source review; no
98.75% interval is quoted in this part; H2 to H5 are described as judged at 0.625%; every "reported without a test"
label in this part (lines 490, 583, 673, 688, 694, 703, 946, 954 of the manuscript; README lines 72 and 145) sits on a
quantity that protocol section 6 lists under "Reported without a test". The only disagreements are F3 to F5.

**Licensed sentences.** H1 and its three further sentences, H2, H3, H4 and H5 are stated as confirmed and nothing else
is, except as listed above. The replication is stated as not met wherever it is mentioned (manuscript lines 7 to 8,
50, 76, 138, 168, 246, 283, 433, 530, 683, 719, 829, 840, 875, 925, 1011; README lines 37 and 60; LIMITATIONS line
72), the significance reading is disclaimed wherever it appears in the manuscript, and the verdict "no conclusion" is
given for all three models (manuscript lines 357, 729, 934, 984, 1014; README line 40) except in F2.

**Pending wording.** A search of the three files for "not yet", "pending", "will be", "to be", "awaits",
"placeholder" and similar found only F1.

**The three forced restarts.** Manuscript lines 388 to 390 and README lines 14 to 15 agree with the three ledger
entries of 2026-12-10 (17:57, about 19:13, about 19:48) and with the closing entry (LEDGER.md line 1271): three
restarts, all inside the blocks of the two other models, each resumed from stored rows, the main model's seven stages
complete at 17:02, before the first. One nuance, not counted as a problem: by the ledger's stage names the second
restart fell in the base model's controlled-intervals stage and the first and third in a probes stage; "the probe
stages of the two other models" is right in the sense of the reports' own line 5 ("probes only; rows present
{'probes': 1896, 'controlled': 4275}"), since both stages of those models consist of probes.

**Files named in this part exist:** `paper/SUMMARY_heldout.md`, `paper/slides_heldout.html`, `demo/index.html`,
`paper/tables_heldout.md` (its line 52 holds 137, 59 and 6), `docs/EXTENSION_PROTOCOL.md` (first committed 2026-12-10
14:20, before the analysis of 2026-12-11 00:05).

## Asides outside the four kinds (not counted)

- `README.md` line 11 says the protocol was frozen "after two rounds of adversarial review"; `paper/manuscript.md`
  lines 417 to 422 say it "was then attacked three times before freezing", and protocol section 12 lists three
  reviews (draft 1, draft 3, and the second check of draft 4). A statement about process, not about a result.
- `paper/manuscript.md` line 47, "an exact form for the first of these errors": by order of mention in the paragraph
  before it the first error is the upper-limit check, while the form concerns the lower-limit check; it reads
  correctly only against the list in the sentence just before it ("recommends a treatment whose benefit is not shown
  to be large enough" first). Contribution 2 (line 76) says "the second of these" for the same check. Ambiguous, not
  wrong.
- `paper/manuscript.md` line 136, "We claim an instance of this wider class only as far as H2 and H3 reach", and
  `README.md` lines 38 to 40 ("is therefore "no conclusion", for all three models") were read as acceptable: the first
  is hedged to the registered hypotheses, and the second agrees with the verdict lines of the three reports, although
  each model's verdict is computed from its own probes and not from the main model's result.
