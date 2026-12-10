# Notes A: audit of paper/manuscript.md lines 13 to 249 (sections 1, 2 and 3) against the confirmatory reports of 2026-12-11

Sources of truth read in full before any finding: `results/confirm_heldout_report_medgemma2-e4b-q4km.txt` (288 lines),
`results/confirm_heldout_report_medgemma2-e4b-udq4kxl.txt` (48 lines), `results/confirm_heldout_report_gemma4-e4b-udq4kxl.txt`
(48 lines), and the last entry of `LEDGER.md` (lines 1263 to 1392). "Report" below means the main model's report unless a
tag is given. Categories: 1 conflicts with a report; 2 superseded; 3 states as established something the confirmatory run
did not confirm or did not test; 4 incomplete without a confirmatory result.

Findings are appended in the order found, most important first. Line numbers are those of `paper/manuscript.md` as it
stood at the time of the audit (824 lines).

Note on line numbers and quotes. While this audit ran, `paper/manuscript.md` was changed by someone else (824 lines at
the start, 899 at 00:14 on 2026-12-11): the status paragraph grew by two lines and section 9.1 was written. Sections 1
to 3 themselves did not change (no hunk of `git diff HEAD` touches them), but they now stand at lines 15 to 251, not 13
to 249. The line numbers below are the current ones (task numbering plus 2). Each quote is verbatim, with the
manuscript's own line breaks and indentation, so it can be found by exact search.

## Part 1: the introduction (section 1)

### A1. Lines 35 to 38. Category 2. Importance high.

Quote:

```text
The answer on
development material is specific. MedGemma 2, the open-weight medical model released in December 2026, reads the
revised numbers correctly and applies the rule faithfully to its own intermediate results. What it gets wrong is the
comparison in between.
```

