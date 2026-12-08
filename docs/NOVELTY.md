# Novelty assessment

Status: **working draft, 2026-12-09.** It rests on a literature pass that was cut short, and it has not had the
adversarial second reading that was planned. Section 7 lists what was not done. Nothing here is a verdict on
novelty; that belongs to people who know the field and to a completed search.

## 1. How the search was done

Sources were reached with `curl` only (arXiv API and HTML, OpenAlex, Crossref, Europe PMC, PubMed Central, medRxiv
where it answered); web-search tools are blocked on this machine. Six clusters were assigned to reading agents on
2026-12-08, each told to verify every identifier by fetching it, to mark how much of each work was read, to quote
the text behind every positive matrix cell, and to run at least eight searches of its own for nearer work.

| Cluster                                                   | Outcome                                                                                                                                                        |
| --------------------------------------------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| A Google health-AI systems                                | Completed: 35 records, 44 searches                                                                                                                             |
| B Knowledge propagation, belief revision, anchoring       | Completed: 35 records, 25 searches                                                                                                                             |
| C Medical evidence change, retraction, outdated knowledge | Completed: 33 records, 34 searches                                                                                                                             |
| D Clinical evidence to patient decisions                  | Stopped by the account's usage limit after writing detailed notes; its main records were transcribed into `literature/records_manual.json`                     |
| E Mechanistic interpretability of context against prior   | Stopped likewise; notes exist; two records transcribed                                                                                                         |
| F Classical foundations                                   | Stopped after verifying 44 bibliographic records by DOI; the question about the dataset's direction convention was answered separately from the source article |
| G Significance-based reading of evidence                  | Run inline on 2026-12-09 after the development results (five queries); McShane et al. then read in full and its ten citing works listed (OpenAlex)             |

`literature/records_ABC.json` holds the 103 structured records (99 distinct works), `literature/notes/` the
working notes with quotations and query logs, and `literature/prior_work_matrix.md` the comparison matrix, which
is generated from the records by `scripts/build_novelty_matrix.py`.

## 2. Corrections to the references supplied in the brief

Every identifier was fetched. Sixteen needed correction.

| Supplied as                                                        | What it is                                                                                                                                                                                                                                                                                          |
| ------------------------------------------------------------------ | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| MedGemma 2 technical report                                        | None was found on arXiv. The model card's arXiv tags are not MedGemma 2 reports: 2604.05081 is the MedGemma 1.5 report; 2601.13918 (AgentEHR), 2605.20176 (ClinSeekAgent), 2603.09018 (Meissa), 2511.15718 (ToolMind) and 2510.01179 (TOUCAN) are third-party benchmarks or datasets the card cites |
| MedGemma technical report and the _Nature Medicine_ 2026 paper     | The same work: arXiv 2507.05201, published as _Nat. Med._ 32, 3695–3704 (2026). It describes MedGemma on Gemma 3                                                                                                                                                                                    |
| Gemma 4 technical report                                           | arXiv 2607.02770                                                                                                                                                                                                                                                                                    |
| "AI Co-Clinician"                                                  | "Towards Conversational Medical AI with Eyes, Ears and a Voice", arXiv 2605.09272, which introduces a system of that name                                                                                                                                                                           |
| "Towards an AI co-scientist"                                       | arXiv 2502.18864; the current title is "Accelerating scientific discovery with Co-Scientist" (_Nature_ 2026)                                                                                                                                                                                        |
| CoDaS                                                              | "An AI Co-Data-Scientist for Prioritizing Candidate Biomarkers from Wearable Sensor Data", arXiv 2604.14615                                                                                                                                                                                         |
| MedRSI (arXiv 2609.24838)                                          | "MedRSI: Recursive Self-Improvement for Medical Agents via Clinically Aligned Self-Evolution". Affiliations Oxford and Stanford; not a Google system                                                                                                                                                |
| MedicalRSI (arXiv 2611.26806)                                      | "MedicalRSI: Medical Recursive Self-Improving Agents via Clinical Model-Harness Co-Evolution". Northwestern and University of Washington; not a Google system                                                                                                                                       |
| "Longitudinal clinical judgment updating" (arXiv 2610.02684)       | "Large language models exhibit unreliable updating of clinical judgment as patient evidence evolves" (Zeng, Zhang)                                                                                                                                                                                  |
| "Decision-informed information acquisition" (arXiv 2610.32181)     | "Not All Information Is Worth Asking For: Decision-Informed Information Seeking with LLMs" (LG AI Research); not a clinical paper                                                                                                                                                                   |
| "An auditable evidence compiler ..." (medRxiv 2026.09.21.26363538) | Real, with three versions under three titles; the current one is "Evidence-processing errors and their correction in an LLM-assisted systematic review: a retrospective methodological case study"                                                                                                  |
| Trojan Paper Medical Benchmark (SSRN 7018684)                      | Registered title "Retraction resistance of large language models against invalidated medical evidence: the Trojan Paper ... Benchmark"; only the abstract could be read                                                                                                                             |
| AGM-BENCH                                                          | Not reached. Known only from a citation in another preprint ("ICLR 2026 workshop"); its text was not read                                                                                                                                                                                           |
| "LLMs are Greedy Agents"                                           | arXiv 2504.16078, first author Schmied (not Paglieri)                                                                                                                                                                                                                                               |
| MedEdit                                                            | Retitled "MKRAG: Medical Knowledge Retrieval Augmented Generation for Medical Question Answering", arXiv 2309.16035                                                                                                                                                                                 |
| Gemma Scope for Gemma 4                                            | None found. Gemma Scope covers Gemma 2 and Gemma Scope 2 covers Gemma 3                                                                                                                                                                                                                             |

