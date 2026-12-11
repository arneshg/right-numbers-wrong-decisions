# Extension protocol

Status: **FROZEN** on 2026-12-11 at 06:00 IST; extension plan sha256
`79fcb5845f7e1b546751af95c75b6d008a337a8f886d264e9bbe2237fea70b2c`. Binding from the commit that wrote this line.
Before that commit no request of this extension was made to any model on reserved material (the held-out items, the
sweep, the second set of controlled intervals); the registered files had been run on development material only, and
the plan hash above was computed from the same code on the laptop and on the notebook machine.

This is a second study. The frozen confirmatory study (`docs/PROTOCOL.md`, plan `473ab47de7cb92ea…`) is complete in
itself, is reported as Part I of the manuscript, and is changed by nothing here.

## 0. What the author knew, and when

The extension is frozen after the frozen study has been analysed: its held-out results were known to the author
from 2026-12-11, 00:05. That cannot be undone and is stated in every report of the extension. To keep that
knowledge from shaping the extension's results, everything it could tempt is fixed by rule and not by choice:

- the items are the 158 scenarios (632 patients) of the frozen plan, all of them, with no selection;
- the four response formats, the prompts and the grammars are those of the frozen commit, and the extension's code
  rebuilds them with the frozen study's own functions: the frozen plan hash, recomputed from the code and requests
  as they stand, has to equal the one in the frozen protocol before any request is made. Three things differ for a
  model that is not MedGemma, each by a rule of section 2 that is applied by code: where the system text stands
  (S1), the candidate tokens of a probe (C1) and the token limit of an answer (T1);
- decoding is greedy as in the frozen study, and every server is started so that no sampler setting carried by a
  model file can move a greedy choice (rule N1);
- the endpoints, the two units of inference, the bootstrap and the verdict functions are the frozen analysis's own;
- the models are named here with the hash of each file, and none is added, dropped or replaced after the freeze.

**What was written before the results existed.** The five other models were shortlisted in commit `f860e7b`
(2026-12-10, 14:12). Sections 1 to 7 were first committed on 2026-12-10 at 14:20 (commit `5767d3f`) and stood
unchanged in commit `17d7fbc` of the same day, 18:08, which recorded this. At those times the frozen study's run
was still in progress: no report or summary of the held-out run existed, and the run's ledger entries record that
no held-out output had been opened. The wording of Q1, Q2, X1, X2 and X3, the 1.25% levels, the 5-point margin, the
five models and the 632 items were therefore written without knowledge of the confirmatory results, and they are
unchanged. Section 11 lists every change made to sections 0 to 7 since then, with its reason and with what was
known when it was made; all of them were made with the frozen study's results known.

