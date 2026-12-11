# Limitations

What this project cannot support, stated once and in one place. Each item names what was done about it, if
anything. Status as of 2026-12-11: both studies are complete. Part I, the confirmatory run, was made once under the
frozen protocol and analysed by the frozen analysis: H1 to H5 were met; the pre-specified replication of the
functional form was not. Part II, the registered extension, was run under its own frozen protocol and analysed by
its registered analysis: Q1 to Q3 and X1 were confirmed, X2 was not, and X3 was not tested. The limits of Part II
are in their own section ("Part II, the registered extension") and, where they change a limit of Part I, beside
it.

## The model

- **One model in one 4-bit conversion.** Every free-generation result is from MedGemma 2 E4B in a community
  conversion to 4 bits (Q4_K_M). The official weights need about twice this machine's memory and the 26B checkpoint
  far more. The model card says converted versions may behave differently and should be validated separately. A second conversion of the same model and the base model were probed in the default format, to show whether a
  finding depends on one conversion file or on the medical tuning. They do not show it: by the protocol's
  definition the verdict for both is "no conclusion", because the replication conditions hold in neither, and no
  statement that another model shows the same pattern is made. Nor do the probes show what full precision does.
  _Done in Part II:_ the official weights at full precision were run on Part I's 632 items, its probes, its
  second controlled set and its sweep, on notebook GPUs. They agree with the 4-bit file within 5 points of BSRA in
  both formats (Q3), H2 and H3 hold at full precision (Q2), and their pattern verdict is also "no conclusion". The base model at full precision shows the same failure and repair (arm G, a description with a
  sentence fixed in advance).
- **One decoding regime for the scored answers.** Structured answers are decoded greedily under a grammar with
  reasoning off. The model card recommends sampling. The probes give exact probabilities, so the expected accuracy
  under sampling at temperature 1 is reported for every probed step, and reasoning mode, the recommended sampler, the unconstrained answer and a free-form answer are measured on a
  subsample of 60 items (reported without a test); a generic reasoning field is measured on every item, with its
  contrast registered under H1. The
  default structured format is a deliberate object of study (cheap structured extraction is how such models are
  often used), not the model's best effort.
- **The default format is a known weak configuration.** An object whose answer fields come first, decoded greedily
  under a grammar, loses accuracy on reasoning tasks in general (Tam et al.; Lee et al.; Kumar et al.). That the
  default format fails is therefore not a finding about statistics or medicine. The findings are at which requirements its two comparisons fail (H2 to H4) and which change of format removes the
  failure (H1 and its further sentences). How much of the failure belongs to the grammar or to the object rests on
  60 held-out items per comparator, reported without a test; the order of its fields (a reasoning field in front)
  and the written condition against the numbers alone were compared on all 632 items, each with a contrast
  registered under H1.
- **Other models: five files, not a population.** Part I ran no other model family. Part II ran five medical models
  from other developers, each as one 4-bit file; its statements are about these five files on these 632
  decisions, not about medical models in general (next section).

## The task

- **One rule.** The decision rule compares a 95% interval of the absolute risk reduction with a patient's stated
  requirement. It was chosen because it is precise, has a deterministic answer and departs from the conventional
  reading of an interval. Clinical decisions are not made this way, and a model that fails this rule has not thereby
  been shown to fail at clinical reasoning.
- **One family of prompts.** One system prompt, one wording of the rule, one field naming, absolute effects always
  displayed. Field names alone can decide a one-token answer (ledger R6b). Wording arms in the controlled intervals
  and a manufacturing frame test some of this; they are not a survey of wordings.
- **Hypothetical patients.** Baseline risks are three fixed values per topic and requirements are chosen by the
  benchmark to lie at set distances from decision boundaries. No patient data of any kind is used.
- **Mostly controlled evidence changes.** Withdrawals, corrections and duplicates are perturbations of real
  evidence. Only the addition of the newest study and the protocol restrictions use real attributes, and the
  earlier evidence state is a reconstruction from publication years, with three topics whose year column is
  unreliable. The update notices are templates and assert nothing about the named studies.
- **One update per conversation.** A conversation holding more than two versions of an evidence table does not fit
  the context this machine allows, so chains of updates and reversals were not run (protocol section 3: scenarios with several updates are not part of
  the run; `docs/COVERAGE.md`, row G).
- **One data source,** with odds ratios converted to absolute risks at assumed baseline risks. Topics with fewer
  than 5 or more than 15 studies are excluded.

## The measurement

- **Probes condition on correct text.** A teacher-forced probe measures a step given a correct derivation up to
  that step. It agrees with free generation where both exist (ledger R1 stage A), but only free generation is used
  for the primary endpoint.
