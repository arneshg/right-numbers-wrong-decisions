# Model, hardware and inference configuration

Everything in this file was read from the machine or from the model hub on 2026-12-08. Nothing is recalled.

## Hardware (inspected, not assumed)

| Item             | Value                                                                                     |
| ---------------- | ----------------------------------------------------------------------------------------- |
| Machine          | MacBook Air (Mac14,2), Apple M2, 8 cores (4 performance, 4 efficiency)                    |
| GPU              | Apple M2 integrated, 8 cores, Metal 4                                                     |
| Memory           | 8 GB unified (shared by CPU and GPU)                                                      |
| Operating system | macOS 27.0.1 (build 26A434)                                                               |
| Disk             | 228 GB volume; 1.9 GB free at the start, 20 GB after clearing (see below)                 |
| Swap             | On the same volume; 5 to 7.5 GB already in use by other applications before any inference |

The machine has no fan, so sustained GPU load is thermally throttled. All timings in this project are from this
machine under these conditions and are not benchmarks of the model.

Disk space was made on the owner's instruction: 3.5 GB of rebuildable caches were removed, and the 15.7 GB state
database of an unused editor (and its 1.2 GB backup) were compressed losslessly, verified by SHA-256 and left in
place with a restore note. Nothing belonging to the historical repository was touched.

## Checkpoints

MedGemma 2 was released on 2026-12-03 as two instruction-tuned checkpoints built on Gemma 4 with no architectural
change (model card, version 2.0.0).

| Checkpoint                                                                           | Official files                  | Feasible on this machine                                |
| ------------------------------------------------------------------------------------ | ------------------------------- | ------------------------------------------------------- |
| `google/medgemma-2-E4B-it` (revision `394ee9f08c07a240872abc64a7b63e0bb8cbc13b`)     | 16.0 GB bf16 safetensors, gated | Not at full precision: twice the machine's memory       |
| `google/medgemma-2-26B-A4B-it` (revision `7b3cfd24a9016d61812993108993b225c840f38e`) | 51.6 GB bf16, gated             | No. The smallest quantisation found (Q4_K_M) is 16.4 GB |

**The 26B mixture-of-experts checkpoint could not be run on the laptop of Part I, so no Part I result comes from
it.** About 3.8 billion parameters are active per token, but all 25.2 billion must be addressable, and the experts
used change from token to token; on 8 GB the weights would be paged from disk continuously. Part II ran its 4-bit
conversion on two notebook GPUs as a descriptive arm (arm S; `extension/MODELS.md`).

### The checkpoint used