"MedRevise", the name proposed for the benchmark, is the name of a UK medical revision wiki and of several small
applications. "ClinRevise" had no hit on arXiv, PyPI, Hugging Face or GitHub on 2026-12-08.

## 3. The matrix in one paragraph

Of the 32 works shown in the matrix (15 read in full, 14 in part, 3 from the abstract), eleven study a change in
the evidence a model is given, nine measure preservation of what should not change, seven analyse internals and
seven intervene on them. **One involves quantitative synthesis, none scores patient-specific decisions as fully
present, and none combines the two.** The proposal as first written sits in a crowded neighbourhood on every other
axis.

## 4. What prior work already establishes

These are not available as contributions.

**Selective belief revision, with a mechanism, in general domains.**
Huang et al. (arXiv 2612.03544, 2 December 2026) define selective belief revision with separate scores for
affected and preserved claims, find that propagation and state read-out dissociate, show that frozen probes decode
the correct state on failed items, and flip the outcome by forcing one token. Park et al. (arXiv 2611.37980) use
the two-stage protocol this project also arrived at (answer, withdraw evidence, ask again with the model's own
first answer retained) on ten open-weight models and find the larger failure on the side of _preservation_. Guo et
al. (arXiv 2609.38866) define "stale binding", show the current value is decodable when the old one is output, and
repair it by attention routing. Xu et al. (arXiv 2605.30219) and Sadhu et al. (DeReLab, arXiv 2608.30413, which
includes Gemma 4 E4B) cover failed-stay, failed-update and confirmation bias. Jin et al. (arXiv 2612.00761)
separate a "knowledge direction" from an "output direction".

**Anchoring on one's own earlier clinical judgement.**
Zeng and Zhang (arXiv 2610.02684) show, with local open-weight models including MedGemma 4B and 27B of the previous
generation, that conditioning on the model's own earlier risk estimate more often harms than helps, that a planted
prior moves the estimate (26 points for a prior moved from 10% to 90%), that worsening evidence moves estimates
more than improving evidence, and that anti-anchoring prompts do not help. The object of revision is patient
data. Srirag et al. (arXiv 2609.22904) show anchoring on the chief complaint in sequential triage, with Gemma 4 E4B
among the models, and name a mechanistic account as future work. Aluguvelly (arXiv 2612.11284, 7 December 2026)
withdraws a referral note in chest radiography and finds MedGemma 4B far worse after withdrawal than on a fresh read.

