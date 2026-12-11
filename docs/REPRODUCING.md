# Reproducing ClinRevise

Exact commands, in order, for everything a reader can rebuild or re-run. Every command is run from the
`clinrevise/` directory of the repository. Model files are kept in `models/` beside that directory (`../models/`
from where the commands run), which is where `scripts/fetch_model.sh`, `scripts/serve.sh` and the Part I pipeline
look by default.

Each section says what the command does, what it should print, and whether it calls a model. A stage that calls a
model resumes from the rows already stored, so in this repository, where the rows of both held-out runs are
committed, re-running a model stage finds it complete. To repeat a run from nothing, work in a copy without the
held-out row files of that run (named in its section).

## 1. Environment

- [uv](https://docs.astral.sh/uv/) and Python 3.12 (the project requires `>=3.12`; the runs used 3.12.13).
- The packages of `pyproject.toml`: numpy, scipy, pandas, requests, matplotlib; pytest and ruff in the `dev` group.
  `pyproject.toml` gives lower bounds only. The versions the runs used were numpy 2.5.5, pandas 3.1.2, scipy 1.18.1
  and requests 2.34.2 (`verification/environment_2026-12-09.txt` for Part I, the full list; the same four are
  pinned in every notebook session of Part II by `extension/kaggle/run_models.py`), with matplotlib 3.11.2.
- For the reference cross-check only: R with the packages `metafor` and `jsonlite` (the run used R 4.5.3).
- For the paper's PDFs only: pandoc and Google Chrome (section 7).

```bash
cd /Users/arneshgade/deepmind/clinrevise && uv sync
# to match the versions of the runs exactly:
cd /Users/arneshgade/deepmind/clinrevise && uv pip install numpy==2.5.5 pandas==3.1.2 scipy==1.18.1 requests==2.34.2 matplotlib==3.11.2
```

## 2. Tests

```bash
cd /Users/arneshgade/deepmind/clinrevise && uv run pytest -q -o addopts=""
```

About 5 minutes on the laptop of Part I; 311 tests at the time of writing. To check the count:

```bash
cd /Users/arneshgade/deepmind/clinrevise && uv run pytest --collect-only -q -o addopts='' | tail -n 2
```

No test calls a model. The tests that compare the reference statistics with R skip themselves when `Rscript` or
`metafor` is missing. On a small machine run the suite when no model is loaded.

## 3. The benchmark

Rebuild the benchmark in memory and compare it with the frozen files (about 30 seconds; prints "benchmark files
match the code", exit status 1 if anything differs):

```bash
cd /Users/arneshgade/deepmind/clinrevise && uv run python scripts/build_benchmark.py --check
```

Recompute every reference number of every scenario independently in R (metafor; it reads no model output); the last
argument is where its comparison is written:

```bash
cd /Users/arneshgade/deepmind/clinrevise && Rscript r/crosscheck_scenarios.R benchmark/scenarios_dev.jsonl benchmark/scenarios_heldout.jsonl crosscheck_out.json
```

## 4. Part I: the confirmatory study

**The model file.** MedGemma 2 E4B in the 4-bit conversion Q4_K_M, pinned by revision and hash (`docs/MODEL.md`).
The script refuses a file whose SHA-256 differs and writes it to `../models/`. The terms of use of the Health AI
Developer Foundations apply to any use of the weights.

```bash
cd /Users/arneshgade/deepmind/clinrevise && bash scripts/fetch_model.sh ggml-org/medgemma-2-E4B-it-GGUF 4f44cb925ca052cb7152d759c0edfcfea68a6116 medgemma-2-E4B-it-Q4_K_M.gguf dd1faa93f7ad4c163101340870d38a33d16d1006701290d96fc515fe5341da6f
```

**The runtime.** llama.cpp build `b12774-171527522` (version 1.1.0, commit `171527522`; Part I used the Homebrew
build with the Metal backend), with `llama-server` on the `PATH`. The harness refuses a server that reports another
build or a context other than 4,096. `scripts/serve.sh` starts the server with the flags of every experiment
(defaults: `../models/medgemma-2-E4B-it-Q4_K_M.gguf`, port 8089, context 4,096; the flags and the reason for each are
in its header):

```bash
cd /Users/arneshgade/deepmind/clinrevise && bash scripts/serve.sh
```

**The plan and its hash.** This recomputes the held-out plan from the code and the benchmark, calls no model and
takes about 20 seconds. The `"sha256"` it prints must be
`473ab47de7cb92ea5da2283516af0fe3d2ee7db0a0eb8095465b06da86c4e803`, the hash named in the status paragraph of
`docs/PROTOCOL.md`; every held-out stage recomputes it and refuses to start if it differs.

```bash
cd /Users/arneshgade/deepmind/clinrevise && uv run python experiments/confirm.py --split heldout --fmt v3m --stage plan
```

**The run.** The run was made by the queue runner (`scripts/queue_runner.sh`: one job at a time, the model server
started and restarted as needed, paused under memory pressure; its header documents every directive). The queue as
it was run is `runs/queue_heldout.txt`: the seven stages of the main model in order (items, sweep, controlled,
probes, seq, recognition, think), then the gate and probes of the two other model files of `docs/MODEL.md`, then
`@stop` and the three analyses. Its lines call `../.venv/bin/python` and name model files by absolute paths of the
author's machine; edit those to your paths (`uv run python` works in place of the interpreter) and install it as the
queue:

```bash
cd /Users/arneshgade/deepmind/clinrevise && cp runs/queue_heldout.txt runs/queue.txt
cd /Users/arneshgade/deepmind/clinrevise && bash scripts/queue_runner.sh
```

Without the runner, start `scripts/serve.sh` and run each stage in the same order, for example:

```bash
cd /Users/arneshgade/deepmind/clinrevise && uv run python experiments/confirm.py --split heldout --fmt v3m --stage items
```

The held-out rows are `runs/confirm_heldout_<stage>_<tag>.jsonl`; a copy without them repeats the run. The run took
about 30 hours of model time on an 8 GB Apple M2.

**The analysis.** The frozen analysis first checks that every hashed file is unchanged and the stored plan is the
frozen one, and stops otherwise. It writes `results/confirm_heldout_summary_<tag>.json`; the report is what it
prints:

```bash
cd /Users/arneshgade/deepmind/clinrevise && uv run python analysis/confirm.py --split heldout --fmt v3m > results/confirm_heldout_report_medgemma2-e4b-q4km.txt 2>&1
```

The two other model files are analysed with `--control-model --tag medgemma2-e4b-udq4kxl` and
`--control-model --tag gemma4-e4b-udq4kxl` (the last lines of `runs/queue_heldout.txt`). Everything written from
the analysis (tables, section 7 of the full manuscript, the summary, the figures, the demonstration page) is
rebuilt by `bash scripts/after_analysis.sh` and copied into `paper/manuscript.md` by
`uv run python paper/assemble.py --split heldout`.

## 5. Part II: the registered extension

**The plan and the lock.** This recomputes Part I's plan hash and the extension's plan hash from the code (no
model; about a minute). It must print the three lines below; with `--split heldout` it ends with an error if the
lock would refuse the held-out stages.

```bash
cd /Users/arneshgade/deepmind/clinrevise && uv run python extension/run.py --stage plan --split heldout
```

```
frozen plan sha256 473ab47de7cb92ea5da2283516af0fe3d2ee7db0a0eb8095465b06da86c4e803
extension plan sha256 79fcb5845f7e1b546751af95c75b6d008a337a8f886d264e9bbe2237fea70b2c; the protocol names 79fcb5845f7e1b546751af95c75b6d008a337a8f886d264e9bbe2237fea70b2c
the lock lets the held-out stages run under this plan
```

The model files, their revisions and hashes are in `extension/MODELS.md` and `extension/models.json`.

### 5.1 As it was run: private notebook sessions

The models ran in private sessions on a free notebook tier (Kaggle; two Tesla T4 GPUs of 15 GB each), started and
fetched by `extension/kaggle/push.py`. It needs the platform's command-line client at `~/.local/bin/kaggle` and an
account token in `~/.kaggle/`; the dataset and every session it creates are private to that account. A held-out
session is refused unless the working tree is committed and the uploaded code archive was made from that commit, and
it is written to `extension/kaggle/sessions/log.jsonl` when it starts. A session name that exists is refused.

Upload the code archive (tracked files only: the frozen code and benchmark, the source table, the two protocols,
the two outputs of Part I that the extension's plan hashes, and `extension/`):

```bash
cd /Users/arneshgade/deepmind/clinrevise && uv run python extension/kaggle/push.py code
```

The llama.cpp server was built once, at commit `171527522` with the CUDA backend, in the feasibility session
`k0-feasibility` (`extension/kaggle/k0_feasibility/`), and every later session reused that build
(`--server-from k0-feasibility`). Without it, a session builds the server itself (`extension/kaggle/run_models.py`;
about 35 minutes).

The held-out sessions as they were run, read from `extension/kaggle/sessions/log.jsonl` (all on 2026-12-11;
`--stages registered` gives each model the stages its family is registered for in `extension/models.json`, and is
the only form a held-out session accepts; the budget default is 10.5 hours):

```bash
cd /Users/arneshgade/deepmind/clinrevise && uv run python extension/kaggle/push.py run --name h1-a --models medgemma2-e4b-bf16-t4 --split heldout --stages registered --server-from k0-feasibility
cd /Users/arneshgade/deepmind/clinrevise && uv run python extension/kaggle/push.py run --name h2-b --models meditron3-gemma2-9b-q4km huatuogpt-o1-7b-q4km biomistral-7b-q4km --split heldout --stages registered --server-from k0-feasibility
cd /Users/arneshgade/deepmind/clinrevise && uv run python extension/kaggle/push.py run --name h3-b --models llama3-med42-8b-q4km ii-medical-8b-q4km medgemma2-e4b-q4km-t4 --split heldout --stages registered --budget-hours 7 --server-from k0-feasibility
cd /Users/arneshgade/deepmind/clinrevise && uv run python extension/kaggle/push.py run --name h4-d --models medgemma2-e4b-q4km-t4r medgemma2-26b-q4km-t4 gemma4-e4b-bf16-t4 --split heldout --stages registered --budget-hours 6 --server-from k0-feasibility
cd /Users/arneshgade/deepmind/clinrevise && uv run python extension/kaggle/push.py run --name h5-g --models gemma4-e4b-bf16-t4 --split heldout --stages registered --budget-hours 1 --server-from k0-feasibility --resume-from h4-d
cd /Users/arneshgade/deepmind/clinrevise && uv run python extension/kaggle/push.py run --name h6-g --models gemma4-e4b-bf16-t4 --split heldout --stages registered --budget-hours 0.6 --server-from k0-feasibility --resume-from h4-d
```

`h1-a` and `h2-b` started together after the freeze; `h3-b` and `h4-d` after them. `h4-d` stopped the base model at
its budget with 2,508 of 2,528 answers. `h5-g` could not take `h4-d`'s rows, because a session carries rows only
from sessions that ran the same code archive and the archive had been uploaded again with two post-freeze files in
its paths; it added no row. After those files were moved to `post_freeze/`, which restored the frozen archive, `h6-g`
completed the base model's arm. The ledger entries of 2026-12-11 record each step.

Each session is followed by its status and its fetch. A fetch puts the session's files, untouched, in
`extension/kaggle/sessions/<name>/`, then merges a held-out session's rows into `extension/runs/` by id (never
replacing a stored row) and its results into `extension/results/`:

```bash
cd /Users/arneshgade/deepmind/clinrevise && uv run python extension/kaggle/push.py status --name h1-a
cd /Users/arneshgade/deepmind/clinrevise && uv run python extension/kaggle/push.py fetch --name h1-a
```

The rehearsal sessions before the freeze (`k2-mg`, `k3-b5`, `k4-smoke`) ran on development material; their answers
were read for technical facts only, by `uv run python extension/dev_facts.py --session k3-b5 k2-mg`.

### 5.2 Without that notebook account

Any machine with two GPUs of about 15 GB each and CUDA can do what a session does; `extension/kaggle/run_models.py`
is the description. In outline, for each registered model:

1. Build llama.cpp at commit `171527522` with CUDA (`git clone https://github.com/ggml-org/llama.cpp`,
   `git checkout 171527522`, `cmake -B build -DGGML_CUDA=ON -DLLAMA_CURL=OFF -DCMAKE_BUILD_TYPE=Release`,
   `cmake --build build --config Release --target llama-server`). The harness refuses a server that does not report
   `b12774-171527522`.
2. Fetch the registered file with `scripts/fetch_model.sh` and the repository, revision, file name and hash of
   `extension/MODELS.md`. The control's file (Part I's own 4-bit file) is served under another name in arms A0 and
   A0R, because the frozen client refuses its name under any tag but Part I's: save it under the `"save_as"` name
   of `extension/models.json` (the note in `extension/MODELS.md`).
3. Serve it with Part I's flags plus the neutral sampler flags of rule N1 (`FLAGS` and `NEUTRAL` in
   `run_models.py`). A file marked `"gpus": "all"` in `extension/models.json` (the two bf16 files and the 26B file)
   takes both GPUs; every other file takes one.
