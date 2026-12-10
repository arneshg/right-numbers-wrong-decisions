# Final trace: the generated pieces, number by number

Read-only audit, 2026-12-11. Source of truth: results/confirm_heldout_report_medgemma2-e4b-q4km.txt (main),
results/confirm_heldout_report_medgemma2-e4b-udq4kxl.txt, results/confirm_heldout_report_gemma4-e4b-udq4kxl.txt.
Also read in full: docs/PROTOCOL.md, figures/out/fig_case_T138-withdraw_hi.csv.
Pieces checked: paper/ABSTRACT_heldout.md, paper/SUMMARY_heldout.md, paper/TALK_heldout.md, paper/EMAIL_heldout.md,
paper/section7_heldout.md, paper/tables_heldout.md.
Kinds: 1 number no report prints; 2 number differs from the report; 3 sentence not licensed; 4 statement of what was
tested or how that contradicts the report or the protocol.

## Problems (appended as found)

### P1. paper/EMAIL_heldout.md, line 11 (and the email as a whole) - kind 3 (by omission) - medium

Quote: "Not confirmed, or not tested: the replication of the functional form on new controlled numbers: not replicated."
Reason: the email names the failed replication (main report line 186) but nowhere gives the pattern verdict, which is
"no conclusion" for all three models (main report line 264; udq4kxl report line 47; gemma4 report line 47); the
abstract, summary, talk, section 7 and tables all carry it, the email is the only piece that does not.
Corrected (the abstract's own sentence added; the body then has 292 words, so the note "Body: 269 words" on line 3
changes with it; the email is written by paper/outreach.py): "Not confirmed, or not tested: the replication of the
functional form on new controlled numbers: not replicated. Probe pattern by verdicts fixed in advance: this model,
no conclusion; second 4-bit conversion, no conclusion; Gemma 4 E4B base model, no conclusion."

### P2. paper/section7_heldout.md, line 5 (copied at paper/manuscript.md line 742) - kind 4 - low

Quote: "632 patients in 101 evidence clusters and 157 source reviews; the confirmatory stages were complete."
Reason: main report line 1 prints 157 reviews as the units of the split, but the 632 patients sit in 156 of them
(docs/PROTOCOL.md lines 287-288: "157 in the split; the 158 sampled scenarios come from 156 of them"; the analysis
summary has H1 units {"cluster": 101, "review": 156}), so "632 patients in ... 157 source reviews" misstates the
review unit of the items by one. Counted again from benchmark/topics.jsonl and the items file: the split has 159
topics, 101 clusters, 157 reviews; the items come from 158 topics, 101 clusters, 156 reviews. The sentence is
written by paper/section7.py from the summary's "units".
Corrected: "632 patients from 158 scenarios; the held-out split has 101 evidence clusters and 157 source reviews
(the 632 patients sit in all 101 clusters and in 156 of the reviews); the confirmatory stages were complete."

### P3. paper/section7_heldout.md, line 60 (copied in paper/manuscript.md, section 7.5) - kind 3 - low

Quote: "By the reading fixed beforehand, where they hold under a wording the finding does not depend on what that wording changes, and where they fail it is stated for the benchmark's wording only."
Reason: main report line 186 prints "NOT replicated" for the benchmark's wording itself (and lines 175, 201, 212, 223
"the four conditions do not all hold here" for all four arms), so nothing about the functional form is left to be
"stated for the benchmark's wording"; the fixed reading (docs/PROTOCOL.md lines 240-243) presupposes that the
conditions hold there, and as written the sentence reads as if they did.
Corrected: "By the reading fixed beforehand, where they hold under a wording the finding does not depend on what
that wording changes, and where they fail it is stated for the benchmark's wording only. Here they fail under every
wording, the benchmark's included, so the functional form is stated for none."

### P4. paper/SUMMARY_heldout.md, lines 28-29 - kind 4 - low

Quote: "The endpoint, BSRA, is the mean of the share of decisions" / "that should change and do and the share that should stay and do; never changing scores 50."
Reason: the endpoint counts a decision as right only if it equals the reference decision at the revised version
(docs/PROTOCOL.md lines 142-144; docs/FRAMEWORK.md lines 88-90), and main report line 105 shows that the two are not
the same thing for the default format: 162 of the 430 decisions that should stay were not changed and are counted
wrong ("kept an earlier error"), 6 of the 202 that should change did change and are counted wrong ("changed to
another wrong decision"); read literally, "should stay and do" is 399 of 430 (237 kept right, main report line 13,
and 162 kept wrong, line 105), not the reported preservation of 58.1 (250 of 430). The note under the table
(line 52) has it right.
Corrected: "The endpoint, BSRA, is the mean of two shares of correct decisions at the revised version: among the
decisions that should change, and among those that should stay; never changing scores 50."

