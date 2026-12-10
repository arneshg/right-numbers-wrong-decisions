# Extension plan: a separately registered second study

Draft for the owner's decision, 2026-12-10. **Nothing in this document has been run, downloaded, registered,
published or sent.** The frozen confirmatory run is not touched by any of it and finishes first. Prices are estimates
from general knowledge of late-2025 rates and have to be checked on the day; model facts were read from the
Hugging Face API on 2026-12-10.

## 1. How the extension stays separate from the frozen study

- The frozen study is completed, analysed and written up exactly as `docs/PROTOCOL.md` fixes it. Its commit is
  tagged, and none of its hashed files is edited afterwards.
- The extension gets its own protocol (`docs/EXTENSION_PROTOCOL.md`), its own plan hash and its own code directory
  (`extension/`), which imports the frozen modules and changes none of them. No extension request is made before
  that protocol is frozen and pushed.
- By the time the extension is registered the author will have seen the frozen study's held-out results. The
  extension protocol says so, and for that reason every choice that those results could tempt is fixed by rule:
  the same items, the same four response formats, the same verdict functions, the same analysis code.
- In the manuscript the frozen study is Part I and stays as it is. The extension is Part II, with each result
  labelled confirmatory (registered extension) or exploratory, and every negative result in the same table as the
  positive ones.

## 2. Priorities at a glance

| #   | Experiment                                       | Question it answers                                                             | Hardware                                             | Machine time                            | Cost                                                | Needs from the owner                                           |
| --- | ------------------------------------------------ | ------------------------------------------------------------------------------- | ---------------------------------------------------- | --------------------------------------- | --------------------------------------------------- | -------------------------------------------------------------- |
| 0   | Frozen study (running)                           | The pre-specified hypotheses                                                    | This laptop                                          | until about 19:15 today                 | $0                                                  | Laptop on power, lid open                                      |
| 1   | Registration of the extension                    | Makes everything below confirmatory                                             | none                                                 | none                                    | $0                                                  | Read and approve the protocol; decide on a public registration |
| 2   | Full precision (official MedGemma 2 E4B weights) | Is the failure, and the remedy, a property of the model or of 4-bit conversion? | One 24 GB GPU, or 2 × 16 GB                          | 6 to 8 GPU-hours (15 to 20 on free T4s) | $0 on a free notebook tier; $4 to $8 rented         | Accept the HAI-DEF terms; approve the compute route            |
| 3   | Five other medical models                        | Is it MedGemma, or small medical models in general? Does the remedy transfer?   | This laptop at 4-bit                                 | 8 to 14 h per model, 2 to 3 days in all | $0 (or $5 to $10 at full precision on a rented GPU) | Approve the shortlist                                          |
| 4   | Independent human review                         | Is the benchmark clinically and statistically sound?                            | none                                                 | reviewers' time: 1 to 3 h each          | $0 unless honoraria are offered                     | Recruit a clinician, a statistician and an ML researcher       |
| 5   | Full-text novelty assessment                     | Are the claims of novelty exact?                                                | none                                                 | reading                                 | $0                                                  | Read the five closest papers yourself                          |
| 6   | Causal experiments on the activations            | Why: where does the wrong answer come from?                                     | Laptop (4-bit); a 24 GB GPU for component-level work | 3 to 4 h locally; 6 to 10 GPU-hours     | $0 locally; $5 to $10 rented                        | Approve only if 2 and 3 are done                               |
| 7   | Replication on fresh evidence                    | Does it hold on evidence clusters never used?                                   | This laptop                                          | 1 to 2 days per model                   | $0                                                  | Decide after a data source is verified                         |

Order of value for a reader at a health-AI lab: 2 (their first objection is "that is your 4-bit file"), then 3
("that is one model"), then 7 and 6. Items 4 and 5 cost no compute and are bound by calendar time, so they start
at once and run beside the rest.

## 3. Each experiment

### 3.1 Registration (priority 1)

**Why.** Without a protocol fixed before the runs, everything added after the held-out results are known is
exploratory, however careful. With one, the extension can carry its own error rates.

**What is registered.** Models with file hashes; items; formats and prompts (unchanged); stages; hypotheses with
criteria and the sentence each licenses; the order of testing; exclusion gates; stopping rules; the analysis code
by hash. Stopping rules proposed: the sample is fixed (no look at results decides whether to continue); a model
that fails the development gate of the frozen protocol (fewer than 99% of 1,001 development probes with at least
0.90 of the probability on the candidate answers) is not run and is reported as "not run"; a model whose run cannot
be completed within a stated time is reported as incomplete; no model is added or replaced after the freeze.