4. Run that model's registered stages (`extension/models.json`, `"stages"` of its family) against the server:

```bash
cd /Users/arneshgade/deepmind/clinrevise && uv run python extension/run.py --tag medgemma2-e4b-bf16-t4 --model ../models/medgemma-2-E4B-it-BF16.gguf --split heldout --stage check gen gen0 free gate probes controlled sweep --port 8089
```

Rows go to `extension/runs/`; the held-out rows of the registered run are committed there, so a run from nothing
needs a copy without them. Another platform changes the hardware, which Part II's control arm A0 exists to measure;
such a run is a replication outside the registered one.

### 5.3 The registered analysis

Rows per stage of every model, and nothing about outcomes (reads rows only; about 25 seconds):

```bash
cd /Users/arneshgade/deepmind/clinrevise && uv run python extension/analyse.py --split heldout --status
```

The registered analysis. It refuses unless the protocol is frozen under the plan computed from the code, computes
nothing about a family until every model it needs is complete or closed, and writes
`extension/results/summary_heldout_<tag>.json`, `pooled_heldout.json` and `report_heldout.md`. An outcome once
written is never replaced: a run that would change one stops and writes nothing.

```bash
cd /Users/arneshgade/deepmind/clinrevise && uv run python extension/analyse.py --split heldout
```