## What was checked (counts)

Method: every sentence of the six pieces read against the reports; every number looked up in the report line it
belongs to; in addition a mechanical pass over every numeric token (does the report print it, exactly or rounded)
and over every "estimate (low to high)" triplet (which report line holds it).

| Piece               | Lines            | Numeric tokens | Not in a report, traced elsewhere                                                                                                                                                                                                       | Result                                                             |
| ------------------- | ---------------- | -------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------ |
| ABSTRACT_heldout.md | 7 (11 sentences) | 24             | 195 (protocol: 36 + 159), example "8.0 >= 9.5" (paper/findings.py), 353 words (recounted: 353)                                                                                                                                          | all held-out numbers traced (14); nothing wrong                    |
| SUMMARY_heldout.md  | 99               | 110            | 195 and 2,082 (benchmark/MANIFEST.json), 36 and 159 topics (protocol), commit 55fe44d pushed 21:45 (git: commit 21:45:07, remote ref updated 21:45:10), first request 21:48 (run-info 21:48:14; ledger line 1039), worked example (CSV) | all held-out numbers traced (about 90); P4                         |
| TALK_heldout.md     | 77               | 108            | worked example (CSV, 12 values), 14 of 60 and 36 of 229 (report percent x n; summary JSON by_position), 195, 2,082, development slide B (out of scope)                                                                                  | all held-out numbers traced; nothing wrong                         |
| EMAIL_heldout.md    | 16               | 20             | 269 words (recounted: 96 + 126 + 47 = 269)                                                                                                                                                                                              | all held-out numbers traced (13); P1                               |
| section7_heldout.md | 85               | 353            | start times 21:48:14 and 13:35:18 (runs/confirm_heldout_runinfo_medgemma2-e4b-q4km.jsonl, rows 1 and 7), forecast ranges 54 to 68, 53.8 to 67.5, 92.8 and the by-position ranges (PROTOCOL section 8)                                   | every number traced; 37 triplets each on its report line; P2, P3   |
| tables_heldout.md   | 136              | 498            | none                                                                                                                                                                                                                                    | 41 triplets each on a report line; 29 spot checks below, all right |

Worked example against figures/out/fig_case_T138-withdraw_hi.csv: P2 (50%, 16.3, insufficient -> comparator; v1 after
"upper 15.6, required 16.3, "upper_below_required": false", insufficient, wrong; v3m after ""15.6 < 16.3",
"upper_below_required": true", comparator, right) and P1 (30%, 16.5, comparator -> comparator; v1 after "upper 11.7,
required 16.5, "upper_below_required": false", insufficient, wrong; v3m after ""11.7 < 16.5", ... true", comparator,
right) agree with rows 22 and 20 of the CSV; "1 of 4" and "4 of 4" agree with the four v1_after_ok / v3m_after_ok
values (False, True, False, False; True x 4). The choice "by a rule on reference values before any held-out output
was opened" agrees with the ledger entry of 2026-12-10, 08:24 (LEDGER.md lines 1052-1060).

What did not hold, piece by piece: abstract (replication "did not hold"; three times "no conclusion"): named.
Summary (lines 71, 73, 81): named. Talk (slides 5 and 7): named. Section 7 (7.5 "Not replicated"; 7.6 three times
"no conclusion"): named. Tables (lines 28, 31-34, 101, 107, 124): named. Email: the replication is named, the
verdict "no conclusion" is not (P1).

The manuscript's section 7 (paper/manuscript.md, from "## 7." to "## 8.") is the same text as section7_heldout.md
once table padding and one double space are ignored (diff after whitespace normalisation: empty).

Spot checks in tables_heldout.md (table line -> report line):

