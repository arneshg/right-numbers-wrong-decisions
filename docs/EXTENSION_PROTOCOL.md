# Extension protocol

Status: **DRAFT of 2026-12-10. Not frozen, not binding.** No request of this extension has been made to any model.
The document becomes binding only from a commit that replaces this paragraph by a status line with a plan hash, as
`docs/PROTOCOL.md` did for the frozen study. Items marked _open_ are decided before that commit and not after.

This is a second study. The frozen confirmatory study (`docs/PROTOCOL.md`, plan `473ab47de7cb92ea…`) is complete in
itself, is reported as Part I of the manuscript, and is changed by nothing here.

## 0. What the author knows when this is registered

The extension is registered after the frozen study has been analysed, so its author has seen that study's held-out
results. That cannot be undone and is stated in every report of the extension. To keep that knowledge from shaping
the extension's results, everything it could tempt is fixed by rule and not by choice:

- the items are the 158 scenarios (632 patients) of the frozen plan, all of them, with no selection;
- the four response formats, the prompts, the grammar and the sampler are those of the frozen commit, byte for byte;
- the endpoints, the two units of inference, the bootstrap and the verdict functions are the frozen analysis's own;
- the models are named here with the hash of each file, and none is added, dropped or replaced after the freeze.

The models themselves were chosen on 2026-12-10, before any of them had been run on anything of this project and
before the frozen study's analysis had run (the shortlist is in commit `f860e7b`), by rules stated in section 2.

**What was written before the results existed.** Sections 1 to 7 were first committed on 2026-12-10 at 14:20
(commit `5767d3f`) and stand unchanged in the commit that adds this paragraph, made the same day at about 18:10. At
both times the frozen study's run was still in progress: the three analysis lines of its queue had not started
(`runs/queue.log`), no report or summary of the held-out run existed, and the run's ledger entries record that no
held-out output had been opened. The hypotheses Q1 to Q3 and X1 to X3, their criteria and levels, the model list
and its selection rules, the stages, the 5-point margin and the stopping rules were therefore written without
knowledge of the confirmatory results. Section 11 lists every later change to sections 1 to 7, with its date, its
reason and whether the results were known when it was made; the freeze commit carries that list.

## 1. Questions

- **A. Precision.** Do the frozen study's findings about MedGemma 2 E4B hold for the official weights at full
  precision, or do they belong to 4-bit conversion?
- **B. Other models.** Does the default format fail in the same way, and does writing each condition repair it, in
  medical language models built by other groups on other base models?

Two further lines of work are exploratory and are registered here only so that they cannot later be mistaken for
tests: causal experiments on activations (section 8) and a replication on fresh evidence (section 9).

## 2. Materials

**Main model at full precision.** `google/medgemma-2-E4B-it`, revision `394ee9f08c07a240872abc64a7b63e0bb8cbc13b`
(16.0 GB, bf16), converted to a 16-bit GGUF without quantization by the converter of the llama.cpp build the frozen
study used, and served by that build. Only the precision of the weights differs from the frozen study. _Open:_ the
hash of the converted file; the machine (section 10).

**Other models.** Chosen by these rules: a medical tuning published by a group other than Google; open weights
under a licence that permits research use; 7 to 9 billion parameters, so that a 4-bit conversion runs on the
study's machine; an instruction or chat template; and no two models from the same developer. Among those that
qualified, the five were taken to cover five base families.

