# Novelty assessment

Status: **working draft, revised 2026-12-09 after a second pass and on 2026-12-10 after a full-text pass (section
4c).** The first pass was cut short. The second
(section 4b) was run as an adversarial completeness check of seven areas the first had covered thinly, and it moved
several findings from "not found" to "an instance of something known". Section 7 lists what is still not done.
Nothing here is a verdict on novelty; that belongs to people who know the field and to a completed search.

## 1. How the search was done

Sources were reached with `curl` only (arXiv API and HTML, OpenAlex, Crossref, Europe PMC, PubMed Central, medRxiv
where it answered); web-search tools are blocked on this machine. Six clusters were assigned to reading agents on
2026-12-08, each told to verify every identifier by fetching it, to mark how much of each work was read, to quote
the text behind every positive matrix cell, and to run at least eight searches of its own for nearer work.

| Cluster                                                   | Outcome                                                                                                                                                                                                                                                     |
| --------------------------------------------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| A Google health-AI systems                                | Completed: 35 records, 44 searches                                                                                                                                                                                                                          |
| B Knowledge propagation, belief revision, anchoring       | Completed: 35 records, 25 searches                                                                                                                                                                                                                          |
| C Medical evidence change, retraction, outdated knowledge | Completed: 33 records, 34 searches                                                                                                                                                                                                                          |
| D Clinical evidence to patient decisions                  | Stopped by the account's usage limit after writing detailed notes; its main records were transcribed into `literature/records_manual.json`                                                                                                                  |
| E Mechanistic interpretability of context against prior   | Stopped likewise; notes exist; two records transcribed                                                                                                                                                                                                      |
| F Classical foundations                                   | Stopped after verifying 44 bibliographic records by DOI; the question about the dataset's direction convention was answered separately from the source article                                                                                              |
| G Significance-based reading of evidence                  | Run inline on 2026-12-09 after the development results (five queries); McShane et al. then read in full and its ten citing works listed (OpenAlex)                                                                                                          |
| I Completeness check of seven areas                       | Run on 2026-12-09 by a separate agent told to find each finding in prior work: 79 records, 67 from the abstract and 12 in part, about 60 logged queries; the fourteen records that bear most on the claims were re-fetched by the main session (section 4b) |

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

## 4b. What the second pass added (2026-12-09)

A separate reading agent was told to assume that each finding of this project had been reported before and to look
for where, in seven areas: structured output, stated rules against familiar conventions, numeric comparison,
confidence intervals and statistical inference, step-wise probing, medical foundation models, and reasoning mode
against cheaper substitutes. It logged 79 records (67 read from the abstract, 12 in part, none in full) with its
queries in `literature/notes/I_completeness_check.md` and `literature/records_I.json`. The main session
re-fetched every record cited in this section except one web page (Abdullin) and one record verified in the first
pass (Wu et al.): fifteen from the arXiv API, whose abstracts it read, and three by DOI from Crossref (title,
authors, venue and date only). The statements below rest on those abstracts and on the sections the notes name.

**An answer-first object under a grammar is a known weak configuration, and a reasoning field before the answer is
its known remedy.** Tam et al. (arXiv 2408.02442) report that format restrictions lower reasoning accuracy. Lee,
D'Antoni and Berg-Kirkpatrick (arXiv 2604.03616) find that most of the loss comes from asking for the format, not
from the decoder's mask, and that reasoning first or extended thinking recovers it. Kumar et al. (arXiv 2610.12056)
find that the loss depends on the order of fields: with the reasoning first a structured answer matches free form,
with the answer first it falls steeply, most in small models; they name finer-grained fields as an open question.
Nguyen et al. (arXiv 2610.35328) separate format, validity and reasoning constraints and show that a grammar which
enforces a reasoning pattern can raise accuracy. The practice has a name, schema-guided reasoning (Abdullin 2025;
analysed by Somov et al., arXiv 2603.16475). Le (arXiv 2604.14862) shows under constrained greedy decoding that the
wording of one key moves accuracy in both directions, and Lin (arXiv 2608.08254) that a required reasoning field
does what native reasoning did not. So this project's default format is the configuration this literature expects to
fail, its remedy is an application of a known technique, and its observation that field names decide a one-token
answer is an instance of a known effect.

**A stated rule that loses to a familiar reading is a known class.** Thota et al. (arXiv 2602.17520) call it
semantic override: a model reverts to the conventional meaning of an operator that the prompt has redefined.
Thimmaiah et al. (arXiv 2510.03415) find the same for program semantics, and Wu et al. (arXiv 2307.02477) for
counterfactual variants of familiar tasks. What this project describes, a rule on an interval limit answered by
significance and the point estimate, is an instance of that class. No study of that instance was found in nine
searches of three sources.

**A comparison can be available inside a model and not be stated.** Yuchi, Du and Eisner (arXiv 2602.07812) decode
the ranking of two numerals from hidden states of small open models that state it wrongly.