### 5.4 The Part II text, and the independent recomputation

Section 8.6 onwards of the paper is generated from the analysis's stored outputs by words fixed before any held-out
row existed (`paper/part2.py`, committed before the freeze). It writes `paper/part2_results_heldout.md`; `--insert`
also puts it into `paper/paper.md` between its markers; `--out` writes elsewhere.

```bash
cd /Users/arneshgade/deepmind/clinrevise && uv run python paper/part2.py --split heldout --insert
```

An independent recomputation of Part II's point estimates from the raw rows, written after the results, that uses
neither analysis file and compares every number with the registered report. It writes
`post_freeze/recompute_from_rows.txt`:

```bash
cd /Users/arneshgade/deepmind/clinrevise && uv run python post_freeze/recompute_from_rows.py
```

`post_freeze/after_extension.sh` holds the steps that followed the last held-out sessions (fetch, status, analysis,
Part II text).

## 6. The causal experiments (exploratory)

Three interventions on the residual stream of Part I's 4-bit file, on controlled prompts with no clinical topic
(`docs/EXTENSION_PROTOCOL.md`, section 8). As run, one notebook session did everything (`m1-causal`; its outputs are
in `extension/kaggle/sessions/m1-causal/`):

```bash
cd /Users/arneshgade/deepmind/clinrevise && uv run python extension/kaggle/push.py mech --name m1-causal --server-from k0-feasibility
```