Reason: the introduction states the study's finding from development material although the main report now prints the
confirmatory values (line 107: v1 numbers read 99.5, decision follows own comparisons 99.8; line 109: first failing
step of v1's wrong answers comparison b 191, comparison a 51, numbers 2, decision 1), and it says "MedGemma 2" where
one 4-bit conversion of the E4B size in its default format was run.

Replacement:

```text
The answer on held-out topics, from one run under a protocol frozen beforehand, is specific about where the default
format fails. MedGemma 2, the open-weight medical model released in December 2026, was run here in its E4B size in one
4-bit conversion. In its default format it reads the revised numbers correctly in 99.5% of its answers, and its
decision follows from its own two comparisons in 99.8%. What it gets wrong is the comparison in between: its wrong
answers fail first at the upper-limit comparison in 191 cases, at the lower-limit comparison in 51, at reading the
numbers in 2 and at the decision in 1.
```

### A2. Lines 38 to 39. Category 3. Importance high.

Quote:

```text
Asked whether the lower limit of the interval is at or above the patient's requirement, it
answers as if asked whether the benefit is statistically significant and the point estimate meets the requirement.
```

Reason: this gives the development account of the lower-limit comparison (a significance reading tied to the point
estimate) as what the model does, and the main report marks the replication of that form "NOT replicated" (lines 179
to 186: slope on the point estimate 0.81, 0.71, 1.0 where at least 0.8 in each order was needed; gate 3 of 12 and 4 of
6 at lower limits 3 and 5); what the report supports is H2 as registered (lines 121 to 129: 75.5, 30.4, 0.2; MET).

Replacement:

```text
Asked whether the lower limit of the interval is at or above the patient's requirement, on real evidence it wrongly
says yes for most requirements between the lower limit and the point estimate when the interval excludes zero (75.5%),
for fewer than half of those above the point estimate (30.4%), and at 0.2% of the first kind when the interval
includes zero (H2). Development suggested an exact reading of this, that the model answers as if asked whether the
benefit is statistically significant and the point estimate meets the requirement. The pre-specified replication of
that form on new controlled numbers did not hold (section 7.5), so we do not claim that the model applies a particular
substitute rule.
```

### A3. Line 40. Category 2. Importance medium.

Quote:

```text
Asked whether the upper limit is below the requirement, it almost never says yes.
```

Reason: "almost never" is the development description (protocol section 1, F3); the main report prints the
confirmatory share, 11.7% of the 944 requirements where the comparison is true (line 132; H3 MET, line 133), and 103 of
313 where "insufficient" is the first line of the rule (line 134), which "almost never" does not describe.

Replacement:

```text
Asked whether the upper limit is below the requirement, it says yes for fewer than half of the requirements above the
upper limit, where that is true (11.7%; H3), and never where it is false. Of those affirmations 103 fall among the 313
requirements at which "insufficient" is the first line of the rule, 1 among the 329 at which it is the second and 6
among the 302 at which it is the last.
```

### A4. Lines 40 to 41. Category 3. Importance high.

Quote:

```text
The substitute is the
conventional reading of a trial result, so this is semantic override with clinical content.
```

Reason: the sentence names the conventional reading as the established account of what the model does and concludes
"semantic override with clinical content"; the main report gives "NOT replicated" for the functional form (line 186)
and the verdict "no conclusion" for the pattern (line 264), and in the wording arm with no clinical word the same wrong
affirmations appear just above zero (line 170: 21 of 21 and 18 of 18 at lower limits 0.3 and 1.5).

Replacement:

```text
In development the substitute looked like the conventional reading of a trial result, which would make this semantic
override with clinical content. As an exact account that reading did not replicate, and it is kept as a development
finding that describes the direction of H2 and the behaviour at zero (section 9.1). Nor does the second controlled set
tie the failure of the lower-limit comparison to clinical wording: in a manufacturing frame with no clinical word the
comparison is wrongly affirmed at 21 of 21 and 18 of 18 probes at lower limits 0.3 and 1.5, as in the benchmark's
wording (reported, no test).
```

### A5. Lines 41 to 43. Category 4. Importance medium.

Quote:

```text
It recommends a
treatment whose benefit is real but not shown to be large enough for this patient, and it withholds the judgement
that the evidence is against it.
```

Reason: the sentence gives the direction of the errors without the confirmatory result that now carries it: H4 MET
with 52 of 52 wrong decisions on "insufficient" items answered "intervention" (main report lines 63 to 65) and 193 of
the 229 comparator items answered "insufficient" (lines 67 to 71); "whose benefit is real" restates the significance
reading of A2.

Replacement:

```text
Where the default format errs on a patient for whom the evidence is insufficient, it errs towards the intervention (52
of 52 such errors; H4): it recommends a treatment not shown to be large enough in benefit for this patient. For 193 of
the 229 patients whose reference decision is the comparator it answers "insufficient": it withholds the judgement that
the evidence is against the treatment.
```

### A6. Lines 43 to 46. Category 1. Importance high.

Quote:

```text
A consequence for revision follows directly: a change that weakens the evidence
while leaving it significant does not move the decision, and in its default format the model recomputing decisions
from revised evidence scores no better than the best answer that needs no model (in one development sample, no
better than never changing them).
```

Reason: the main report prints a BSRA of 63.0 (58.0 to 67.1 by cluster, 58.4 to 67.5 by review) for the default
format (line 9) beside 56.3 for the best answer that needs no model and 50.0 for never changing (lines 27 to 29), so
"scores no better than the best answer that needs no model" does not describe the held-out result; the first clause
derives a consequence from the significance reading, whose form was not replicated (line 186).

Replacement:

```text
The consequence for revision was measured on the held-out items. Of the 202 decisions that the update changes the
default format gets 137 right and in 59 gives the decision it gave for the earlier evidence; of the 430 that should
stay it gets 250 right. Its BSRA is 63.0 (95% interval 58.0 to 67.1 by evidence cluster, 58.4 to 67.5 by source
review), beside 56.3 for always answering "insufficient", the best answer that needs no model, and 50.0 for never
changing a decision (reported, no test). In one development sample the default format scored no better than never
changing a decision (section 6.2).
```

### A7. Lines 53 to 55. Category 2. Importance high.

Quote:

```text
Writing the rule's condition with the numbers filled in, immediately before
the model evaluates it, removes the failure on development items at under twice the tokens, where the model's own
reasoning mode needs sixteen times.
```

Reason: the remedy's effect and cost are given from development items although H1 is now MET on the held-out items
(main report lines 32 to 34: 36.8, 32.6 to 41.6 and 32.2 to 41.4; lines 9 and 18: 63.0 and 99.8), with the cost at
lines 115 to 116 (52.1 and 83.7 generated tokens per answer) and the reasoning mode at lines 275 to 276 (85.0 with
1013 tokens and 7 unfinished decoded greedily; 100.0 with 828 tokens under the model card's sampler).

Replacement:

```text
Writing the rule's condition with the numbers filled in, immediately before the model evaluates it, raised BSRA on 632
held-out patient decisions, in prompts showing one version of the evidence, from 63.0 to 99.8, a difference of 36.8
points (95% interval 32.6 to 41.6 by evidence cluster, 32.2 to 41.4 by source review; H1), at a mean of 83.7 generated
tokens per answer against 52.1. On a subsample of 60 items the model's own reasoning mode was right on 60 of 60 at a
mean of 828 generated tokens with the model card's sampler, and on 51 of 60 at 1,013 decoded greedily, with 7 answers
unfinished at the token limit (reported, no test).
```

### A8. Lines 55 to 56. Category 2. Importance high.

Quote:

```text
Whether that does more than a generic reasoning field would is one of the things
the confirmatory run measures.
```

Reason: the sentence speaks of the confirmatory run as still to measure this; the main report licenses "format v3m is
more accurate than a generic reasoning field" and "writing the condition is what helps" (lines 59 to 60), with v1r at
64.9 (line 51) and v3mn at 79.8 (line 44).

Replacement:

```text
It does more than a generic reasoning field would: the format is more accurate than the default object with a
free-text reasoning field in front of it (64.9) and than the same numbers placed side by side without the condition
(79.8), so writing the condition is what helps. Under it more than 90% of the decisions follow the stated rule, among
those that should change and among those that should not.
```

### A9. Lines 63 to 66 (contribution 2). Category 3. Importance high.

Quote:

```text
2. **A finding, on development material and to be confirmed**: the rule a medical foundation model applies in place
   of a stated interval rule, in functional form. The answer follows the point estimate one for one, ignores the
   upper limit, and switches on when the interval excludes zero; the opposite comparison is almost never affirmed;
   out of context and under neutral names the same comparisons are answered correctly.
```

Reason: "to be confirmed" is superseded (category 2 as well), and the functional form offered as the finding is what
the main report marks "NOT replicated" (line 186; slope on the point estimate 0.81, 0.71, 1.0 at line 179 with the
condition "at least 0.8 in each order: NOT met" at line 182; gate 3 of 12 and 4 of 6 at lower limits 3 and 5 at line
181, "NOT met" at line 185); what the report supports is H2, H3 and H4 (MET at lines 129, 133 and 65).

Replacement:

```text
2. **Where the default format fails, confirmed on held-out topics.** In intervals that exclude zero the lower-limit
   comparison is wrongly affirmed for most requirements between the lower limit and the point estimate (75.5%), for
   fewer than half of those above the point estimate (30.4%), and more often than in intervals that include zero
   (0.2%) (H2). The upper-limit comparison is affirmed for fewer than half of the requirements above the upper limit,
   where it is true (11.7%) (H3). Where the default format errs on an item whose evidence is insufficient, it errs
   towards the intervention (52 of 52) (H4). Development also suggested an exact functional form for the first of
   these: an answer that follows the point estimate one for one, ignores the upper limit and switches on when the
   interval excludes zero. Its pre-specified replication on a second set of controlled intervals did not hold (slope
   of the change point on the point estimate 0.81, 0.71 and 1.00 in the three orders of the rule's lines, where at
   least 0.8 in each was needed; wrong affirmations complete at lower limits 0.3 and 1.5 and not at 3 and 5), and we
   do not claim that the model applies a particular substitute rule. That out of context and under neutral names the
   same comparisons are answered correctly is a development finding (section 6.5).
```

### A10. Lines 67 to 68 (contribution 3). Category 4. Importance medium.

Quote:

```text
3. **Its consequence for decisions when evidence changes**, measured separately on the decisions that should change
   and those that should not, against answers that need no model.
```

Reason: the item names the measurement without its confirmatory result, which the main report prints (lines 9 to 11:
BSRA 63.0, revision 67.8, preservation 58.1; lines 27 and 29: never change 50.0, always insufficient 56.3), and "Its"
points back to the substitute rule of item 2, which was not replicated.

Replacement:

```text
3. **The consequence for decisions when evidence changes**, measured separately on the decisions that should change
   and those that should not, against answers that need no model: on the held-out items the default format's revision
   is 67.8, its preservation 58.1 and its BSRA 63.0, beside 56.3 for always answering "insufficient" and 50.0 for
   never changing a decision.
```

### A11. Lines 69 to 72 (contribution 4). Category 4. Importance high.

Quote:

```text
4. **A comparison of remedies at the failing step**: the rule's condition written with its numbers, in three
   candidate formats each with a criterion written before it was run, and as controls and comparators the numbers
   alone, the decision mapping alone, a generic reasoning field, a free-form answer and the model's reasoning mode,
   with the cost of each.
```

Reason: the comparison of remedies is listed without its outcome; the main report licenses the four sentences of H1 in
their fixed order (lines 57 to 61) with v3m 99.8, v1 63.0, v1r 64.9 and v3mn 79.8 (lines 18, 9, 51, 44) and prints the
cost of each (lines 115 to 118).

Replacement:

```text
4. **A comparison of remedies at the failing step**: the rule's condition written with its numbers, in three
   candidate formats each with a criterion written before it was run, and as controls and comparators the numbers
   alone, the decision mapping alone, a generic reasoning field, a free-form answer and the model's reasoning mode,
   with the cost of each. On the held-out items the chosen format is more accurate than the default (BSRA 99.8 against
   63.0; H1) and than a generic reasoning field (64.9); writing the condition is what helps (the numbers alone 79.8);
   and under it more than 90% of the decisions follow the stated rule, among those that should change and among those
   that should not. Generated tokens per correct decision are 84.0, against 85.1 for the default, 112.7 for the
   numbers alone and 194.7 for the reasoning field.
```

### A12. Lines 73 to 74 (contribution 5). Category 4. Importance medium.

Quote:

```text
5. **A confirmatory protocol** frozen before any held-out topic is shown to the model, reviewed adversarially before
   freezing, with the hypotheses, the criteria and the sentence each criterion licenses.
```

Reason: the item stops at the freeze and uses the present tense for showing held-out topics to the model, as if that
were still to come; the run has ended and the main report prints its outcome (H1 MET at line 34, H2 at 129, H3 at
133, H4 at 65, H5 at 148, the replication "NOT replicated" at 186).

Replacement:

```text
5. **A confirmatory protocol** frozen before any held-out topic was shown to the model, reviewed adversarially before
   freezing, with the hypotheses, the criteria and the sentence each criterion licenses, run once and reported whole:
   the primary hypothesis and the four secondary hypotheses were confirmed, and the pre-specified replication of the
   functional form on new controlled numbers was not.
```

### A13. Lines 49 to 53. Category 3. Importance low.

Quote:

```text
What open weights and a structured
derivation add is the ability to say what the failure consists of: exact next-token probabilities at each step in
place of sampled answers, controlled intervals in which the lower limit, the point estimate and the upper limit are
set independently, and comparators that separate the grammar, the object, the order of its fields and the content
of what is written before the answer.
```

Reason: "what the failure consists of" promises an account of the substitute rule, which rested on the functional form
that the main report marks "NOT replicated" (line 186); the report supports saying at which step the default format
fails (line 109) and at which requirements (lines 121 to 134).

Replacement:

```text
What open weights and a structured derivation add is the ability to say at which step the failure occurs and at which
requirements: exact next-token probabilities at each step in place of sampled answers, controlled intervals in which
the lower limit, the point estimate and the upper limit are set independently, and comparators that separate the
grammar, the object, the order of its fields and the content of what is written before the answer.
```

## NOTICE written at about 00:30 on 2026-12-11: the introduction was rewritten by someone else while this audit ran

At 00:22:47 `paper/manuscript.md` changed again (913 lines). `git diff HEAD` shows two new hunks inside section 1:
the paragraph that states the finding (now lines 34 to 51) and the end of the next paragraph with contributions 2, 4
and 5 (now lines 58 to 88). The quotes of A1, A2, A3, A4, A5, A6, A7, A8, A9, A11 and A12 above are therefore NO LONGER
IN THE FILE: those findings are WITHDRAWN (the new text already does most of what they proposed). A10 and A13 quote
text that is unchanged and still stand, with new line numbers. The new text of the introduction is audited below
(findings N1 onwards). Section 2 now starts at line 93 and section 3 at line 232.

## Part 2: related work (section 2) and section 3. Text unchanged since the start of the audit; line numbers as at 00:33.

### B7. Lines 228 to 229 (positioning paragraph). Category 3. Importance high.

Quote:

```text
In none of them did we find a model shown to substitute a
significance-style reading for a stated threshold rule.
```

Reason: the positioning rests on this study showing such a substitution, and the main report marks the functional
form "NOT replicated" (line 186) and gives the pattern verdict "no conclusion" (line 264); what it supports is H2 as
registered (lines 121 to 129: 75.5, 30.4, 0.2; MET).

Replacement:

```text
In none of them did we find what H2 confirms here for one small model in one 4-bit conversion: under a stated
threshold rule on an interval, the lower-limit comparison is wrongly affirmed for most requirements between the lower
limit and the point estimate when the interval excludes zero (75.5%), for fewer than half of those above the point
estimate (30.4%), and at 0.2% of the first kind when the interval includes zero. We do not claim that the model
substitutes a significance-style reading for the rule: that account comes from development and, as an exact form, did
not replicate on new controlled numbers (section 7.5).
```

### C1. Lines 264 to 267 (section 3, last paragraph). Category 3. Importance high.

Quote:

```text
What development found the model to apply in place of the rule (the
result is significant and its point estimate clears the requirement) is therefore close to how such guidance words
a conclusion: a convention applied where a different rule was stated, not an arbitrary error. A model that follows convention instead of the
stated rule will be right whenever the two agree and wrong, in a predictable direction, where they part.
```

Reason: the development account (significant, and the point estimate clears the requirement) is used to characterise
the model's errors as "a convention applied where a different rule was stated"; the main report marks the replication
of that form "NOT replicated" (line 186) and the pattern verdict "no conclusion" (line 264).

Replacement:

```text
What development suggested the model applies in place of the rule (the result is significant and its point estimate
clears the requirement) would be close to how such guidance words a conclusion: a convention applied where a different
rule was stated. As an exact account it did not replicate on new controlled numbers (section 7.5), and we do not claim
that the model follows that convention. A model that did would be right whenever convention and the stated rule agree
and wrong, in a predictable direction, where they part. What the held-out topics confirm is narrower: at which
requirements the two comparisons fail (H2 and H3) and that an error which could go either way goes towards the
intervention (52 of 52; H4).
```

### B2. Lines 135 to 136. Category 3. Importance high.

Quote:

```text
We claim an
instance of this wider class, described to the point of saying which quantity the model's answer follows.
```

Reason: "which quantity the model's answer follows" is the point estimate of the functional form; the main report
reads "slope on the point estimate at least 0.8 in each order: NOT met" (line 182) and prints
'change_point_follows_the_point_estimate': False (line 264), and by protocol section 6 H2 cannot tell the point
estimate from a fixed position inside the interval.

Replacement:

```text
We claim an instance of this wider class only as far as H2 and H3 reach (section 7.3). Development described it to the
point of saying which quantity the model's answer follows, the point estimate; the replication of that description on
new controlled numbers did not hold (section 7.5), and H2 cannot tell the point estimate from a fixed position inside
the interval.
```

### B5. Lines 185 to 186. Category 3. Importance medium.

Quote:

```text
What we add is at a finer grain than the order of fields: what the answer-first fields
contain when they are wrong, and which part of what is written before a field is needed to make it right.
```

Reason: "what the answer-first fields contain when they are wrong" claims the content of the wrong answers, the
substitute rule, which the main report does not support ("NOT replicated", line 186); the second half now has a
confirmatory result that is not given (category 4 as well): "writing the condition is what helps: LICENSED" (line 60),
with v1r 64.9, v3mn 79.8 and v3m 99.8 (lines 51, 44, 18).

Replacement:

```text
What we add is at a finer grain than the order of fields: at which requirements the answer-first fields are wrong (H2
and H3, section 7.3), and which part of what is written before a field is needed to make it right. On the held-out
items a reasoning field before the object scored a BSRA of 64.9, the same numbers side by side without the condition
79.8 and the condition written with its numbers 99.8, so writing the condition is what helps (section 7.2).
```

### B1. Lines 121 to 123. Category 2. Importance medium.

Quote:

```text
The second, like ours, states the decision rule in
full, and fails differently: its answers do not respond to later evidence, where on development material ours
respond to the wrong property of it.
```

Reason: the study's result is set against prior work by a development description although the main report now
prints where the default format fails on held-out items (lines 76 to 80: decisions correct 23.3 at A, 100.0 at B, 15.7
at C, 97.5 at D, 100.0 at E), and "the wrong property" is the functional-form account (the answer follows the point
estimate), which was not replicated (line 186).

Replacement:

```text
The second, like ours, states the decision rule in full, and fails differently: its answers do not respond to later
evidence, where the errors of our default format lie at particular positions of the requirement relative to the
interval: on the held-out items 23.3% and 15.7% of its decisions are correct at positions A and C of section 7.3, and
97.5% to 100.0% at the three others.
```

### B3. Lines 144 to 146. Category 2. Importance medium.

Quote:

```text
Our setting starts where theirs ends and, on development
material, comes out the other way: the complete rule is supplied, the model writes the rule's inputs itself, and the
comparison is still replaced.
```

Reason: the contrast with He et al. is drawn "on development material" although the main report now prints the
held-out result (line 115: 387 of 632 default-format answers correct; line 109: first failing step comparison b 191,
comparison a 51, numbers 2, decision 1), and "replaced" asserts a substitute comparison, which the report does not
support ("NOT replicated", line 186).

Replacement:

```text
Our setting starts where theirs ends and, in the default format, comes out the other way on the held-out items: the
complete rule is supplied, the model writes the rule's inputs itself, and 387 of 632 decisions are correct, the wrong
answers failing first at a comparison (comparison b 191, comparison a 51) and seldom at reading the numbers (2) or at
the decision (1).
```

### B4. Line 161. Category 3. Importance low.

Quote:

```text
These are the precedent for the direction of what we find.
```

Reason: "what we find" is left to mean the significance reading, which as an account of the model was not replicated
(main report line 186); the confirmed result with this direction is the third condition of H2 (line 128: "p_in above
the same share without the gate: met", 75.5 against 0.2 at lines 122 and 124).

Replacement:

```text
These are the precedent for the direction of H2: on real evidence the lower-limit comparison is wrongly affirmed at
75.5% of the requirements between the lower limit and the point estimate when the interval excludes zero, and at 0.2%
when it includes zero. We do not claim that the model dichotomises on significance: the exact form that development
suggested did not replicate (section 7.5).
```

### B6. Lines 188 to 191. Category 2. Importance low.

Quote:

```text
_Intermediate structure and step-resolved audits._ Somov et al. (arXiv:2603.16475), with text templates and no
grammar, find across twelve open-weight models that a decision which agrees with the model's own intermediate
structure often stops agreeing when that structure is edited, more often when the edit corrects an error than when
it introduces one; the decision step of our probes (section 6.4) is an instance.
```

Reason: the instance is taken from a development section although the main report now prints the held-out probes of
the same step (line 243: with reference text before it, the default format's decision is correct on 59.0% of the
items whose reference decision is the comparator, and on 100.0% of the others).

Replacement:

```text
_Intermediate structure and step-resolved audits._ Somov et al. (arXiv:2603.16475), with text templates and no
grammar, find across twelve open-weight models that a decision which agrees with the model's own intermediate
structure often stops agreeing when that structure is edited, more often when the edit corrects an error than when
it introduces one; the decision step of our probes is an instance: with both comparisons written correctly before
it, the default format's decision is right on 59.0% of the held-out items whose reference decision is the comparator
(section 7.7 names where the probes are printed; section 6.4 has the development result).
```
