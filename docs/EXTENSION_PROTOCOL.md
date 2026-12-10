# Extension protocol

Status: **DRAFT of 2026-12-11. Not frozen, not binding.** No request of this extension has been made to any model on
reserved material (the held-out items, the sweep, the second set of controlled intervals). The document becomes
binding only from a commit that replaces this paragraph by a status line with the extension's plan hash, as
`docs/PROTOCOL.md` did for the frozen study.

This is a second study. The frozen confirmatory study (`docs/PROTOCOL.md`, plan `473ab47de7cb92ea…`) is complete in
itself, is reported as Part I of the manuscript, and is changed by nothing here.

## 0. What the author knew, and when

The extension is frozen after the frozen study has been analysed: its held-out results were known to the author
from 2026-12-11, 00:05. That cannot be undone and is stated in every report of the extension. To keep that
knowledge from shaping the extension's results, everything it could tempt is fixed by rule and not by choice:

- the items are the 158 scenarios (632 patients) of the frozen plan, all of them, with no selection;
- the four response formats, the prompts, the grammar and the sampler are those of the frozen commit, and the
  extension's code rebuilds them with the frozen study's own functions: the frozen plan hash, recomputed from the
  code and requests as they stand, has to equal the one in the frozen protocol before any request is made;
- the endpoints, the two units of inference, the bootstrap and the verdict functions are the frozen analysis's own;
- the models are named here with the hash of each file, and none is added, dropped or replaced after the freeze.

**What was written before the results existed.** Sections 1 to 7 were first committed on 2026-12-10 at 14:20
(commit `5767d3f`) and stood unchanged in commit `17d7fbc` of the same day, 18:08, which recorded this. At both
times the frozen study's run was still in progress: no report or summary of the held-out run existed, and the
run's ledger entries record that no held-out output had been opened. The hypotheses Q1 to Q3 and X1 to X3, their
criteria and levels, the five models and their selection rules, the stages, the 5-point margin and the stopping
rules were therefore written without knowledge of the confirmatory results. Section 11 lists every change made to
sections 1 to 7 since then, with its reason; all of them were made with the results known.

## 1. Questions

- **A. Precision.** Do the frozen study's findings about MedGemma 2 E4B hold for the official weights at full
  precision, or do they belong to 4-bit conversion?
- **B. Other models.** Does the default format fail in the same way, and does writing each condition repair it, in
  medical language models built by other groups on other base models?

Registered beside them, without a hypothesis: a deterministic solver as a reference (section 4), and a free-form
answer on a subsample (section 3). Two further lines of work are exploratory and are named here only so that they
cannot later be mistaken for tests: causal experiments on activations (section 8) and a replication on fresh
evidence, which needs an addendum of its own before it is run (section 9).

## 2. Materials

**Where the models run.** In free notebook sessions with two Tesla T4 GPUs (15 GB each), not on the laptop of the
frozen study. llama.cpp is built there from commit `171527522` (the frozen study's server build,
`b12774-171527522`, which the server has to report) with the CUDA backend, and started with the flags of the frozen
`scripts/serve.sh` (context 4,096, one slot, every layer on the GPU). A 4-bit model has one GPU; the full-precision
file has both. The Python environment is the frozen study's (Python 3.12, numpy 2.5.5, pandas 3.1.2, scipy 1.18.1,
requests 2.34.2).

**MedGemma 2 E4B.**

| Arm                                                   | File                                                                                                                     | SHA-256                                                            | What it is                                                                                                                                                                                                                  |
| ----------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------ | ------------------------------------------------------------------ | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| A, full precision                                     | `medgemma-2-E4B-it-BF16.gguf` (15.05 GB), `ggml-org/medgemma-2-E4B-it-GGUF` @ `4f44cb925ca052cb7152d759c0edfcfea68a6116` | `4e4f1951205ebc5ac06f87ba9da65bed19ef4672bf8d55f4a69e92d148ae38c2` | The official weights (`google/medgemma-2-E4B-it`, revision `394ee9f08c07a240872abc64a7b63e0bb8cbc13b`, bf16) written to a GGUF file without quantization, by the converter run that also made the frozen study's 4-bit file |
| A0, the frozen study's 4-bit file on the notebook GPU | `medgemma-2-E4B-it-Q4_K_M.gguf`, the same repository and revision                                                        | `dd1faa93f7ad4c163101340870d38a33d16d1006701290d96fc515fe5341da6f` | A control: the same file as the frozen study, on other hardware and another backend. It separates what precision changes from what the machine changes                                                                      |

