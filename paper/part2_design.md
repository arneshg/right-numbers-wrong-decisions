<!-- Part II, design. Written from docs/EXTENSION_PROTOCOL.md before any result of the extension existed. No number of the extension's results appears here; those are generated from extension/results/ into part2_results_<split>.md. -->

## 8. A registered extension: precision, other models, and three descriptive arms

The confirmatory study left three questions that its own design could not answer. It ran one 4-bit conversion of
one model on a laptop, so its findings might belong to quantization. It ran one medical model, so they might
belong to MedGemma. And its base model was probed but never asked to answer, so nothing separated medical tuning
from the behaviour of the underlying model. We registered a second study to answer these, after the first had been
analysed. Its protocol states what that order implies: the author knew the confirmatory results when the
extension was frozen. To keep that knowledge from shaping the outcome, the extension reuses the frozen study's
items, prompts, grammars, endpoints, units of inference and verdict functions through the frozen code itself, and
fixes everything else by rule before any of its models was asked a held-out item. Its hypotheses, levels, margin
and list of models were committed while the confirmatory run was still in progress and are unchanged; every later
change is listed in the protocol with what was known when it was made (Appendix C).

### 8.1 Models

**Precision (family A).** The official weights of MedGemma 2 E4B, unquantized (bf16), in the same runtime as the
frozen study. Because the extension runs on other hardware (two Tesla T4 GPUs in a free notebook tier, CUDA in
place of Metal), a control arm runs the frozen study's own 4-bit file there (A0), so that a difference from the
frozen study can be assigned to precision or to the machine.

**Other medical models (family B).** Five models chosen by rules fixed in advance: a medical tuning published by a
group other than Google, open weights, 7 to 9 billion parameters, a chat template, no two from one developer, and
five base families: HuatuoGPT-o1-7B (Qwen 2.5), Llama3-Med42-8B (Llama 3), Meditron3-Gemma2-9B (Gemma 2),
BioMistral-7B (Mistral 7B) and II-Medical-8B (Qwen 3). Each is run as a 4-bit conversion chosen by a rule and
pinned by hash before it was downloaded.

**Descriptive arms, without a hypothesis.** The control asked a second time in another session (the floor under
every comparison between runs); the larger checkpoint of the same family, MedGemma 2 26B, in 4 bits; and the base
model, Gemma 4 E4B, at full precision beside arm A.

### 8.2 What differs from the frozen study for another model

A model with another tokenizer or template cannot receive byte-identical requests. Four rules, each applied by
code and recorded for each model, cover the differences. If a template has no system role, the system text is put
in front of the user turn. The candidate tokens of a probe are the first tokens of the same labels in that
model's tokenizer. The token limit of a structured answer is doubled for another tokenizer, since under a grammar
an answer ends by itself and the limit can only cut it. And every server is started with each sampler that could
move a greedy choice set to neutral, because the runtime otherwise takes such defaults from the model file.

Two of the five models were trained to reason before they answer. A grammar that forces a structured object from
the first token is not how they were trained to respond, and that limits every structured comparison for those
two. A free-form arm on a subsample of 60 items, with no grammar, shows each model answering in its own way; it
is exploratory.

### 8.3 Hypotheses

The extension has two primary hypotheses, each tested one-sided at 1.25% under both units of inference, and a
fixed order within each family in which a later hypothesis is tested only if every earlier one was confirmed.

- **Q1 (primary).** At full precision, v3m is more accurate than the default format (BSRA).
- **Q2.** The sweep hypotheses H2 and H3 of the frozen study hold at full precision.
- **Q3.** For v1 and for v3m, full precision and the 4-bit conversion agree within 5 points of BSRA, both against
  the frozen study's stored answers and against the control on the same machine.
- **X1 (primary).** Averaged over the other medical models, v3m is more accurate than the default format.
- **X2.** The same in each model, by Holm's procedure.
- **X3.** Averaged over models, v3m is more accurate than a generic reasoning field (v1r), and then more accurate
  than the same numbers side by side without the written conditions (v3mn).

Three readings were fixed in advance. That the frozen findings are "not an artefact of 4-bit conversion" needs Q1
and the frozen study's strongest pattern verdict at full precision; that they are an artefact needs the opposite
at full precision and a control that does not show the same thing. A faithful replication licenses the sentences
of Q1 to Q3 and nothing more. For the base model one sentence was fixed: if its default format fails and v3m
repairs it, nothing found here is specific to medical tuning.

### 8.4 A reference that needs no model

The decision rule is three lines of code. Applied to the numbers in each prompt it reproduces the reference
decision on every item. Applied to the numbers a model itself wrote in its answer, it gives the accuracy the same
answers would have had if code had taken the last step. We report it beside every structured result. It fixes the
reading of every positive result in this paper: a model that follows this rule has shown rule-following on numbers
it read, not clinical judgement.

### 8.5 Conduct

Free generation, on which both primary hypotheses rest, runs first for every model; probes follow and are gated by
the frozen study's check of the read-out. Sessions are logged when they start; each continues from the rows of the
one before it, and no stored row is replaced. A model is closed when its stages are complete or after six
sessions, and the analysis refuses to compute anything about a family's outcomes until every model that a
statement needs is complete or closed. Before the freeze the registered files were run on development material to
rehearse the pipeline; those answers were read for technical facts only, by a script that reads no field saying
what a model answered or whether it was right.
