# Harness map for the extension

Written on 2026-12-11 by reading the repository only. Nothing was run against a model, no test was run, and no
file other than this one was written. Line numbers refer to the files as they stand at commit `24d1407` (the frozen
files are byte-identical to the plan's hashes; see section 2). Paths are relative to
`/Users/arneshgade/deepmind/clinrevise/`.

Sources of each statement are marked: **[code]** read from the file named, **[run]** read from a stored result or
log, **[help]** read from `llama-server --help` of the installed build (1.1.0, build 12774, commit 171527522; the
binary was asked for its help text only), **[inference]** my reasoning, not verified on a model. Everything about
how another model's tokenizer or chat template behaves is **[inference]** until the development gate has run.

Contents: 1 confirm.py · 2 lock and plan · 3 the client · 4 the gate · 5 the server scripts · 6 the analysis ·
7 the rule and the answer fields · 8 building scenarios · 9 activations · 10 recommended design and hazards.

---

## 1. `experiments/confirm.py` (478 lines, frozen)

### 1.1 Command line [code, L359-372]

```
python experiments/confirm.py --split {dev,heldout} --fmt v3m --stage <one or more of: plan items sweep controlled probes seq recognition think>
       [--port 8089] [--model ../models/medgemma-2-E4B-it-Q4_K_M.gguf] [--tag medgemma2-e4b-q4km]
       [--write] [--v1-only] [--think-per-stratum 12]
```

- `--fmt` is required and must be a candidate format: `v1`, `v1r`, `v3mn` and unknown names are refused (L373-374).
- There is **no `--model-sha256` flag** in this script. The hash is looked up by file name in
  `llm.KNOWN_MODELS` (L378, L409-410, L413). `--model-sha256` exists only in `experiments/r1_dev.py` (L66),
  `experiments/r2_sweep.py` (L102) and `experiments/r6_controlled.py` (L249), where its default is the main model's
  hash (see hazard H7 in section 10).
- `--write` (with `--stage plan`) stores `benchmark/confirm_plan_<split>.json` (L392-395). **Never run this for
  the held-out split again: it would overwrite the frozen plan file.**

### 1.2 Constants that define the run [code, L77-110]

| Name                                                                 | Value                                                                                                                                                             |
| -------------------------------------------------------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `SAMPLE_SEED`                                                        | `"clinrevise-confirm-v1"`                                                                                                                                         |
| `KINDS10`                                                            | `plans.KINDS` without `chain` and `reversal`                                                                                                                      |
| `CONTROL_FMT`, `GENERIC_FMT`                                         | `"v3mn"`, `"v1r"`                                                                                                                                                 |
| `WORDING_ARMS`                                                       | `("v1b", "v1c", "v1s", "neutral")`                                                                                                                                |
| `REASONING_FIELD_MAX_TOKENS`                                         | 280 (v1r); v1 uses 160 (default of `plans.calls_fresh`), v3m and v3mn 220                                                                                         |
| `MAIN_MODEL`, `MAIN_TAG`                                             | `"medgemma-2-E4B-it-Q4_K_M.gguf"`, `KNOWN_MODELS[MAIN_MODEL][1]` = `"medgemma2-e4b-q4km"`                                                                         |
| `SERVER_BUILD`, `N_CTX`                                              | `"b12774-171527522"`, 4096                                                                                                                                        |
| `CHARS_PER_TOKEN`                                                    | 2.6, calibrated on the MedGemma tokenizer (comment L96-99)                                                                                                        |
| `CONFIRMATORY`, `STAGES`                                             | `("items","sweep","controlled")`, then `"probes","seq","recognition","think"`                                                                                     |
| `CODE_FILES`                                                         | every `src/clinrevise/*.py` (17 files) + `experiments/{confirm,r2_sweep,r5_recognition,r6_controlled}.py` + `analysis/{confirm,r6_controlled}.py` = 23 files      |
| `INPUT_FILES`                                                        | `benchmark/topics.jsonl`, `benchmark/scenarios_dev.jsonl`, `scripts/serve.sh`                                                                                     |

### 1.3 Stages, the function that builds each and the function that runs it [code]

| Stage         | Requests built by                                                                                                                                                                                                  | Run by (in `main`)                                                                     | Output file                                       | n (held-out plan) |
| ------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ | -------------------------------------------------------------------------------------- | ------------------------------------------------- | ----------------- |
| `items`       | `gen_calls(items, fmt)` L153-156                                                                                                                                                                                   | `runner.run_calls(server, …, path("items"), plan_hash=…)` L429                         | `runs/confirm_<split>_items_<tag>.jsonl`          | 3,792             |
| `sweep`       | `r2.build([t for t in topics if t.split == split], ["clinical_full"], True, "stratum")` (`experiments/r2_sweep.py` L61-95)                                                                                         | `runner.run_probes` L431                                                               | `runs/confirm_<split>_sweep_<tag>.jsonl`          | 9,834             |
| `controlled`  | `controlled_probes(v1_only)` L230-242 → `r6.build(["full"], "d2")` for a control model; `r6.build(["full","interval"], "d2")` + four `r6.build_wording(w, "d2")` for the main model                                 | `runner.run_probes` L433                                                               | `runs/confirm_controlled_<tag>.jsonl` (no split)  | 18,825 (4,275)    |
| `probes`      | `all_probes(items, fmt, v1_only)` L179-180 → `probe_set(items, "v1")` (+ `probe_set(items, fmt)` + `probe_set(items, "v3mn")` for the main model), L159-176                                                        | `runner.run_probes` L435                                                               | `runs/confirm_<split>_probes_<tag>.jsonl`         | 5,688 (1,896)     |
| `seq`         | `seq_calls(items, fmt, own)` L183-188, needs the complete items file (L437-440)                                                                                                                                    | `runner.run_calls` L448                                                                | `runs/confirm_<split>_seq_<tag>.jsonl`            | ≤ 1,264           |
| `recognition` | `recognition_jobs(items)` L191-202                                                                                                                                                                                 | `server.chat(msgs, max_tokens=80, extra={"grammar": r5.GRAMMAR})` directly, L449-471   | `runs/confirm_<split>_recognition_<tag>.jsonl`    | 158               |
| `think`       | `think_calls(items, per_stratum)` L212-227                                                                                                                                                                         | `runner.run_calls(…, every=5)` L473                                                    | `runs/confirm_<split>_think_<tag>.jsonl`          | 240               |
| `plan`        | `plan(topics, split, fmt, think_per_stratum)` L274-330                                                                                                                                                             | printed; stored with `--write`                                                         | `benchmark/confirm_plan_<split>.json`             |                   |

Numbers in brackets are what a control model receives (`--v1-only`). Other files of a run: the run-info log
`runs/confirm_<split>_runinfo_<tag>.jsonl` (`log_start`, L349-356: stage, plan hash, git head, start time, hash of
the model file, and `server_settings(server)` L333-346, which records the server's default sampler, the SHA-256 of
`/props.chat_template`, `model_path`, `build_info`, `total_slots`), and the response cache
`runs/cache/<tag>_confirm_<split>.jsonl` (L412).

The stages always run in the order of `STAGES`, whatever order the command line gives (L425).

### 1.4 How a free-generation request is built [code]

`gen_calls` (L153-156) is four calls of `plans.calls_fresh` (`src/clinrevise/plans.py` L56-80):

```python
def gen_calls(items, fmt: str) -> list[Call]:
    return (plans.calls_fresh(items, (0, 1)) + plans.calls_fresh(items, (0, 1), fmt=fmt, max_tokens=220)
            + plans.calls_fresh(items, (1,), fmt=CONTROL_FMT, max_tokens=220)
            + plans.calls_fresh(items, (1,), fmt=GENERIC_FMT, max_tokens=REASONING_FIELD_MAX_TOKENS))
```

So the frozen items stage is: v1 at versions 0 and 1 (160 tokens), v3m at 0 and 1 (220), v3mn at 1 (220), v1r at 1
(280): 6 × 632 = 3,792. The extension's sets are subsets of exactly these calls:

- revised version, four formats (2,528): `[c for c in gen_calls(items, "v3m") if c.meta["v"] == 1]`
- earlier version, v1 and v3m (1,264): `[c for c in gen_calls(items, "v3m") if c.meta["v"] == 0]`

`plans.calls_fresh(items, versions=(0, 1), *, level="L1", named=True, mode="struct", max_tokens=160, fmt="v1")`:

- messages: `conditions.fresh(t, sc, p, v, level=level, named=named, order=order)` (`conditions.py` L65-72), which
  is always `[{"role": "system", "content": render.SYSTEM_PROMPT}, {"role": "user", "content": recompute_block(…)}]`;
  for any format but v1 the user turn is rewritten by `formats.with_format(msgs, FORMATS[fmt])` (`formats.py`
  L340-352), which replaces `render.FORMAT_BLOCK` by the format's own block.
- the user turn (`conditions.recompute_block`, L44-52) is `render.rule_text(order, level)` + blank line +
  `render.dossier(topic, sc.versions[v], level, named)` + blank line + `render.patient_line(p)` + newline +
  `render.decision_question(p, v)`; the order of the rule's three lines is `conditions.rule_order_for(sc)` (L37-41,
  a hash of the scenario id, one of six orders).