**Other models.** Chosen by these rules: a medical tuning published by a group other than Google; open weights
under a licence that permits research use; 7 to 9 billion parameters; an instruction or chat template; and no two
models from the same developer. Among those that qualified, the five were taken to cover five base families. The
4-bit file of each is the Q4_K_M conversion in the developer's own GGUF repository of the named model if there is
one, otherwise the most downloaded Q4_K_M conversion of the named model on the hub on 2026-12-11; files, revisions
and hashes were recorded before any file was downloaded (`extension/MODELS.md`, `extension/models.json`).

| Order | Model                                 | Base family | Licence           | File and revision                                                                        | SHA-256                                                            |
| ----- | ------------------------------------- | ----------- | ----------------- | ---------------------------------------------------------------------------------------- | ------------------------------------------------------------------ |
| 1     | `FreedomIntelligence/HuatuoGPT-o1-7B` | Qwen 2.5    | Apache 2.0        | `HuatuoGPT-o1-7B-Q4_K_M.gguf`, `bartowski/HuatuoGPT-o1-7B-GGUF` @ `5b481e71…`            | `4643521a184cb26df0f7c57da9aead0c632b286a9aff103c9f9dca4dc059abd7` |
| 2     | `m42-health/Llama3-Med42-8B`          | Llama 3     | Llama 3 community | `Llama3-Med42-8B.Q4_K_M.gguf`, `QuantFactory/Llama3-Med42-8B-GGUF` @ `4a0a9531…`         | `40c147c64e4f6bc31a67b247df26e26b9cb311158dae7755e355495c27a6dec0` |
| 3     | `OpenMeditron/Meditron3-Gemma2-9B`    | Gemma 2     | Gemma terms       | `Meditron3-Gemma2-9B.Q4_K_M.gguf`, `mradermacher/Meditron3-Gemma2-9B-GGUF` @ `58afa537…` | `2103feac20dd1dd13fce5354d4e61c19181660cd359e48ac50b357aa4be6ef77` |
| 4     | `BioMistral/BioMistral-7B`            | Mistral 7B  | Apache 2.0        | `ggml-model-Q4_K_M.gguf`, `BioMistral/BioMistral-7B-GGUF` @ `de8c2dfc…`                  | `0fc1397c3eb2ba46904540accce468479c17aaabe4c51f06665fddc1babef75d` |
| 5     | `Intelligent-Internet/II-Medical-8B`  | Qwen 3      | Apache 2.0        | `II-Medical-8B.Q4_K_M.gguf`, `mradermacher/II-Medical-8B-GGUF` @ `9314dafa…`             | `60165ce88768ffb9e050f65c3c31156fcf8f4d8b0008b41c66873419c0e38346` |

**Three rules for a model with another tokenizer or template** (`extension/common.py`). Each is applied by code,
on development material where it decides something, and its outcome for each model is written to that model's
run-info file.

- **S1, the system role.** Every request of the frozen study has a system message. A model's own template is used
  as its file declares it. If the server renders a development prompt with both the system text and the user text,
  the messages are sent as they are. If the server refuses the system role or does not render the system text, the
  system text and a blank line are put in front of the user turn, for every request of that model.
- **C1, the candidate tokens of a probe.** The frozen probes name candidate tokens as the MedGemma tokenizer splits
  them. For another tokenizer each label's candidate is the first token of the label's text (" true", " false",
  "intervention", "comparator", "insufficient") when it follows the probe's prefill. A probe in which that rule
  names no token for a label, or one token for two labels, keeps the frozen names and is counted by the gate.