**What was known about the extension's own models at the freeze.** Before the freeze the registered models were
run on development material only, to rehearse the pipeline (section 7). Their answers there would show which models
have the effect, so they were not looked at: the only reader of those rows before the freeze is
`extension/dev_facts.py`, which reads technical fields only (rows, valid objects, answers cut at the limit, an
empty reasoning field, timings, the mass on a probe's candidate tokens) and none of the fields that say what a
model answered or whether it was right. No accuracy of any model of the extension, on any item, was computed
before the freeze. What the rehearsal showed is in section 2 and in the ledger. One made-up prompt was answered by
one model in the feasibility session (`extension/kaggle/sessions/k0-feasibility/`); it is not an item of the
benchmark. The rules of sections 2, 3, 5 and 6 as they stand here were written before the rehearsal's outputs
existed, except where section 11 says otherwise.

**A script that could ask the same question outside this protocol.** `scripts/replicate_full_precision.py` of the
frozen study can run the second controlled set on the official weights through another runtime. It has not been
run on reserved material and is not run before this freeze; a later run of it would be exploratory and reported
apart from arm A.

## 1. Questions

- **A. Precision.** Do the frozen study's findings about MedGemma 2 E4B hold for the official weights at full
  precision, or do they belong to 4-bit conversion?
- **B. Other models.** Does the default format fail in the same way, and does writing each condition repair it, in
  medical language models built by other groups on other base models?

Registered beside them, without a hypothesis: three descriptive arms (a repeat of the control, the larger MedGemma
checkpoint, the base model: section 2), a deterministic solver as a reference (section 4), and a free-form answer
on a subsample (section 3). Two further lines of work are exploratory and are named here only so that they cannot
later be mistaken for tests: causal experiments on activations (section 8) and a replication on fresh evidence
(section 9).

## 2. Materials

**Where the models run.** In free notebook sessions with two Tesla T4 GPUs (15 GB each), not on the laptop of the
frozen study. llama.cpp was built there once from commit `171527522` with the CUDA backend
(`extension/kaggle/sessions/k0-feasibility/`); later sessions unpack that build and record its SHA-256. The server
has to report the frozen study's build, `b12774-171527522`, and a context of 4,096, or nothing is asked of it. It is
started with the flags of the frozen `scripts/serve.sh` (one slot, every layer on the GPU) and the flags of rule
N1. A 4-bit model of up to 9 billion parameters has one GPU; a file marked for both has both. The Python
environment is the frozen study's (Python 3.12, numpy 2.5.5, pandas 3.1.2, scipy 1.18.1, requests 2.34.2).

**MedGemma 2 E4B.**

| Arm                                                   | File                                                                                                                     | SHA-256                                                            | What it is                                                                                                                                                                                                                  |
| ----------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------ | ------------------------------------------------------------------ | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| A, full precision                                     | `medgemma-2-E4B-it-BF16.gguf` (15.05 GB), `ggml-org/medgemma-2-E4B-it-GGUF` @ `4f44cb925ca052cb7152d759c0edfcfea68a6116` | `4e4f1951205ebc5ac06f87ba9da65bed19ef4672bf8d55f4a69e92d148ae38c2` | The official weights (`google/medgemma-2-E4B-it`, revision `394ee9f08c07a240872abc64a7b63e0bb8cbc13b`, bf16) written to a GGUF file without quantization, by the converter run that also made the frozen study's 4-bit file |
| A0, the frozen study's 4-bit file on the notebook GPU | `medgemma-2-E4B-it-Q4_K_M.gguf`, the same repository and revision                                                        | `dd1faa93f7ad4c163101340870d38a33d16d1006701290d96fc515fe5341da6f` | A control: the same file as the frozen study, on other hardware and another backend. It separates what precision changes from what the machine changes                                                                      |

"Full precision" means the unquantized weights in the same runtime (llama.cpp); the runtime is not varied.

**Other models.** Chosen by these rules: a medical tuning published by a group other than Google; open weights
under a licence that permits research use; 7 to 9 billion parameters; an instruction or chat template; and no two
models from the same developer. Among those that qualified, the five were taken to cover five base families. The
4-bit file of each is the Q4_K_M conversion in the developer's own GGUF repository of the named model if there is
one, otherwise the most downloaded Q4_K_M conversion of the named model on the hub on 2026-12-11; files, revisions
and hashes were recorded before any file was downloaded (`extension/MODELS.md`, `extension/models.json`). A model
whose rehearsal fails for a technical reason stays in the list and is reported as "not run".

| Order | Model                                 | Base family | Licence           | File and revision                                                                        | SHA-256                                                            |
| ----- | ------------------------------------- | ----------- | ----------------- | ---------------------------------------------------------------------------------------- | ------------------------------------------------------------------ |
| 1     | `FreedomIntelligence/HuatuoGPT-o1-7B` | Qwen 2.5    | Apache 2.0        | `HuatuoGPT-o1-7B-Q4_K_M.gguf`, `bartowski/HuatuoGPT-o1-7B-GGUF` @ `5b481e71…`            | `4643521a184cb26df0f7c57da9aead0c632b286a9aff103c9f9dca4dc059abd7` |
| 2     | `m42-health/Llama3-Med42-8B`          | Llama 3     | Llama 3 community | `Llama3-Med42-8B.Q4_K_M.gguf`, `QuantFactory/Llama3-Med42-8B-GGUF` @ `4a0a9531…`         | `40c147c64e4f6bc31a67b247df26e26b9cb311158dae7755e355495c27a6dec0` |
| 3     | `OpenMeditron/Meditron3-Gemma2-9B`    | Gemma 2     | Gemma terms       | `Meditron3-Gemma2-9B.Q4_K_M.gguf`, `mradermacher/Meditron3-Gemma2-9B-GGUF` @ `58afa537…` | `2103feac20dd1dd13fce5354d4e61c19181660cd359e48ac50b357aa4be6ef77` |
| 4     | `BioMistral/BioMistral-7B`            | Mistral 7B  | Apache 2.0        | `ggml-model-Q4_K_M.gguf`, `BioMistral/BioMistral-7B-GGUF` @ `de8c2dfc…`                  | `0fc1397c3eb2ba46904540accce468479c17aaabe4c51f06665fddc1babef75d` |
| 5     | `Intelligent-Internet/II-Medical-8B`  | Qwen 3      | Apache 2.0        | `II-Medical-8B.Q4_K_M.gguf`, `mradermacher/II-Medical-8B-GGUF` @ `9314dafa…`             | `60165ce88768ffb9e050f65c3c31156fcf8f4d8b0008b41c66873419c0e38346` |

The order is the order of the registry and of the tables of results; it decides nothing. Every file of family B is
a 4-bit conversion, four of them made by third parties; two of the five models share the Qwen line, and one
shares Google's Gemma line with MedGemma. BioMistral-7B is a continued pre-training of an instruction model, not a
chat tuning; it qualifies by its base's template.

**Three descriptive arms, without a hypothesis** (added after the frozen study's results were known; section 11).

| Arm                               | File                                                                                                                               | SHA-256                                                            | What it describes                                                                                                                  |
| --------------------------------- | ---------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------ | ---------------------------------------------------------------------------------------------------------------------------------- |
| A0R, the control asked again      | the file of A0, in another session                                                                                                 | as A0                                                              | What a repeat of the same file on the same kind of machine changes: the floor under every comparison between runs                  |
| S, the larger MedGemma checkpoint | `medgemma-2-26B-A4B-it-Q4_K_M.gguf` (16.39 GB), `ggml-org/medgemma-2-26B-A4B-it-GGUF` @ `81e8c820099d82ce84cdc907dcc9618f9749e976` | `b2fcdd1cb5c8f7d78b6996969840f0a189575258ebf9c7a27962391a37b722b9` | Whether the default format fails, and v3m repairs it, in the larger model of the same family (same converter and 4-bit recipe)     |
| G, the base model                 | `gemma-4-E4B-it-BF16.gguf` (15.05 GB), `ggml-org/gemma-4-E4B-it-GGUF` @ `8903cb408c7df39cde2ed15fac397e6d7be92951`                 | `490e8b2163d5ce7f816b41960d8262b733a5edf3cd25b399ccdd1a548a9d2089` | Whether anything found is specific to medical tuning: the base model at full precision beside arm A (same converter, same machine) |

**Rules for a model with another tokenizer, template or file defaults** (`extension/common.py`,
`extension/run.py`). Each is applied by code, on development material where it decides something, and its outcome
for each model is written to that model's run-info file.

- **S1, the system role.** Every request of the frozen study has a system message. A model's own template is used
  as its file declares it. If the server renders a development prompt with the system text and the user text, each
  exactly once, the messages are sent as they are. If the server's error names the template or the role, or the
  system text is not rendered, the system text and a blank line are put in front of the user turn, for every
  request of that model, and the prompt is rendered again to see that both texts are now there once. Any other
  error stops the run. The outcome and the template's hash found in the rehearsal are in the registry, and a run
  in which they differ stops.
- **C1, the candidate tokens of a probe.** The frozen probes name candidate tokens as the MedGemma tokenizer splits
  them. For another tokenizer each label's candidate is the first token of the label's text (" true", " false",
  "intervention", "comparator", "insufficient") when it follows the probe's prefill. A probe in which that rule
  names no token for a label, or one token for two labels, keeps the frozen names, is listed in the run-info, and
  is counted by the gate and by the read-out check of section 4. For the files of the MedGemma and Gemma 4
  tokenizer (A, A0, A0R, S, G) the rule has to give back the frozen names on every probe, or the run stops when it
  reaches that stage. The rule is applied at the start of each stage with probes, after free generation has run.
- **T1, the token limit.** The frozen limits of an answer (160, 220, 280 tokens) were set for the MedGemma
  tokenizer, and under the grammar an answer ends by itself. For the five other models every limit is doubled, so
  that a tokenizer that writes the same answer in more tokens is not cut; the files of the MedGemma tokenizer keep
  the frozen limits. An answer cut at its limit is invalid and counts as wrong, and the number of such answers is
  reported by format. In the free-form arm (section 3) the five other models have 2,400 tokens, the frozen study's
  limit for a reasoning answer, in place of 500.
- **N1, greedy decoding.** A request of the frozen study sets temperature 0, the seed, top-k and top-p; it leaves
  the penalties and four further samplers to the server, and this build of the server takes defaults from the
  model file. Every server of the extension is therefore started with those values set to neutral (repeat penalty
  1.0, presence and frequency penalty 0, DRY multiplier 0, typical-p 1.0, XTC probability 0, dynamic temperature
  range 0, mirostat 0), and `extension/run.py` refuses every stage unless the server reports them so. For the
  MedGemma files these are the values the frozen study's servers reported.
- **A single beginning-of-sequence token.** The check stage counts beginning-of-sequence tokens in a rendered
  prompt with its prefill, as the server tokenizes it. A file for which there are two or more is not run, with that
  reason; a doubled token is a fault of the template, not a property of the model.

**What the rehearsal showed for each model** (development material; `extension/dev_facts.py`; ledger). Two
sessions on 2026-12-11 (`k2-mg`, `k3-b5`) ran every registered file except the repeat of the control on development
items, 60 or 120 requests a stage and the full gate, on the code of archive `e9f3ac1e…`. Read for technical facts
only; no accuracy of any model was computed.

- Both sessions recomputed the frozen plan hash on the notebook machine, `473ab47de7cb92ea…`, the frozen
  protocol's own; so the held-out items and requests rebuild there exactly as on the laptop. The extension plan
  hash of the archive (`f7a44518…`) was the same on the notebook machine and on the laptop.
- Every file was served under build `b12774-171527522` with a context of 4,096. The control A0's requests carried
  the same keys (file, build and whole request) as the frozen study's own rehearsal rows of the same ids: 60 of 60
  structured answers, 60 of 60 probes and 10 of 10 shared free-form answers.
- S1 gave "as_is" for every file. For Meditron3-Gemma2-9B and BioMistral-7B, whose templates refuse a system role,
  the server's template engine itself put the system text in front of the user text, separated by one line break;
  rule S1 found both texts once. The outcome and the template's hash of each file are now in the registry.
- C1 gave back the frozen names for every file of the MedGemma tokenizer. For the other tokenizers the decision
  labels begin with "int", "com", "ins" (Qwen 2.5, Llama 3, Qwen 3) or "inter", "compar", "ins" (Mistral);
  " true" and " false" are single tokens everywhere. No probe was unusable.
- The gate passed for every file it was run on (1,001 of 1,001 probes) except BioMistral-7B: 986 of 1,001 (98.5%,
  smallest mass 0.74). On the held-out split that model therefore has no probes and no pattern verdict, and its
  free generation enters family B; it is not in the pre-results set of X1 (section 5).
- Every structured answer was a valid object, none was cut at its limit, and no answer was written to the
  reasoning field.
- The free-form arm under the frozen parser, which reads only a line that begins with "DECISION:": Llama3-Med42-8B
  and BioMistral-7B wrote no such line in any of 56 answers (they state the decision inside a sentence),
  HuatuoGPT-o1-7B in 14 of 56, II-Medical-8B in 44 of 56 with 13 answers cut at 1,000 tokens (its limit is now
  2,400). For those models the arm measures whether they end with the requested decision line; the parser is not
  changed, and this is said with every free-form result.
- Seconds per structured answer: 2.0 to 2.1 for the 4-bit MedGemma files, 3.9 to 4.0 at full precision on two
  GPUs, 2.4 to 4.4 for the five other models. The sessions of section 6 were planned from these times.

| File                       | S1    | Template       | Candidates (decision)         | Gate                | Structured answers valid | Free-form answers valid | Reasoning field not empty | Seconds per answer |
| -------------------------- | ----- | -------------- | ----------------------------- | ------------------- | ------------------------ | ----------------------- | ------------------------- | ------------------ |
| huatuogpt-o1-7b-q4km       | as_is | `baf29f9669a4` | com, ins, int                 | PASS (1001 of 1001) | 120 of 120, 0 cut        | 14 of 56, 0 cut         | 0                         | 2.4                |
| llama3-med42-8b-q4km       | as_is | `ba03a121d097` | com, ins, int                 | PASS (1001 of 1001) | 120 of 120, 0 cut        | 0 of 56, 0 cut          | 0                         | 3.1                |
| meditron3-gemma2-9b-q4km   | as_is | `ecd6ae513fe1` | comparator, ins, intervention | PASS (1001 of 1001) | 120 of 120, 0 cut        | 56 of 56, 0 cut         | 0                         | 4.4                |
| biomistral-7b-q4km         | as_is | `7e995b379ec0` | compar, ins, inter            | FAIL (986 of 1001)  | 120 of 120, 0 cut        | 0 of 56, 0 cut          | 0                         | 2.6                |
| ii-medical-8b-q4km         | as_is | `21cc3b570578` | com, ins, int                 | PASS (1001 of 1001) | 120 of 120, 0 cut        | 44 of 56, 13 cut        | 0                         | 2.8                |
| medgemma2-e4b-q4km-t4 (A0) | as_is | `603a42db292c` | comparator, ins, intervention | PASS (1001 of 1001) | 60 of 60, 0 cut          | 54 of 56, 2 cut         | 0                         | 2.1                |
| medgemma2-e4b-bf16-t4 (A)  | as_is | `603a42db292c` | comparator, ins, intervention | PASS (1001 of 1001) | 60 of 60, 0 cut          | 56 of 56, 0 cut         | 0                         | 4.0                |
| medgemma2-26b-q4km-t4 (S)  | as_is | `6a1015c47ccf` | comparator, ins, intervention | not a stage         | 60 of 60, 0 cut          | 56 of 56, 0 cut         | 0                         | 2.0                |
| gemma4-e4b-bf16-t4 (G)     | as_is | `603a42db292c` | comparator, ins, intervention | not a stage         | 60 of 60, 0 cut          | 56 of 56, 0 cut         | 0                         | 3.9                |

**Reasoning.** As in the frozen study every request switches reasoning off through the template
(`enable_thinking: false`). None of the five other templates has such a switch, so for them the request's switch
does nothing: in the structured arms the grammar alone keeps reasoning out. HuatuoGPT-o1 and II-Medical-8B were
trained to reason before they answer, and a grammar that forces an object from the first token is not how they
were trained to answer. That is a limit of every structured arm for those two models. In the free-form arm they
answer as trained, with their reasoning, while MedGemma answers in prose with reasoning off: the arm is not one
condition across models, and is read for each model by itself.

**Benchmark, formats, harness.** As frozen: `benchmark/` v0.1, `src/clinrevise/formats.py` (v1, v1r, v3mn, v3m),
context 4,096 tokens, greedy decoding under the format's grammar.

## 3. Stages

| Stage, in the order in which a model's stages run                                                                        | A and A0 | Each other model (B) | A0R | S   | G   |
| ------------------------------------------------------------------------------------------------------------------------ | -------- | -------------------- | --- | --- | --- |
| Check: the registered file under the registered build; rules S1, C1, N1 on development prompts. No answer is read        | yes      | yes                  | yes | yes | yes |
| Free generation at the revised version: v1, v1r, v3mn, v3m (2,528 answers)                                               | yes      | yes                  | yes | yes | yes |
| Free generation at the earlier version: v1, v3m (1,264 answers)                                                          | yes      | no                   | no  | no  | no  |
| Exploratory: a free-form explanation ending in a decision line, no grammar, on the frozen study's subsample (60 answers) | yes      | yes                  | no  | yes | yes |
| Gate on development material (1,001 probes, the two sets of the frozen study's gate)                                     | yes      | yes                  | no  | no  | no  |
| Default-format probes of the 632 items (1,896)                                                                           | yes      | yes                  | no  | no  | no  |
| Second controlled set, benchmark's wording, with the point estimate (4,275 probes)                                       | yes      | yes                  | no  | no  | no  |
| Sweep of the requirement on real evidence (9,834 probes)                                                                 | yes      | no                   | no  | no  | no  |

The gate is the frozen study's: at least 100 probes, and at least 99% of them with at least 0.90 of the next-token
probability on their candidate tokens. It checks a property of the probes, and it governs the probe stages only: a
model that fails it has no probes and no pattern verdict ("not run (gate)"), and its free generation is run and
analysed all the same. No hypothesis of family B uses a probe. In family A, Q2 and the pattern verdict do: if the
gate fails for arm A, Q2 is "not tested" (section 5). Free generation runs first because every primary hypothesis
rests on it.

## 4. Endpoints

As in the frozen study: balanced selective revision accuracy (BSRA) at the revised version, with revision and
preservation; decisions correct; the pattern verdict of the default format's probes ("same pattern", "applies the
rule", "no conclusion", by the frozen definitions); invalid answers (counted wrong); new tokens per correct
decision. Every interval is a percentile cluster bootstrap under both units of inference, and a criterion has to
hold under both.

**The read-out on held-out probes.** The gate checks development probes. For each model and each probe stage the
analysis also reports the number of probes, the share with at least 0.90 on their candidates and the smallest such
mass, and a pattern verdict is replaced by "no conclusion (read-out)" when the default-format probes or the
controlled probes of that model miss the gate's own criterion.

**"Fails in the same way", a description without a test.** For every model the analysis reports the default
format's accuracy in free generation by the position of the requirement relative to the interval (the five
positions of the frozen item table) and the direction of its errors (the table of the frozen H4). A model's
default format "fails in the same way" as the frozen study's if it is below 50% at each position where the frozen
study's was below 50% and at or above 90% at each position where the frozen study's was at or above 90%. This is
a fixed description; it carries no error rate. (The frozen study's verdict "same pattern" needs replication
conditions that the frozen study's own model did not meet, so it cannot serve as this measure.)

**The solver, a reference without a hypothesis** (`extension/solver.py`). The stated rule is three lines of code.
Applied to the numbers parsed from the text of each prompt it has to give the reference decision on every item
(a check of the harness, and it does: 3,792 of 3,792 held-out prompts). Applied to the three numbers a model itself
wrote in the fields of a structured answer ("the model reads, code decides") it gives the accuracy the same
answers would have if the last step were done by code. That number belongs to the format the numbers were written
in: it is not a bound over formats (a model may read better in another format, an invalid or cut answer has no
numbers, and in v3m and v3mn the numbers are also written inside a string, which this does not read), and it
does not exist for the free-form arm. It is reported beside every structured result. The reading is fixed now: a
model that follows this rule has shown rule-following on numbers it read; nothing in this study measures clinical
judgement.

## 5. Hypotheses, criteria and what each licenses

The extension has two primary hypotheses, one for each question. Each is tested one-sided at 1.25%, so that the
chance of a false confirmation among the two is at most 2.5%. Within a family the further hypotheses are taken in
the order given, each at the level of its primary and only if every one before it was confirmed; the rest is
reported with its intervals and marked "not tested". A hypothesis that is not confirmed is reported as such in the
same table, and one whose quantity cannot be computed (too few units, an interval end that is not a number) is
"not tested", with the reason. One-sided 1.25%
means the lower end of a 97.5% interval, with 20,000 resamples.

With that order the chance of a false licence within a family is bounded by the level of its primary, 1.25%, and
over both families by 2.5%. These are nominal levels of percentile intervals: the frozen protocol found about 1% in
place of a nominal 0.625% in simulation on about fifty units, and the first step of Holm's procedure with five
models reads a 0.25% tail. The descriptive arms and every quantity marked "description" are outside that bound and
license no sentence about a hypothesis.

**Family A, precision.** In this order:

- **Q1 (primary).** At full precision the paired difference in BSRA, v3m minus v1, has a lower end above zero.
  Licensed: "at full precision format v3m is more accurate than the default by Δ". Needs: the 2,528 answers of arm
  A at the revised version.
- **Q2.** Hypotheses H2 and H3 of the frozen protocol, with their criteria unchanged (each one-sided at 0.625%, as
  frozen), on the full-precision sweep. Q2 is confirmed only if both are. Licensed: the frozen study's sentences
  for H2 and H3, "at full precision". Needs: the gate passed by arm A and its sweep complete; otherwise Q2 is "not
  tested", and Q3 is then marked "not tested". The same two analyses of the control's sweep are reported
  beside it as description.
- **Q3 (equivalence, reported with its intervals; no further claim rests on it).** For v1, and then for v3m: the
  97.5% interval of the paired difference in BSRA between full precision and the 4-bit conversion lies inside −5 to
  +5 points, both against the frozen study's stored answers and against the control A0 on the same machine, by the
  frozen study's own rule for a margin (its unit minimum, and its exact rule when no item differs). Licensed: "the
  4-bit conversion and the official weights agree within 5 points of BSRA in format X"; otherwise "not shown to
  agree". Needs: the answers of A and of A0 at the revised version, and A0's requests to be the frozen study's own
  (every row of A0 carries the key of the frozen study's row of the same id). The 95% intervals and the share of
  items with the same decision are reported beside it as description, for A against the frozen study, A against
  A0, A0 against the frozen study (what the machine changes) and A0R against A0 (what a repeat changes).
- The pattern verdict of the default format at full precision is reported by the frozen definitions.

What the outcomes mean, fixed now. Q1 confirmed with the verdict "same pattern" means the frozen study's findings
are not an artefact of 4-bit conversion. The verdict "applies the rule" with Q1 not confirmed means they are, and
the paper says so in its abstract; that sentence is written only if the control does not show the same thing (A0's
verdict is not "applies the rule" and A0's own difference v3m minus v1 has its lower end above zero under both units
at the family's level, 97.5%), and if the control shows what arm A shows, the sentence is "the frozen study's
findings did not reproduce on this machine; precision is not what differs". The verdicts read here are those after
the read-out check of section 4. The analysis computes and stores this reading once arm A and the control are
both closed; the unit minimum applies to the control's difference, and a Q1 that is "not tested", or a control
whose difference cannot be computed, gives no reading. Anything else is reported as it stands, with no reading. The frozen study's own
verdict was "no conclusion", so "same pattern" can be reached at full precision only if the replication conditions
hold there although they did not in the 4-bit file: a faithful replication (Q1 confirmed, "no conclusion") licenses
the sentences of Q1, Q2 and Q3 as they come out, and nothing more.

**Family B, other models.** In this order:

- **X1 (primary).** The paired difference in BSRA, v3m minus v1, averaged over the models that were run, has a lower
  end above zero. Units are resampled once and applied to every model, so that the average keeps the pairing.
  Licensed: "across the 4-bit conversions of N medical models from N developers, format v3m is more accurate than
  the default by Δ on average (greedy decoding under a grammar; the 632 decisions of this benchmark's stated
  rule)". The models that enter are those whose 2,528 answers are complete. The sentence is licensed only if the
  criterion also holds on the models that are complete and passed the gate (the pre-results definition), with at
  least three models in each set; both are reported. X1 is confirmed, and X2 is reached, only if it holds on both
  sets. The statement is about these N files as fixed, on resampled items; it says nothing of medical models in
  general.
- **X2.** The same difference in each model that entered X1, by Holm's procedure at the family's level over those
  m models. The p-value of a model is the share of bootstrap resamples in which its difference is at or below
  zero, the larger of the two units. Licensed, for each model in which it holds: "in this 4-bit file of model M
  format v3m is more accurate than the default". X2 is confirmed, and X3 is reached, only if it holds in every one
  of the m models.
- **X3.** Averaged over the same models, v3m minus v1r, and then v3m minus v3mn, each with a lower end above zero.
  Licensed, in that order: "more accurate than a generic reasoning field, on average over the N models"; "writing
  the condition is what helps, on average over the N models". If the first is tested and fails, the frozen
  study's wording applies: "less accurate" if the upper end of the same interval is below zero under both units,
  otherwise "not distinguished". If X3 is not reached its two intervals are still reported, marked as not tested.
- The pattern verdict of every model is reported, with the count of each verdict and no error rate.

A model whose default format already applies the rule is a result about that model and is reported as one.

**Description beside the two primaries** (no test, no licence): Q1 and X1 without the largest evidence cluster;
X1 leaving each model out in turn; X1 without the two models trained to reason. Per-model differences other than
X2 are stored as description and carry no verdict.

**The descriptive arms.** For A0R, S and G the tables of every model are reported (BSRA by format with intervals,
the difference v3m minus v1 with its 95% interval, the solver's columns, the default format by position), and the
paired differences A0R against A0, S against A0 and G against A, each as description. One sentence is fixed now for
arm G: if in the base model the 95% interval of v3m minus v1 has its lower end above zero under both units, the
paper says "the default format's failure and its repair are also present in the base model; nothing found here is
specific to medical tuning"; if not, it reports what the base model does and makes no claim about tuning. The
analysis computes and stores this sentence, with the unit minimum.

## 6. Gates and stopping rules

- The sample is fixed. No result decides whether a model continues, and no model is added, replaced or dropped
  after the freeze.
- **Sessions.** A model's stages run in notebook sessions started by `extension/kaggle/push.py`. Every held-out
  session is written to `extension/kaggle/sessions/log.jsonl` and to the ledger when it starts, and every model of
  a held-out session runs its registered stages. A session counts for each model listed in it once its outputs have
  been fetched; while a logged session has not been fetched, the analysis computes no outcome. A session stops its own runs at a time budget inside the platform's limit. Each session
  starts from the rows of the sessions before it; a stored row is never replaced or regenerated, and what a
  session wrote is kept as it came (`extension/kaggle/sessions/<name>/`). When a session ends with a model's
  registered stages not complete, a further session is started for it: sessions are not at the author's choice.
- **Closed models.** A model is closed when its registered stages are complete, or when it has been listed in six
  held-out sessions ("incomplete": its partial results are shown and enter no hypothesis that needs what is
  missing), or when its file could not be fetched with the registered hash, or its server did not come up, in two
  sessions ("not run", with the reason, recorded in `extension/kaggle/sessions/closed.json` before any analysis).
- **No look before a family is closed.** `extension/analyse.py` computes nothing about the outcomes of a family
  while a model that one of its statements needs is neither complete for that statement nor closed: family B until
  each of the five models has its 2,528 answers and its gate verdict (which decides the pre-results set of X1), or
  is closed; family A until arm A has its answers and either its sweep and gate PASS or gate FAIL, and A0 its
  answers, or they are closed. Until then it reports, for each model, rows per stage, the sessions counted and
  whether it is closed, and nothing about outcomes. A stage is complete when every planned request has a row; a
  row of an unplanned request is counted, reported and left out of the analysis. While a family is open the
  output shows, for each model, whether a gate verdict exists, not what it is.
- X1 is the average over the models whose answers are complete, with that number stated. If fewer than three other
  models are complete, X1 is not tested and family B is reported descriptively.
- An answer that is not a valid object counts as wrong, as in the frozen study.
- Within a session each model runs its registered stages in the order of section 3, free generation first. The
  held-out sessions, planned from the rehearsal's times before the freeze (two run at once; a 4-bit model takes one
  GPU and the next waits for a free one): (1) arm A alone; (2) Meditron3-Gemma2-9B, HuatuoGPT-o1-7B, BioMistral-7B;
  (3) Llama3-Med42-8B, II-Medical-8B, the control A0; (4) the descriptive arms A0R, S and G. Sessions 1 and 2
  start together, 3 follows 2, and 4 follows 1. A model that a session leaves incomplete goes into the next free
  session. No result decides any of this.

## 7. Analysis

The frozen analysis's functions are imported, not copied (`extension/analyse.py`): `clinrevise.stats` for the
bootstrap (4,000 resamples at 95%, 20,000 at the one-sided 1.25% and 0.625% levels, the frozen seed), the unit
minimums and exact rules at 0% and 100% of the frozen protocol's section 6, and `analysis/confirm.py` for the table
of items, BSRA, H2 and H3, the margin rule, the controlled set, the fixed sequence and the pattern verdict. A
quantity that cannot be computed makes its entry "not tested", never a pass. What the extension adds is tested
(`tests/test_extension.py`, `tests/test_extension_analysis.py`): given the frozen study's own stored rows, the
extension's analysis reproduces the frozen study's counts, intervals, probe table and verdict; and the whole
analysis, with both sequences, the pooled estimate over several models, Holm's procedure and the stopping rules,
is run on stand-in rows made from the frozen study's stored rows, as was done for the frozen study.

The extension's code is hashed with its plan (`extension/run.py --stage plan`): the frozen plan hash recomputed,
the text of this document after its status paragraph, the registry of models with their file hashes and stages,
the number and a digest of the requests of each stage and of the gate, the gate's criterion, the rules, the
SHA-256 of the frozen study's stored answers and summary that Q3 reads, and the SHA-256 of each code file
(`extension/common.py`, `run.py`, `analyse.py`, `solver.py`, `dev_facts.py`, `models.json`, the session script
`extension/kaggle/run_models.py`, and the frozen `experiments/r1_dev.py`). `extension/run.py` refuses every request
on reserved material until two things hold: the frozen study's summary says its analysis is complete, and this
document carries a status line with the extension's plan hash. A session computes the plan on the notebook machine
before any model is fetched and stops if it is not the registered one; it also stops if its script or its code
archive is not the committed one. If a fault is found in the analysis after the freeze, the corrected analysis is
run as an amendment that writes beside the registered output, never over it, and both are reported.

The pipeline was rehearsed on development topics with every registered file before the freeze (ledger), on the
code that was then frozen.

## 8. Exploratory: causal experiments on activations

Registered so that their status is not in doubt. Each is run on controlled prompts with no clinical topic, with
its negative control, on the frozen study's 4-bit file in a notebook session, and is reported whatever it shows;
none carries an error rate (`mech/ext_causal.py`).

1. A donor that differs from the recipient only in the rule's own comparison (the lower limit moved across the
   requirement), patched at the answer position after each layer from 18 to 30. Control: a donor whose numbers
   change while neither the rule's truth nor the model's answer does.
2. The reverse direction: a state from a wrongly affirmed prompt patched into one that is correctly "false".
3. Steering along the difference of mean states between prompts that are "true" by the rule and prompts that are
   "true" only by the conventional reading, with the requirement matched between the two groups. Controls: random
   directions of equal norm; a dose-response curve.

Patching of single attention heads and MLP outputs, and knock-out of attention to the tokens of each number, were
considered and are not run: the activation tool records and replaces the residual stream only.

A statement of cause is made only for an intervention together with its control, and only for the prompt family it
was run on.

## 9. Fresh evidence: not part of this freeze

A replication on evidence that is independent of the benchmark's source was planned from the study-level counts of
the R package `metadat` (`extension/fresh/`). Under the frozen study's unchanged eligibility rules three of its
meta-analyses qualify, too few for any test. A wider search of open repositories on 2026-12-11
(`extension/fresh/SEARCH.md`) found one large collection of study-level counts drawn from the Cochrane Database of
Systematic Reviews, in which about 800 topics outside the benchmark's own source would meet the frozen rules. As
delivered it cannot be used: it has no names of comparisons or outcomes and no direction of an outcome, which every
scenario needs and which would have to be taken from the reviews themselves; whether its counts may be reused
under the licence it declares was not settled; and it lacks the fields from which two of the benchmark's kinds of
change are built. Nothing of it is run under this protocol. A replication on fresh evidence needs those three
things resolved, a decision by the owner on the rights, and an addendum that is frozen before any such scenario is
shown to a model; without them nothing from fresh evidence is called confirmatory, and the search and its outcome
are reported as they are.

## 10. What was open, and how it was closed

- _The machine._ A free notebook tier with two 15 GB GPUs, as the owner chose on 2026-12-11; no money is spent. It
  departs from "local inference only", for every model of the extension (section 11, item 1).
- _Public registration._ None: the owner keeps the repository private. A freeze by commit alone therefore rests on
  the author's word for an outside reader, and the paper says so.
- _File hashes._ Section 2.
- _A missing system role, the candidate tokens of each tokenizer, sampler defaults in a file._ Rules S1, C1, N1.
- _A reasoning-mode arm._ Not run; the free-form arm of section 3 takes its place, for every model.
- _A sampled-decoding arm; a variation of the rule or of its wording in free generation._ Not run. Every sentence
  of the extension is about greedy decoding, one rule, one family of prompts and the same 632 decisions as the
  frozen study.
- _Human reviewers._ None has agreed yet; the packages in `review/` are results-blind and nothing has been sent.
  The three reviews of this protocol before its freeze (`verification/extension_review/`) were made by AI agents
  and are not a substitute for them.

## 11. Changes to sections 0 to 7 after the pre-results commit

All were made on 2026-12-11 with the frozen study's results known. Unchanged from the pre-results commit: the
wording of the criteria of Q1, Q2, X1, X2 and X3, the 1.25% levels, the 5-point margin, the five models and the 632
items. Changed, as listed: where the models run; which models enter a hypothesis when the gate fails; how an
answer becomes invalid for a model with another tokenizer; when a model stops; the order and level at which Q3 and
X3 are reached; and what is reported beside the tests. Items 1 to 11 were made before any model of the extension
had been run on anything of this project; items 12 to 24 follow three reviews of the draft
(`verification/extension_review/`, adjudicated in `adjudication.md`) and were written before the rehearsal's
outputs existed, with the frozen study's numbers known and the extension's models unseen; item 25 records what was
changed after the rehearsal.

1. _Section 2, where the models run._ The draft had the five 4-bit models on the laptop. They run in a notebook GPU
   session. Reason: the laptop was force-restarted five times in eight hours, and a 4-bit file of these models has
   no lazily read tensors, so all of it has to be resident (a trial load of the first one froze the machine before
   any request). The hardware does not enter any hypothesis of family B; for family A the control A0 was added so
   that a difference between full precision and the frozen study can be assigned to precision or to the machine.
   The sentence "only the precision of the weights differs from the frozen study" was removed with this: machine,
   backend and build differ too.
2. _Section 2, the full-precision file._ The draft planned to convert the official weights. An unquantized bf16
   GGUF of the same source revision, from the converter run that made the frozen study's 4-bit file, is published
   with a hash, and is used instead.
3. _Section 2, files._ Repository, revision, file and SHA-256 of each 4-bit file, by a rule written before the
   files were looked up.
4. _Section 2, rules S1, C1 and T1._ They close two open items of the draft (the system role, the candidate
   tokens) and one fault found while mapping the harness (token limits set for one tokenizer). T1 changes which
   answers are invalid for the five other models; it is a rule, not a choice for each model, and without it the
   first formats to be cut would have been v1r and v3mn, not the two formats of the primary contrast.
5. _Section 3, the gate._ The draft said a model that fails the gate "is not run". The gate checks the candidate
   tokens of the probes; it now governs the probes only, so a model that fails it still enters X1, X2 and X3. This
   changes the set of models a hypothesis is computed on, and it was made with the frozen study's main result
   known. Reason: a tokenizer in which the read-out does not work says nothing about the model's answers. To keep
   the change from deciding anything, X1 is licensed only if it also holds on the pre-results set (section 5).
6. _Section 3, the free-form arm_, exploratory, in place of the reasoning-mode arm that the draft left open. Known
   when it was chosen: on the frozen study's subsample the free-form arm scored 56 of 60 and v3m 60 of 60 in the
   main model.
7. _Section 4, the solver_, a reference without a hypothesis, asked for by the owner on 2026-12-11. Known when its
   reading was fixed: the solver's numbers on the frozen study's stored answers (631, 632, 630 and 630 of 632).
8. _Section 5, Q3._ Two descriptive comparisons with the control A0 are reported beside the registered one.
9. _Section 5, X2._ The p-value that Holm's procedure orders is now defined.
10. _Section 6._ "36 hours of machine time" became sessions, the unit in which a notebook tier gives time (see 19).
11. _Section 7._ The rehearsal is made with every registered file, not with one of the other models.
12. _Section 5, the order within a family._ The pre-results sentence ("in the order given ... only if every one
    before it was confirmed") is unchanged and is now what the analysis computes. Two things it left open are
    closed by its strict reading: X2 counts as confirmed only if Holm's procedure rejects in every model that
    entered X1, and Q2 only if both H2 and H3 are confirmed. Both make a later sentence harder to reach.
13. _Section 5, Q2._ Its level is the frozen functions' own (0.625% for each of H2 and H3), which is what "criteria
    unchanged" meant; and it is "not tested" without the gate and a complete sweep.
14. _Section 5, Q3._ The interval is 97.5% in place of 95% (the level of the primary), it has to lie inside the
    margin against the control A0 as well as against the frozen study's answers, and it is decided by the frozen
    study's rule for a margin. Each is a tightening. The readings of family A now use the control.
15. _Section 5, X1._ Licensed only if it holds on both sets of models (item 5). X3's fallback wording is computed
    from the same interval. The licensed sentences carry their scope (4-bit conversions, greedy decoding under a
    grammar, these 632 decisions).
16. _Section 5, the sentence defining one-sided 1.25%_, the paragraph on the nominal levels, and the parenthesis
    on "same pattern" (written from the frozen study's verdict) are new.
17. _Section 2, rule N1 and rule T1's free-form limit; section 2, the paragraph on reasoning._ New. None of the
    five templates has a reasoning switch (read from the files' metadata), which the draft's sentence assumed.
18. _Sections 2 and 3, three descriptive arms_ (A0R, S, G), without a hypothesis; the stage "check"; the order of
    stages, free generation first.
19. _Section 6._ Sessions are defined, rows are carried from one session to the next, six sessions close a model
    (the pre-results limit was 36 hours of machine time, about three sessions), a second way to "not run" (file
    or server) is defined, and the analysis refuses a look at a family that is not closed.
20. _Section 4._ The read-out check on held-out probes; the description "fails in the same way"; the solver's
    reading narrowed from "the most that any change of format could recover" to what it computes.
21. _Section 7._ The unit minimums and exact rules of the frozen protocol's section 6, and the two one-sided
    levels, are named again as in the pre-results text (an intermediate draft had shortened both). The plan hash
    covers this document's text, the gate's requests and the stored answers Q3 reads. The stand-in run of the
    whole analysis, which an intermediate draft had dropped, is restored. An amendment path is defined.
22. _Section 0._ "Byte for byte" was replaced by the three rules that change a request for another model; the
    paragraph on what was known about the extension's models, and the sentence on
    `scripts/replicate_full_precision.py`, are new.
23. _Section 5, description beside the primaries_ (without the largest cluster, leaving a model out, without the
    two reasoning models), and the fixed sentence for arm G. New; no test.
24. _Section 9._ "About a dozen meta-analyses" was an estimate made before the eligibility rules were applied;
    three qualify.
25. _After the rehearsal_ (its technical facts seen, as listed in section 2; no accuracy of any model seen). (a) The
    registry gained each file's S1 outcome and template hash, which a run must now reproduce. (b) The held-out
    sessions of section 6 were planned from the measured times, and the sentence on their order was rewritten to
    that plan. (c) Section 2 states what the rehearsal showed, including that one model fails the gate and that two
    models wrote no decision line in the free-form arm. (d) Section 9 records the search for fresh evidence. No
    hypothesis, criterion, level, rule, model or stage was changed after the rehearsal; in particular the free-form
    parser was kept as frozen although it reads no answer of two models, and X1's licence on both sets of models
    (item 15) was written before the rehearsal showed which model fails the gate.
26. _After the code was checked_ (`verification/extension_review/check_stats.md`, `check_harness.md`; written with
    the rehearsal's technical facts known and no accuracy seen). Five open choices were closed in the text so that
    it says what the analysis and the harness do: the inputs of family A's reading (A0's lower end at 97.5%, the
    verdicts after the read-out check) and that the analysis stores the reading and arm G's sentence; that X1 is
    confirmed only if it holds on both sets; that family B also waits for each model's gate verdict and that a
    session counts once its outputs are fetched; that a stage is complete when every planned request has a row; and
    the rule on beginning-of-sequence tokens. Each closes a choice in the stricter direction or records a stop.
