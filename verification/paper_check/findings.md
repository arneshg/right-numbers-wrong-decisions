# Independent check of `paper/paper.md` and `paper/supplement.md` before release

A read-only check by a language-model agent, 2026-12-11 (not a human review). Line numbers refer to the files as
they stood (`paper.md` 795 lines, `supplement.md` 1,771 lines). The agent could not write this file itself; its
findings are copied here as it reported them.

**Result.** All 648 numbers in `paper.md` trace to a source with the same value; two have a slipped meaning (S1,
S10). All 34 references match a record in `docs/literature/` or `docs/DATA.md`; none is fabricated. Counts: MUST
8, SHOULD 22, NOTE 18.

## MUST

- **M1. Part II is said to have been frozen; it has not been.** §8 line 524: "The author knew Part I's results when
  the extension was frozen, and every report of it says so." The protocol's status line says "DRAFT ... Not frozen,
  not binding." Correction: "... before the extension is frozen, and every report of it will say so."
- **M2. Part II is called "registered" and its protocol "completed"** (abstract lines 23–24; lines 64, 77; banner
  line 511; §8 heading line 517; line 522; Table 8 caption line 568) while the protocol is a draft. Correction:
  "designed" for "registered"; abstract "designed after these results under a protocol still in draft, has not been
  run"; line 64 "drafted ... and will be frozen by hash before any run"; Table 8 "The hypotheses of Part II as
  drafted."
- **M3. The abstract omits one of the two results that did not hold:** the pattern verdict "no conclusion" for the
  main model, the second 4-bit conversion and the Gemma 4 E4B base model (main report line 264; the two other
  reports line 47; §6.4; `ABSTRACT_heldout.md`). Correction: add "; and by the verdicts fixed in advance the probes
  allow no conclusion about the pattern, for this model, a second 4-bit conversion or the Gemma 4 E4B base model."
- **M4. Guo et al. are credited with a frame they do not use** (§2 lines 84–85). The record marks it "NOT
  SUPPORTED" (`docs/literature/fulltext/guo2026-stale-binding.md` lines 109–113); the supplement has the corrected
  wording. Correction: "Two recent studies score ... (Huang et al., 2026a; Park et al., 2026). With Guo et al.
  (2026), they show that ..."
- **M5. Fraile Navarro et al. are cited for a repair they did not attempt** (§2 lines 109–110; record
  `fraile2026-decodable-not-usable.md` lines 49–55). Correction: "... hard to use for repair (Basu et al., 2026),
  or decodable while a case is read and weak where a forced answer is chosen (Fraile Navarro et al., 2026)".
- **M6. "The criteria ... the levels ... are unchanged" overstates the protocol** (§8 lines 527–529). Only the
  wording of the criteria and the 1.25% levels are unchanged; which models enter X1, X1's licence on both sets, and
  the order and level at which Q3 and X3 are reached were changed with Part I's results known (protocol §11 items
  5, 12–15). Correction: state exactly that, with a pointer to Appendix F.3.
- **M7. "No answer was invalid" is false as written** (§6 lines 326–327): 7 reasoning-mode answers decoded greedily
  and 1 object without a grammar were invalid (report lines 6, 275, 277). Correction: "no structured answer at the
  revised version was invalid".
- **M8. The supplement calls language-model checkers "independent"** (supplement lines 8–9; ledger lines
  1439–1440 say "Two language-model checkers, read-only"). Correction: "by two language-model checkers working
  read-only".

## SHOULD

- **S1.** §1 lines 42–43 "tested once on 159 held-out topics": free generation used 158 scenarios, the sweep 155
  topics. Correction: "on the held-out topics (158 scenarios from the 159 held-out topics)".
- **S2.** §1 line 51 "(Figure 1)" for the primary endpoint: Figure 1 is one scenario. Correction: "(Table 4,
  Figure 3; one case in Figure 1)".
- **S3.** §1 lines 51–52 "the remedy that work on structured output prescribes": the records of Tam and Lee mark
  this NOT SUPPORTED. Correction: "the remedy that work on field order prescribes (Kumar et al., 2026)".
- **S4.** §1 lines 57–59 and §9.2 lines 621–623 give "no conclusion" only for the other two models; the main
  model's verdict is "no conclusion" too.
- **S5.** The solver result is unlabelled in §1 (lines 52–53) and §9.3 (lines 631–636), and §9.3 builds a
  recommendation on it ("leave the model the reading"). Correction: "(section 6.6; exploratory, after the results)",
  "631 of the default format's 632", and drop or qualify the recommendation.
- **S6.** §1 lines 35–36: an absolute novelty claim. Correction: "In the work we found (section 2), none joins ...".
- **S7.** §2 lines 95–96 "we claim an instance of this class only as far as H2 and H3 reach". Correction: "H2 and
  H3 are consistent with an instance of this class but do not establish one (section 6.4)."
- **S8.** §4 lines 203–204 and §9.3 lines 629–630 attribute an accuracy loss to grammar-constrained decoding; the
  loss was shown for answer-first order without constrained decoding (`kumar2026` record line 68). Correction: "an
  answer-first object, a configuration known to lose accuracy on reasoning tasks (Kumar et al., 2026), here decoded
  greedily under a grammar".