**How.** As for the frozen study: one hash over requests, code and benchmark, a commit, a push. Because the
repository is private, that timing rests on the author's word for an outside reader. A public registration (for
example on OSF, which is free and gives an immutable timestamp) would remove that weakness; it is a publication and
is done only if the owner approves.

### 3.2 Full precision (priority 2)

**Why.** Every result of the frozen study comes from a community 4-bit conversion, and the model card says
converted weights "should be validated separately". The frozen study probes a second conversion and the base
model; it says itself that this cannot exclude 4-bit conversion as such. This is the largest stated threat to the
paper's validity and the cheapest to remove.

**Design.** The same harness and the same llama.cpp build serve the official weights converted to a 16-bit GGUF
without quantization, so that the precision of the weights is the only thing that differs: same prompts, grammar,
sampler, items. Stages: the default-format probes of the 632 items and the second controlled set (the frozen
verdict "same pattern / applies the rule / no conclusion"), then free generation in the four formats.

**Hypotheses (proposed).** Q1: at full precision the written-condition format raises BSRA over the default (paired,
one-sided 2.5%, both units of inference). Q2: the pattern verdict of the default format at full precision, by the
frozen definitions (no error rate). Q3, equivalence: the BSRA of each format at full precision lies within 5 points
of its 4-bit value (two one-sided tests on the paired difference); agreement of decisions item by item is reported.
If Q2 gives "applies the rule" and Q1 finds no difference, the paper's main finding is a quantization artefact and
is reported as one.

**Hardware.** The weights are 16.0 GB in bf16 (gated; the HAI-DEF terms have to be accepted on the model page by
the owner). They need about 19 GB with a 4,096-token context: one 24 GB GPU (L4, A10G, RTX 3090 or 4090), or two
16 GB GPUs with the layers split, or an Apple-silicon machine with 32 GB. A single 16 GB GPU is not enough, and an
8-bit load is not full precision. The 26B checkpoint (51.6 GB) needs an 80 GB GPU or two of 48 GB.

**Cost.** Free on a notebook service with two T4s (Kaggle has offered about 30 GPU-hours a week; to be
checked): the probes take 1 to 2 hours there and the four formats on 632 items about 10 to 15. Rented: a 24 GB GPU
at $0.4 to $1.0 an hour for 6 to 8 hours, $4 to $8. The 26B checkpoint: an 80 GB GPU at $1.5 to $3 an hour for
about 4 hours of probes and one format pair, $6 to $12; optional.

### 3.3 Other medical models (priority 3)

**Why.** One model from one developer supports no statement about medical language models. The question a reader
asks is whether the substitution of the conventional reading for a stated rule, and its repair by writing the
condition, belong to MedGemma, to the Gemma family, or to small instruction-tuned medical models in general. Models
are chosen to differ in developer and in base family, so that agreement across them cannot be inherited from one
source.