What that session does is `extension/kaggle/run_mech.py`: build the activation tool `tools/actx.cpp` against the
pinned llama.cpp, fetch the model file, write the factorial grid of prompts (`mech/prepare_controlled.py --model
<file>`, with a server running for the chat template only), record the plain pass over the grid with the tool, then

```bash
cd /Users/arneshgade/deepmind/clinrevise && uv run python mech/ext_causal.py prepare
cd /Users/arneshgade/deepmind/clinrevise && ACTX=<path to the built actx> MODEL=<path to the model file> bash runs/acts/ext_commands.sh
cd /Users/arneshgade/deepmind/clinrevise && uv run python mech/ext_causal.py analyse
```

The last step writes `results/mech_ext_causal.txt`, the registered output; the session's copy, the one reported,
is `extension/kaggle/sessions/m1-causal/mech/mech_ext_causal.txt`. The correction of one patch set's join,
written after that output was read, pairs rows by position, checks that it reproduces the three other sets exactly,
and writes `mech_ext_causal_by_position.txt` into the folder it is given:

```bash
cd /Users/arneshgade/deepmind/clinrevise && uv run python post_freeze/ext_causal_by_position.py extension/kaggle/sessions/m1-causal/mech
```

## 7. The paper and its PDFs

`paper/paper.md` (Parts I and II) and `paper/supplement.md` are printed as `paper/pdf/manuscript.pdf` and
`paper/pdf/supplement.pdf` in the layout of a NeurIPS 2017 paper. Needs pandoc and Google Chrome at
`/Applications/Google Chrome.app` (the path is fixed in the script, so as written it runs on macOS); nothing is
fetched from the network.

```bash
cd /Users/arneshgade/deepmind/clinrevise && uv run python paper/build_pdf.py
cd /Users/arneshgade/deepmind/clinrevise && uv run python paper/build_pdf.py --only supplement
```

## 8. The review packages

The results-blind material (scenarios, evidence sets, the benchmark's answers for the statistician) is written by
`review/build_package.py`; the forms and `review/README.md` are written by hand. `review/bundle.py` packs four
archives into `review/bundles/` (not committed): `clinician.zip`, `statistician.zip`, `ml.zip` and `full.zip`. Build
the PDFs first (section 7). The machine-learning package takes the manuscript as it stood before any held-out result
from the repository's history, so it needs git and the full history. Nothing is sent from here.

```bash
cd /Users/arneshgade/deepmind/clinrevise && uv run python review/build_package.py
cd /Users/arneshgade/deepmind/clinrevise && uv run python review/bundle.py
```