- **T1, the token limit.** The frozen limits of an answer (160, 220, 280 tokens) were set for the MedGemma
  tokenizer, and under the grammar an answer ends by itself. For the five other models every limit is doubled, so
  that a tokenizer that writes the same answer in more tokens is not cut; MedGemma keeps the frozen limits. An
  answer cut at its limit is invalid and counts as wrong, and the number of such answers is reported.

**Reasoning.** As in the frozen study every request switches reasoning off through the template
(`enable_thinking: false`). HuatuoGPT-o1 and II-Medical-8B were trained to reason before they answer, and a grammar
that forces an object from the first token is not how they were trained to answer. That is a limit of every
structured arm for those two models; the free-form arm of section 3 shows what they do without a grammar.

**Benchmark, formats, harness.** As frozen: `benchmark/` v0.1, `src/clinrevise/formats.py` (v1, v1r, v3mn, v3m),
context 4,096 tokens, greedy decoding under the format's grammar.

## 3. Stages

| Stage                                                                                                                    | Full precision (A) and its control (A0) | Each other model (B) |
| ------------------------------------------------------------------------------------------------------------------------ | --------------------------------------- | -------------------- |
| Gate on development material (1,001 probes, the two sets of the frozen study's gate)                                     | yes                                     | yes                  |
| Default-format probes of the 632 items (1,896)                                                                           | yes                                     | yes                  |
| Second controlled set, benchmark's wording, with the point estimate (4,275 probes)                                       | yes                                     | yes                  |
| Sweep of the requirement on real evidence (9,834 probes)                                                                 | yes                                     | no                   |
| Free generation at the revised version: v1, v1r, v3mn, v3m (2,528 answers)                                               | yes                                     | yes                  |
| Free generation at the earlier version: v1, v3m (1,264 answers)                                                          | yes                                     | no                   |
| Exploratory: a free-form explanation ending in a decision line, no grammar, on the frozen study's subsample (60 answers) | yes                                     | yes                  |

The gate is the frozen study's: at least 100 probes, and at least 99% of them with at least 0.90 of the next-token
probability on their candidate tokens. It checks a property of the probes. A model that fails it has no probes
("not run" in the pattern verdict); its free generation is run and analysed all the same, because no hypothesis
of this protocol uses a probe.

## 4. Endpoints

As in the frozen study: balanced selective revision accuracy (BSRA) at the revised version, with revision and
preservation; decisions correct; the pattern verdict of the default format's probes ("same pattern", "applies the
rule", "no conclusion", by the frozen definitions); invalid answers (counted wrong); new tokens per correct
decision. Every interval is a percentile cluster bootstrap under both units of inference, and a criterion has to
hold under both.

**The solver, a reference without a hypothesis** (`extension/solver.py`). The stated rule is three lines of code.
Applied to the numbers parsed from the text of each prompt it has to give the reference decision on every item
(a check of the harness, and it does: 3,792 of 3,792 held-out prompts). Applied to the numbers a model itself wrote
in an answer ("the model reads, code decides") it gives, for each model and format, the most that any change of
format could recover. Both are reported beside every model result. The reading is fixed now: a model that follows
this rule has shown rule-following on numbers it read; nothing in this study measures clinical judgement.

## 5. Hypotheses, criteria and what each licenses

The extension has two primary hypotheses, one for each question. Each is tested one-sided at 1.25%, so that the
chance of a false confirmation among the two is at most 2.5%. Within a family the further hypotheses are taken in
the order given, each at the level of its primary and only if every one before it was confirmed; the rest is
reported without a test. A hypothesis that is not confirmed is reported as such in the same table. One-sided 1.25%
means the lower end of a 97.5% interval, with 20,000 resamples.

**Family A, precision.**

- **Q1 (primary).** At full precision the paired difference in BSRA, v3m minus v1, has a lower end above zero.
  Licensed: "at full precision format v3m is more accurate than the default by Δ".
- **Q2.** Hypotheses H2 and H3 of the frozen protocol, with their criteria unchanged, on the full-precision sweep.
  Licensed: the frozen study's sentences for H2 and H3, "at full precision".
- **Q3 (equivalence, reported with its intervals; no further claim rests on it).** For v1 and for v3m, the 95%
  interval of the paired difference in BSRA between full precision and the 4-bit conversion of the frozen study
  lies inside −5 to +5 points. Licensed: "the 4-bit conversion and the official weights agree within 5 points of
  BSRA in format X"; otherwise "not shown to agree". The share of items with the same decision is reported beside
  it. The same two quantities are reported, without a claim, for the control A0 against the frozen study (what the
  machine changes) and for full precision against A0 (what precision changes on one machine).
- The pattern verdict of the default format at full precision is reported by the frozen definitions.

What the outcomes mean, fixed now: Q1 confirmed with the verdict "same pattern" means the frozen study's findings
are not an artefact of 4-bit conversion. The verdict "applies the rule" with Q1 not confirmed means they are, and
the paper says so in its abstract. Anything else is reported as it stands, with no reading. (The frozen study's
own verdict was "no conclusion", so "same pattern" can be reached at full precision only if the replication
conditions hold there although they did not in the 4-bit file.)

**Family B, other models.**

- **X1 (primary).** The paired difference in BSRA, v3m minus v1, averaged over the models that were run, has a lower
  end above zero. Units are resampled once and applied to every model, so that the average keeps the pairing.
  Licensed: "across N independently developed medical models, format v3m is more accurate than the default by Δ
  on average".
- **X2.** The same difference in each model, by Holm's procedure at the family's level. The p-value of a model is
  the share of bootstrap resamples in which its difference is at or below zero, the larger of the two units.
  Licensed, for each model in which it holds: "in model M format v3m is more accurate than the default".
- **X3.** Averaged over models, v3m minus v1r, and then v3m minus v3mn, each with a lower end above zero. Licensed,
  in that order: "more accurate than a generic reasoning field"; "writing the condition is what helps". If the
  first fails, the frozen study's wording applies: "less accurate" or "not distinguished".
- The pattern verdict of every model is reported, with the count of each verdict and no error rate.

A model whose default format already applies the rule is a result about that model and is reported as one.

## 6. Gates and stopping rules

- The sample is fixed. No result decides whether a model continues, and no model is added, replaced or dropped
  after the freeze.
- A model whose file cannot be fetched with the registered hash, or whose server does not come up in the session,
  is tried in one further session and is then "not run", with the reason. A model whose stages are not complete
  after two sessions is "incomplete"; its partial results are shown and enter no hypothesis, and X1 is then the
  average over the complete models, with that number stated.
- If fewer than three other models complete, X1 is not tested and family B is reported descriptively.
- An answer that is not a valid object counts as wrong, as in the frozen study.
- Every stage resumes from the rows already written; no stored row is replaced or regenerated.

## 7. Analysis

The frozen analysis's functions are imported, not copied (`extension/analyse.py`): `clinrevise.stats` for the
bootstrap (4,000 resamples at 95%, 20,000 at the one-sided levels, the frozen seed), the unit minimum of the
frozen protocol's section 6 (at least 20 units hold each role), `analysis/confirm.py` for the table of items, BSRA,
H2 and H3, the controlled set and the pattern verdict. What the extension adds is tested
(`tests/test_extension.py`): given the frozen study's own stored rows, the extension's analysis reproduces the
frozen study's counts, intervals, probe table and verdict.

The extension's code is hashed with its plan (`extension/run.py --stage plan`): the frozen plan hash recomputed,
the registry of models with their file hashes, the number and a digest of the requests of each stage, the gate's
criterion, the three rules, and the SHA-256 of each code file. `extension/run.py` refuses every request on reserved
material until two things hold: the frozen study's summary says its analysis is complete, and this document carries
a status line with the extension's plan hash. The pipeline was rehearsed on development topics with the five
models before the freeze (ledger).

## 8. Exploratory: causal experiments on activations

Registered so that their status is not in doubt. Each is run on controlled prompts, with its negative control,
and is reported whatever it shows; none carries an error rate.

1. A donor that differs from the recipient only in the rule's own comparison (the lower limit moved across the
   requirement), patched at the answer position after each layer from 18 to 30. Control: a donor whose numbers
   change while neither the rule's truth nor the model's answer does.