**Shortlist (verified on the Hugging Face API, 2026-12-10).** All have community 4-bit GGUF conversions; all fit
this laptop at 4 bits (4.4 to 5.8 GB, the frozen study's model is 5.65 GB).

| Model               | Developer                           | Base family | Licence           | Weights | Why it is in                                                                                        |
| ------------------- | ----------------------------------- | ----------- | ----------------- | ------- | --------------------------------------------------------------------------------------------------- |
| HuatuoGPT-o1-7B     | FreedomIntelligence (CUHK-Shenzhen) | Qwen 2.5    | Apache 2.0        | 15.2 GB | Trained for step-by-step medical reasoning                                                          |
| Llama3-Med42-8B     | M42 Health                          | Llama 3     | Llama 3 community | 16.1 GB | Clinically tuned, widely used                                                                       |
| Meditron3-Gemma2-9B | OpenMeditron (EPFL, Yale)           | Gemma 2     | Gemma terms       | 18.5 GB | A Gemma-family base with medical tuning by another group: separates the base family from the tuning |
| BioMistral-7B       | Avignon, Nantes                     | Mistral 7B  | Apache 2.0        | 14.5 GB | Biomedical pretraining on PubMed Central, a different lineage and an older generation               |
| II-Medical-8B       | Intelligent Internet                | Qwen 3 (to be confirmed from its card)      | Apache 2.0        | 16.4 GB | A recent small medical reasoning model                                                              |

Reserves, used only if a listed model fails the gate before the freeze: Llama3.1-Aloe-Beta-8B (Barcelona
Supercomputing Center, non-commercial licence), Llama3-OpenBioLLM-8B, MedReason-8B. Not chosen: MedGemma 27B (same
developer), Baichuan-M2-32B (67 GB, not runnable here), multimodal-only models.

**Design.** For each model: the development gate; then, on the 632 held-out items, free generation at the revised
version in the default format, with a generic reasoning field, with the two numbers side by side, and with each
condition written; the default-format probes and the second controlled set for the pattern verdict. Decoding as in
the frozen study (greedy, grammar, reasoning off where the model has such a mode). Cost per answer is recorded.

**Hypotheses (proposed).** X1, primary: the paired difference in BSRA between the written-condition format and the
default, averaged over the models, is above zero (one-sided 2.5%; clusters resampled jointly across models, both
units of inference). X2: the same for each model, Holm-adjusted. X3, in the fixed order of the frozen study:
written condition against the generic reasoning field, then against the numbers side by side, pooled. X4: the
pattern verdict of each model by the frozen definitions, reported as a count with no error rate. A model in which
the default format already applies the rule is a finding, not a failure of the extension.

**Hardware and cost.** Locally at 4 bits: about 2,500 answers and 6,200 probes per model, 8 to 14 hours each, 2 to
3 days for five, one model on disk at a time (the two control models of the frozen study, 10 GB, are removed once
its analysis is archived). $0. Optional at full precision on a rented 24 GB GPU: 1 to 2 hours per model, $5 to $10
for all five, which would also remove 4-bit conversion as an explanation for differences between models.

### 3.4 Independent human review (priority 4)

**Why.** The frozen study's reviews were made by language-model agents briefed by the author. They found real
faults and are not independent. The paper says that no clinician and no statistician has read the benchmark, the
rule or the claims; only people can change that sentence.

**Package (prepared locally, results-blind).** Reviewers see the methods and not the outcomes, so their judgement
of the design cannot follow the results.

- Clinician (about 1.5 h): 20 scenarios drawn by a seeded rule, as the model sees them, with the reference
  decision. Questions: is the rule clinically intelligible; are the patients' requirements plausible; do the
  update notices read like real ones; where would a clinician decide differently, and why.
- Statistician (2 to 3 h): the exact definitions of the reference, the R cross-check, ten syntheses to recompute by
  hand or in their own software, the protocol's hypotheses and criteria. Questions: estimator and interval; units
  of inference; the exact rules at 0% and 100%; multiplicity.
- ML researcher (2 to 3 h): prompts, formats, harness, the freeze, the manuscript without its results section.
  Questions: leakage between development and held-out material; the comparators; what the default format's
  weakness does to the claims; reproducibility.
- For each: a form with fixed questions and free text, a statement of what was and was not shown to them, and a
  place to record conflicts of interest. Responses are published with the paper as given, including criticism
  that is not acted on.

**Cost.** No compute. The owner recruits; nothing is sent by the agent.

### 3.5 Full-text novelty assessment (priority 5)

**Why.** The second literature pass read most works from their abstracts. Two statements of the related-work
section were already corrected today because the records did not support them. A claim of novelty is only as exact
as the reading behind it.

**Design.** The 25 closest works (the matrix of the first search and the second pass's nearest) are read in full
from arXiv, Europe PMC and publishers' open versions; for each, a structured record: task, models, whether a stated
rule departs from convention, whether intermediate steps are scored, whether evidence changes, what was found, and
the one sentence our paper may say about it. `docs/NOVELTY.md` and section 2 are rewritten from the records, and
anything that anticipates a claim is said plainly. Agent-assisted reading is appropriate here; it is not a
substitute for the owner reading the five closest papers.

**Cost.** $0; one to two sessions of reading.

### 3.6 Causal experiments on the activations (priority 6)

**Why.** The present analyses are descriptive. They show that the answer is fixed at the answer position between
layers 18 and 30 and that the strength of the answer follows the rule's comparison without crossing one half. They
do not show where the conventional reading comes from, and no donor so far differed from its recipient in the
rule's own comparison.

**What could be established, and what could not.**

- Locally, with the existing tool, at 4 bits: (a) a donor that differs from the recipient only in the rule's
  comparison (the lower limit moved across the requirement, everything else equal), patched at every layer from 18
  to 30: does the state carry the comparison, and how many log-odds does it move; (b) the reverse direction;
  (c) a negative control whose numbers change while neither the rule's truth nor the model's answer does;
  (d) steering along a difference of means with the requirement matched between the groups (the confound a review
  found in the prepared design), against random directions of equal norm, with a dose-response curve. These can
  show that a quantity is carried at a position and is sufficient to move the answer. They cannot show which
  components compute it.
- At full precision on a GPU: patching of attention heads and MLP outputs between layers 18 and 30, and knock-out
  of attention from the answer position to the tokens of each number, with the same controls. This could localise
  the "significant, so affirm" contribution to components. It is exploratory, a null result is likely (two cited
  works found that such interventions rarely repair a model's errors), and it would be reported as found.

Every result is labelled descriptive or causal; a causal statement is made only for an intervention with its
negative control, and only for the prompt family it was run on.

**Cost.** Local part: about 3 to 4 hours of model time, $0, after the laptop is free. Component-level part: 6 to
10 GPU-hours, $5 to $10 rented or free on a notebook tier; only worth doing after 3.2.

### 3.7 Replication on fresh evidence (priority 7)

**Why.** All 101 held-out clusters have now been used once, one cluster holds 44 of 159 topics, and the author has
seen results on them. A replication on evidence clusters that entered nothing would be the strongest answer to
both, and would test the benchmark construction as well as the model.

**Routes, in order of strength.** (1) A second open source of study-level meta-analytic data, built into scenarios
by the frozen builder with unchanged rules and verified in R: new clusters by construction. No such source has
been verified yet; finding and licensing one is the first step, and the experiment is dropped if fewer than about
40 new clusters result. (2) The topics of the present source that were excluded for having more than 15 studies
(31 topics), if they are not linked to a used cluster and fit the context. (3) Unused scenarios of held-out topics
(about 1,500 exist): new items, not new clusters, and to be described as such.

**Cost.** $0 locally; about a day of building and verification and 1 to 2 days of model time per model.

## 4. Budget tiers

| Tier                              | What it buys                                                                                          | Money                                               |
| --------------------------------- | ----------------------------------------------------------------------------------------------------- | --------------------------------------------------- |
| A. Local only                     | Other models at 4 bits, local causal experiments, review package, novelty assessment, fresh scenarios | $0                                                  |
| B. Free notebook GPUs             | A plus full precision for MedGemma 2 E4B                                                              | $0, with the owner's accounts and the gated licence |
| C. One rented 24 GB GPU           | B done in a day instead of a week, five models at full precision, component-level patching            | about $15 to $30 in total                           |
| D. One 80 GB GPU for an afternoon | The 26B checkpoint's probes and one format pair                                                       | $6 to $12 more                                      |

The original directive allowed no paid compute and required local inference. Tiers B to D depart from it and are
taken only on the owner's explicit approval; tier A alone already answers "is it one model".

## 5. Sequence

1. Today: the frozen study's analysis and write-up, unchanged.
2. Next: the extension protocol is drafted, read by the owner, frozen and pushed (and registered publicly if
   approved). The review package is assembled and handed to the owner. The full-text reading starts.
3. Then, on the laptop, one model at a time: the five models (2 to 3 days). In parallel, if approved: full
   precision on a GPU (1 day).
4. Then: local causal experiments (half a day); fresh evidence if a source is verified (3 to 5 days).
5. Human reviews return on their own calendar (1 to 3 weeks) and are added as they are.

## 6. How it enters the paper

Part I is the frozen study, unchanged. Part II, "Registered extension", has four short sections (full precision;
other models; fresh evidence; mechanism), one table that sets every model and precision side by side under the
same four formats, and a paragraph on the human reviews. The abstract states the frozen result first and the
extension second. This is coherent because the extension uses the same benchmark, formats and analysis; if the
other models behave differently, that difference is the finding.

## 7. What is prepared without the owner, and what waits

Prepared locally at no cost, after the frozen write-up: the extension protocol draft, the `extension/` runner (model
table, gate, stages, analysis reusing the frozen functions), the results-blind review package, the reading list
and record template for the novelty assessment, the designs and prompt files of the local causal experiments, and
a notebook that runs the full-precision stage end to end on a GPU.

Waits for the owner: accepting the HAI-DEF terms for the official weights; any paid or cloud compute; a public
registration; making the repository or any document public; contacting reviewers; sending any email.