- call id: `f"{sc.scenario_id}|{p.pid}|fresh|v{v}|{level}|{rep}|{mode}{suffix}"`, with `rep` = `named`, `mode` =
  `struct`, and `suffix` empty for v1, `|v3m`, `|v3mn`, `|v1r` otherwise. Example shape: `T10-criteria_rob|P1|fresh|v1|L1|named|struct|v3m`.
- `truth = render.reference_response(sc, p, v)`; `meta = plans.item_meta(sc, p, v, condition="fresh", level=level, representation=rep)`
  (`plans.py` L37-53); `meta["split"]` is `"heldout"`, which is what makes the call reserved (section 2).
- the request itself is `runner._chat_kwargs(c)` (`runner.py` L181-195): for `mode == "struct"`
  `{"enable_thinking": False, "max_tokens": c.max_tokens, "extra": {"grammar": FORMATS[c.fmt].grammar}}`.

### 1.5 How a probe is built [code, L159-176]

```python
def probe_set(items, fmt: str, versions=(1,)) -> list[Probe]:
    f = FORMATS[fmt]
    ...
            for p in sc.patients:
                ref = render.reference_response(sc, p, v)
                msgs = conditions.fresh(t, sc, p, v, order=order)
                msgs = msgs if fmt == "v1" else with_format(msgs, f)
                base = plans.item_meta(sc, p, v, condition="fresh", level="L1", representation="named")
                base.pop("tables")
                base.update(truth=ref, fmt=fmt, stratum_label=plans.stratum_of(sc, p, v))
                for point in f.points:
                    pid = f"{sc.scenario_id}|{p.pid}|fresh|v{v}|L1|named|" + ("" if fmt == "v1" else f"{fmt}|") + f"probe:{point}"
                    out.append(Probe(pid, msgs, f.prefix(ref, point), CANDIDATES[point], {**base, "field": point}))
```