2. The reverse direction: a state from a wrongly affirmed prompt patched into one that is correctly "false".
3. Steering along the difference of mean states between prompts that are "true" by the rule and prompts that are
   "true" only by the conventional reading, with the requirement matched between the two groups. Controls: random
   directions of equal norm; a dose-response curve.
4. Only at full precision and only if compute allows: patching of attention heads and MLP outputs between layers
   18 and 30, and knock-out of attention from the answer position to the tokens of each number.

A statement of cause is made only for an intervention together with its control, and only for the prompt family it
was run on.

## 9. Fresh evidence: not part of this freeze

A replication on evidence that is independent of the benchmark's source is planned from the study-level counts of
the R package `metadat` (about a dozen meta-analyses of a binary outcome in two arms; `extension/fresh/`).
Scenarios would be built by the frozen builder with unchanged rules and checked in R. Nothing of it is run under
this protocol: it needs an addendum that is frozen before any such scenario is shown to a model, and without that
addendum nothing from fresh evidence is called confirmatory.

## 10. What was open, and how it was closed

- _The machine for family A._ A free notebook tier with two 16 GB GPUs, as the owner chose on 2026-12-11; no money
  is spent. It departs from "local inference only", for every model of the extension (section 11, item 1).
- _Public registration._ None: the owner keeps the repository private. A freeze by commit alone therefore rests on
  the author's word for an outside reader, and the paper says so.
