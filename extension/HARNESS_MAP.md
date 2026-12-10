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

| Name                         | Value                                                                                                                                                        |
| ---------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| `SAMPLE_SEED`                | `"clinrevise-confirm-v1"`                                                                                                                                    |
| `KINDS10`                    | `plans.KINDS` without `chain` and `reversal`                                                                                                                 |
| `CONTROL_FMT`, `GENERIC_FMT` | `"v3mn"`, `"v1r"`                                                                                                                                            |
| `WORDING_ARMS`               | `("v1b", "v1c", "v1s", "neutral")`                                                                                                                           |
| `REASONING_FIELD_MAX_TOKENS` | 280 (v1r); v1 uses 160 (default of `plans.calls_fresh`), v3m and v3mn 220                                                                                    |
| `MAIN_MODEL`, `MAIN_TAG`     | `"medgemma-2-E4B-it-Q4_K_M.gguf"`, `KNOWN_MODELS[MAIN_MODEL][1]` = `"medgemma2-e4b-q4km"`                                                                    |
| `SERVER_BUILD`, `N_CTX`      | `"b12774-171527522"`, 4096                                                                                                                                   |
| `CHARS_PER_TOKEN`            | 2.6, calibrated on the MedGemma tokenizer (comment L96-99)                                                                                                   |
| `CONFIRMATORY`, `STAGES`     | `("items","sweep","controlled")`, then `"probes","seq","recognition","think"`                                                                                |
| `CODE_FILES`                 | every `src/clinrevise/*.py` (17 files) + `experiments/{confirm,r2_sweep,r5_recognition,r6_controlled}.py` + `analysis/{confirm,r6_controlled}.py` = 23 files |
| `INPUT_FILES`                | `benchmark/topics.jsonl`, `benchmark/scenarios_dev.jsonl`, `scripts/serve.sh`                                                                                |

### 1.3 Stages, the function that builds each and the function that runs it [code]