| Model                                 | Developer                       | Base family                            | Licence           | 4-bit file (_open:_ repository revision and SHA-256) |
| ------------------------------------- | ------------------------------- | -------------------------------------- | ----------------- | ---------------------------------------------------- |
| `FreedomIntelligence/HuatuoGPT-o1-7B` | FreedomIntelligence             | Qwen 2.5                               | Apache 2.0        | Q4_K_M                                               |
| `m42-health/Llama3-Med42-8B`          | M42 Health                      | Llama 3                                | Llama 3 community | Q4_K_M                                               |
| `OpenMeditron/Meditron3-Gemma2-9B`    | OpenMeditron                    | Gemma 2                                | Gemma terms       | Q4_K_M                                               |
| `BioMistral/BioMistral-7B`            | Avignon and Nantes universities | Mistral 7B                             | Apache 2.0        | Q4_K_M                                               |
| `Intelligent-Internet/II-Medical-8B`  | Intelligent Internet            | Qwen 3 (_open:_ confirm from its card) | Apache 2.0        | Q4_K_M                                               |

Each model is run with its own chat template as its file declares it, under the same grammar, greedily, with any
reasoning mode switched off where the template has such a switch. _Open:_ for a model without a system role, where
the system text goes (decided on development topics, for all such models alike, before the freeze).

**Benchmark, formats, harness.** As frozen: `benchmark/` v0.1, `src/clinrevise/formats.py` (v1, v1r, v3mn, v3m),
llama.cpp build `b12774-171527522`, context 4,096 tokens.

## 3. Stages

| Stage                                                                               | Full precision (A) | Each other model (B) |
| ----------------------------------------------------------------------------------- | ------------------ | -------------------- |
| Gate on development material (1,001 probes; protocol section 2 of the frozen study) | yes                | yes                  |
| Default-format probes of the 632 items (1,896)                                      | yes                | yes                  |
| Second controlled set, benchmark's wording, with the point estimate (4,275 probes)  | yes                | yes                  |
| Sweep of the requirement on real evidence (9,834 probes)                            | yes                | no                   |
| Free generation at the revised version: v1, v1r, v3mn, v3m (2,528 answers)          | yes                | yes                  |
| Free generation at the earlier version: v1, v3m (1,264 answers)                     | yes                | no                   |

A model that fails the gate is not run and is reported as "not run". Its place is not filled.

## 4. Endpoints

As in the frozen study: balanced selective revision accuracy (BSRA) at the revised version, with revision and
preservation; decisions correct; the pattern verdict of the default format's probes ("same pattern", "applies the
rule", "no conclusion", by the frozen definitions); invalid answers (counted wrong); new tokens per correct
decision. Every interval is a percentile cluster bootstrap under both units of inference, and a criterion has to
hold under both.

## 5. Hypotheses, criteria and what each licenses

The extension has two primary hypotheses, one for each question. Each is tested one-sided at 1.25%, so that the
chance of a false confirmation among the two is at most 2.5%. Within a family the further hypotheses are taken in
the order given, each at the level of its primary and only if every one before it was confirmed; the rest is
reported without a test. A hypothesis that is not confirmed is reported as such in the same table.

**Family A, precision.**

- **Q1 (primary).** At full precision the paired difference in BSRA, v3m minus v1, has a lower end above zero.
  Licensed: "at full precision format v3m is more accurate than the default by Δ".
- **Q2.** Hypotheses H2 and H3 of the frozen protocol, with their criteria unchanged, on the full-precision sweep.
  Licensed: the frozen study's sentences for H2 and H3, "at full precision".
- **Q3 (equivalence, reported with its intervals; no further claim rests on it).** For v1 and for v3m, the 95%
  interval of the paired difference in BSRA between full precision and the 4-bit conversion lies inside −5 to +5
  points. Licensed: "the 4-bit conversion and the official weights agree within 5 points of BSRA in format X";
  otherwise "not shown to agree". The share of items with the same decision is reported beside it.
- The pattern verdict of the default format at full precision is reported by the frozen definitions.

What the outcomes mean, fixed now: Q1 confirmed with the verdict "same pattern" means the frozen study's findings
are not an artefact of 4-bit conversion. The verdict "applies the rule" with Q1 not confirmed means they are, and
the paper says so in its abstract. Anything else is reported as it stands, with no reading.

**Family B, other models.**