- **"Revision" in the fresh condition is recomputation.** In the fresh condition the model sees one version of the
  evidence. Revision and preservation there are accuracy on the patients whose decision should change and on those
  whose decision should not. Only the sequential condition, and hypothesis H5, concern a model that has the earlier
  evidence and its own earlier answer in view.
- **No human baseline and no human expert review.** No clinician, statistician or other human expert has reviewed
  the benchmark, the rule or the findings of either study. Every review so far (of both protocols, the code and
  the manuscript) was made by AI agents briefed by the author. Review packages for a clinician, a statistician and
  a machine-learning researcher are prepared in `review/`; none has been sent.
- **No judge model.** Every score is a comparison with a deterministic reference. Reasoning text is never scored.

## The inference

- **Development and confirmation are by one author.** Part I was developed and run on one machine, Part II on
  notebook GPUs by the same author. The held-out topics are untouched until a protocol is frozen, each freeze binds
  the requests and the code by hash, and each protocol was attacked before freezing by reviewing agents (language
  models briefed by the author, not independent experts). None of this replaces replication by someone else.
- **Clusters.** The rule that links topics into evidence clusters joins unrelated topics through common study-name
  strings; one held-out cluster holds 44 of 159 topics. Confirmatory intervals are therefore given under two units
  of inference and a conclusion needs both.
- **Small numbers behind some development statements.** The curve of the first comparison on real evidence rests on
  12 development topics; the reasoning-mode comparison on 40 items; percentile intervals on about ten clusters are
  too narrow. The ledger states the denominator beside each number.
- **The functional form found in development was not replicated.** The form of the first comparison (a change point
  that follows the point estimate one for one in every order of the rule's lines, behind a gate that is all or
  nothing for every lower limit above zero) was found on one set of hand-chosen values and checked on a second set
  fixed before it was run. On the second set two of the four conditions fail. The slope of the change point on the
  point estimate is 0.81, 0.71 and 1.00 in the three orders where at least 0.8 in each was needed. The gate holds
  at and below zero (0 of 105 probes affirmed) and just above it (21 of 21 at a lower limit of 0.3, 18 of 18 at
  1.5) and fails at lower limits 3 and 5 (3 of 12 and 4 of 6). The two other conditions hold (slope on the upper
  limit -0.09, -0.13, -0.10; mean distance of the change point from the point estimate 0.98). None of the four
  wording arms meets the four conditions (with neutral names the slopes are 0.17, 0.17 and 0.21). By the protocol's
  definition the pattern verdict is therefore "no conclusion", and the form stays a development finding. What the
  confirmatory run supports about the first comparison is H2 as registered: on real evidence it is wrongly affirmed
  at 75.5% of the requirements between the lower limit and the point estimate when the lower limit is above zero,
  at 30.4% of those between the point estimate and the upper limit, and at 0.2% when the lower limit is not above
  zero. The replication was on other numbers by the same author in the same wording, with conditions fixed in
  advance and no error rate, and the gate condition rests on 12 and 6 probes at the two lower limits where it
  fails. Before it the same form had been seen three times on development material: on real evidence, on the first
  controlled set, and on a factorial grid of 1,344 controlled intervals built for the activation analysis (93.9% of
  its prompts are answered as "lower limit above zero and requirement below the point estimate"). Seeing it three
  times on development material did not make it hold on new numbers.
- **Criteria were changed after the rehearsal was seen.** A review of the protocol after the rehearsal led to
  stricter or more exactly defined criteria (a fixed order for the further sentences of the primary hypothesis,
  exact rules where a rate is 0% or 100%, the revision-in-context hypothesis judged only on a complete stage). One
  change is not simply stricter: the second condition of that hypothesis now compares BSRA where it compared
  decisions correct over all items, which is stricter for decisions that should change and less strict for those
  that should stay (protocol section 8). No held-out output existed, but the changes were written by someone who
  had seen the development numbers.
- **Activation analyses are descriptive.** Reading a variable from the residual stream shows that the information
  is available at a position, not that the model computes or uses it. Interventions touch one position.

## Part II, the registered extension

- **Designed with Part I's results known.** The extension was designed and frozen after Part I had been analysed.
  Its items, prompts, endpoints and verdict functions are Part I's, rebuilt by Part I's code, and the wording of its
  criteria, its levels, its margin, its five models and its 632 items were committed while Part I's run was still in
  progress. Other choices were made with Part I's results known, among them which models enter X1, that X1 must
  hold on both sets of models, and the order and level at which Q3 and X3 are reached (protocol section 11 lists
  every change with what was known when). Neither protocol was publicly registered; for an outside reader a freeze
  by commit rests on the repository's history and the author's word.
- **Four of the five other models are 4-bit files made by third parties.** HuatuoGPT-o1-7B (bartowski, with an
  importance matrix), Llama3-Med42-8B (QuantFactory), Meditron3-Gemma2-9B and II-Medical-8B (mradermacher) are
  community conversions; only BioMistral-7B's file is its developer's own. Each file was chosen by a rule fixed
  before the files were looked at (`extension/MODELS.md`), but none was compared with its model's full-precision
  weights, so a result for one of these models is a result for that file.