1. l.9 v1 new tokens 52 -> main 115 (52.1)
2. l.10 v1r new tokens 124 -> main 118 (123.8)
3. l.11 v3mn tokens per correct decision 113 -> main 117 (112.7)
4. l.14 always comparator 33.3 -> main 28
5. l.14 always intervention 10.3 -> main 30
6. l.21 v3m minus v1r by review 34.9 (29.7 to 39.9) -> main 54
7. l.24 p_in minus the share without the gate 75.2 (68.4 to 81.4); by review 75.2 (68.6 to 81.7) -> main 125
8. l.25 H3 upper end 15.81 by cluster, 15.17 by review -> main 133
9. l.26 H4 0.5^36 = 1.5e-11 -> main 65
10. l.27 H5 0.606^104 = 2.5e-23 -> main 146
11. l.30 display without the point estimate 0.44, 0.28, 0.30 -> main 189
12. l.31 neutral arm 0.17, 0.17, 0.21; -0.03, -0.03, -0.04; 5.22 -> main 168
13. l.34 v1s arm 0.63, 0.58, 0.35; -0.06, -0.14, -0.05; 4.04 -> main 216
14. l.43 position A: v1r 53, v3mn 58 of 60 -> main 76 (88.3%, 96.7%)
15. l.46 position C: v3mn 92, v1r 43 of 229 -> main 78 (40.2%, 18.8%)
16. l.52 fresh v1: changed without reason 18, kept an earlier error 162 -> main 105
17. l.54 sequential v1: 140 of 202, 3, 255 of 430, 12, 163 -> main 159
18. l.61 and l.64 wrong answers v1 245 (632 - 387), v1r 230 with 28 at the decision -> main 109, 112, 115, 118
19. l.73 v1 sequential, decisions correct 1.3 (-1.2 to 4.3); 44 items differ -> main 155, 156
20. l.80 reasoning: 82.9 s, 1191 tokens per correct decision -> main 283
21. l.82 unconstrained: 5.6 s, 115 -> main 285
22. l.93 v3mn probes 99.8 (99.7), 79.4 (79.3), 99.8 (99.9) -> main 231-239
23. l.97 studies named exactly 112 of 112 -> main 271
24. l.116 second conversion: 0.91, 0.75, 1.05; -0.08, -0.13, -0.12; 0.86 -> udq4kxl 10
25. l.117 second conversion: 11 of 480; 0 of 945 -> udq4kxl 18
26. l.118 second conversion probes 90.3; 69.3; 90.5 -> udq4kxl 26-28
27. l.131 base model: b correct elsewhere 0.995 -> gemma4 47 (0.99504)
28. l.133 base model: 0.57, 0.48, 0.58; -0.04, -0.06, 0.03; 1.95 -> gemma4 10
29. l.135 base model probes 89.6; 65.2; 92.2 -> gemma4 26-28

## Clean

- ABSTRACT_heldout.md: nothing wrong.
- TALK_heldout.md: nothing wrong (slide B is development material and was not traced).
- tables_heldout.md: nothing wrong in any table.
- SUMMARY_heldout.md: every number right; the results table, H1, the three further sentences, H2 to H5, the
  replication, the other models, "What this does not show": nothing wrong. One loose definition (P4).
- section7_heldout.md: 7.2, 7.3, 7.4, 7.6, 7.7 nothing wrong; 7.1 one unit count (P2); 7.5 one sentence (P3).
- EMAIL_heldout.md: every number right; one omission (P1).

## Seen in passing, outside the four kinds or outside these files (not counted as problems)

- SUMMARY_heldout.md line 31 "after two rounds of review": docs/PROTOCOL.md section 12 dates three review events
  before the freeze (of draft 1, of draft 3, and a second check of draft 4). A statement about the process, not
  about the held-out run; README.md line 11 has the same words.
- The words of P2 and P4 also stand outside my files: README.md line 19 ("101 evidence clusters, 157 source
  reviews") and line 20 ("should change and do ... should stay"); paper/summary_template.md line 29.
- The start times, the push time and the first-request time are in no report; they agree with the run-info file,
  the ledger and the repository's own record, so they are not listed as untraceable.
- Scratch: one temporary copy of the manuscript's section 7 was written outside the repository, in the session's
  scratch folder, for the diff; nothing in the repository was touched except this file.

## Added after the first pass

- The worked example was also read against the recorded answers themselves
  (runs/confirm_heldout_items_medgemma2-e4b-q4km.jsonl, the 24 fresh rows of T138-withdraw_hi): at the revised
  version the default format answers insufficient for P1, P2, P3 and P4 (right only for P4: 1 of 4) with
  "upper_below_required" false at 11.7 against 16.5 and at 15.6 against 16.3; format v3m writes "11.7 < 16.5" and
  "15.6 < 16.3", sets the boolean true and answers comparator; 4 of 4 right. The CSV and both pieces agree with it.
- Benchmark numbers in the summary and the talk (195 questions, 2,082 scenarios, Zenodo 12795970) agree with
  benchmark/MANIFEST.json ("eligible": 195, "total": 2082, doi 10.5281/zenodo.12795970).

## Totals

Four problems: one of medium importance (P1, the email does not carry "no conclusion"), three of low importance
(P2 a review count off by one in section 7.1, P3 a fixed sentence in section 7.5 that reads as if the finding stood
in the benchmark's wording, P4 a loose definition of the endpoint in the summary). No number about the held-out
run in any of the six pieces differs from the reports, and none is untraceable.