- **S9.** §2 lines 116–117 Sousa-Pinto et al. "apply decision rules by code": known from the abstract only (one tool,
  human oversight). Correction: "is developing a tool that applies expert-validated decision rules ..., under human
  oversight".
- **S10.** §7 line 485 "1,344 controlled intervals": these are prompts (32 intervals, 14 requirements, three
  orders).
- **S11.** §8.1 lines 540–543 "five base families": add that two share the Qwen line and one Google's Gemma line.
- **S12.** §8.2 line 558 "shows each model answering in its own way" reads as a result. Correction: "will let each
  model answer in its own way".
- **S13.** §8.3 line 579 "Three readings were fixed in advance": fixed before any run of Part II, with Part I's
  results known (protocol §11 items 14, 16, 23).
- **S14.** "Has not been run" (line 7, abstract line 24) and "no result of Part II appears" (lines 512–513): a
  technical rehearsal on development items has been run and §8.2 reports its facts. Correction: "has not been run on
  held-out material (a technical rehearsal on development items has been)".
- **S15.** §9.1 lines 608–609 "The failure had the shape development predicted": qualify ("in the respects the
  forecast and H2 to H4 tested; its exact form did not replicate (section 6.4)").
- **S16.** Banner line 193 and Author's note lines 691–692: sequential requests depend on model output and could not
  be fixed in advance. Correction: "every request that does not depend on a model output".
- **S17.** Reference lines 728–729, Lampinen, Dasgupta et al. (2022), arXiv:2207.07051: the author order is
  version 4's (2024); version 1 lists Dasgupta first. Correction: cite v4 as 2024, or v1 as "Dasgupta, Lampinen et
  al. (2022)".
- **S18.** Reference line 703 "Google (2026). MedGemma 2 model card" is never cited and has no version (`MODEL.md`:
  2.0.0). Cite it in §4 and §9.4 with the version.
- **S19.** Figure 4's in-image annotations "72%" and "9%" are single bins (CSV 71.53 and 9.05), not the tested shares
  (75.5%, 11.7%); Figure C2 has the same problem. Annotate the pooled shares, or label the numbers as bins.
- **S20.** Figure 2's panel titles state the form that did not replicate, unqualified. Retitle "First set: ...".
- **S21.** Supplement preface lines 9–10 "Only cross-references were changed": a new paragraph on Part II's design
  was added at the end of Appendix E (lines 1196–1200). Say so, or move it to F.4.
- **S22.** Supplement Appendix A lines 180–182 "All but two of these works were read in full": Han et al. partly,
  Zhang et al. as a preprint, several main text only. Correction: "read in full text, most in their main text only
  (one partly, one as its preprint)".

## NOTE

- N1. §5 line 283 quotes first-set slopes 1.01 and 0.00 (T50-based); §6.4 uses an area-based change point (0.95–1.06
  and 0.01–0.03): quote the like-for-like values.
- N2. Figure 1 caption holds for P1–P3 only; P4 is decided by comparison a and answered correctly.
- N3. In the Figure 1 image the withdrawn study (Bansal 1986) has its point off the axis.
- N4. Figure C1 caption: P1 (22.2) is not affirmed; it affirms only between the lower limit and the point estimate.
- N5. Figure C2 appears before Figure C1.
- N6. Guyatt 2025, Huang 2026b, Yuchi 2026 and Yun 2025 are cited only in the supplement.
- N7. The Park et al. record gives "2611.37980v1, 21 October 2026"; an identifier beginning 2611 belongs to November.
  Verify before submission.
- N8. Thimmaiah et al. (2025): the cited title is version 3's (2026).
- N9. Im et al.: the record says "whitespace, delimiters and the question statement", not only delimiters.
- N10. The comment at line 601 names `paper/part2.py`, which does not exist yet; the two intended comments are the
  only placeholders.
- N11. The abstract's "not the reading" rests on a share (99.5%) reported without a test; say so.
- N12. §1 line 48 "recommends treatments" could read as clinical advice; "chooses 'intervention'" avoids that.
- N13. §9.1 line 608 "revised the wrong decisions" is ambiguous.
- N14. §6.2 line 387 "errors sit at positions A and C": 239 of 245 do; 6 are at D.
- N15. Author's note line 689 "as section 4 describes": §4 covers only the protocol reviews.
- N16. The §6.4 heading "No conclusion about other models" understates: the verdict covers the main model too.
- N17. Nothing closes the Part II block before §9; add "Section 9 discusses Part I" or similar.
- N18. References to ledger entries and repository paths cannot be followed by outside readers while the repository
  is private.

## Checked and found correct

All other numbers trace with the same meaning (Tables 4–7, interval levels, development numbers, the abstract);
Table 2 reproduces `PROTOCOL.md` §6; licensed sentences stay within their licence; the replication failure is
stated plainly in §1, §6.4 and §9.2; nothing claims clinical validity, safety, deployment, affiliation with or
endorsement by Google, or generality to other models; no Part II result appears; every in-text citation has a list
entry; all seven figure paths exist; the copied appendices equal their sources apart from S21; all cross-references
resolve.
