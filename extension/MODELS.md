# Models of the extension: files, revisions and hashes

Looked up on the Hugging Face API on 2026-12-11 (01:15 IST), before any of these files was downloaded. The hash is
the SHA-256 that the hub stores for the file; `scripts/fetch_model.sh` pins the revision in the URL and refuses a
file whose hash differs.

**Rule for choosing the 4-bit file of a model**, fixed before the files were looked at: the Q4_K_M conversion in
the developer's own GGUF repository of the named model if there is one; otherwise the most downloaded Q4_K_M
conversion of the named model on the hub that day.

| Model (source repository) | Licence | Conversion repository and revision | File | Size | SHA-256 |
| --- | --- | --- | --- | --- | --- |
| `FreedomIntelligence/HuatuoGPT-o1-7B` (base `Qwen/Qwen2.5-7B-Instruct`) | Apache 2.0 | `bartowski/HuatuoGPT-o1-7B-GGUF` @ `5b481e71fa41e2ccffdd863dc01f27be48075bd1` | `HuatuoGPT-o1-7B-Q4_K_M.gguf` | 4.68 GB | `4643521a184cb26df0f7c57da9aead0c632b286a9aff103c9f9dca4dc059abd7` |
| `m42-health/Llama3-Med42-8B` | Llama 3 community | `QuantFactory/Llama3-Med42-8B-GGUF` @ `4a0a9531f9fd542101cc2fe8c43199a1303738dc` | `Llama3-Med42-8B.Q4_K_M.gguf` | 4.92 GB | `40c147c64e4f6bc31a67b247df26e26b9cb311158dae7755e355495c27a6dec0` |
| `OpenMeditron/Meditron3-Gemma2-9B` | Gemma terms (the source repository's record could not be read through the API on this date) | `mradermacher/Meditron3-Gemma2-9B-GGUF` @ `58afa5379cce0ec09ad7f56ad5381578b98ebf6e` | `Meditron3-Gemma2-9B.Q4_K_M.gguf` | 5.76 GB | `2103feac20dd1dd13fce5354d4e61c19181660cd359e48ac50b357aa4be6ef77` |
| `BioMistral/BioMistral-7B` | Apache 2.0 | `BioMistral/BioMistral-7B-GGUF` (the developer's own) @ `de8c2dfcead24fd23ccb33f6ca5ff015e9ecdb4b` | `ggml-model-Q4_K_M.gguf` | 4.37 GB | `0fc1397c3eb2ba46904540accce468479c17aaabe4c51f06665fddc1babef75d` |
| `Intelligent-Internet/II-Medical-8B` | Apache 2.0 | `mradermacher/II-Medical-8B-GGUF` @ `9314dafac920562cf389d2eb818cfb4f2f84f491` | `II-Medical-8B.Q4_K_M.gguf` | 5.03 GB | `60165ce88768ffb9e050f65c3c31156fcf8f4d8b0008b41c66873419c0e38346` |

Notes. The developer of II-Medical-8B also publishes a GGUF repository, but for a later model
(`II-Medical-8B-1706`), not the one named. The bartowski conversion is made with an importance matrix; the others
are static conversions. The laptop holds one of these files at a time beside the main model: the two secondary
files of the frozen study (`gemma-4-E4B-it-UD-Q4_K_XL.gguf`, `medgemma-2-E4B-it-UD-Q4_K_XL.gguf`) were removed on
2026-12-11 to make room and can be fetched again from the repositories, revisions and hashes in `docs/MODEL.md`.

## MedGemma arms and the descriptive arms

Looked up on the same API on 2026-12-11 (01:40 to 02:30 IST). All are conversions published by `ggml-org`, the
publisher of the frozen study's 4-bit file; none was downloaded to the laptop.

| Arm | Repository and revision | File | Size | SHA-256 |
| --- | --- | --- | --- | --- |
| A, MedGemma 2 E4B, unquantized bf16 | `ggml-org/medgemma-2-E4B-it-GGUF` @ `4f44cb925ca052cb7152d759c0edfcfea68a6116` | `medgemma-2-E4B-it-BF16.gguf` | 15.05 GB | `4e4f1951205ebc5ac06f87ba9da65bed19ef4672bf8d55f4a69e92d148ae38c2` |
| A0 and A0R, the frozen study's 4-bit file | the same repository and revision | `medgemma-2-E4B-it-Q4_K_M.gguf` | 5.65 GB | `dd1faa93f7ad4c163101340870d38a33d16d1006701290d96fc515fe5341da6f` |
| S, MedGemma 2 26B-A4B, 4-bit | `ggml-org/medgemma-2-26B-A4B-it-GGUF` @ `81e8c820099d82ce84cdc907dcc9618f9749e976` | `medgemma-2-26B-A4B-it-Q4_K_M.gguf` | 16.39 GB | `b2fcdd1cb5c8f7d78b6996969840f0a189575258ebf9c7a27962391a37b722b9` |
| G, Gemma 4 E4B (the base model), unquantized bf16 | `ggml-org/gemma-4-E4B-it-GGUF` @ `8903cb408c7df39cde2ed15fac397e6d7be92951` | `gemma-4-E4B-it-BF16.gguf` | 15.05 GB | `490e8b2163d5ce7f816b41960d8262b733a5edf3cd25b399ccdd1a548a9d2089` |

Notes. The base model's repository of that publisher holds no Q4_K_M file (Q4_0, Q8_0 and BF16 only), so the base
model is compared with MedGemma at full precision, where both files come from the same converter. The frozen
client refuses the name `medgemma-2-E4B-it-Q4_K_M.gguf` under any tag but the frozen study's, so the control's
file is stored in a session under another name (`…--t4.gguf`, `…--t4r.gguf`); its hash is checked as registered.
