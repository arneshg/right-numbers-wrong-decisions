# External review of the manuscript (2026-12-11), as received

A review written by a language model (Claude Opus 5.5) at the owner's request; not a human review. Recommendation:
major revision. "The experiment is careful and every number I recomputed matches. The framing, the scope of the
claims and the presentation need work before submission." Its points, condensed by the author's session; the claims
of fact in it are checked in `claims_check.md`.

## Major issues

1. **Framed as evidence revision, tested as single-prompt rule application.** Each prompt shows one version of the
   evidence with absolute effects already computed; the model picks the patient's row, copies L, U and T and compares
   them. BSRA reweights accuracy by a label the model never sees; per-position accuracy alone predicts revision and
   preservation (68.8 and 57.7 against 67.8 and 58.1). With history in context v3m scores 100.0 against 99.8 (H5).
   "Staleness" suggests a temporal process the design rules out. Fix: retitle around the finding, describe the task in
   the abstract as it was run, keep evidence change as motivation and for H5, make accuracy by position the primary
   description.
2. **The remedy is a rule-specific scaffold, and code already solves the task.** Out of context the model orders such
   pairs in 1,055 of 1,056; code applied to the default format's numbers is right on 631 of 632. MedGemma 2 is built
   for tool calling. Fix: put the code result in the abstract and introduction; present the contribution as a
   diagnosis of answer-first failures, or name a pipeline where the rule is known but cannot run as code; optionally
   an exploratory arm in which the model emits code or a tool call.
3. **The default's failure depends on field names and wording that the held-out test does not vary** (Appendix C.5:
   1 of 198 with "at or above", 151 of 198 with ">="; neutral names 1,055 of 1,056; manufacturing frame 404 of 480
   against 13 of 480). v3m differs from v3mn in the written inequality and in the boolean's definition. Fix: report
   the exact field names and definitions of every format; describe H1 as relative to this default schema; the gain
   over a better-worded default may be smaller; optionally held-out runs with symbolic definitions and neutral names.
4. **The effect generalises less than the abstract implies.** Large gains only in the Gemma 4 E4B lineage (36.8,
   37.9, 38.1); 26B 28.8; other medical models 6.3 on average, 1.6 (-1.8 to 4.4) without the reasoning-trained two,
   Med42 -12.2; three of the five below 56.3 in both formats. Arm G is gemma-4-E4B-it (instruction-tuned), not a
   pretrained base model, and had no probes; "nothing found here is specific to medical tuning" claims more than the
   arm shows. Fix: name the lineage in title or abstract; one forest plot for Part II; call arm G "the
   general-purpose Gemma 4 E4B"; give the narrower reading of the fixed sentence in the discussion.
5. **What counts as real evidence.** The source pools randomised and non-randomised studies and converted continuous
   outcomes to odds ratios via SMDs; applying such an OR at a baseline risk gives a "risk" with no defined event;
   Figure 1's topic reads as continuous. H1's size follows from the item mix (A and C hold 45.7% of items; without C
   the default is right on 87.1%). Distributions of T and baseline risk not reported. Fix: outcome type for the 195
   topics; a descriptive binary-only sensitivity analysis; a binary-outcome topic for Figure 1; distributions of T
   and baseline risk; per-position accuracy as the portable result, BSRA as specific to this benchmark.
6. **Reproducibility.** No system prompt, example user prompt, schemas or grammars in either file. Repository
   private. Fast timeline, one author, AI-assisted. Fix: a supplement section with full prompts, field definitions,
   grammars and one raw output per format; make the repository public or reviewer-accessible and archive it with a
   DOI; ask a statistician and a clinician to read the paper.
7. **Readability and length.** Private vocabulary (v1, v1r, v3mn, v3m; comparisons a and b; positions E, A, B, D, C;
   F1-F7, H1-H5, Q1-Q3, X1-X3; arms A, A0, A0R, S, G; "licensed sentence", "pattern verdict", "fails in the same
   way"). Abstract lines that do not stand alone. About 8,800 words of prose plus 2,300 in tables; supplement 36,800.
   Negative results restated in many places. Fix: descriptive names (Default, Condition written, Numbers only,
   Reasoning first); positions labelled in order along the interval; one table of every registered statement and
   its outcome in place of Tables 2 and 8; move section 7, 8.10, Table 12 and most of section 5 to the supplement;
   state each negative result once.

## Section comments

- Title options: "Answer-first fields make a small medical model misapply a stated rule: a frozen-protocol test of
  MedGemma 2"; "Reading is not deciding: structured output and rule application in MedGemma 2 under changing
  evidence".
- Abstract: structured (Background, Methods, Results, Conclusions), the task as run, the code result and the
  no-model baseline, no protocol language; conclusions: in this model family answer-first true/false fields misapply
  a simple rule to numbers read correctly; where a rule can be written down, code should apply it, and evaluations
  should score reading and deciding separately.
- Introduction: narrow the novelty claim to changes in meta-analytic evidence (He et al. link prevalence updating,
  patient-specific estimates and clinical actions); ground the motivation in living systematic reviews and the
  threshold approach to clinical decisions.
- Related work: add tool use and program-aided reasoning; evidence withdrawal; recognising versus acting on evidence.
- Section 3: notation K(t, p) = A(S(t), x_p); 10 of 12 kinds of change entered, the two control kinds have no
  affected patients; give the range of T, the three baseline risks and the rotation of the rule's lines.
- Section 4: cite or soften "the way small models are often used for cheap structured extraction"; say the model
  card recommends sampling (temperature 1.0, top-p 0.95, top-k 64), so greedy with reasoning off is a choice.
- Section 5: keep one paragraph and Table 3; move the rest. Section 6: consider Table 7's columns in Table 4; 6.4 to
  three sentences. Section 7 to the supplement.
- Section 8: describe S as the 26B mixture-of-experts model activating about 4B parameters per token; the "same way"
  sentence covers only three models, show per-position counts for all five; report X1's spread (-12.2 to +15.5) as
  the finding and the mean as secondary.
- Section 9: 9.3's point belongs in the abstract; add a practical sentence (let the model extract, let code decide,
  evaluate extraction on its own).