**"Knows but does not act", in medicine.**
He et al. (medRxiv 10.64898/2026.09.14.26363047) build NUMBERS and report a strict discordance, a correctly stated
cutoff with an explicitly chosen wrong action, in 11.0% of calls for five proprietary models; supplying the
complete rule raised action accuracy from 85.6% to 99.4%; and the same arithmetic was 97.8% correct framed as
manufactured parts against far lower rates in clinical wording. Basu (arXiv 2603.00076) finds models acknowledge
patient preferences and barely shift recommendations. Gao and Yuan (arXiv 2612.04866) show small tool-using agents
flag a corrupted result and act on it, with the signal linearly decodable.

**Interventions on internals mostly fail to repair such errors.**
Basu et al. (arXiv 2603.18353): probes at 0.98 AUROC, but steering, sparse-autoencoder ablation and patching fix a
minority of errors and disturb correct answers about as often, with random directions doing comparably. Fraile
Navarro et al. (arXiv 2605.29889) on Gemma 3 with Gemma Scope 2: information decodable while reading, attenuated at
the decision token, interventions change 0 to 2 of 60 predictions; they localise a forced-letter format effect.
Modi et al. (medRxiv 10.64898/2026.01.26.26344845) train sparse autoencoders on MedGemma 27B and report definitive
staging when information was insufficient.

**Language models read statistical results dichotomously.**
McShane, Gal and Duhachek (_Judgment and Decision Making_ 2025;20:e23; read in full) put three multiple-choice
questions taken from earlier studies of researchers (describe a difference, predict which drug is better, advise
which drug to prescribe) to twelve versions of ChatGPT, Gemini and Claude, 100 trials per cell, changing only the
reported p-value (0.01 to 0.27, with 0.049 against 0.051 and 0.099 against 0.101). Answers change at 0.05 and at
0.10. Adding the American Statistical Association's principles to the prompt does not help and arguably makes it
worse; newer and larger versions are not reliably better; a reasoning model (o3-mini) still dichotomises on two of
the three questions; the models' explanations appeal to significance even when no p-value is given. The study has
no interval, no stated decision rule, no patient-specific requirement, no intermediate steps and no open model.
Rovetta, Castaldo and Mansournia (_BMC Medical Research Methodology_ 2026, 10.1186/s12874-026-03005-w; abstract
only) ask six chat models to judge 25 false statements about statistical tests: most are rejected, yet the
explanations often bring in "ritualistic reliance on thresholds" and "null privileging".

So it is established, for proprietary chat models and p-values, that language models lean on significance
thresholds when they read results. Left open: whether that habit overrides an explicit and different rule the model
has been told to apply and whose inputs it has itself written down; at which step of the derivation it enters; and
what it does to decisions when the evidence changes.

**Medical evidence that changes, is counterfactual or is retracted.**
Mo et al. (MedCounterFact, arXiv 2601.11886): models follow implausible substituted evidence; medical fine-tuning
does not help. Ha et al. (ACL Findings 2026): correct retraction status with web results, yet retracted papers
still cited. Zeng et al. (ChronoEvo, arXiv 2610.30631): recognition of a guideline revision exceeds its full
incorporation, judged by a language model. Thede et al. (MedKIT, arXiv 2609.38543): recall of updates improves
while compositional and operational use stays near baseline, with MedGemma among the models. DeYoung et al.
(arXiv 2301.13844): summarisers are under-sensitive to removing the trials that flip a meta-analysis.

**Incremental recomputation costs less and models do not do it unaided.**
Jiang (Zenodo preprint): an exact incremental update needs 7.8% of from-scratch operations while reasoning models
re-derive what they are told is valid; the author recommends system-side dependency bookkeeping. Chu (arXiv
2610.03902): local repair of derived memory against re-reading in intensive-care records, with costs charged.
Truth maintenance (Doyle 1979; de Kleer 1986), self-adjusting computation (Acar et al.) and AGM revision
(Alchourrón, Gärdenfors, Makinson 1985; Darwiche and Pearl 1997) are the classical base, and "selective revision"
is already a term of art (Fermé and Hansson 1999) with a different meaning from the informal one used here.

## 5. What was not found

Not found in these searches, which is weaker than "does not exist":