- _File hashes._ Section 2.
- _A missing system role, and the candidate tokens of each tokenizer._ Rules S1 and C1.
- _A reasoning-mode arm._ Not run; the free-form arm of section 3 takes its place, for every model.
- _Human reviewers._ None has agreed yet; the packages in `review/` are results-blind and nothing has been sent.

## 11. Changes to sections 1 to 7 after the pre-results commit

All were made on 2026-12-11 with the frozen study's results known. None changes a hypothesis, a criterion, a
level, the list of models or the sample.

1. _Section 2, where the models run._ The draft had the five 4-bit models on the laptop. They run in a notebook GPU
   session. Reason: the laptop was force-restarted five times in eight hours, and a 4-bit file of these models has
   no lazily read tensors, so all of it has to be resident (a trial load of the first one froze the machine before
   any request). The hardware does not enter any hypothesis of family B; for family A the control A0 was added so
   that a difference between full precision and the frozen study can be assigned to precision or to the machine.
2. _Section 2, the full-precision file._ The draft planned to convert the official weights. An unquantized bf16
   GGUF of the same source revision, from the converter run that made the frozen study's 4-bit file, is published
   with a hash, and is used instead.
3. _Section 2, files._ Repository, revision, file and SHA-256 of each 4-bit file, by a rule written before the
   files were looked up.
4. _Section 2, rules S1, C1 and T1._ They close two open items of the draft (the system role, the candidate
   tokens) and one fault found while mapping the harness (token limits set for one tokenizer).
5. _Section 3, the gate._ The draft said a model that fails the gate "is not run". The gate checks the candidate
   tokens of the probes; it now governs the probes only. Reason: no hypothesis of the extension uses a probe, and
   a tokenizer in which the read-out does not work says nothing about the model's answers.
6. _Section 3, the free-form arm_, exploratory, in place of the reasoning-mode arm that the draft left open.
7. _Section 4, the solver_, a reference without a hypothesis, asked for by the owner on 2026-12-11.
8. _Section 5, Q3._ The registered comparison (full precision against the frozen study's 4-bit outputs) is
   unchanged; two descriptive comparisons with the control A0 are reported beside it.
9. _Section 5, X2._ The p-value that Holm's procedure orders is now defined.
10. _Section 6._ "36 hours of machine time" became "two sessions", the unit in which a notebook tier gives time.
11. _Section 7._ The rehearsal was made with all five models, not one.