**Step-resolved audits against an explicit expert rule exist in evidence appraisal.** Huang et al. (arXiv
2609.11185) formalise the Cochrane risk-of-bias algorithm as a rule set and find atomic answers 98.9% consistent
while end-to-end consistency is 45.1%. Somov et al. show across twelve models that a decision agrees with the
model's own intermediate structure and often does not follow when that structure is edited, which warns against
reading consistency as mediation. Im et al. (arXiv 2610.30630) read next-token distributions along a fixed response
and patch activations in Gemma-4-E4B-it, the base model of the one studied here.

**MedGemma 2 has been studied once.** Toksöz and Işık (arXiv 2612.12130, 7 December 2026) audit it against Gemma 4
on six multiple-choice benchmarks at full precision. Its reported gain replicates. With thinking on, greedy decoding
collapses it (14.0% against 83.5% under the model card's sampler, with answers that loop to the token limit); with
thinking off, greedy decoding is harmless. Quantised models were not evaluated.

**Reasoning mode and rules: results go both ways.** It repairs rule application in some open models (Han et al.,
arXiv 2610.17643; Efe, arXiv 2612.02497) and hurts on a guideline-criteria task in Gemma 4 (Zhang et al., J Imaging
Inform Med 2026, 10.1007/s10278-026-02178-6).

**The rule's owners apply it in code.** The GRADE Working Group's tool rates certainty with coded decision rules
(Sousa-Pinto et al., J Clin Epidemiol 2026), and delegating a deterministic mapping to a tool removes most of the
corresponding failure elsewhere (Somov et al.). A language model converting risks to an absolute benefit is
reported near ceiling (Jiao et al., Research Square 10.21203/rs.3.rs-11277331/v1).

## 4c. What reading the cited works in full changed (2026-12-10)

Until this date most of the works cited in the manuscript's related-work section were known from their abstracts.
On 2026-12-10 two reading agents fetched and read each of the 31 works and wrote one record per work
(`docs/literature/fulltext/`, with an index): 29 in full, two (the GRADE articles of Guyatt et al. and Sousa-Pinto
et al.) from the abstract because the full text could not be obtained. Each record gives the place of every number
it quotes and a verdict on each sentence the manuscript said about the work. The manuscript's sentences were marked
"not supported" in 10 places and "needs rewording" in 23; section 2 was rewritten from the corrected sentences.

What it changes in this assessment:

- **The instance is still not found.** No work read shows a model substituting a significance-style reading for a
  stated threshold rule. The nearest are named in the manuscript: the error class of Wang et al. ("numbers are
  captured correctly, but their clinical meaning is misjudged", counted and not described), the endorsed misreading
  of an interval in Rovetta et al., the exchanged relational operators of Thimmaiah et al., the supplied cutoffs of
  He et al., and the complete triage rule of Srirag et al.
- **A supplied complete rule is usually applied.** In He et al. supplying the cutoff, the comparator and the action
  map raises action accuracy to 99.4% in five models. Our development finding goes the other way in one small
  4-bit model under an answer-first format. The paper must not read as if models in general fail to apply stated
  rules; the literature shows the reverse for larger models, and the extension asks how far ours reaches.
- **The remedy has more precedents than the manuscript said.** Text written just before an answer repairs errors in
  Guo et al. (the current value written again), in Park et al. (a reason before the answer, in a revision task, at
  a cost to the answers that should change in Gemma3-4B) and in Yun et al. (a judgement asked for as the first key).
  What remains ours is the specific content (the rule's own condition with the model's numbers) and the controls
  that separate it from proximity of the numbers and from a generic reasoning field.
- **"A reasoning field first repairs an answer-first object" was too simple.** Kumar et al. support it; the
  reasoning-first objects of Tam et al. and of Lee et al. still lose, and what recovers accuracy there is reasoning
  outside the formatted object. Our generic-reasoning-field control is therefore one of two remedies the literature
  offers, and the manuscript now says so.
- **Parts of the design have precedents.** Han et al. seal labels computed by an executable rule by hash and score
  pairs that must change and pairs that must not; Wu et al. check that the stated condition was taken in; Lampinen,
  Dasgupta et al. use a neutral-content control; Somov et al. write a corrected intermediate structure into the
  answer and watch whether the decision follows.
- **The rule and the convention.** GRADE guidance (from its abstract) compares an interval with a threshold of
  importance, as our rule does, but takes the conclusion from the side on which the point estimate lies and lets a
  crossing interval lower certainty. The reading the model applied on development material (significant, and the
  point estimate clears the requirement) is close to that convention. The manuscript now describes the failure as a
  convention applied where a different rule was stated. The full text of both GRADE articles should be obtained
  before submission.
- **About the model.** Toksöz and Işık show that the collapse of greedy decoding with thinking on belongs to
  MedGemma 2 E4B at its released precision and not to its base model, and they did not test quantised weights;
  Srirag et al. and Im et al. study Gemma-4-E4B, the base; Kumar et al., Park et al. and Fraile Navarro et al.
  include Gemma 3 4B. None tests what we test.

Not done by this pass: a new search. It read what was already cited. Works published since 2026-12-09, and works
the earlier searches missed, are not covered.

## 5. What was not found

Not found in these searches, which is weaker than "does not exist":

1. A benchmark that gives a model the study-level effects of a real meta-analysis, changes that evidence, and scores
   patient-specific decisions against a deterministic reference.
2. A step-resolved account of where a model's derivation from an interval to a decision breaks. Step-resolved audits
   of other derivations exist (section 4b).
3. A report that a model handed a rule on the limit of an interval evaluates it by statistical significance and the
   point estimate, or a description of what a model does in place of such a rule in functional form (which quantity
   the answer follows, which it ignores, where it switches on). The class is known; this instance was not found.
4. A study of MedGemma 2's internals, or of any Gemma 4 model's internals on a clinical task. The internals of
   Gemma-4-E4B-it have been read and patched on other tasks, and no sparse autoencoders for Gemma 4 were found.
5. A contrast, at one step of a derivation, between writing the rule's condition with its numbers, writing the same
   numbers side by side, and stating the decision mapping, against a generic reasoning field and a free-form answer
   on the same items.
6. Revision fidelity measured separately by the direction of the correct change after a change in quantitative
   evidence. Zeng and Zhang report a direction asymmetry for patient-level risk estimates.

## 6. Consequence for the project

The first formulation, "a medical model recognises an evidence change but keeps its earlier decision", was largely
occupied when the project began (section 4). The second pass shows that the general shape of what the development
runs found is occupied too: a constrained answer-first format that fails, a stated rule that loses to a familiar
one, a remedy that puts reasoning before the answer. Reporting those as discoveries would be wrong.

What is left is specific, and it is in the empty part of the matrix. When the evidence is a pooled estimate with an
interval and the decision is a patient-specific threshold on that interval, the rule MedGemma 2 applies in place of
the stated one can be written down: the interval excludes no effect and the point estimate meets the requirement.
That substitute is the conventional reading of a trial result. It makes decisions insensitive to the evidence
changes that weaken an effect while leaving it "significant", and it fails in one direction.

| Claim that could be made                                                                                                                                                | Condition for making it                                                                                                                                                                                                                            |
| ----------------------------------------------------------------------------------------------------------------------------------------------------------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| A benchmark of real meta-analytic evidence, controlled evidence changes and patient-specific decisions with a deterministic, cross-validated reference                  | Released with its limitations (hypothetical patients and baseline risks, counterfactual retractions)                                                                                                                                               |
| In a greedy, grammar-constrained, answer-first derivation, MedGemma 2 E4B at 4-bit precision answers the rule's first comparison by significance and the point estimate | Confirmed on held-out clusters and on a second set of controlled values; stated as an instance of semantic override under structured output, with that scope in the sentence; reported with the base model and the wording arms whatever they show |
| What that does to decisions after an evidence change: recomputation in the default format is not distinguishable from never changing the decision                       | Confirmed on held-out clusters, with the model-free lines on the same items                                                                                                                                                                        |
| Which ingredient of a reasoning-first schema is needed at this step: the written condition, the numbers alone, the mapping alone, a generic reasoning field, or prose   | The control contrast confirmed on held-out clusters; the other arms reported on the subsample as descriptive                                                                                                                                       |
| The cost of each way of answering correctly (tokens per correct decision), reasoning mode included                                                                      | Reported with decoding settings, token limits and the number of unfinished answers, given the audit of this model's thinking mode under greedy decoding                                                                                            |
| A description of the residual stream at the failing step on a factorial grid of controlled intervals                                                                    | Reported as description, with random-direction controls for any intervention                                                                                                                                                                       |

Claims that must not be made on this evidence: that a structured format failing, a stated rule being overridden, or
a reasoning-first schema repairing it is new; that the default format's failure is specific to statistics or to
medicine, unless the free-form and base-model results show it; that dependency tracking, selective recomputation or
belief revision is new; that "knowing without acting" is newly discovered; that the result holds for MedGemma 2 at
full precision or for the 26B checkpoint; that it holds for clinical practice (patients and thresholds are
hypothetical, and those who own such rules apply them in code); that reasoning mode in general does or does not
repair rule application; that any internal mechanism is established.

## 7. What was not checked

- Nothing in the second pass was read in full; 67 of its 79 records rest on the abstract. The first pass read 15
  works in full.
- Clusters D, E and F of the first pass did not return structured records; their notes were read in part by the
  main session (D in full for its main records, E for two records, F in full).
- Read from the abstract only: Rovetta et al.; the Trojan Paper benchmark; He, Hu et al. (Grounded Continuation);
  otto-SR; twenty-six of cluster C's thirty-three records; the audit of MedGemma 2 beyond the sections named in the
  notes.
- AGM-Bench and ReviseQA were not reached.
- Not searched: Google Scholar, Semantic Scholar (rate-limited throughout), PubMed directly, the ACL Anthology,
  OpenReview, medRxiv and bioRxiv directly, the Alignment Forum and LessWrong, vendor documentation on structured
  output. Long result lists were listed only in part (the notes give the counts).
- Works posted after about 7 December 2026 may be missing. Several of the closest works are days or weeks old.
- No human expert has reviewed this assessment.