- **Greedy decoding under a grammar.** Every structured answer of every model is decoded greedily under the grammar
  of its format, as in Part I, with every sampler that could move a greedy choice set to neutral. Nothing here says
  what these models do under their recommended samplers.
- **One rule and the same 632 decisions.** Part II uses Part I's rule, prompts and items. It adds models and
  precision; it does not add tasks, wordings or evidence.
- **Two models trained to reason cannot answer in their own way in the structured formats.** HuatuoGPT-o1-7B and
  II-Medical-8B were trained to reason before they answer, which a grammar that forces an object from the first
  token does not allow. This limits every structured comparison for those two. Without them the mean of v3m minus v1
  over the other three was 1.6 points (97.5% −1.8 to 4.4; a description).
- **The free-form arm measures instruction-following for two models.** Part I's parser found the required decision
  line in 1 of 60 answers of Llama3-Med42-8B and in none of BioMistral-7B's (in the rehearsal both put the decision
  inside a sentence), so their 0 of 60 correct in that arm says that they did not follow the answer format, not
  how they decide. The parser was kept as frozen. The arm is exploratory and on 60 items.
- **Notebook hardware.** Part II ran on two Tesla T4 GPUs with CUDA, not on Part I's laptop with Metal. The control
  arm A0 measures what the machine changes: Part I's own file gave the same decision on 99.2% (v1) and 100.0% (v3m)
  of items, and the same file asked again in another session (A0R) gave 100.0% in both formats.
- **The descriptive arms carry no test.** The repeat (A0R), the 26B checkpoint (S) and the base model (G) license
  no sentence about a hypothesis. For G one sentence was fixed in advance and its condition held; for S nothing was
  fixed, and its numbers (BSRA 71.1 in v1, 99.9 in v3m) are a description of one 4-bit file run in free generation
  only.
- **Corrections after the freeze.** Two, both recorded in `LEDGER.md` (2026-12-11) and kept beside what they
  correct. (1) In the causal experiments, the registered analysis joined the rows of one patch set
  (`reverse_point`, where 37 recipients serve in 82 pairs) to their pairs by recipient, counting 198 rows a layer;
  `post_freeze/ext_causal_by_position.py` joins them by position, reproduces the three other sets exactly, and
  corrects that one. Both outputs are reported. (2) The base model's arm stopped at its session's time budget with
  2,508 of 2,528 answers. Its first top-up session (`h5-g`) could not resume from the stored rows, because the code
  archive had been uploaded again with two files written after the freeze in its paths; it added no row. The two
  files were moved to `post_freeze/`, which restored the frozen archive exactly, and a second top-up (`h6-g`)
  completed the arm. Families A and B had been analysed before either top-up and are not affected.
- **No replication on fresh evidence.** A search for a second source of study-level data found one large
  collection, derived from Cochrane reviews and declared CC BY 4.0, that cannot be used as delivered: it lacks the
  names of comparisons and outcomes and the direction of each outcome, which every scenario needs, the reuse of its
  counts under its declared licence is unsettled, and it lacks the fields for two kinds of change
  (`extension/fresh/SEARCH.md`). No such replication was run.
- **Causal experiments are exploratory.** They carry no error rate, act at one position on controlled prompts of one
  model file, and cannot tell a direction of the rule from a direction of confidence.

## The claims

- The findings are instances of known classes: an answer-first structured format that fails, and text written
  before the answer that repairs it. The generic member of the second class, a reasoning field before the object,
  did not repair it here (BSRA 64.9 beside 63.0 for the default); writing each condition did (99.8). A stated rule
  that loses to a familiar reading is a third known class; an instance of it is claimed only as far as H2 and H3
  reach, because the exact reading found in development was not replicated. Only the instance is offered as new, and
  only as "not found in two searches" (`NOVELTY.md`).
- The repair does not carry over in general. Across five other medical models writing the condition helped on
  average (X1) but was confirmed in three models only (X2); in Llama3-Med42-8B it made the answers worse. What a
  structured format does for rule-following belongs to a model and a format together.
- A rule of this kind is better applied by code than by a model, and those who own such rules do so. The results
  describe what a model does when it is asked to apply one anyway; they are not an argument that it should be.
- Nothing here is clinical advice or evidence about the safety of any use of the model. MedGemma is not a medical
  device, and the terms it is released under put validation for any clinical purpose on the developer who uses it.
- This is independent research. It is not affiliated with, endorsed by or conducted with Google or Google DeepMind.
- "Not found in the literature" (see `NOVELTY.md`) is the result of a search that was cut short and is weaker than
  "does not exist".
