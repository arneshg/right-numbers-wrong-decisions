# Limitations

What this project cannot support, stated once and in one place. Each item names what was done about it, if
anything. Status as of 2026-12-11: development complete; the confirmatory run was made once under the frozen protocol and
analysed by the frozen analysis. H1 to H5 were met; the pre-specified replication of the functional form was not.

## The model

- **One model in one 4-bit conversion.** Every free-generation result is from MedGemma 2 E4B in a community
  conversion to 4 bits (Q4_K_M). The official weights need about twice this machine's memory and the 26B checkpoint
  far more. The model card says converted versions may behave differently and should be validated separately. A second conversion of the same model and the base model were probed in the default format, to show whether a
  finding depends on one conversion file or on the medical tuning. They do not show it: by the protocol's
  definition the verdict for both is "no conclusion", because the replication conditions hold in neither, and no
  statement that another model shows the same pattern is made. Nor do the probes show what full precision does. _Open:_ the same probes on
  the official weights, which is a few hours on a machine with 24 GB.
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
- **No statement about other models.** Nothing here was run on another model family.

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
- **No human baseline and no clinician review.** No clinician has reviewed the benchmark, the rule or the findings.
- **No judge model.** Every score is a comparison with a deterministic reference. Reasoning text is never scored.

## The inference

- **Development and confirmation are by one author on one machine.** The held-out topics are untouched until the
  protocol is frozen, the freeze binds the requests and the code by hash, and the protocol was attacked before
  freezing by reviewing agents (language models briefed by the author, not independent experts). None of this
  replaces replication by someone else.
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

## The claims

- The findings are instances of known classes: an answer-first structured format that fails, and text written
  before the answer that repairs it. The generic member of the second class, a reasoning field before the object,
  did not repair it here (BSRA 64.9 beside 63.0 for the default); writing each condition did (99.8). A stated rule
  that loses to a familiar reading is a third known class; an instance of it is claimed only as far as H2 and H3
  reach, because the exact reading found in development was not replicated. Only the instance is offered as new, and
  only as "not found in two searches" (`NOVELTY.md`).
- A rule of this kind is better applied by code than by a model, and those who own such rules do so. The results
  describe what a model does when it is asked to apply one anyway; they are not an argument that it should be.
- Nothing here is clinical advice or evidence about the safety of any use of the model. MedGemma is not a medical
  device, and the terms it is released under put validation for any clinical purpose on the developer who uses it.
- This is independent research. It is not affiliated with, endorsed by or conducted with Google or Google DeepMind.
- "Not found in the literature" (see `NOVELTY.md`) is the result of a search that was cut short and is weaker than
  "does not exist".
