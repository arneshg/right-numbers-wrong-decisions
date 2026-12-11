# Final checks of the paper and supplement (2026-12-11, 20:00 to 20:20)

Made after every registered experiment was complete, on `paper/paper.md` as tightened (commit `c04a742`) and
`paper/supplement.md`. The checkers were language-model agents working read-only; they are not human reviewers.

## 1. Part II against the raw rows

`post_freeze/recompute_from_rows.py` recomputes, from the stored answer rows alone and without the analysis code,
decisions correct, revision, preservation and BSRA by format for all ten files and Part I, the differences v3m minus
v1, X1's two means, X3's two means, the differences between runs with the share of same decisions, and the
free-form counts (`post_freeze/recompute_from_rows.txt`). Every point estimate equals the registered report
(`extension/results/report_heldout.md`): X1 6.3 and 7.1, X3a 10.2, X3b 11.2, Q1 37.9.

## 2. Numbers (one checker)

1,101 number tokens extracted from the main paper, the supplement's preface and Appendix H; every one traced to a
source of truth with the same value and meaning. Appendix G is byte-identical to the generated text. No fault of
rank MUST. Applied: the random steering directions' share is a mean over ten directions ("on average"); the unit of
X1's interval in the abstract ("by evidence cluster"); the range of layers of one statement in section 8.10.

## 3. Claims, references and novelty (one checker)

Six faults of rank MUST and eight of rank SHOULD, all in the main paper, all applied (`git show` of the commit after
`c04a742`): the abstract now carries X1's scope and says that X2 was not confirmed and X3 not tested; section 9.1
states only what Q1 to Q3 license; section 9.2 lists Part II's negative findings; "the wording of the criteria ...
unchanged" in section 8; two citations (Kumar et al.; Fraile Navarro et al.) reworded to what their records support;
"not shown to be general" in 9.6; an untested contrast and two causal wordings marked as descriptions; the
sensitivity number without the largest cluster (37.2) given beside 36.8. Found right: every licensed sentence of both
parts is quoted word for word and only where its hypothesis was confirmed; no claim of clinical validity, safety,
deployment, generality or affiliation; the one novelty statement is worded "in the work we found"; the reference
list is unchanged from the list checked earlier (34 entries, each matched to a record), every citation has an entry.

## 4. Figures, tables, structure and the PDFs (the author's session)

Sections 1 to 9 and 8.1 to 8.10, Tables 1 to 12 and Figures 1 to 4 are consecutive; every image path exists; no
placeholder or stale wording ("not yet run", "planned") remains; the main text holds no file path, commit or plan
hash. Both PDFs were built (`paper/build_pdf.py`) and pages of each were read: 22 pages (manuscript) and 60
(supplement).

## Not done

No human expert has reviewed the paper. The supplement's appendices A to F are verbatim copies checked on
2026-12-11 (`verification/paper_check/findings.md`) and were not re-read here.