1. A benchmark that gives a model the study-level effects of a real meta-analysis, changes that evidence, and scores
   patient-specific decisions against a deterministic reference. Cluster D searched specifically for language
   models computing absolute risk reductions or numbers needed to treat from relative effects and baseline risk
   and found no such paper on arXiv.
2. A step-resolved account, in one response, of where a model's derivation from interval to decision breaks.
3. Any report that a model which is handed an explicit threshold rule, and writes that rule's own intermediate
   values correctly, nevertheless evaluates the comparison by statistical significance and the point estimate.
4. Any study of MedGemma 2 or of Gemma 4 internals on a clinical decision task. (Gemma 4 E4B appears as a
   behavioural subject in two works; no sparse autoencoders for Gemma 4 were found.)
5. Revision fidelity measured separately by the direction of the correct change (towards or away from an
   intervention) after a change in quantitative evidence. Zeng and Zhang report a direction asymmetry for
   patient-level risk estimates.

## 6. Consequence for the project

The first formulation, "a medical model recognises an evidence change but keeps its earlier decision", is largely
occupied: the two-stage protocol, the affected-and-preserved split, anchoring on one's own answer, decodability
during failure and token-level repair have all been published in the last six months, some on Gemma-family or
MedGemma models. Repeating them on MedGemma 2 would be a replication with a new model name.

What the development runs point to instead (ledger R1 and R2) is narrower and falls in the empty part of the
matrix: when the evidence is a pooled estimate with an interval and the decision is a patient-specific threshold on
that interval, MedGemma 2 reads every number correctly and then evaluates the threshold comparison as a textbook
significance test (interval excludes no effect, point estimate meets the requirement). That would make its
decisions insensitive to exactly the evidence changes that matter most clinically: a retraction that leaves an
effect "significant" but no longer large enough for this patient.

If the remaining development runs and the held-out run bear this out, the claims that could be made are:

| Claim                                                                                                                                                  | Condition for making it                                                                                                                       |
| ------------------------------------------------------------------------------------------------------------------------------------------------------ | --------------------------------------------------------------------------------------------------------------------------------------------- |
| A benchmark of real meta-analytic evidence, controlled evidence changes and patient-specific decisions with a deterministic, cross-validated reference | Released with its limitations (hypothetical patients and baseline risks, counterfactual retractions)                                          |
| A step-resolved measurement (structured derivation plus teacher-forced read-out of each step) that separates reading, comparison and rule application  | Shown to predict free generation                                                                                                              |
| The comparison step follows significance and the point estimate rather than the declared rule, in MedGemma 2 E4B at 4-bit precision                    | Confirmed on held-out clusters; reported with the neutral-frame and base-model controls whatever they show; McShane et al. read in full first |
| Revision fidelity is asymmetric in the direction of the correct change                                                                                 | Confirmed on held-out clusters in free generation, conditional on a correct earlier decision                                                  |
| Writing the comparison out restores the declared rule at a fraction of the cost of free reasoning                                                      | Meets its pre-stated criterion on development items and then on held-out clusters                                                             |

Claims that must not be made on this evidence: that dependency tracking, selective recomputation or belief revision
is new; that "knowing without acting" is newly discovered; that the result holds for MedGemma 2 at full precision
or for the 26B checkpoint; that it holds for clinical practice (patients and thresholds are hypothetical); that any
internal mechanism is established without the controls of section 4's interpretability work.

## 7. What was not checked

- The adversarial re-read of the fifteen closest works, and the completeness critic, did not run.
- Clusters D, E and F did not return structured records; their notes were read in part by the main session
  (cluster D in full for its main records, E for two records, F in full).
- Read from the abstract only: Rovetta et al.; the Trojan Paper benchmark; He, Hu et al. (Grounded Continuation);
  otto-SR; twenty-six of cluster C's thirty-three records.
- AGM-Bench and ReviseQA were not reached. arXiv 2611.13562 ("An evidence-traceable benchmark of clinical
  reasoning in large language models") was seen by title only.
- PubMed, Google Scholar and Semantic Scholar were not searched directly (the last was rate-limited throughout).
- Works posted after about 5 December 2026 may be missing. Three of the closest works are less than ten days old.
- No human expert has reviewed this assessment.