- Back matter: competing interests, funding, ethics (no human participants; public data under CC BY 4.0), author
  contributions; move the independence statement into competing interests.

## Figures and tables

Figure 1: Bansal 1986 off the axis; continuous-outcome topic. Figure 2: panel titles assert the form that did not
replicate. Figure 3: middle panel uses inequalities while Table 5 uses letters. Figure 4: "Thresholds" against
"requirements"; single-bin percentages; caption counts 155 topics in 100 clusters (say four topics cannot be swept);
"54 topics in 37 clusters" against "37 clusters, 54 reviews". Table 5: positions run E, A, B, D, C. Tables 2 and 8:
move to the supplement, one results table of every registered statement. Table 10: p as 0.00000, report p < 0.00005.
Table 11: define "fails in the same way" in its caption. Table 12: to the supplement with 8.10. Missing: a Part II
forest plot.

## Supplement

Remove the mapping table to "the full manuscript" and every "Moved from the full manuscript" note; renumber Appendix
G's sections and tables (G1, G2...); number every table (S1, S2...) and put figures in order (C2 comes before C1);
Appendix E pastes output as paragraphs: make tables; F.3 and F.4 copy the extension protocol: publish both protocols
as separate files, cite them, summarise what changed after each freeze. Missing: system prompt, a full user prompt,
schema and grammar of each format with one raw output; distributions of T, baseline risk and outcome type; a
TRIPOD-LLM checklist if a medical journal. Appendix A says Zhang et al. used "Gemma 4 27B" (no such size). Internal
paths help only once the repository is public.

## References

Kumar et al. published at AACL-IJCNLP 2026 (Vol. 1, pp. 4620-4644); Lampinen et al. PNAS Nexus 2024;3(7):pgae233,
Lampinen first; Salcher-Konrad 2024b JAMA Netw Open 2024;7(9):e2436230; Toksoz and Isik arXiv:2612.12130 not found;
Wu et al. NAACL 2024 and Tam et al. EMNLP 2024 Industry Track (from memory). Four references cited only in the
supplement; two known from abstracts only (Guyatt 2025; Sousa-Pinto 2026). Suggested additions: Aluguvelly (NeurIPS
2026 workshop, evidence withdrawal in medical VLMs); Ding et al. WARD arXiv:2611.29243; Pauker and Kassirer 1980;
Elliott et al. 2014; Gao et al. PAL 2023; Khandekar et al. MedCalc-Bench 2024; TRIPOD-LLM (Gallifant et al. 2025);
Google's statement that MedGemma 2 is not intended to inform clinical decisions directly.

## Minor

"Points" for BSRA points and percentage points; one term for requirement / threshold / minimum required benefit;
call comparisons a and b the lower-limit and upper-limit checks; abstract fragments; "released on 3 December 2026";
sentences over 40 words; number style 3278 against 3,278; lists that lose their bullets in the Word export; data
availability URL; one reference style.

## Checklist (as given)

Before submission: retitle and rewrite the abstract with the code result and the no-model baseline; scope the main
claim to the MedGemma 2 and Gemma 4 models and report the Part II spread; verbatim prompts, field names, definitions,
grammars and one raw output per format; make the repository public or reviewer-accessible with a DOI; outcome types,
binary-only sensitivity, Figure 1's topic; rename formats and positions, one results table of every registered
statement; move sections 7 and 8.10, Table 12 and most of section 5 to the supplement; fix Figures 1, 2 and 4 and add
a Part II forest plot; update the references and check Toksoz and Isik and "Gemma 4 27B"; renumber the supplement;
competing interests, funding, ethics, contributions. Strongly recommended: a statistician and a clinician read the
paper; exploratory held-out arms (symbolic definitions and neutral names; the model emitting code or a tool call);
distributions of T and baseline risk; TRIPOD-LLM. Optional: narrow the novelty claim, add related work, recheck every
preprint citation.