- **X1 (primary).** The paired difference in BSRA, v3m minus v1, averaged over the models that were run, has a lower
  end above zero. Units are resampled once and applied to every model, so that the average keeps the pairing.
  Licensed: "across N independently developed medical models, format v3m is more accurate than the default by Δ
  on average".
- **X2.** The same difference in each model, by Holm's procedure at the family's level. Licensed, for each model in
  which it holds: "in model M format v3m is more accurate than the default".
- **X3.** Averaged over models, v3m minus v1r, and then v3m minus v3mn, each with a lower end above zero. Licensed,
  in that order: "more accurate than a generic reasoning field"; "writing the condition is what helps". If the
  first fails, the frozen study's wording applies: "less accurate" or "not distinguished".
- The pattern verdict of every model is reported, with the count of each verdict and no error rate.

A model whose default format already applies the rule is a result about that model and is reported as one.

## 6. Gates and stopping rules

- The sample is fixed. No result decides whether a model continues, and no model is added, replaced or dropped
  after the freeze.
- A model that fails the gate is "not run". A model whose stages are not complete after 36 hours of machine time
  is stopped and reported as "incomplete"; its partial results are shown and enter no hypothesis, and X1 is then
  the average over the complete models, with that number stated.
- If fewer than three other models complete, X1 is not tested and family B is reported descriptively.
- An answer that is not a valid object counts as wrong, as in the frozen study.

## 7. Analysis

The frozen analysis's functions are imported, not copied: `clinrevise.stats` for the bootstrap (4,000 resamples at
95%, 20,000 at the one-sided 1.25% and 0.625% levels, the frozen seeds), the unit minimums and exact rules at 0%
and 100% of the frozen protocol's section 6, and `analysis/confirm.py` for BSRA, the verdicts and the tables. The
extension's own code lives in `extension/` and is hashed with the plan. It refuses every request until two things
hold: the frozen study's summary says its analysis is complete, and this document carries a status line with the
extension's plan hash. The whole analysis is rehearsed on
development topics with one of the other models before the freeze, and its branches that a rehearsal cannot reach
are run on stand-in rows, as was done for the frozen study.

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
4. Only at full precision and only if the owner approves the compute: patching of attention heads and MLP outputs
   between layers 18 and 30, and knock-out of attention from the answer position to the tokens of each number.

A statement of cause is made only for an intervention together with its control, and only for the prompt family it
was run on.

## 9. Exploratory unless separately registered: fresh evidence

If a second open source of study-level meta-analytic data is verified, scenarios are built from it by the frozen
builder with unchanged rules, checked in R, and run under an addendum to this protocol that is frozen before any
of them is shown to a model. Without that addendum nothing from fresh evidence is called confirmatory.

## 10. Open before the freeze

- The machine for family A: full precision needs about 19 GB of GPU memory. A free notebook tier with two 16 GB
  GPUs or a rented 24 GB GPU both depart from "local inference only"; neither is used without the owner's approval.
- Whether this protocol is also registered publicly. The repository is private, so a freeze by commit alone rests
  on the author's word for an outside reader.
- File hashes of the five 4-bit conversions and of the 16-bit GGUF.
- The handling of a missing system role (section 2).
- The rule that names the candidate tokens of a probe in each model's tokenizer ("true" and "false" are split
  differently by different tokenizers). The gate of section 3 reads the probability on those tokens, so the rule is
  fixed on development material, for all models alike, before any model is put through the gate.
- Whether a model that has a reasoning mode is also run with that mode on, on the frozen plan's subsample of 60
  items. If it is, the arm is exploratory, as it was in the frozen study, and enters no hypothesis.
- The names of the human reviewers, if any have agreed, and that their reviews are results-blind (`review/`).

## 11. Changes to sections 1 to 7 after the pre-results commit

None so far. Entries take the form: date; section; what changed; why; whether the frozen study's results were
known to the author when the change was made.