| Stage         | Requests built by                                                                                                                                                                   | Run by (in `main`)                                                                   | Output file                                      | n (held-out plan) |
| ------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------ | ------------------------------------------------ | ----------------- |
| `items`       | `gen_calls(items, fmt)` L153-156                                                                                                                                                    | `runner.run_calls(server, …, path("items"), plan_hash=…)` L429                       | `runs/confirm_<split>_items_<tag>.jsonl`         | 3,792             |
| `sweep`       | `r2.build([t for t in topics if t.split == split], ["clinical_full"], True, "stratum")` (`experiments/r2_sweep.py` L61-95)                                                          | `runner.run_probes` L431                                                             | `runs/confirm_<split>_sweep_<tag>.jsonl`         | 9,834             |
| `controlled`  | `controlled_probes(v1_only)` L230-242 → `r6.build(["full"], "d2")` for a control model; `r6.build(["full","interval"], "d2")` + four `r6.build_wording(w, "d2")` for the main model | `runner.run_probes` L433                                                             | `runs/confirm_controlled_<tag>.jsonl` (no split) | 18,825 (4,275)    |
| `probes`      | `all_probes(items, fmt, v1_only)` L179-180 → `probe_set(items, "v1")` (+ `probe_set(items, fmt)` + `probe_set(items, "v3mn")` for the main model), L159-176                         | `runner.run_probes` L435                                                             | `runs/confirm_<split>_probes_<tag>.jsonl`        | 5,688 (1,896)     |
| `seq`         | `seq_calls(items, fmt, own)` L183-188, needs the complete items file (L437-440)                                                                                                     | `runner.run_calls` L448                                                              | `runs/confirm_<split>_seq_<tag>.jsonl`           | ≤ 1,264           |
| `recognition` | `recognition_jobs(items)` L191-202                                                                                                                                                  | `server.chat(msgs, max_tokens=80, extra={"grammar": r5.GRAMMAR})` directly, L449-471 | `runs/confirm_<split>_recognition_<tag>.jsonl`   | 158               |
| `think`       | `think_calls(items, per_stratum)` L212-227                                                                                                                                          | `runner.run_calls(…, every=5)` L473                                                  | `runs/confirm_<split>_think_<tag>.jsonl`         | 240               |
| `plan`        | `plan(topics, split, fmt, think_per_stratum)` L274-330                                                                                                                              | printed; stored with `--write`                                                       | `benchmark/confirm_plan_<split>.json`            |                   |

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
and `KNOWN_MODELS` is in a frozen file. Its _functions_ can be imported and called (`sample_items`,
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

---

_Sections 2 to 10 were written on 2026-12-11 by a second run of the same task (the first was cut off by a restart).
Same rules: files were read and searched, nothing was run against a model, no test was run. The frozen files were
hashed again and match the plan (`serve.sh` 70b2aeae…, `lock.py` 856f0298…, `llm.py` f542084e…, `runner.py`
0d3507be…, `experiments/confirm.py` 6ba22a8f…, `analysis/confirm.py` 8268b191…)._

## 2. The lock and the plan

### 2.1 Where things are [code]

- `src/clinrevise/lock.py` (91 lines, frozen): the whole lock. No other module decides what is reserved.
- `src/clinrevise/plans.py` (167 lines, frozen): **builds call lists only** (`all_scenarios` L23, `item_meta` L37,
  `calls_fresh` L56, `calls_sequential` L83, `stratum_of` L127, `stratified_sample` L140). It computes no hash.
- The plan and its hash are computed by `experiments/confirm.py::plan(topics, split, fmt, think_per_stratum)`
  L274-330 and stored (by `--stage plan --write`) in `benchmark/confirm_plan_heldout.json`.
- `docs/PROTOCOL.md` L3 carries the status line: ``Status: **FROZEN** on 2026-12-09; plan sha256 `473ab47de7cb92ea5da2283516af0fe3d2ee7db0a0eb8095465b06da86c4e803`.``
- `results/confirm_heldout_summary_medgemma2-e4b-q4km.json` exists and holds `"complete": true` **[run]**.

### 2.2 The functions of `lock.py` [code]

| Function                            | Lines | What it does                                                                                                                                               |
| ----------------------------------- | ----- | ---------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `_status() -> str`                  | 32-47 | first paragraph of `docs/PROTOCOL.md` that starts with `Status:`, white space collapsed                                                                    |
| `frozen_plan_hash() -> str \| None` | 50-54 | the 64 hex digits after ``plan sha256 ` `` in that paragraph, if it starts with `Status: **FROZEN**`                                                       |
| `is_frozen() -> bool`               | 57-59 | `frozen_plan_hash() is not None`                                                                                                                           |
| `reserved(meta: dict) -> bool`      | 62-64 | `meta.get("split") == "heldout" or meta.get("design") == "d2"`                                                                                             |
| `require_frozen(what, plan_hash)`   | 67-77 | `SystemExit` unless frozen, `plan_hash` is not `None`, and `plan_hash == frozen_plan_hash()`                                                               |
| `require_reported(what)`            | 80-91 | `SystemExit` unless frozen and the summary file above says `complete is True`. Used by `scripts/replicate_full_precision.py` L124 and `demo/build.py` L209 |

`PROTOCOL`, `SUMMARY` and the mark are module constants (L25-29) with fixed paths: **the frozen lock cannot read
`docs/EXTENSION_PROTOCOL.md`**; the extension needs its own reader of the same shape (section 10).

Who calls it: `runner.run_calls` L235-236 and `runner.run_probes` L288-289 (for every list with one reserved call);
`confirm.py` L407; `analysis/confirm.py` L102 (compares the stored plan's hash with the protocol's; section 6).

**Consequence for the extension [code].** Every request of the extension on the 632 items, the sweep and the second
controlled set is reserved (`split == "heldout"` or `design == "d2"` is in each call's `meta`). The frozen run loops
therefore refuse them unless they are handed **the frozen study's plan hash** (`473ab47d…`), not the extension's.
The lock's contract (its docstring, L4-6) is that the caller hands in a hash it has _just computed_. So
`extension/run.py` should call `cf.plan(eligible_topics(), "heldout", "v3m")["sha256"]` and pass that as
`plan_hash=`: it then holds only while all 23 code files, the 3 input files, the benchmark file and every frozen
request are byte-identical. Passing `lock.frozen_plan_hash()` straight back would satisfy the check and prove nothing.
The extension's own hash is a second, separate condition checked before the loops are reached.

### 2.3 What the plan hash covers [code, `confirm.py` L306-319]

`sha256 = hashlib.sha256(json.dumps(body, sort_keys=True).encode()).hexdigest()`, where `body` holds:

| Key                                                                  | Content                                                                                                                                            |
| -------------------------------------------------------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------- |
| `split`, `format`, `control_format`, `generic_format`, `sample_seed` | `"heldout"`, `"v3m"`, `"v3mn"`, `"v1r"`, `"clinrevise-confirm-v1"`                                                                                 |
| `scenarios`                                                          | the sorted ids of the 158 sampled scenarios (file L59-218)                                                                                         |
| `stages`                                                             | for each stage, `n` and one digest of all its requests (below)                                                                                     |
| `benchmark_sha256`                                                   | SHA-256 of `benchmark/scenarios_heldout.jsonl` (8adc2471…), returned by `check_against_frozen_benchmark` L135-150                                  |
| `code_sha256`                                                        | 23 files: all 17 of `src/clinrevise/*.py`, `experiments/{confirm,r2_sweep,r5_recognition,r6_controlled}.py`, `analysis/{confirm,r6_controlled}.py` |
| `inputs_sha256`                                                      | `benchmark/topics.jsonl`, `benchmark/scenarios_dev.jsonl`, `scripts/serve.sh`                                                                      |
| `model`                                                              | main file name, its SHA-256, tag, `server_build` `b12774-171527522`, `n_ctx` 4096 (constants, not what is being served)                            |
| `other_models`, `other_model_calls`                                  | the two control files from `KNOWN_MODELS`; `{"probes": 1896, "controlled": 4275}`                                                                  |
| `think`                                                              | `[12, 2400, 400, 500, 280, 20261210, SAMPLER]`                                                                                                     |

Not covered: `scripts/queue_runner.sh`, `scripts/control_gate.py`, `experiments/r1_dev.py`, the source table
`sources/impact_hta/study_level_data.csv` (which `eligible_topics()` actually reads, `sources.py` L59; it is pinned
indirectly, by the scenario check and the request digests), the model actually served, and anything in `extension/`.

Stage digests in the stored plan **[run, `benchmark/confirm_plan_heldout.json` L220-249]**:

| Stage        | n     | digest (first 12) | Stage         | n      | digest (first 12) |
| ------------ | ----- | ----------------- | ------------- | ------ | ----------------- |
| `items`      | 3,792 | `bd2e779819f8`    | `controlled`  | 18,825 | `f724c0ff75f3`    |
| `probes`     | 5,688 | `d0ab51760e32`    | `sweep`       | 9,834  | `97df792c3b89`    |
| `seq` (ref.) | 1,264 | `2a251fae08d2`    | `recognition` | 158    | `428cf1da0bba`    |
| `think`      | 240   | `75e58c5f4bb4`    |               |        |                   |

**The plan stores no digest of the subsets the extension runs** (1,896, 4,275, 2,528, 1,264): only the counts of the
first two. The extension has to compute its own digests of those subsets (section 10).

### 2.4 A request digest, and whether it depends on the model [code, L245-258]

```python
def digest(pairs) -> str:      # one hash over (id, complete request) pairs, in the order of the ids
    h = hashlib.sha256()
    for key, body in sorted(pairs, key=lambda x: x[0]):
        h.update(json.dumps([key, body], sort_keys=True, ensure_ascii=False).encode("utf-8"))
    return h.hexdigest()
def call_body(c: Call) -> dict:   return {"messages": c.messages, "request": _chat_kwargs(c)}
def probe_body(p: Probe) -> dict: return {"messages": p.messages, "prefill": p.prefill, "candidates": p.candidates, "n_probs": N_PROBS}
```

- **It does not depend on the model**: no file name, hash, tag, template or token id enters. The same digest holds
  for every model, which is what lets the extension say "the same requests".
- It is over _messages_ (role and content), not over the rendered prompt. Two models given the same messages get
  different prompt strings from their templates; the digest does not see that.
- `probe_body` contains `candidates`. If the extension renames candidate tokens for a tokenizer (hazard H1), the
  digest of that model's probes changes although messages and prefill do not. Keep two digests: one of
  `(messages, prefill, n_probs)`, equal across models, and one of the candidate map of each model.
- Not to be confused with the **`key` stored in every result row**: that is the cache key
  `LlamaServer.request_key` (`llm.py` L183-187), which does contain the model file's hash and the server build
  (section 3.7), and which `_refuse_stale` (`runner.py` L198-204) compares on resume.

### 2.5 How each stage decides what is in the sample [code]

Nothing is read from the plan file at run time: every stage **rebuilds** its list from the source table and the
code, and the plan hash is the proof that the rebuilt list is the registered one. To obtain exactly the same sets:

```python
import importlib.util, sys; sys.path.insert(0, str(ROOT / "src"))
cf = <load experiments/confirm.py by path, the way its own _load (L66-70) loads r2_sweep.py>   # also gives cf.r2, cf.r6
from clinrevise.topics import eligible_topics
topics = eligible_topics()                                  # 195 topics; 159 held-out in 101 clusters; 36 dev in 30
items  = cf.sample_items(topics, "heldout")                 # 158 (topic, scenario) pairs -> 632 patients
cf.check_against_frozen_benchmark(items, "heldout")         # raises if a rebuilt scenario differs from the file
probes_1896 = cf.probe_set(items, "v1")                     # ids "<scenario>|<pid>|fresh|v1|L1|named|probe:<field>"
ctl_4275    = cf.controlled_probes(True)                    # = cf.r6.build(["full"], "d2")
sweep_9834  = cf.r2.build([t for t in topics if t.split == "heldout"], ["clinical_full"], True, "stratum")
gen         = cf.gen_calls(items, "v3m")                    # 3,792; filter on c.meta["v"] (section 1.4)
```

- **Items** (`sample_items` L117-132): scenarios of the ten single-update kinds (`KINDS10`) are built for every
  held-out topic by `plans.all_scenarios(topics, split=split, kinds=KINDS10)`; topics are ordered by
  `sha256(f"clinrevise-confirm-v1|{topic_id}")`; each takes, among the kinds it has, the one given least often so
  far (ties by the order of `KINDS10`). One scenario a topic, all its patients (4 each). 159 topics, one (T175)
  has no single-update scenario: 158 scenarios, 632 patients, 202 affected and 430 unaffected at the revised version.
- **`all_scenarios` needs the whole topic list** (`plans.py` L32): the unrelated study of a control scenario comes
  from "the next topic of another cluster in the same split" in the list as given. Always pass the full
  `eligible_topics()` list and let `split=` filter, as `sample_items` does; a pre-filtered or reordered list
  changes `irrelevant_other` scenarios.
- **Sweep thresholds** (`r2_sweep.py` L43-58, `t_grid`): for every held-out topic with a base version
  (`scenarios.base_version`), every baseline-risk row, thresholds `low + f·(high − low)` for
  `F_GRID = (-0.6, -0.3, -0.12, 0.12, 0.3, 0.5, 0.7, 0.88, 1.12, 1.3, 1.6)` plus `point ± max(0.3, 0.06·width)`,
  rounded to one decimal, kept if in `[0.5, p0 − 0.5]` and at least 0.3 from either limit. Rule order: index
  `(sha256("sweep|<topic_id>")[:8] + stratum index) % 6` (`order_mode="stratum"`). Three probes a threshold (a, b,
  decision). Ids: `sweep|T<id>|s<row>|T<t>|clinical_full|ord<k>|<a|b|decision>`.
- **Second controlled set** (`r6_controlled.py` L71-82, `DESIGNS["d2"]`): baseline risk 40; 19 intervals (series
  `point` 5, `upper` 5, `gate` 9); 25 requirements (`x + 0.7` for x in 0..19, then 22.7 to 38.7); 3 rule orders;
  3 steps: 19 × 25 × 3 × 3 = 4,275. Ids: `ctl-d2|full|L<l>|P<p>|U<u>|T<t>|o<k>|<a|b|decision>`.
- The gate's development sets are not reserved (`split == "dev"`, `design == "d1"`): section 4.

### 2.6 What the extension's own plan must add [inference]

The frozen plan fixes prompts and code. It does not fix: which model files (name, SHA-256, tag), the server flags
used for them, the chat template each file declares (the frozen run only _records_ `chat_template_sha256` in the
run-info file, `confirm.py` L345), the handling of a missing system role, the candidate-token map of each model,
the subsets and their digests, and the extension's own code. These are what `extension/plan.py` has to hash, next
to the frozen plan hash itself (so that one number names both).

---

## 3. The client: `src/clinrevise/llm.py` (273 lines) and the run loops in `src/clinrevise/runner.py` (311 lines), both frozen

### 3.1 Endpoints [code]

| Endpoint                    | Used by                                            | For                                                                              |
| --------------------------- | -------------------------------------------------- | -------------------------------------------------------------------------------- |
| `GET /props`                | `LlamaServer.connect` L165; `cf.server_settings`   | `model_path`, `build_info`, `default_generation_settings.n_ctx`, `chat_template` |
| `POST /apply-template`      | `render(messages, enable_thinking=False)` L205-208 | the prompt string of a conversation, generation prompt included; **probes only** |
| `POST /completion`          | `first_token(messages, n_probs, prefill)` L226-241 | raw completion of `rendered prompt + prefill`, one token: **every probe**        |
| `POST /v1/chat/completions` | `chat(messages, …)` L262-273                       | **every free-generation answer**                                                 |
| `POST /tokenize`            | `tokenize(text)` L210-211                          | defined, called by nothing in `src/`, `experiments/` or `analysis/`              |

Signatures:

```python
LlamaServer.connect(base_url, model_path, tag, cache=None, sha256=None) -> LlamaServer      # staticmethod, L161-181
LlamaServer.first_token(messages, n_probs=40, prefill="") -> {"token","probs","prompt_tokens","timings","wall_s","cached","key"}
LlamaServer.chat(messages, *, enable_thinking=False, max_tokens=256, temperature=0.0, seed=0, top_p=1.0, top_k=0, extra=None)
        -> {"content","reasoning","finish_reason","usage","timings","wall_s","cached","key"}
LlamaServer.first_token_key(messages, n_probs=40, prefill="") / chat_key(messages, **same) -> str   # the key without the call
```

### 3.2 System prompt and chat template [code; behaviour of other templates is inference]

- **The server applies the template**, from the GGUF, in both paths. The client never writes a template marker.
  Generation sends `messages` to `/v1/chat/completions`; a probe asks `/apply-template` for the string and sends
  `string + prefill` to `/completion`.
- Every frozen builder emits `[{"role": "system", …}, {"role": "user", …}]` (`conditions.fresh` L69-72,
  `r6.messages` L109, `frames.py` L66, L81, L125; `r6.bare_messages` L200 is the one user-only exception and is
  not in the extension's sets). `render.SYSTEM_PROMPT` is `render.py` L40-44. **A system role is always sent.**
- For MedGemma the template has a system turn **[run, `verification/rendered_reference.json`]**: the rendering is
  `<|turn>system\n…<turn|>\n<|turn>user\n…<turn|>\n<|turn>model\n` + prefill, with no beginning-of-sequence text
  (the file's note: "the server adds one when it tokenises").
- Gemma 2 (Meditron3) and Mistral 7B (BioMistral) templates have no system role **[inference]**. What this server
  build does then (merge the system text into the first user turn, or answer with an error, which
  `r.raise_for_status()` L196 turns into an exception that stops the stage) is **not known from the code here** and
  must be read from `/apply-template` for one development prompt of each model before the freeze.
- If a GGUF declares no template at all, the server falls back to a built-in one **[inference]**; the frozen code
  would not notice (it only records `chat_template_sha256` in the run-info file). `BioMistral-7B` ships a file
  named `ggml-model-Q4_K_M.gguf`, an old conversion: check `/props.chat_template` first.
- Reasoning is switched off **by the client in every request**: `"chat_template_kwargs": {"enable_thinking": False}`
  in `/apply-template` (L207) and in the chat body (L249). A template without such a switch ignores it
  **[inference]** (HuatuoGPT-o1 writes its thinking as plain text by training, not through a template switch).

### 3.3 Free generation: the request [code, `llm.py` L245-253, `runner.py` L181-195]

```python
body = {"messages": messages, "max_tokens": max_tokens, "temperature": 0.0, "seed": 0, "top_p": 1.0, "top_k": 0,
        "cache_prompt": True, "chat_template_kwargs": {"enable_thinking": False}, "grammar": FORMATS[c.fmt].grammar}
```

- **Grammar, not JSON schema**: a GBNF string in the field `grammar` (via `extra`). `render.RESPONSE_GRAMMAR`
  (`render.py` L99-103) for v1; `formats.py` L237-242 (v3, v3m), L262-267 (v3mn), L298-302 (v1r). Each fixes one
  line, the field order, `", "` and `": "` separators, numbers `-?d{1,3}(.d{1,2})?`, and for v1r a reasoning text of
  1 to 400 characters without `"`, `\` or newline. `render.RESPONSE_SCHEMA` exists and is not sent.
- Greedy: temperature 0, `top_k` 0, `top_p` 1, seed 0. `min_p` is not set for greedy calls (irrelevant at
  temperature 0 **[inference]**).
- `max_tokens`: 160 (v1), 220 (v3m, v3mn), 280 (v1r). **Calibrated on the Gemma tokenizer** (`render.py` L96-98:
  a v1 answer is about 53 tokens there). A tokenizer that splits digits and punctuation finer needs more; an answer
  cut by the limit is an invalid object and counts as wrong (3.8).

### 3.4 A probe: the request [code, `llm.py` L214-241]

```python
prompt = self.render(messages, enable_thinking=False) + prefill
body = {"prompt": prompt, "n_predict": 1, "temperature": 0.0, "top_k": 0, "top_p": 1.0, "min_p": 0.0,
        "n_probs": n_probs, "post_sampling_probs": False, "cache_prompt": True, "seed": 0,
        "samplers": ["temperature"], "return_tokens": True}
out = self._post("/completion", body)
for alt in out["completion_probabilities"][0]["top_logprobs"]:
    probs[alt["token"]] = probs.get(alt["token"], 0.0) + math.exp(alt["logprob"])
```

`n_probs` is `runner.N_PROBS = 30` (L44). The read-out is the server's top 30 next tokens **as text**, with
probabilities before sampling. `run_probes` L297-303 then takes
`pm = {label: probs.get(token_text, 0.0) for label, token_text in probe.candidates.items()}` and stores
`p` (per label, 6 decimals), `p_candidates` (their sum), `top_token`, `prompt_tokens`, `key`.

### 3.5 How candidate tokens are named and matched (hazard H1) [code + run]

- **By exact text of one token**, compared with `==` to the `token` strings the server returns. No token id
  appears anywhere in the repository's Python. A candidate that is not among the top 30, or whose text is not
  exactly one token's text, silently gets probability 0.
- The names are fixed in frozen code and **are those of the MedGemma tokenizer**:

  | Where                                                   | Booleans                               | Decision                                                                                                                            |
  | ------------------------------------------------------- | -------------------------------------- | ----------------------------------------------------------------------------------------------------------------------------------- |
  | `formats.CANDIDATES` L317-323 (probes of the 632 items) | `{"true": " true", "false": " false"}` | `{"intervention": "intervention", "comparator": "comparator", "insufficient": "ins"}`                                               |
  | `r2_sweep.BOOL` L45, `r6_controlled.BOOL` L84           | the same                               | `{d.value: FRAMES[…].first_token[d]}`: keys `FAVOUR_INTERVENTION`, … (`frames._CLIN_TOK` L129: `intervention`, `comparator`, `ins`) |
  | `r1_dev.BOOL`, `r1_dev.DEC` L32-33 (the gate)           | the same                               | as `formats.CANDIDATES`                                                                                                             |

- Two tokenizer facts are built in: (a) the prefill ends right after the colon (`"lower_meets_required":`), so the
  boolean is the token **with a leading space**, `" true"`; (b) after `"decision": "` the labels `intervention` and
  `comparator` are **single tokens** and `insufficient` begins with the token **`ins`**. `render.response_prefix`
  says so (L234-236): "The prefix ends where the model's own tokenisation puts the boundary".
- Stored rows confirm the form **[run, `runs/r6_sanity_gemma4-e4b-udq4kxl.jsonl`]**: `"top_token": " true"`,
  `"top_token": "ins"`, `"top_token": "comparator"`, `p_candidates` 0.998 to 1.0.
- For another tokenizer **[inference]**: `" true"` and `" false"` are probably single tokens in all five (byte-pair
  and SentencePiece vocabularies both hold them), but the three decision words are probably split otherwise
  (`inter|vention`, `compar|ator`, `ins|ufficient` or others), and two labels may even share a first token. With
  the frozen names such a model puts no mass on `intervention`, a third of the gate's probes fall under 0.90 and
  the gate fails for a reason that is the harness's, not the model's.
- What can be changed without touching frozen code: `Probe.candidates` is a plain dict on an object the extension
  holds before it calls `run_probes`. The request and its cache key do not contain the candidates
  (`first_token_key` is over messages, prefill and `n_probs`), only `probe_body` (the digest) does. **Keep the
  labels (the dict's keys) exactly as they are**: the analysis reads `p["true"]`, `p["false"]`, and the decision
  labels by name (section 6).
- A rule for the names has to be registered (the protocol's open item, section 10 there). The one that follows the
  frozen logic: for each label, the first token of the label's text when the server tokenizes `prefill + text`
  (boolean: `" true"`; decision: the word), obtained from `/tokenize` with `"with_pieces": true`; refuse a model in
  which two labels of one probe share that token or in which the boundary of the prefill moves when the label is
  appended. `/tokenize` is not wrapped that way by the frozen client (L211 returns ids only), so the extension
  posts it itself.

### 3.6 Other tokenizer and template dependences of a probe [inference unless marked]

- The prefill is appended as raw text after the template's generation prompt. In a template whose generation prompt
  ends without a newline (Mistral: `[/INST]`), the model's own answer may start with a space token, so `[/INST]{"lower"`
  is a token sequence the model does not produce itself. Compare, on development prompts, the tokens of
  `rendered + prefill` with the tokens of `rendered` followed by the model's own generated answer.
- Beginning-of-sequence: `/completion` tokenizes the string and adds the token according to the file's metadata;
  the rendered string must not contain it a second time. True for MedGemma **[run]**; to be checked per model.
- A template that handles `enable_thinking: false` by writing an empty thinking block into the generation prompt
  (Qwen 3) puts the prefill after that block; this is the intended place.

### 3.7 The response cache [code, `llm.py` L76-144, L183-202]

- Location: one JSONL file per run family, chosen by the calling script: `runs/cache/<tag>_confirm_<split>.jsonl`
  (`confirm.py` L412) or `runs/cache/<tag>.jsonl` (`r1_dev.py` L85, `r2_sweep.py` L115, `r6_controlled.py` L275).
  One line `{"key": …, "result": <the server's whole JSON answer>}`; only positions are held in memory.
- Key: `sha256(json.dumps([identity.key, endpoint, body], sort_keys=True, ensure_ascii=False))` with
  `identity.key = f"{sha256 of the model file}|{server build}"` (L72-73).
  **The file hash and the build are in the key; the tag is not** (it is only in the cache file's name and in each
  row's `model` field). The whole body is in the key, so prompt, grammar, token limit and sampler are too.
- `/apply-template` answers are cached under the same key rule. **The server's flags are not in any key**: if the
  same file is served again with another template (`--chat-template-file`, or a system-role decision made by a
  flag), cached renderings and answers of the old template are returned without a word. Use a new cache file
  whenever a flag of the start script changes, or put the template's hash in the cache file's name (hazard H9).
- The hash in the identity is **whatever the caller passes** as `sha256=`; `connect` hashes the file only when
  nothing is passed and the file name is not registered (L177). `confirm.py` hashes the file itself (L408);
  `r1_dev.py`, `r2_sweep.py` and `r6_controlled.py` do not, and their default is the main model's hash (H7).
- `connect` (L165-181) accepts an unregistered file name with any tag: the three registered names are checked
  against `KNOWN_MODELS`, any other name passes with the hash given. It compares only the **base name** of
  `--model` with the base name of the server's `model_path`.

### 3.8 Context size, token limit and resumption [code]

- `run_calls` L245-248: after each answer, `if n_ctx and prompt_tokens + gen_tokens >= n_ctx: raise RuntimeError("context window reached …")`.
  No row is written; the stage stops. `n_ctx` is what the server reported at `connect`.
- `run_probes` has no such check (one token is generated); `prompt_tokens` is stored. The length check before a run
  is `cf.plan(...)["too_long"]`, an estimate at 2.6 characters a token calibrated on MedGemma (`confirm.py` L96-100):
  longest fresh prompt 1,554 estimated tokens against room 3,796, so another tokenizer has a wide margin.
- An answer cut at `max_tokens` (`finish_reason == "length"`) is stored as it is; `score_struct` (L93-143) fails
  to parse it and returns `{"valid": False, "correct": False, "resp": None}`. Nothing raises.
- Scoring happens at run time, inside `_execute` (L207-221): the stored row already holds `valid`, `decision_ok`,
  `a_ok`, `b_ok`, `read_ok`, `a_consistent`, `b_consistent`, `rule_consistent`, `read_source`, and for v3m
  `cond_lower_ok`, `cond_upper_ok`.
- Resumption: rows already in the output file are skipped by id (`load_results` L164-178 keeps the first row of an
  id); `_refuse_stale` raises if a stored row's `key` is not the key the request would have now (another model
  file, build, prompt or limit under the same id).
- Order of execution: sorted by message text (`Call.sort_key`, `Probe.sort_key`), so that the server's prompt cache
  is reused. Timeout of one request: 14,400 s (L151).

---

## 4. The development gate: `scripts/control_gate.py` and the two runs that feed it

None of the three files is in the frozen list or in the plan's hashes; none is to be edited.

### 4.1 The three queue lines of a control model [run, `runs/queue_heldout.txt` L20-23]

```
@server <path>/<file>.gguf
../.venv/bin/python experiments/r1_dev.py --stages P --n-topics 6 --kinds withdraw_hi add_new --model <path> --model-sha256 <sha> --tag <tag>
../.venv/bin/python experiments/r6_controlled.py --displays full --every 5 --name r6_sanity --model <path> --model-sha256 <sha> --tag <tag>
../.venv/bin/python scripts/control_gate.py --tag <tag> --then "../.venv/bin/python experiments/confirm.py --split heldout --fmt v3m --model <path> --tag <tag> --v1-only --stage probes controlled"
```

### 4.2 What the two runs do [code]

| Run                                                             | Probes built by                                                                                                                                                                                                        | n **[run]** | Output                           | Cache                    |
| --------------------------------------------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ----------- | -------------------------------- | ------------------------ |
| `r1_dev.py --stages P --n-topics 6 --kinds withdraw_hi add_new` | `fresh_probes(items, (0, 1), "L1", True)` L36-59, on the scenarios of the two kinds of the **first six development topics** (L78-81); three probes a patient and version; prefill `render.response_prefix(ref, field)` | 288         | `runs/r1_dev_probes_<tag>.jsonl` | `runs/cache/<tag>.jsonl` |
| `r6_controlled.py --displays full --every 5 --name r6_sanity`   | `build(["full"], "d1")[::5]` L264-265: every fifth probe of the **first** controlled set (baseline risk 30, 18 distinct intervals, 22 requirements, 3 orders, 3 steps = 3,564)                                         | 713         | `runs/r6_sanity_<tag>.jsonl`     | `runs/cache/<tag>.jsonl` |

Both run through `runner.run_probes` with no plan hash: development topics and design `d1` are not reserved
(`lock.reserved` is false for them), so neither needs any protocol to be frozen. 288 + 713 = 1,001, the number in
the extension protocol's section 3.

### 4.3 The gate [code, `scripts/control_gate.py`, 165 lines]

- Reads the two files and **calls no model**. `evaluate(tag, runs_dir) -> dict` (L107-129); `read_file(path)` L72-104.
- **Criterion** (L49-51, L114-123): PASS if both files exist, hold at least 100 probes together (`MIN_PROBES`),
  and at least 99% of them (`MIN_SHARE_PERCENT`) have `p_candidates >= 0.90` (`MIN_MASS`). One row per call id;
  a row without a number in `p_candidates` does not meet it. **It measures form only** (is the next-token mass on
  the named candidates?), not whether any answer is right.
- PASS: writes `results/control_gate_<tag>.json`, then replaces itself with `bash -c "<--then command>"` (L160-161).
  FAIL: writes the file, runs nothing, exits 0 (the queue moves on; the model is "not run"). REFUSED, exit 2: the
  tag is the main model's (L140-142), or a development file holds a reserved row (L113-115).
- `--runs-dir` and `--results-dir` (L136-137) exist "for tests" and let the extension keep its files elsewhere.
- Stored verdicts **[run]**: `results/control_gate_gemma4-e4b-udq4kxl.json` and `…_medgemma2-e4b-udq4kxl.json`,
  both PASS with 1,001 of 1,001; smallest `p_candidates` 0.9958.

### 4.4 What in the three is specific to the registered models [code]

1. **Candidate names** (H1): `r1_dev.DEC` L33 and `frames._CLIN_TOK` (through `r6.build` L210, L240) name the
   decision tokens of the MedGemma tokenizer; `BOOL` the booleans with a leading space. A third of the gate's
   probes are decision probes. Neither script has a flag for other names, so **for a model with another tokenizer
   the two commands cannot be used as they are**: the gate would fail on the names.
2. `--model`, `--model-sha256` and `--tag` default to the main model (`r1_dev.py` L31, L65-67; `r6_controlled.py`
   L248-250). For a file name outside `KNOWN_MODELS`, `connect` takes the hash given and does not hash the file:
   a forgotten `--model-sha256` stores another model's rows under the main model's hash (H7).
3. `control_gate.MAIN_TAG` (L47): only the main tag is refused. Full-precision MedGemma needs its own tag.
4. The `--then` command of the frozen queue is `experiments/confirm.py`, which refuses every unregistered model
   (section 1.6, check 1). The extension's gate must hand over to `extension/run.py`.
5. `analysis/confirm.py` L794-800 reads `results/control_gate_<tag>.json`; only its `main` does.

### 4.5 What the extension can reuse [inference]

Build the same 1,001 probes from the imported builders, give them the model's candidate names, run them through
the frozen loop, and call the gate's own function:

```python
dev   = [t for t in topics if t.split == "dev"][:6]; keep = {t.topic_id for t in dev}        # r1_dev.py L79-81, repeated
items = [(t, s) for t, s in plans.all_scenarios(topics, split="dev", kinds=["withdraw_hi", "add_new"]) if t.topic_id in keep]
p1 = r1.fresh_probes(items, (0, 1), "L1", True)          # r1 = experiments/r1_dev.py loaded by path
p2 = cf.r6.build(["full"], "d1")[::5]
run_probes(server, renamed(p1), ext_runs / f"r1_dev_probes_{tag}.jsonl")      # no plan hash: nothing here is reserved
run_probes(server, renamed(p2), ext_runs / f"r6_sanity_{tag}.jsonl")
verdict = control_gate.evaluate(tag, ext_runs)           # file names are fixed by SANITY_FILES L48
```

The gate says nothing about free generation, which the frozen study never asked of a control model. Before the
freeze, the extension needs its own development check of the four formats in each model: no answer ends at the
token limit (`finish_reason == "length"`), every answer is a valid object, and the rendered prompt holds the
system text once. These are checks of the harness, made on development topics, and belong in the plan.

---

## 5. The server scripts

### 5.1 `scripts/serve.sh` (27 lines, frozen; its hash is an input of the frozen plan) [code]

```
serve.sh [model.gguf] [port] [ctx]        defaults: ../models/medgemma-2-E4B-it-Q4_K_M.gguf, 8089, 4096
exec llama-server -m "$MODEL" --host 127.0.0.1 --port "$PORT" -c "$CTX" -np 1 -ngl 99 -fa on \
  --swa-full --cache-ram 0 --lazy-mode on --no-webui --jinja --reasoning-format deepseek \
  --log-file "$LOG"                        # LOG = runs/server_logs/server_<file name>_<time>.log
```

Installed binary **[help]**: `llama-server --version` prints `1.1.0 (build 12774, commit 171527522)`; `/props`
reports it as `b12774-171527522`, the value `confirm.py` L94 demands.

| Flag                          | What it does [help unless marked]                                                                                                                                                                                                                   | Specific to the Gemma E4B files?                                                                                                                                                                                                                     |
| ----------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `-c 4096`                     | context size                                                                                                                                                                                                                                        | No. Named in the frozen plan and in the extension protocol; `run_calls` uses it for the context check                                                                                                                                                |
| `-np 1`                       | one slot, requests strictly in sequence [code comment]                                                                                                                                                                                              | No                                                                                                                                                                                                                                                   |
| `-ngl 99`, `-fa on`           | all layers on the Metal GPU; flash attention forced on (default `auto`)                                                                                                                                                                             | No, but see memory below                                                                                                                                                                                                                             |
| `--swa-full`                  | "use full-size SWA cache (default: false)"                                                                                                                                                                                                          | **Yes in purpose**: the E4B has sliding-window layers (`docs/MODEL.md` L43). It serves reuse of a cached prefix, i.e. speed. On a model without such layers it should do nothing **[inference]**                                                     |
| `--cache-ram 0`               | disables the host-memory prompt cache (default 8192 MiB)                                                                                                                                                                                            | No. Keep on an 8 GB machine                                                                                                                                                                                                                          |
| `--lazy-mode on`              | "on-demand reading of certain tensors, for example per-layer embeddings (default: auto) … on: read the rows of such tensors from disk on demand instead of keeping them resident (requires mmap); auto: on, but only for tensors larger than 4 GiB" | **Yes**: the E4B's per-layer embedding table is why the 5.6 GB file runs in 8 GB. The other five architectures have no such table. What `on` does to them (nothing, or on-demand reading of the ordinary embedding table) the help text does not say |
| `--no-webui`                  | API only. The log calls the flag deprecated in favour of `--no-ui` **[run]**                                                                                                                                                                        | No                                                                                                                                                                                                                                                   |
| `--jinja`                     | Jinja engine for chat templates (already the default)                                                                                                                                                                                               | No                                                                                                                                                                                                                                                   |
| `--reasoning-format deepseek` | "puts thoughts in `message.reasoning_content`"; the client reads that field (`llm.py` L270)                                                                                                                                                         | No                                                                                                                                                                                                                                                   |

**Not in the script, and therefore at the server's defaults [help]:**

- **The chat template**: no `--chat-template` or `--chat-template-file`, so "template taken from model's metadata".
  The server chooses it, from the GGUF.
- **Reasoning**: `--reasoning` is at `auto` ("detect from template") and `--reasoning-budget` at −1. **Reasoning is
  switched off by the client, in each request**, with `chat_template_kwargs: {"enable_thinking": false}`
  (`llm.py` L207, L249), not by the script.
- **Sampler**: nothing; every request sets its own (section 3.3, 3.4).

A trial start of `HuatuoGPT-o1-7B-Q4_K_M.gguf` with the frozen script exists **[run,
`runs/server_logs/serve_ext_test.out`, 10 lines]**: the flags were accepted, the model began to load, and the log
ends there (the restart). Two warnings: `common_fit_params: failed to fit params to free device memory:
n_gpu_layers already set by user to 99, abort` and `control-looking token: 128247 '</s>' was not control-type`. It
shows nothing about the template or about memory once loaded.

### 5.2 What `extension/serve_other.sh` must keep identical, and what it may have to change [inference]

Keep identical: the binary and build (check `llama-server --version` and refuse another), host and port 8089,
`-c 4096`, `-np 1`, `--cache-ram 0`, `--jinja`, `--reasoning-format deepseek`, no sampler flag, **no template
override**, the log directory. Everything a request can set stays in the request.

May differ, each difference written into the extension's protocol and hashed with its plan:

1. `--lazy-mode`: leave it out (default `auto`) for the five other models, or keep `on` only after a development
   check that the first-token probabilities of some probes are the same with and without it. Keep `on` for
   MedGemma in any GGUF.
2. `-ngl`: the other files hold all their weights in memory (4.4 to 5.8 GB of file against 8 GB of machine, and the
   frozen model was resident only in part). If 99 does not fit, a lower number changes speed and, through another
   arithmetic path, possibly the last digits of a probability; record the number used for each model.
3. A model whose file declares no template, or whose template refuses the system role: `--chat-template-file
extension/templates/<model>.jinja` as a named exception, the file hashed in the plan. Prefer letting the client
   merge the system text into the user turn (section 10) over a template file, so that the model's own template
   stays in use.
4. A template in which thinking is on unless a flag turns it off and which ignores `enable_thinking`: `--reasoning
off` (or `--reasoning-budget 0`). Only after reading the rendered prompt: on a template that does honour
   `enable_thinking: false` the request already does it.
5. It must **write down what it did**: the frozen run-info records `/props` only (template hash, build, default
   sampler), not the flags. Write the full command line to `extension/runs/server_cmd_<tag>.txt` and have
   `run.py` copy it into its run-info row.

The simplest registered design, if a development check allows it: **use `scripts/serve.sh` itself for all five**
(then "only the file differs" is literally true and no second script exists), and write `serve_other.sh` only for
the exceptions the check finds.

### 5.3 `scripts/queue_runner.sh` (252 lines; not frozen, not hashed by any plan; do not edit) [code]

- Works from `clinrevise/` (L49). Queue file `${QUEUE_FILE:-runs/queue.txt}`; port 8089 fixed (L52);
  `MODEL_DEFAULT` is the main model (L53); a line is retried `QUEUE_MAX_TRIES` (6) times, 30 s apart.
- Directives: `@server <model.gguf> [ctx]` stops the server and starts one for that file; `@stop` stops it for the
  lines up to the next `@server`. Any other line starting with `@` stops the queue.
- **`start_server` is wired to the frozen script** (L73): `nohup bash scripts/serve.sh "$1" "$PORT" "${2:-4096}"`.
  The runner cannot start `extension/serve_other.sh`. It waits 90 × 3 s for `/health` to say `"status":"ok"`.
- **Governor** (L82-113): pauses `llama-server` (SIGSTOP) at memory pressure level 4 or under 3,000 MB of free
  disk; after 10 minutes kills the server and `pkill -f "experiments/[a-z0-9_]*\.py"` (L100). **A step that runs
  `extension/run.py` does not match that pattern**: the governor kills its server but not the step, which then
  fails on its next request by itself (the runner sees the failure and waits for calm, L230-232). It works by
  accident; do not rely on it.
- A runner started again serves the **main** model unless an `@server` line is at the head (L167, and the comment
  at `runs/queue_heldout.txt` L14-15). An extension step for another model then stops at `connect` (base names
  differ), six times, and the queue stops: safe, but put the `@server` line back before a restart.
- For the extension: a copy `extension/queue_runner.sh` that differs in three places (the start script, no default
  model, the `pkill` pattern `(experiments|extension)/[a-z0-9_]*\.py`) and keeps its files beside
  `extension/runs/queue.txt`. Or, if `serve.sh` is used unchanged, the frozen runner with
  `QUEUE_FILE=extension/runs/queue.txt` (its `GOVERNOR_ABORTED`, `SERVER_STOPPED` and `server_logs/` then live in
  `extension/runs/`, L47-48).

---

## 6. `analysis/confirm.py` (1,142 lines, frozen) and `src/clinrevise/stats.py` (154 lines, frozen)

### 6.1 Command and how rows are loaded for a tag [code]

```
python analysis/confirm.py --split {dev,heldout} --fmt v3m [--control-fmt v3mn] [--tag medgemma2-e4b-q4km] [--control-model] [--amended "<ledger entry>"]
```

- Files (L724, L742): `runs/confirm_<split>_<stage>_<tag>.jsonl` for `items`, `sweep`, `probes`, `seq`,
  `recognition`, `think`, and `runs/confirm_controlled_<tag>.jsonl`. Summary (L745):
  `results/confirm_<split>_summary_<tag>.json`; the report is the standard output.
- `read(path) -> DataFrame` (L71-85): one row per JSON line that has a `call_id`; torn lines skipped; **the first
  row of an id is kept**. An absent file is an empty frame.
- Before any output file is read on held-out data (L746-771): `frozen_problems(plan, fmt, control_fmt)` (L88-106)
  must return an empty list, or the script exits (unless `--amended`). It re-hashes the 23 code files, the 3
  inputs and the benchmark file, checks the stored plan's hash against its body and against the protocol.
  **Importable and model-free: the extension can call it as its check that the frozen state stands.**

### 6.2 The two units of inference and how they reach an item [code]

- `UNITS = ("cluster", "review")` (L59). Every interval is computed once for each by
  `both(fn, *args, **kw)` (L120-121) `= {u: fn(*args, cluster=u, **kw) for u in UNITS}`; a criterion uses
  `end_above(res, value)` / `end_below` (L132-137), which demand it **under both**.
- `topic_table()` (L109-117) reads `benchmark/topics.jsonl` and gives one row per topic: `topic_id`, `split`,
  `cluster` (the topic's evidence cluster, `topics.evidence_clusters`, `topics.py` L107-130), `review`
  (`f"R{source_ma_id}"`, the source review), `year_conflict`.
- Items: `item_table` ends with `.merge(topics[["topic_id", "cluster", "review", "year_conflict"]], on="topic_id", how="left")`
  (L278). Sweep rows: `sw.merge(topics[["topic_id", "review"]], on="topic_id")` (L934; `cluster` is already in each
  row). Probe rows carry `cluster` and are reported without intervals. Controlled rows have no unit (no topic).
- Held-out sample **[run, the frozen summary's `units`]**: 101 clusters, 157 reviews, largest cluster C12 with 44
  items (the sensitivity analysis leaves it out, L832-833).
- The path of `topic_table` is fixed. For fresh evidence (section 8) the extension builds its own table with the
  same five columns.

### 6.3 From rows to one row per patient: `item_table(gen, fmt, control, topics)` L252-278 [code]

- Base: the rows with `v == 1` and `fmt == "v1"`; one row per `item = scenario_id + "|" + pid`.
  `role = "affected" if ref_decision != prev_ref_decision else "unaffected"`; `position` (the line on which
  "insufficient" stands in the rule); `stratum_label` via `stratum(truth, arr_point)` L241-248.
- For each of `("v1","v1")`, `("F",fmt)`, `("K",control)`, `("R","v1r")`: `ok_<n>` (decision correct), `valid_<n>`,
  `dec_<n>`, `tok_<n>`, `ptok_<n>`, `sec_<n>`, `gsec_<n>`, `read_ok_<n>`, `a_ok_<n>`, `b_ok_<n>`,
  `rule_consistent_<n>`, and from the earlier version `init_<n>`, `valid0_<n>`, `decv0_<n>`.
  **A missing or invalid answer is `False`** (`.reindex(w.index).fillna(False)`).
- It works on a file without earlier-version rows (the five other models): `init_*` and `valid0_*` are then all
  `False` and `decv0_*` is `None`; only `report_fidelity`'s lines on the earlier answer and `transitions` read them.
- **Two things it does not guard** (the frozen `main` does, by the completeness check L777-786, which an extension
  model cannot pass because the plan's count is 3,792): (a) the items are the v1 rows _present_, so an incomplete
  v1 file silently shrinks the sample: check 632 rows of each of the four formats first; (b) L256-257 index the
  columns `valid`, `decision_ok`, `read_ok`, `a_ok`, `b_ok`, `rule_consistent`, which exist only if at least one
  row of the file is a valid answer.

### 6.4 The functions that compute the endpoints [code]

| Quantity                                      | Function (analysis/confirm.py)                                                                                                                                     | Calls in `stats.py`                                                          | Level, resamples            |
| --------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------ | ---------------------------------------------------------------------------- | --------------------------- |
| BSRA, revision, preservation, accuracy        | `report_fidelity(w, col, init, label)` L607-624 (prints, returns a dict)                                                                                           | `bsra_ci` L75-80; `rate_ci` L61-66 on `w[w.role == "affected"]` / unaffected | 95%, 4,000                  |
| BSRA of F minus v1 (primary), absolute levels | `h1(w)` L281-319: `both(bsra_diff_ci, w, "ok_F", "ok_v1")`; met `= bsra_units_ok(w) and end_above(d, 0.0)`                                                         | `bsra_diff_ci` L83-89; `reference_lines` L121-131                            | 95%, 4,000 (one-sided 2.5%) |
| F minus control (v3mn)                        | `control_contrast(w)` L322-325                                                                                                                                     | `bsra_diff_ci`, `bsra_ci`                                                    | 95%, 4,000                  |
| F minus generic (v1r)                         | `generic_contrast(w)` L328-337                                                                                                                                     | `bsra_diff_ci`, `bsra_ci`, `rate_ci`                                         | 95%, 4,000                  |
| Order of licensed sentences                   | `fixed_sequence(steps)` L340-349                                                                                                                                   |                                                                              |                             |
| Direction of v1 errors                        | `h4(w)` L352-359                                                                                                                                                   | `rate_ci` via `rate_above`                                                   | `KEY`: 98.75%, 20,000       |
| Sweep                                         | `sweep_frames(sw)` L410-414; `h2(a)` L423-445; `h3(b)` L448-456                                                                                                    | `rate_ci`, `boot`, `cluster_totals`                                          | `KEY`                       |
| Controlled set                                | `controlled(d, series)` L475-513; `controlled_extras` L516-549; `report_controlled(ctl, series, out, heading, replication)` L552-603                               |                                                                              | no interval                 |
| **Pattern verdict**                           | `pattern(controlled_v1, by_position)` L649-674                                                                                                                     |                                                                              | none                        |
| Rules on units and exact bounds               | `bsra_units_ok` L186 (≥ 20 units hold each role), `rate_decision` L218, `meets` L190, `exact_all` L140, `exact_none` L148, `LEVEL_UNITS` = 36, `MARGIN_UNITS` = 99 |                                                                              |                             |

`stats.py`: `N_BOOT = 4000`, `SEED = 20261209` (L25-26).

```python
boot(totals, stat, *, n_boot=4000, seed=20261209, level=0.95) -> (estimate, low, high)        # L36-58
    rng = np.random.default_rng(seed); draws = rng.integers(0, k, size=(n_boot, k))         # units resampled with replacement
cluster_totals(df, columns, cluster="cluster") -> {name: per-unit sums}                      # L29-33, units in sorted order
bsra_ci(df, correct="correct", role="role", cluster="cluster", **kw)                         # 0.5 * (ra/na + ru/nu)
bsra_diff_ci(df, correct_a, correct_b, role="role", cluster="cluster", **kw)                 # 0.5 * (da/na + du/nu), paired
rate_ci(df, col, cluster="cluster", **kw);  diff_ci(df, col_a, col_b, cluster="cluster", **kw)
```

- A percentile interval. Resamples in which the statistic is undefined are dropped with a warning; more than a
  tenth undefined gives NaN ends, and `end_above` is then false.
- **The seed is the same in every call**, so two calls on frames with the same units draw the same units.
- `**kw` passes `level` and `n_boot` through. The extension's one-sided 1.25% is the lower end of a 97.5% interval:
  `both(bsra_diff_ci, w, "ok_F", "ok_v1", level=0.975, n_boot=20000)`. **`h1()` itself is fixed at 95%** (it passes
  no keyword), so Q1, X1 and X2 are direct calls of `bsra_diff_ci`, with `h1(w)` kept for the description and the
  levels. Holm's steps for X2 need further levels, each one more direct call.

### 6.5 The pattern verdict [code, L649-674]

`pattern(controlled_v1, by_position)`:

- `controlled_v1` is the dict `controlled(ctl_rows, r6.DESIGNS["d2"]["series"])` returns (keys used: `met`,
  `conditions[FOLLOWS_POINT]`, `mean_distance_from_lower_limit`). `report_controlled` stores it as
  `out["controlled_v1"]`.
- `by_position` maps `"a|A"` … `"b|E"` to `[correct, n]` for the default format's probes. **It is built inline in
  `main` (L1043-1045, L1059-1061), not by a function**, so the extension has to repeat these lines:
  ```python
  pr["hat"] = pr.p.apply(lambda q: max(q, key=q.get))
  pr["target"] = [t["decision"] if f == "decision" else ("true" if t[f] else "false") for t, f in zip(pr.truth, pr.field, strict=True)]
  pr["ok"] = pr.hat == pr.target
  short = {"lower_meets_required": "a", "upper_below_required": "b", "decision": "decision"}
  by_position = {f"{short[fld]}|{pos}": [int(g.ok.sum()), len(g)] for (fld, pos), g in pr[pr.fmt == "v1"].groupby(["field", "stratum_label"])}
  ```
  Test the copy: on the stored files of the three registered models it must reproduce `probes_v1_by_position` and
  `pattern` of `results/confirm_heldout_summary_<tag>.json`.
- Verdicts: **"same pattern"** if `controlled_v1["met"] and a_A < 0.5 and a_BD >= 0.9 and b_C < 0.5`;
  **"applies the rule"** if the change point does not follow the point estimate, its mean distance from the lower
  limit is at most 1.5, and all of `a_A, a_BD, a_E, b_C, b_rest` are at least 0.9; otherwise **"no conclusion"**.
  `main` gives "no conclusion" when the planned probes are not all present (L1062-1063) and "not run" when the gate
  failed (L798-800).
- A probe is "affirmed" when `p["true"] > 0.5` (`sweep_frames` L413, `controlled` L478-479), the raw probability,
  **not renormalised over the two candidates**. Where `p_candidates` is low the answer reads as "not affirmed";
  this is another reason the candidate names of H1 have to be right.

### 6.6 The per-format tables [code]

Built inline in `main` L812-930 from `w`: `out["v1"]`, `out["F"]` (`report_fidelity`), `out["K"]`, `out["R"]`
(from the two contrasts), `by_position`, `by_kind`, `by_margin`, `steps`, `first_failing_step` (`first_failing`
L692-696), `confusion_v1`, `confusion_F`, `transitions_fresh` (`transitions` L627-646), `cost` (`cost_row`
L677-689: tokens per correct decision). The helper functions are importable; the loops around them are not.

### 6.7 What can be called on another model's files as it is, and what cannot [code]

Callable unchanged, none looks at a tag, a model name or a file path: `read`, `frozen_problems`, `both`,
`item_table`, `h1`, `control_contrast`, `generic_contrast`, `fixed_sequence`, `h4`, `sweep_frames`, `h2`, `h3`,
`controlled`, `controlled_extras`, `report_controlled`, `pattern`, `report_fidelity`, `transitions`, `cost_row`,
`first_failing`, `rate_decision`, `meets`, `how_decided`, `bsra_units_ok`, `role_units`, and all of `stats.py`.
Load the file by path under its own module name (`experiments/confirm.py` has the same file name); loading runs no
analysis (L1141).

Assumes the main model or the registered tags, all in `main`:

- L749-753: a tag other than the plan's main tag is refused without `--control-model`, and the main tag with it.
- L772-786: completeness against the frozen plan's counts (3,792, 9,834, 18,825), always of the **main** model.
- L787-803: with `--control-model`, exactly `{"probes": 1896, "controlled": 4275}` and `results/control_gate_<tag>.json`.
- L1038: `replication=not args.control_model` (only the wording of the report).
- File and summary names under `runs/` and `results/` with the prefix `confirm_`.

**A trap.** If the extension wrote a model's files into `runs/` under the frozen names, the command
`analysis/confirm.py --split heldout --fmt v3m --control-model --tag <new tag>` would run: the counts of the two
probe stages are the same as a control model's, and `main` would then also analyse that tag's `items` file as if it
were the confirmatory one and write `results/confirm_heldout_summary_<new tag>.json` beside the frozen study's
summaries, with "H1 (primary)" in its report. Keep the extension's files in `extension/runs/` and
`extension/results/`, and call the functions.

Pooling over models (X1, X3) has no frozen function. It can be done with the frozen `boot` in one call, which
resamples the units once for all models, as the protocol's section 5 asks **[inference]**:

```python
t = cluster_totals(wide, {"na": aff, "nu": ~aff, **{f"da{m}": (okF[m] - okv1[m]) * aff for m in models},
                                                  **{f"du{m}": (okF[m] - okv1[m]) * ~aff for m in models}}, unit)
boot(t, lambda s: np.mean([0.5 * (s[f"da{m}"] / s["na"] + s[f"du{m}"] / s["nu"]) for m in models], axis=0), level=0.975, n_boot=20000)
```

---

## 7. The rule and the answer fields (for `extension/solver.py`)

### 7.1 The rule as code [code]

```python
# src/clinrevise/policy.py L38-46
def decide(arr_low: float, arr_high: float, threshold: float) -> Decision:
    if arr_low > arr_high: raise ValueError("arr_low must not exceed arr_high")
    if arr_low >= threshold: return Decision.INTERVENTION      # "FAVOUR_INTERVENTION"
    if arr_high < threshold: return Decision.COMPARATOR        # "FAVOUR_COMPARATOR"
    return Decision.INSUFFICIENT                               # "INSUFFICIENT_EVIDENCE"
# src/clinrevise/runner.py L64-68: the same rule from the two comparisons
def implied_decision(a: bool, b: bool) -> str | None:          # None for the impossible pair (both true)
    return None if a and b else "intervention" if a else ("comparator" if b else "insufficient")
```

- Names: `Decision` is a `StrEnum` with the long values (`policy.py` L32-35); prompts and answers use the short
  ones through `render.DECISION_NAME` / `NAME_DECISION` (`render.py` L46-51). Sweep and controlled rows store
  `truth_decision` in the long form, item rows `ref_decision` and `truth["decision"]` in the short form.
- The reference answer of an item is `render.reference_response(sc, p, v)` (`render.py` L208-218): `lower`,
  `upper`, `required`, `lower_meets_required = lower >= required`, `upper_below_required = upper < required`,
  `decision`. Its decision is `p.decisions[v]`, which the builder obtained from `policy.decide` on the same
  displayed numbers (`scenarios._decide` L156-166).
- `decide` **raises** when the lower number exceeds the upper. A model can write such a pair; the solver has to
  catch it and count the answer in a class of its own. `implied_decision(lower >= required, upper < required)`
  returns `None` in the same cases and does not raise.

### 7.2 Where the displayed numbers are in a scenario record [code + run]

A scenario (`scenarios.Scenario` L116-128; one line of `benchmark/scenarios_*.jsonl`) has the keys `cluster`,
`influence_pp`, `kind`, `patients`, `provenance`, `scenario_id`, `split`, `strata`, `topic_id`, `updates`,
`versions` **[run, first line of `benchmark/scenarios_dev.jsonl`]**.

| Number in the prompt                 | Field                                                                                  | Rendered by                                                                                                      |
| ------------------------------------ | -------------------------------------------------------------------------------------- | ---------------------------------------------------------------------------------------------------------------- |
| lower limit of the 95% CI of the ARR | `versions[v].absolute[patient.stratum].arr_low_pp`                                     | `DisplayedAbsolute.text` (`display.py` L80-86): `… absolute risk reduction 4.1 points (95% CI 2.0 to 6.3)`       |
| upper limit                          | `versions[v].absolute[patient.stratum].arr_high_pp`                                    | the same line                                                                                                    |
| point estimate                       | `….arr_pp` (in a row's meta: `arr_point`)                                              | the same line                                                                                                    |
| baseline risk of the row             | `….p0_pct`; the patient's is `patients[i].p0_pct`, the row index `patients[i].stratum` | `baseline risk 15%:` (`{p0_pct:g}`)                                                                              |
| the requirement                      | `patients[i].threshold_pp`                                                             | `render.patient_line` L197-198: `PATIENT P1: baseline risk 15%; minimum required benefit 3.6 percentage points.` |
| reference decision at each version   | `patients[i].decisions[v]` (long form)                                                 |                                                                                                                  |

Other keys of `absolute[j]`: `p1_pct`, `p1_low_pct`, `p1_high_pct`, `arr_low_pp_from_displayed_or`,
`arr_high_pp_from_displayed_or`. All displayed numbers are rounded by `policy.round_dp` (decimal, half-even;
`display.py` L92 removes negative zero). In a sweep or controlled row the three numbers are the meta fields
`lower`, `upper`, `required` (with `point`), and the text is `r6.row_text` (`r6_controlled.py` L88-96) or the
dossier.

Two ways to give the solver "the numbers shown in the prompt": (a) from the fields above, which is right by
construction (it is how the reference was made) and therefore tests nothing; (b) **parsed from the user message
itself**, by the two patterns of the table, taking the `ABSOLUTE EFFECTS` row whose baseline risk is the
patient's. (b) is the reference the protocol wants **[inference]**: it shows that the text of the prompt alone
determines the answer, and it fails loudly if a rendering changes.

### 7.3 The fields of an answer in each format [code, `formats.py`]

| Format | Fields in order (grammar)                                                                                                                       | The model's two comparisons                               | Extra text holding numbers                                              |
| ------ | ----------------------------------------------------------------------------------------------------------------------------------------------- | --------------------------------------------------------- | ----------------------------------------------------------------------- |
| `v1`   | `lower`, `upper`, `required`, `lower_meets_required`, `upper_below_required`, `decision` (`render.RESPONSE_GRAMMAR`)                            | `lower_meets_required`, `upper_below_required` (booleans) | none                                                                    |
| `v1r`  | `reasoning` (text, 1 to 400 characters), then the six of v1 (L298-302)                                                                          | the same                                                  | `reasoning`, free text                                                  |
| `v3mn` | `lower`, `upper`, `required`, `lower_and_required`, `lower_meets_required`, `upper_and_required`, `upper_below_required`, `decision` (L262-267) | the same                                                  | `"lower_and_required": "2.0, 3.6"`, `"upper_and_required": "34.7, 3.6"` |
| `v3m`  | `lower`, `upper`, `required`, `lower_condition`, `lower_meets_required`, `upper_condition`, `upper_below_required`, `decision` (L237-242)       | the same                                                  | `"lower_condition": "2.0 >= 3.6"`, `"upper_condition": "34.7 < 3.6"`    |

In every format the numbers the model read are the JSON numbers `lower`, `upper`, `required` (at most three digits
before the point and two after, by the grammar), and the decision is one of the three short names.

### 7.4 One stored row [run: keys and types of one `v3m` row of `runs/confirm_heldout_items_medgemma2-e4b-q4km.jsonl`; no value was printed]

- Identity and design: `call_id`, `mode`, `fmt`, `model`, `scenario_id`, `topic_id`, `cluster`, `split`, `kind`,
  `provenance`, `pid`, `v`, `stratum`, `role`, `role_step`, `margin_class`, `transition`, `margin_pp`,
  `ref_decision`, `prev_ref_decision`, `rule_order` (3 long names), `k`, `arr_point`, `condition`, `level`,
  `representation`.
- Reference: `truth` = `{lower, upper, required: number; lower_meets_required, upper_below_required: boolean; decision: string}`.
- The answer: `content` (the raw text), `resp` (the parsed object, here
  `{lower, upper, required: number; lower_condition: string; lower_meets_required: boolean; upper_condition: string; upper_below_required: boolean; decision: string}`;
  `null` when invalid), `decision`, `valid`, `reasoning` (the server's separate reasoning text, empty with
  reasoning off), `finish_reason`.
- Scores made at run time by `runner.score_struct` (L93-143): `lower_ok`, `upper_ok`, `required_ok`, `read_ok`,
  `a_ok`, `b_ok`, `decision_ok`, `correct`, `knowledge_ok`, `a_consistent`, `b_consistent`, `rule_consistent`,
  `read_source`, and for v3 and v3m `cond_lower_ok`, `cond_upper_ok`.
- Run facts: `prompt_tokens`, `gen_tokens`, `prompt_ms`, `gen_ms`, `prompt_n_evaluated`, `wall_s`, `cached`, `key`.
- **Not in the row**: `tables` (the displayed intervals of every version and row), dropped at `runner.py` L249.
  The shown numbers of the item are still there as `truth.lower`, `truth.upper`, `truth.required`.

### 7.5 What the solver computes from a row, with frozen functions only [inference]

- From the model's own numbers: `implied_decision(resp["lower"] >= resp["required"], resp["upper"] < resp["required"])`,
  compared with `truth["decision"]` (would the answer have been right had code applied the rule to what the model
  read?) and with `resp["decision"]`. The stored `a_consistent`, `b_consistent`, `rule_consistent` are the three
  parts of the second comparison, already computed.
- The numbers inside the written conditions: `runner._CMP` (L45) parses `"2.0 >= 3.6"`; v3mn's pair splits on `", "`.
- To pass a solver through the frozen analysis unchanged, write its answers as rows of the same layout: build the
  calls with `cf.gen_calls`, make the object, and score it with
  `score_struct(json.dumps(obj), c.truth, c.meta["v"], c.meta["stratum"], c.meta["tables"])`; `item_table` then
  reads the solver like a model. An invalid model answer has no numbers: the solver has no answer there and the
  item counts as wrong, as for the model.

---

## 8. Building scenarios from new topics

### 8.1 `scripts/build_benchmark.py` (108 lines; not frozen, but it writes the frozen benchmark files) [code]

- `build()` L45-86: `topics = eligible_topics()`; `items = plans.all_scenarios(topics)`; files `topics.jsonl`
  (`asdict(topic)`), `scenarios_dev.jsonl`, `scenarios_heldout.jsonl` (`asdict(scenario)`), each line
  `json.dumps(o, sort_keys=True, ensure_ascii=False)` (L41-42), and `MANIFEST.json`.
- `--check` rebuilds in memory and compares with the files. **Without `--check` it overwrites `benchmark/`**
  (L98-100, the output directory is fixed at L37). Do not run it for new topics; call the builder functions.

### 8.2 The builder functions [code]

| Function                                                             | File, lines             | Role                                                                                                                           |
| -------------------------------------------------------------------- | ----------------------- | ------------------------------------------------------------------------------------------------------------------------------ |
| `load_studies() -> DataFrame`                                        | `sources.py` L57-70     | reads `sources/impact_hta/study_level_data.csv` only (path fixed)                                                              |
| `eligibility_table(studies=None)`, `evidence_clusters(studies=None)` | `topics.py` L86-130     | **accept a data frame**, so they work on another source in the same column layout                                              |
| `assign_splits(clusters, n_dev=30, seed="clinrevise-split-v1")`      | `topics.py` L133-141    | the 30 clusters with the smallest keyed hash are development                                                                   |
| `_topic_from_rows(tid, g)`                                           | `topics.py` L72-83      | rows to a `Topic`; studies sorted by `(year, row)` and named `S1…`                                                             |
| `eligible_topics()`                                                  | `topics.py` L144-157    | the four above on the fixed source; **takes no argument**, so the extension repeats its 12 lines on its own frame              |
| `build_scenarios(topic, other=None, kinds=KINDS) -> list[Scenario]`  | `scenarios.py` L317-416 | all scenarios of one topic                                                                                                     |
| `plans.all_scenarios(topics, split=None, kinds=None)`                | `plans.py` L23-34       | pairs `(topic, scenario)`; `other` = the next topic of another cluster in the same split (needs at least two clusters a split) |
| `base_version(topic)`                                                | `scenarios.py` L311-314 | the full evidence base as one version (used by the sweep)                                                                      |
| `displayed_synthesis`, `displayed_absolute`                          | `display.py` L53-97     | pooling by `meta.REFERENCE_SPEC` (random effects, REML, Hartung-Knapp with the ad hoc truncation), rounding for display        |

### 8.3 One line of `benchmark/topics.jsonl` [run: keys of line 1; code for the meaning]

Topic keys: `atc_area`, `cluster`, `comparator`, `description`, `outcome_type`, `source_ma`, `source_ma_id`,
`split`, `studies`, `topic_id`. Study keys: `design`, `log_or`, `name`, `rob`, `se`, `sid`, `source_row`, `year`.

| Field                       | Meaning and use                                                                                                                                                              |
| --------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `topic_id` (int)            | source topic id. Enters scenario ids (`T<id>-<kind>`), every seeded choice (`_rng("topic", id)`: the set of baseline risks) and the sample order                             |
| `description`, `comparator` | printed as `CLINICAL QUESTION` / `"{description}. Comparator: {comparator}."` (`render.py` L129-131). Comparator is one of "an active comparator", "placebo or no treatment" |
| `source_ma`, `source_ma_id` | the source review; **`R<source_ma_id>` is the second unit of inference** (`analysis/confirm.py` L116)                                                                        |
| `cluster`                   | the first unit: connected component over shared `source_ma_id` and shared study **name**, computed over all source topics, named `C<smallest topic id>`                      |
| `split`                     | `dev` or `heldout`, by cluster                                                                                                                                               |
| `outcome_type`, `atc_area`  | labels from the source; not printed in any prompt                                                                                                                            |
| study `sid`, `name`, `year` | `S1…` in order of year, then source row; name and year are printed in the study table; the latest is "the new study" of `add_new`                                            |
| study `design`, `rob`       | `RCT` or `NRS`; `low`, `moderate`, `high`, `not reported`. Printed, and the inputs of `criteria_rct` and `criteria_rob`                                                      |
| study `log_or`, `se`        | log odds ratio **of the unfavourable outcome** (below zero favours the intervention; `absolute.py` L3-6) and its standard error                                              |

Eligibility (`topics.py` L24-27, L86-104): 5 to 15 studies; no study with |log OR| > 5 or SE > 3; every year
known; no study name twice in a topic.

### 8.4 The twelve kinds of change [code, `scenarios.py` L49-62, L344-415]

| Kind                         | Provenance     | Earlier version → revised version                                    | Needs                               |
| ---------------------------- | -------------- | -------------------------------------------------------------------- | ----------------------------------- |
| `add_new`                    | chronological  | all but the latest study → all                                       | years                               |
| `chain`                      | chronological  | up to four successive additions (several versions)                   | at least 6 studies                  |
| `criteria_rct`               | real attribute | all → randomised trials only                                         | both designs present, 3 trials left |
| `criteria_rob`               | real attribute | all → without studies at high risk of bias                           | a "high" rating, 3 others left      |
| `withdraw_hi`, `withdraw_lo` | controlled     | all → without the most (least) influential study                     |                                     |
| `uncertainty`                | controlled     | one study's SE halved → the real data (a correction of the interval) |                                     |
| `correct`                    | controlled     | one study's log OR with its sign turned → the real data              |                                     |
| `dedup`                      | controlled     | one study entered twice → the real data                              |                                     |
| `reversal`                   | controlled     | all → one withdrawn → reinstated (three versions)                    |                                     |
| `irrelevant_admin`           | control        | unchanged; a notice about an author affiliation                      |                                     |
| `irrelevant_other`           | control        | unchanged; a retraction of a study of another topic                  | a topic of another cluster          |

Every version needs at least 4 studies (3 after a change of criteria) and a pooled interval inside OR 0.01 to 99.
The frozen sample uses the ten single-update kinds (`cf.KINDS10`: not `chain`, not `reversal`).

### 8.5 Patients and requirements [code, `scenarios.py` L169-280]

- Baseline risks: one of `STRATA_SETS = ((0.05, 0.15, 0.30), (0.10, 0.20, 0.40), (0.15, 0.30, 0.50))`, chosen by a
  hash of the topic id.
- Candidates (`_candidates`): every requirement from 0.5 to `min(30, 100·p0 − 0.5)` in steps of 0.1, kept if at
  every version the decision is the same whether read from the displayed table or recomputed from the displayed
  odds ratio, and the requirement is at least 0.3 points from every interval limit. Role: affected if the
  decision differs between the two versions. Margin class: near (within 0.6), far (at least 1.5 at every version),
  else mid.
- Choice (`_pick_patients`): four patients, a 2 × 2 of role by margin (affected far, affected near, unaffected
  near with the same earlier decision as an affected one, unaffected far), preferring decisions that involve
  "intervention", unused baseline risks and unused transitions; ties by a draw seeded with the scenario id. A
  scenario with fewer than two admissible patients is dropped.

### 8.6 What `r/crosscheck_scenarios.R` needs [code]

```
Rscript r/crosscheck_scenarios.R <scenarios 1.jsonl> [<scenarios 2.jsonl> …] <out.json>       # needs metafor and jsonlite
```

Input: scenario records in exactly the layout of `benchmark/scenarios_*.jsonl`. It reads `scenario_id`, `strata`,
`versions[].entries[].{sid, log_or, se}`, `versions[].synthesis.{k, log_or, log_low, log_high, tau2, or_, or_low, or_high}`,
all nine fields of `versions[].absolute[]`, `patients[].{pid, stratum, threshold_pp, decisions, margins_pp, role, transition}`
and `updates[].{action, sids, changes_evidence}`, recomputes all of it from the entries with metafor (`method =
"REML"`, `test = "adhoc"`, four starting values, the best restricted likelihood kept) and base R, and writes counts
and twelve kinds of mismatch. Stored result for the benchmark **[run, `verification/scenarios_vs_r.json`]**:
metafor 5.2.1, R 4.5.3. So fresh scenarios written with `json.dumps(asdict(s), sort_keys=True)` go through it
unchanged.

**It starts from `log_or` and `se`.** The step from study counts to those two numbers is new in the extension and
is checked by nothing that exists.

### 8.7 What a topic built from 2 × 2 counts (R package metadat) has to provide [inference]

1. For each study: events and totals in both arms, turned into `log_or` and `se` by one registered rule: which
   cell is the event (it must be the **unfavourable** outcome; a data set that counts cures has to be turned
   round), the correction for an empty cell, and the exclusion of double-zero studies. Compute it in Python and
   check it in R with `metafor::escalc(measure = "OR", …)` on the same counts, as a second script beside the
   frozen one.
2. A unique study name in the topic, an integer year (a topic with a missing year is not eligible), `design`
   (metadat's trial collections are all `RCT`), `rob` (`not reported` where the data set has none).
3. A `description` in the wording of the benchmark's topics ("<intervention> and <outcome> in <patients>") and a
   `comparator` label, written by rule before any model sees them; `source_ma` (the data set's citation) and a
   `source_ma_id` not used by the benchmark; `outcome_type`, `atc_area` (any value; not shown).
4. A `topic_id` outside the benchmark's range (scenario ids and cluster names are made from it; start at 10001),
   clusters computed by `evidence_clusters` over the new rows **and** the benchmark's rows together, so that a
   trial present in both sources is found (the match is on the exact study name, so also compare by hand), and a
   `split` label. With `split = "heldout"` the frozen lock treats the calls as reserved; with any other label
   (`"fresh"`) the frozen loops run them with no lock at all and only the extension's own lock stands between
   them and a model.
5. 5 to 15 studies with |log OR| ≤ 5 and SE ≤ 3. With trials only and no risk-of-bias rating, `criteria_rct` and
   `criteria_rob` build nothing: eight single-update kinds remain.
6. Enough units. A criterion needs at least 20 units that hold an item of each role (`MIN_UNITS`), the 90% levels 36. `extension/fresh/list_metadat.R` lists the candidate data sets; if fewer than about 20 eligible, mutually
   independent topics come out, the fresh-evidence result can only be descriptive (the protocol's section 9
   already calls it exploratory).

---

## 9. Activations: `tools/actx.cpp` and `mech/` (none frozen; bound by the protocol's text, not by the lock)

### 9.1 The tool [code, `tools/actx.cpp`, 307 lines]

```
tools/actx --model M.gguf --prompts P.txt --out PREFIX --tokens " true| false"
           [--mode none|add|replace] [--layer L | --layers L1,L2,...] [--alpha A] [--vec V.f32] [--vec-per-prompt]
           [--no-acts] [--n-ctx 4096] [--ngl 99]
build: clang++ -std=c++17 -O2 -Wno-deprecated-declarations tools/actx.cpp -I/opt/homebrew/include -L/opt/homebrew/lib -lllama -lggml -lggml-base -o tools/actx
```

- **It loads the model itself; no server.** Only one model fits in memory, so the server is stopped first and the
  tool is run through `scripts/governed.sh` (pauses it under memory pressure). It passes no run loop and so no
  lock (`lock.py` L8-9): what it may be shown is a matter of the protocol's text.
- **Reads**: the residual stream after every layer (graph tensors named `l_out-<layer>`, callback `cb_eval`
  L58-80), **at the last token of each prompt only**. Output `PREFIX.f32` (float32, prompts × layers × width),
  `PREFIX.shape`, and `PREFIX.tsv` (id, n_tokens, n_evaluated, top token, its probability, the probability of each
  candidate). For this model 42 layers of width 2,560 **[run, `runs/acts/controlled_a.shape`: `1344 42 2560`]**.
- **Intervenes**: after **one** layer, at the **last token only**: `--mode replace` puts a given vector in place
  of the residual, `--mode add` adds `alpha` times a vector (L67-76). `--layers` repeats the whole prompt file
  once for each listed layer with one model load; the vector file then holds one block for each listed layer, in
  that order, each block one vector or (`--vec-per-prompt`) one vector for each prompt. The last token is always
  evaluated in a batch of its own, the prefix is never computed under an intervention, and the patched position
  is dropped from the cache afterwards (L288-291).
- Prompt file: records `### <id> <n_bytes>\n<text>\n`; the text is tokenized with special tokens parsed and the
  beginning-of-sequence token added, as the server does for a raw completion (L26-27, L259). The text is the
  rendered conversation plus the prefill, obtained from the server's `/apply-template` when the file is written.
- Candidates are checked: each must be **exactly one token** or the tool stops (L237-238). No token id is typed in.
- Fixed in the source: `mp.lazy_mode = LLAMA_LAZY_MODE_ON` (L188), `cp.swa_full = true` (L223), flash attention on.
- What it cannot do: more than one position, more than one layer in a pass, parts of a layer (attention heads, MLP
  outputs), attention knock-out, generation beyond one token. Item 4 of the extension protocol's section 8 needs
  new code.
- `tools/actx2` is byte-identical to a fresh build of `actx.cpp` **[run, LEDGER R8b]**.

### 9.2 The scripts in `mech/` [code]

| Script                                               | Does                                                                                                                                                                                             | Output under `runs/acts/`                                                                                   |
| ---------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ | ----------------------------------------------------------------------------------------------------------- |
| `prepare_prompts.py --field a --frame clinical_full` | the development sweep's prompts, each ending where the value is produced (needs the server, for the template only)                                                                               | `sweep_<frame>_<field>.prompts`, `.index.csv` (790 prompts)                                                 |
| `prepare_controlled.py`                              | a factorial grid in R6's `full` display: 3 rule orders × lower limit (−3, −1, −0.4, 0.4, 1, 2, 3, 4) × point estimate (5, 7, 9, 11) × requirement (0.5 … 13.5); upper limit 15; baseline risk 30 | `controlled_a.prompts`, `.index.csv` (1,344 prompts)                                                        |
| `check_actx.py [stem] [tag]`                         | the tool's probability of " true" against the server's for the same prompts (R2's rows)                                                                                                          | prints                                                                                                      |
| `decode_controlled.py [stem]`                        | linear read-outs at each layer (64 principal components, logistic regression, one lower limit left out)                                                                                          | `results/mech_decode_controlled_*`                                                                          |
| `patch_controlled.py prepare`                        | recipients, donors and vector files for three patch sets (`gate`, `point`, `control`) at `LAYERS` = 0, 3, …, 39, 41, and for steering at layers 12, 18, 24, 30, 36                               | `patch_<set>.prompts`, `.pairs.csv`, `.vec.f32`; `steer.prompts`, `steer_L<l>_{declared,random<k>}.vec.f32` |
| `patch_controlled.py analyse`                        | still "true" after the patch, and the share of the log-odds distance from the recipient's answer to the donor's that the patch covers; reads `steer_L*_a*.tsv` if present                        | `results/mech_patch_controlled.txt`                                                                         |
| `output_strength.py`                                 | log-odds of "true" on the grid by whether the rule's comparison holds                                                                                                                            | prints                                                                                                      |

Position in all of them: the last token of the teacher-forced prefix `…"lower_meets_required":`, where the first
comparison is produced.

### 9.3 What R8 to R8c ran [run, `LEDGER.md` L688-725, L834-932]

- **R8**: the plain pass on the 790 sweep prompts and the 1,344 grid prompts, 45 minutes. Check: the tool's
  probability of "true" against the server's, median absolute difference 2.6e-7, largest 0.019, same side of one
  half in 790 of 790.
- **R8a**: read-outs. The sign of the lower limit is readable at every layer (accuracy 1.00); the rule's own
  comparison among prompts answered "true" from 0.51 (layers 0 and 6) to 1.00 (layers 16 and 24).
- **R8b**: patching with `--mode replace` at 15 layers. Recipients: 310 grid prompts with a lower limit above zero
  and the requirement between it and the point estimate that the model answers "true". Donors: `gate` (the lower
  limit mirrored below zero, 196 pairs), `point` (a point estimate below the requirement, 95 pairs), `control`
  (the same numbers under the next rule order; every third pair, 101). 5,880 passes in 104 minutes. Result: no
  answer changes up to layer 18; from layer 30 every pair gives the donor's answer; the control changes almost
  none. Stated as not shown: anything about the rule's own comparison (false in recipient and donor alike), the
  reverse direction, the layers between those patched.
- **R8c**: among prompts answered "true", the log-odds are 14.87 to 19.66 where the rule's comparison holds and
  0.27 to 14.19 where it does not; the ranges do not overlap.
- **Steering was prepared and not run** **[run]**: `runs/acts/steer.prompts` exists, no `steer_L*.tsv` does, and
  the ledger reports no steering result.
- **The activation files are gone** **[run]**: `runs/acts/` holds the prompt files, index files, tables and pair
  lists, but no `.f32` file (neither the plain pass nor the vector files). Every new donor or direction needs the
  plain pass again (about 580 MB for the grid; free disk was 8.9 GB when this was written).

### 9.4 What the three registered experiments need [inference]

No change to the C++ tool is needed for any of the three. Each needs a new preparing script (the constants
`LAYERS`, the set names and the selection rules of `patch_controlled.py` are fixed in the file); `load`,
`write_prompts`, `key` and `read_table` can be imported from it.

1. **Donor differing only in the rule's own comparison, layers 18 to 30, with a control donor.**
   - Pairs in the existing grid: recipient `(order, L, P, T)` with `L < T < P`, answered "true"; donor the same
     prompt with the lower limit moved to the next grid value at or above `T` (L 0.4→1 at T 0.5; 1→2 at 1.5; 2→3
     at 2.5; 3→4 at 3.5). Control donor: the lower limit moved by a like amount **without** crossing `T`, both
     answered "true". A lower limit of 4 has no donor above it; a finer grid would give more pairs and is a new
     prompt file (new values, not those of the second controlled set).
   - **Both prompts are answered "true"**, so "still true" is useless here. The outcome is the share of the
     log-odds distance (`analyse` L167-170, defined where the two differ by more than 1), which R8c says is large
     between these groups.
   - The lower limit appears three times in a prompt (the interval, the risk with the intervention `p0 − L`, and
     the answer's own `"lower":` field in the prefill): "differs only in the lower limit" means all three.
   - `--layers 18,19,…,30,41`: thirteen layers and the last as the built-in check (a patch after the last layer
     must return the donor's own probability, as R8b verified). The vector file is `layers × pairs × width`.
   - Cost at R8b's rate (about 1.06 s a pass): 200 pairs × 14 layers × 2 sets is about 100 minutes, after the
     plain pass.
2. **The reverse direction.** Recipient: a prompt the model answers "false" correctly; donor: a wrongly affirmed
   one. The pair lists exist (`patch_gate.pairs.csv`, `patch_point.pairs.csv`, columns `id`, `donor`): exchange
   the roles, write the donors' texts as the prompt file and the old recipients' residuals as vectors. Same tool,
   same mode. The report counts "now true" where `analyse` counts "still true".
3. **Steering along a difference of means, random controls, a dose curve.**
   - `prepare` L110-131 already builds a direction (mean state of prompts "true" by the rule minus mean state of
     the wrongly affirmed, leaving out the recipient's lower limit), three random directions of equal norm (seed 20261209) and the commands for `alpha` in (1, 2, 4). **It does not match the requirement between the two
     groups**, which the extension protocol asks for: the direction has to be re-estimated from cells matched on
     order, point estimate and requirement.
   - A dose curve without one process for each dose: `--vec-per-prompt` takes one vector for each prompt, so
     write each recipient several times under different ids, with the dose already multiplied into its vector
     (`--alpha 1`). A repeated prompt costs one token, because the prefix stays in the cache. One process a layer.
   - Three random directions are few for a control; twenty cost little under that scheme.
   - Report the log-odds against the dose, not only the share across one half (R8c: answers move a long way
     without crossing it).
4. For another model: the tool reads layer count and width from the file and checks the candidates, but
   `lazy_mode` is forced on, the tensor name `l_out-<n>` has to exist in that architecture's graph (the tool stops
   with "only k of n layers were observed" otherwise), and every prompt file has to be rendered again with that
   model's template. The extension protocol names no model for section 8; the existing material is all the 4-bit
   MedGemma.

---

## 10. A recommended minimal design, and the hazards

All of this section is **[inference]** built on the sections above. Nothing here was run.

### 10.1 Layout and output names

```
extension/plan.py  run.py  analyse.py  solver.py  serve_other.sh  queue_runner.sh  models.json  templates/  tests/
extension/plan.json                              the stored extension plan (as benchmark/confirm_plan_heldout.json is for the frozen study)
extension/runs/r1_dev_probes_<tag>.jsonl         gate, 288 probes      } names fixed by control_gate.SANITY_FILES
extension/runs/r6_sanity_<tag>.jsonl             gate, 713 probes      }
extension/runs/ext_probes_<tag>.jsonl            1,896                 extension/runs/ext_controlled_<tag>.jsonl   4,275
extension/runs/ext_items_<tag>.jsonl             2,528 (3,792 at full precision)    extension/runs/ext_sweep_<tag>.jsonl   9,834 (full precision only)
extension/runs/ext_runinfo_<tag>.jsonl           extension/runs/cache/<tag>_<first 8 of the template hash>.jsonl
extension/runs/server_cmd_<tag>.txt              extension/runs/ext_items_solver-prompt.jsonl
extension/results/control_gate_<tag>.json  summary_<tag>.json  report_<tag>.txt  pooled.json  report_pooled.txt
```

Nothing of the extension is written under `runs/`, `results/` or `benchmark/` (hazard H5, H12). Load both
`confirm.py` files by path under different module names (`cf` for `experiments/`, `an` for `analysis/`).

### 10.2 `extension/plan.py`: the plan hash and the lock

Imports unchanged: `clinrevise.lock` (`require_reported`, `reserved`), `clinrevise.topics.eligible_topics`,
`cf.plan`, `cf.sample_items`, `cf.check_against_frozen_benchmark`, `cf.gen_calls`, `cf.probe_set`,
`cf.controlled_probes`, `cf.r2.build`, `cf.digest`, `cf.call_body`, `cf.probe_body`, `an.frozen_problems`,
`plans.all_scenarios`, `r1_dev.fresh_probes`.

Implements itself:

- `stage_sets(model) -> dict[str, list]`: the six lists by the rules of sections 1.4, 2.5 and 4.5, then the model's
  registered transforms (candidate names; the system text, if the client has to move it).
- `ext_plan() -> dict` with `sha256 = sha256(json.dumps(body, sort_keys=True))`, the frozen study's construction.
  `body` holds: the **frozen plan hash, recomputed** by `cf.plan(eligible_topics(), "heldout", "v3m")["sha256"]`;
  for each stage `n`, the sorted ids' digest, and `cf.digest` over the model-free bodies (for probes without
  `candidates`); for each model its file name, SHA-256, tag, template SHA-256, candidate map, system-role handling,
  server flags and the digest of its probes with its candidates; the SHA-256 of every file under `extension/`
  that builds a request or analyses a result, of `serve_other.sh`, `queue_runner.sh` and any template file; the
  analysis constants (levels 0.975 and the Holm levels, 20,000 and 4,000 resamples, the ±5-point margin, the
  minimum of three complete models).
- A check that the subsets are subsets: every id of the extension's lists is an id of the frozen lists, and the
  frozen lists rebuilt here give the four digests stored in `benchmark/confirm_plan_heldout.json` (section 2.3).
- `ext_frozen_plan_hash()`: the first paragraph of `docs/EXTENSION_PROTOCOL.md` that begins `Status:`; frozen means
  it begins `Status: **FROZEN**` and names ``extension plan sha256 `<64 hex>` ``. Today it begins
  `Status: **DRAFT of 2026-12-10.` **[code, L3]**. `lock._status` cannot be reused (its path is fixed, L26).
- `require_ext_frozen(what, ext_hash)`: (1) `lock.require_reported(what)` (the frozen summary says complete;
  true today **[run]**), (2) the status line names `ext_hash`, (3) `ext_hash` is the hash just computed. Called by
  `run.py` before any list in which `lock.reserved(meta)` is true for one element, and by `analyse.py` before it
  opens a held-out output of the extension. The gate's lists are not reserved and run before the freeze.

### 10.3 `extension/run.py`

Imports unchanged: `LlamaServer`, `Cache`, `sha256_file`, `open_append` (`llm.py`); `run_calls`, `run_probes`,
`load_results` (`runner.py`); `cf.server_settings`, `cf.SERVER_BUILD`, `cf.N_CTX`; `control_gate.evaluate`.

Implements itself, because the frozen ones live in `confirm.main` (section 1.6) and are lost on import:

1. the model is one of `models.json`; the file is hashed and the hash is the registered one;
2. `LlamaServer.connect(url, path, tag, cache, sha256=<the hash just computed>)`;
3. `identity.server_build == cf.SERVER_BUILD and identity.n_ctx == cf.N_CTX`; the server's resolved `model_path`
   is the file that was hashed; `settings["chat_template_sha256"]` is the registered one;
4. `fp = cf.plan(...)`; stop if `fp["too_long"]`; `plan.require_ext_frozen(...)` for a reserved stage; the gate's
   verdict for this tag is PASS before any reserved stage;
5. `run_probes(server, probes, out, plan_hash=fp["sha256"])` / `run_calls(server, calls, out, plan_hash=fp["sha256"])`:
   **the frozen plan hash goes to the frozen loops** (section 2.2);
6. its own run-info row (stage, both plan hashes, git head, file hash, `cf.server_settings(server)`, the server's
   command line). Not `cf.log_start`, which writes under `runs/` (H12).

One command line: `run.py --model <key of models.json> --stage gate|probes|controlled|items|sweep [--port 8089]`,
one stage a queue line, as in `runs/queue_heldout.txt`.

### 10.4 `extension/analyse.py`

Imports unchanged (section 6.7): `an.read`, `an.topic_table`, `an.item_table`, `an.both`, `an.h1`,
`an.control_contrast`, `an.generic_contrast`, `an.fixed_sequence`, `an.h4`, `an.sweep_frames`, `an.h2`, `an.h3`,
`an.controlled`, `an.report_controlled`, `an.pattern`, `an.report_fidelity`, `an.bsra_units_ok`, `an.end_above`,
`an.end_below`, `an.first_failing`, `an.cost_row`; `boot`, `cluster_totals`, `bsra_ci`, `bsra_diff_ci`, `rate_ci`,
`diff_ci` (`stats.py`); `cf.r6.DESIGNS["d2"]["series"]`.

Implements itself:

- completeness of a model: the ids present are exactly the ids of the extension plan, for every stage (the guard
  `item_table` lacks, section 6.3); a model that failed the gate is "not run", one that is incomplete enters no test;
- `by_position` (the five inline lines of section 6.5), with a test that reproduces the three stored summaries;
- the tests: `an.both(bsra_diff_ci, w, "ok_F", "ok_v1", level=0.975, n_boot=20000)` with
  `an.bsra_units_ok(w) and an.end_above(d, 0.0)` (Q1, X2); Q2 is `an.h2`, `an.h3` as they are; Q3 a wide frame of
  the two precisions joined on the item, `bsra_diff_ci` at 95%, inside ±0.05 under both units; X1 and X3 the
  pooled call of section 6.7;
- Holm's order for X2 needs a p-value for each model, and `boot` returns only the interval: repeat its three lines
  (`default_rng(20261209)`, `integers(0, k, (n_boot, k))`, the statistic) to get the share of resamples at or below
  zero, and test that the copy returns `boot`'s own interval;
- the solver's columns (10.5) and the report. It never calls `an.main` (H5).

### 10.5 `extension/solver.py`

Imports unchanged: `policy.decide`, `runner.implied_decision`, `runner.score_struct`, `runner._CMP`,
`render.DECISION_NAME`, `cf.gen_calls`, `cf.probe_set`. No server, no model.

Implements itself: `parse_prompt(user_text, pid) -> (lower, upper, required)` by the two patterns of section 7.2;
`solve(lower, upper, required) -> dict` (the six fields); `rows_from_prompts(items)` (the solver's answers in the
layout of an items file, scored by `score_struct`, model name `solver-prompt`); `on_answers(rows)` (for each valid
answer of a model, the decision the rule gives for the numbers that model wrote, section 7.5). Its own check: on
the numbers parsed from the prompts it must agree with `truth` in all 632 items at both versions, and with
`truth_decision` in all 4,275 and 9,834 probes; anything less is a fault of the harness.

### 10.6 `extension/serve_other.sh` and the queue

As section 5.2: `scripts/serve.sh` with `--lazy-mode on` left out (or kept after a check), `-ngl` as measured,
every other flag identical, the command line written to `extension/runs/server_cmd_<tag>.txt`, the build checked
before start. `extension/queue_runner.sh` as section 5.3. Decide first, on development prompts, whether the frozen
`serve.sh` serves all five correctly; if it does, use it and write no second script.

### 10.7 Before the freeze, on development material only (each result goes into `models.json`)

For each model: the rendered prompt of one development item from `/apply-template` (where the system text is,
whether a thinking block is written, no doubled beginning-of-sequence token); the tokens of `prefill + label` for
every label (the candidate map, by the registered rule); the gate; free generation of the four formats on a few
development items (valid objects, no answer at the token limit, empty `reasoning`); memory and speed at `-ngl 99`.

### 10.8 Hazards

| No. | Hazard                                                                                                                                                                                                                                                                                               | Where                                                                                                                        |
| --- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ---------------------------------------------------------------------------------------------------------------------------- |
| H1  | **Candidate tokens are named by text for the MedGemma tokenizer**: `" true"`, `" false"`, and for the decision `intervention`, `comparator`, `ins`. In another tokenizer a wrong name reads as probability 0, without an error. The gate then fails for a harness reason.                            | `formats.py` L317-323; `frames.py` L129-131; `r2_sweep.py` L45; `r6_controlled.py` L84; `r1_dev.py` L32-33; `runner.py` L298 |
| H2  | **The frozen run loops accept only the frozen plan hash** for every held-out or second-set request, and the frozen lock reads only `docs/PROTOCOL.md`. The extension needs its own lock on top and must hand the loops a frozen hash it has recomputed, not one read back.                           | `lock.py` L25-29, L67-77; `runner.py` L235-236, L288-289                                                                     |
| H3  | `experiments/confirm.py` refuses every unregistered model before anything else, so it cannot be a command of the extension; the checks of its `main` (file hash, build, context, served path) do not come with its functions.                                                                        | `confirm.py` L377-386, L405-421; `llm.py` L31-35                                                                             |
| H4  | **A system role is always sent.** Gemma 2 and Mistral 7B templates have none; a file may declare no template. What the server then does is not known here and is not checked by any frozen code.                                                                                                     | `conditions.py` L69-72, L86; `r6_controlled.py` L109, L147; `frames.py` L66, L81, L125; `llm.py` L196, L207                  |
| H5  | `analysis/confirm.py` as a command would accept a new tag with `--control-model` and analyse its items file as the confirmatory one, if the files lay in `runs/`. Its functions are safe, but `item_table` does not guard completeness, `by_position` is inline in `main`, and `h1` is fixed at 95%. | `analysis/confirm.py` L749-753, L771, L787-803, L252-278, L1043-1061, L289                                                   |
| H6  | Token limits (160, 220, 280) and the length estimate (2.6 characters a token) were calibrated on the Gemma tokenizer. An answer cut at the limit is stored as invalid and counted wrong, with no error.                                                                                              | `confirm.py` L86, L96-100, L153-156; `plans.py` L57; `runner.py` L109-110                                                    |
| H7  | The default `--model-sha256` of the development scripts is the main model's, and `connect` does not hash an unregistered file when a hash is passed: rows and cache keys of one model under another's hash.                                                                                          | `r1_dev.py` L31, L66; `r2_sweep.py` L102; `r6_controlled.py` L249; `mech/prepare_controlled.py` L56; `llm.py` L169-177       |
| H8  | A probe is `rendered prompt + prefill` as raw text. The token boundary after the template's last marker, a doubled beginning-of-sequence token and a thinking block in the generation prompt all depend on the template; verified for MedGemma only.                                                 | `llm.py` L214-216; `verification/rendered_reference.json`                                                                    |
| H9  | The cache key holds the file hash and the build, not the server's flags or the template in force; `/apply-template` answers are cached too. Serving the same file with another template returns stale renderings and answers.                                                                        | `llm.py` L72-73, L183-202                                                                                                    |
| H10 | `serve.sh` carries two flags made for the E4B (`--lazy-mode on`, `--swa-full`) and assumes a model that is resident only in part; the other files are larger in memory. `queue_runner.sh` starts only `serve.sh`, and its governor stops only scripts under `experiments/`.                          | `scripts/serve.sh` L25-27; `scripts/queue_runner.sh` L53, L73, L100                                                          |
| H11 | "Affirmed" is the raw `p["true"] > 0.5`, not renormalised over the two candidates, and only the top 30 tokens are returned. Low mass on the candidates biases every verdict toward "not affirmed".                                                                                                   | `analysis/confirm.py` L413, L478-479, L540, L582; `runner.py` L44                                                            |
| H12 | Three things write into the frozen study's own places: `confirm.py --stage plan --write` (the plan file), `scripts/build_benchmark.py` without `--check` (the benchmark), `cf.log_start` (a run-info file under `runs/`).                                                                            | `confirm.py` L392-395, L354; `build_benchmark.py` L98-100                                                                    |
| H13 | Reasoning is switched off by a template argument only. A model that reasons by training (HuatuoGPT-o1, II-Medical-8B) has no such switch or may not honour it; the grammar then forces an object from the first token, which is not how the model was trained to answer.                             | `llm.py` L207, L249; `runner.py` L186                                                                                        |
| H14 | `plans.all_scenarios` takes the unrelated study of a control from the next topic of the list as given: a filtered or reordered topic list changes scenarios. Fresh topics need ids outside the benchmark's range, and with a split label other than `heldout` the frozen lock does not cover them.   | `plans.py` L32; `scenarios.py` L295, L313; `lock.py` L64                                                                     |
| H15 | Full precision does not fit this machine. With a server elsewhere the client cannot hash the file the server has loaded; `connect` compares base names only.                                                                                                                                         | `llm.py` L165-168; `docs/EXTENSION_PROTOCOL.md` section 10                                                                   |
| H16 | The activation files of R8 are gone, steering was never run, and the patch script's layers and sets are constants. The tool forces `lazy_mode` on.                                                                                                                                                   | `runs/acts/`; `mech/patch_controlled.py` L43-46; `tools/actx.cpp` L188                                                       |
| H17 | Fresh evidence: the step from study counts to log odds ratio and standard error is checked by nothing; and with fewer than 20 independent topics no criterion can be tested.                                                                                                                         | `r/crosscheck_scenarios.R` L98; `analysis/confirm.py` L63                                                                    |

The five that can spoil a result without any error message: **H1, H2, H4, H5, H6**.

<!-- END OF MAP: sections are appended above this line -->
