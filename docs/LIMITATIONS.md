# Limitations

What this project cannot support, stated once and in one place. Each item names what was done about it, if
anything. Status as of 2026-12-09: development complete, confirmatory run not yet made.

## The model

- **One model in one 4-bit conversion.** Every free-generation result is from MedGemma 2 E4B in a community
  conversion to 4 bits (Q4_K_M). The official weights need about twice this machine's memory and the 26B checkpoint
  far more. The model card says converted versions may behave differently and should be validated separately. A
  second conversion of the same model and the base model are probed, which shows whether a finding depends on one
  conversion file or on the medical tuning; it does not show what full precision does. _Open:_ the same probes on
  the official weights, which is a few hours on a machine with 24 GB.
- **One decoding regime for the scored answers.** Structured answers are decoded greedily under a grammar with
  reasoning off. The model card recommends sampling. The probes give exact probabilities, so the expected accuracy
  under sampling at temperature 1 is reported for every probed step, and reasoning mode, the recommended sampler,
  the unconstrained answer, a free-form answer and a generic reasoning field are measured on a subsample. The
  default structured format is a deliberate object of study (cheap structured extraction is how such models are
  often used), not the model's best effort.
- **The default format is a known weak configuration.** An object whose answer fields come first, decoded greedily
  under a grammar, loses accuracy on reasoning tasks in general (Tam et al.; Lee et al.; Kumar et al.). That the
  default format fails is therefore not a finding about statistics or medicine. The findings are what it does
  instead of the rule and what removes it. How much of the failure belongs to the grammar, to the object or to the
  order of its fields rests on 60 held-out items per comparator, reported without a test.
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
  the context this machine allows, so chains of updates and reversals are evaluated only by recomputation at their
  final version, not as revision in context.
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
- **Controlled intervals are the author's numbers.** The functional form of the first comparison was found on one
  set of hand-chosen values and is checked on a second set fixed before it was run. That is a replication on other
  numbers by the same author in the same wording, not an independent confirmation. Before that replication the same
  form had been seen three times on development material: on real evidence, on the first controlled set, and on a
  factorial grid of 1,344 controlled intervals built for the activation analysis (93.9% of its prompts are answered
  as "lower limit above zero and requirement below the point estimate"). The third look came after the
  replication's conditions were written and did not change them.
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

- The findings are instances of known classes: a stated rule that loses to a familiar reading, an answer-first
  structured format that fails, a reasoning-first schema that repairs it. Only the instance is offered as new, and
  only as "not found in two searches" (`NOVELTY.md`).
- A rule of this kind is better applied by code than by a model, and those who own such rules do so. The results
  describe what a model does when it is asked to apply one anyway; they are not an argument that it should be.
- Nothing here is clinical advice or evidence about the safety of any use of the model. MedGemma is not a medical
  device, and the terms it is released under put validation for any clinical purpose on the developer who uses it.
- This is independent research. It is not affiliated with, endorsed by or conducted with Google or Google DeepMind.
- "Not found in the literature" (see `NOVELTY.md`) is the result of a search that was cut short and is weaker than
  "does not exist".