| Field                     | Value                                                                                                                                                                                                                                                      |
| ------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Model                     | MedGemma 2 E4B, instruction-tuned ("MedGemma 2 4B" in the model card)                                                                                                                                                                                      |
| Architecture (model card) | Gemma 4 E4B: decoder-only, 42 layers, about 8 billion parameters including per-layer embeddings, 4.5 billion effective; local-to-global attention ratio 5 to 1 with a 512-token sliding window on local layers; 262K vocabulary; validated to 128K context |
| File                      | `medgemma-2-E4B-it-Q4_K_M.gguf`, 5,648 MB                                                                                                                                                                                                                  |
| SHA-256                   | `dd1faa93f7ad4c163101340870d38a33d16d1006701290d96fc515fe5341da6f` (verified after download)                                                                                                                                                               |
| Repository                | `ggml-org/medgemma-2-E4B-it-GGUF`, revision `4f44cb925ca052cb7152d759c0edfcfea68a6116`                                                                                                                                                                     |
| Converted from            | `google/medgemma-2-E4B-it` at `394ee9f08c07a240872abc64a7b63e0bb8cbc13b` (the repository's `.src_sha`), with llama.cpp's `convert_hf_to_gguf.py` (the repository's `convert.log`)                                                                          |
| Precision                 | Q4_K_M: 4-bit feed-forward weights; attention projections and per-layer embedding projections kept at 8 bits                                                                                                                                               |
| Reported fidelity to bf16 | KL divergence 0.0265 on wikitext-2, 92.9% same top token (converter's own figures, not re-measured here)                                                                                                                                                   |
| Weights                   | Frozen. Nothing is fine-tuned or edited                                                                                                                                                                                                                    |

`fetch_model.sh` pins the revision in the URL and refuses a file whose SHA-256 differs.

**Quantisation is a limitation.** The model card says that quantised and community-converted versions "may perform
differently from the original BF16 weights and should be validated separately". The official bf16 weights cannot be
loaded here, so the findings of this project are findings about this 4-bit conversion of MedGemma 2 E4B. Whether
they hold at full precision is an open question that needs a machine with at least 24 GB of memory.

### The two other model files (probes only)

| File                                          | SHA-256 (verified after download)                                  | Repository and revision                                                      | Role                                                                                                                                                                       |
| --------------------------------------------- | ------------------------------------------------------------------ | ---------------------------------------------------------------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `gemma-4-E4B-it-UD-Q4_K_XL.gguf`, 5,126 MB    | `3cf61de12daa015ee0f7b68e7b7c541405bf220e1e942bad8b47cab827d7df80` | `unsloth/gemma-4-E4B-it-GGUF`, `bfc15c382204943c3a8fff0c750b94ae2364d7a3`    | The base model MedGemma 2 E4B was tuned from, for the question whether a finding is specific to the medical tuning                                                         |
| `medgemma-2-E4B-it-UD-Q4_K_XL.gguf`, 5,126 MB | `a197e29718b3195847f858c85063a519758ecaf4a1e4ecf549843c05c2b4e551` | `unsloth/medgemma-2-E4B-it-GGUF`, `2b6419abdd5464520b48c3e62415c9f18e5dd2c2` | A second 4-bit conversion of the main model, by the same recipe as the base model's file, so that the base-model comparison is not also a comparison of conversion recipes |

Both are community conversions; neither is run in free generation. `src/clinrevise/llm.py` holds the three hashes
and refuses to store results of one file under the identity of another. Comparing the two conversions of the
medical model shows whether a finding depends on one conversion file; it cannot show what full precision would do.

### Licence

MedGemma is governed by the Health AI Developer Foundations Terms of Use
(<https://developers.google.com/health-ai-developer-foundations/terms>) and the Prohibited Use Policy. Points that
matter here, from the text of the terms:

- The terms apply to the weights "regardless of the source that you obtained it from", and are accepted by use.
- Redistribution is allowed under conditions (section 3.1), which is what makes the GGUF conversion legitimate.
- "Clinical Use" means any use in the diagnosis or treatment of patients, including in a research study. This
  project uses hypothetical patient profiles only; no real patient is involved and no output informs care.
- The model card states that outputs "are not intended to directly inform clinical diagnosis, patient management
  decisions, treatment recommendations, clinical calculations or any other direct clinical practice applications". The decision policy in this benchmark is a simplified rule for a
  controlled experiment, not a guideline.

The official repositories are gated behind acceptance of these terms. The owner should accept them on the official
model page; this was not done by the agent, which obtained the weights from the ungated conversion above.

No model weights are stored in this repository.

## Inference stack

| Item                      | Value                                                                                                                                                                                                                                                                                                          |
| ------------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Runtime                   | llama.cpp 1.1.0 (Homebrew, build 12774, commit 171527522), Metal backend                                                                                                                                                                                                                                       |
| Interface                 | `llama-server` on localhost, one slot, strictly sequential requests                                                                                                                                                                                                                                            |
| Server flags              | `-np 1 -ngl 99 -c 4096 --swa-full --cache-ram 0 --lazy-mode on --no-webui --jinja --reasoning-format deepseek` (see `scripts/serve.sh` for the reason for each)                                                                                                                                                |
| Chat template             | The checkpoint's own ("Google Gemma 4 Canonical Chat Template", 2026-07-09), applied by the server                                                                                                                                                                                                             |
| Other backends considered | Transformers (needs bf16: too large); MLX 4-bit (loads the whole embedding tables into memory, where llama.cpp reads them on demand); LiteRT-LM (official 4.7 GB bundle, gated, and exposes neither token probabilities nor activations); Ollama and vLLM (not installed; the latter has no Apple GPU support) |

Why llama.cpp: it is the only route found that (a) fits 8 GB, (b) returns the full next-token distribution, and
(c) exposes residual-stream activations and layer-wise activation addition on the same weights file through its C
API, so behavioural and mechanistic results come from one set of weights.

### Decoding

The ways of answering are always named in results. (The first design, a decision read from one answer letter, was
withdrawn before any benchmark run: forced to one letter the model was right in 8 of 48 calls; ledger R0c.)

- **Structured derivation** (every scored result unless stated): thinking off, greedy decoding under the grammar of
  the response format (`src/clinrevise/formats.py`). No sampling noise and no seed.
- **Teacher-forced probe**: the reference derivation is written into the response up to one value and the
  probabilities of the candidate next tokens are read (30 most probable tokens requested). Exact, no sampling.
- **Reasoning mode** (`enable_thinking`): free text ending in the same object, no grammar. Run twice, decoded
  greedily and with the model card's sampler (temperature 1.0, top-p 0.95, top-k 64, one fixed seed), with a limit
  of 2,400 new tokens; an answer that does not finish counts as wrong and is counted.
- **Without a grammar**: the same object asked for with thinking off and no grammar; a free-form explanation ending
  in a decision line, thinking off; and the default object with a free-text reasoning field in front, under its
  grammar.

An independent audit of this model at full precision (Toksöz and Işık, arXiv 2612.12130, 7 December 2026) reports
that greedy decoding is harmless with thinking off and collapses the model with thinking on (14.0% against 83.5%
under the card's sampler on MedQA, with answers that loop to the token limit). The scored structured answers here
are thinking-off and greedy, the case the audit found harmless. Reasoning mode is reported under both decodings for
that reason. In development (ledger R3), 3 of 40 greedy reasoning answers ran to the token limit and none that
finished was wrong; the audit did not evaluate quantised models, and nothing in print says how the 4-bit conversion
used here behaves.

Every response is cached under the SHA-256 of the weights file, the server build, the endpoint and the complete
request body.