For v1 the three points are `lower_meets_required`, `upper_below_required`, `decision` (`formats.py` L306), so the
default-format probes of the 632 items are `probe_set(items, "v1")`: 632 × 3 = 1,896. The prefill is the reference
answer up to the value (`ResponseFormat.prefix`, `formats.py` L104-111, pieces of `_V1` L114-123): it ends with
`"lower_meets_required":` (no space after the colon) for a boolean and with `"decision": "` (after the opening
quote) for the decision. The candidates are `formats.CANDIDATES[point]` (L317-323); see section 3.5.

### 1.6 `--model`, `--tag`, and every check that refuses a model or a tag [code]

In the order in which `main` reaches them:

1. L377-379. **Any file name that is not a key of `llm.KNOWN_MODELS`, or a tag that is not the one registered for
   that file name, is refused before anything else, for every split and every stage including `plan`:**
   ```python
   name = Path(args.model).name
   if name not in KNOWN_MODELS or KNOWN_MODELS[name][1] != args.tag:
       raise SystemExit(f"{name} with tag {args.tag!r} is not a registered model (llm.KNOWN_MODELS)")
   ```
   `KNOWN_MODELS` (`llm.py` L31-35) holds exactly three entries (the main file and the two control files).
2. L381-386 (held-out, any stage but `plan`): the main tag with `--v1-only` is refused; any other tag is refused
   unless `--v1-only` is given and the stages are a subset of `{probes, controlled}`.
3. L399-400: a prompt whose estimated length exceeds its room stops everything (`pl["too_long"]`).
4. L401-403: `controlled` on the development split is refused.
5. L405-410 (held-out): `lock.require_frozen("the held-out stages", plan_hash)`; then the file is hashed
   (`sha256_file(args.model)`) and must equal `KNOWN_MODELS[name][0]`.
6. L413: `LlamaServer.connect(url, args.model, args.tag, cache, sha256=KNOWN_MODELS[name][0])` (`llm.py` L161-181)
   raises if the base name of the server's `/props.model_path` is not the base name of `--model`, or if hash or tag
   contradict `KNOWN_MODELS`.
7. L414-416: the server must report `build_info == "b12774-171527522"` and `n_ctx == 4096`.
8. L419-421 (held-out): the resolved `/props.model_path` must be the resolved `--model` path.
9. Inside the run loops: `runner.run_calls` L235-236 and `runner.run_probes` L288-289 call
   `lock.require_frozen(…, plan_hash)` whenever one call is reserved; `_refuse_stale` (L198-204) raises if a row
   already in the output file under the same id was produced by another request (its `key` differs).

**Consequence for the extension.** `confirm.py` cannot be used as a command for a new model: check 1 refuses it,
and `KNOWN_MODELS` is in a frozen file. Its *functions* can be imported and called (`sample_items`,
`check_against_frozen_benchmark`, `gen_calls`, `probe_set`, `controlled_probes`, `digest`, `call_body`,
`probe_body`, `server_settings`, `plan`); none of them looks at the model. Loading it as a module has no side
effect beyond `sys.path.insert` and loading `r2_sweep`, `r5_recognition` and `r6_controlled` (L66-75); it is how
the frozen analysis itself loads `r6_controlled.py` (`analysis/confirm.py` L704-708).

### 1.7 What differs for a control model (probes only) [code]

- Command: `--v1-only --stage probes controlled` with the control file's `--model` and `--tag` (queue lines 23 and
  28 of `runs/queue_heldout.txt`).
- `all_probes(items, fmt, True)` = `probe_set(items, "v1")` only; `controlled_probes(True)` =
  `r6.build(["full"], "d2")` only.
- Same output file names with the other tag, own cache file `runs/cache/<tag>_confirm_heldout.jsonl`, own run-info
  file. The plan hash handed to the run loops is the same frozen plan hash (the plan does not depend on which model
  is run; the other models are named inside it as `other_models`, and what they receive as `other_model_calls =
  {"probes": 1896, "controlled": 4275}`).
- Before it: the two development runs and the gate of section 4.
- Analysis: `analysis/confirm.py --control-model --tag <tag>` (section 6).

<!-- END OF MAP: sections are appended above this line -->
