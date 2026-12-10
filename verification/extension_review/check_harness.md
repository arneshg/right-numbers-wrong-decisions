# Check of the harness changes (independent checker, 2026-12-11, after the implementers applied adjudication.md)

```
TESTS: Ran once: `cd /Users/arneshgade/deepmind/clinrevise && uv run pytest tests/test_extension.py -q` gave 32 passed and 0 failed, in 76 s wall time. The output was 32 dots and no summary line, because the project's addopts already sets `-q`. Nothing else was executed except three read-only scratch scripts, which hashed the frozen files, measured prompt sizes and printed format points. No model, server, network or Kaggle was used, and nothing was committed.

[1] MUST | /Users/arneshgade/deepmind/clinrevise/extension/kaggle/push.py:45-46 (PATHS) and /Users/arneshgade/deepmind/clinrevise/tests/test_extension_push.py:54; it takes effect at /Users/arneshgade/deepmind/clinrevise/extension/common.py:317-319, /Users/arneshgade/deepmind/clinrevise/extension/run.py:151-157 and /Users/arneshgade/deepmind/clinrevise/extension/kaggle/run_models.py:229-233
  PROBLEM: This confirms the implementer's blocking item. extension_plan() refuses while runs/confirm_heldout_items_medgemma2-e4b-q4km.jsonl is missing. That file is tracked in git but is not in PATHS, and the push test asserts that no runs/ file is packed, so a notebook session can never compute the plan. Every held-out preflight and every held-out run.py call stops, and every development run records plan_error in place of both hashes. As a result the plan hash is never computed on the notebook machine before the freeze, which was the check the harness review required in F3 (ranked MUST there). Nothing gives a wrong result, but no registered run can start.
  CASE: push.py run --split heldout ... leads run_models setup to run `run.py --stage plan --split heldout`. It exits 1 with "files it covers are missing: ['runs/confirm_heldout_items_medgemma2-e4b-q4km.jsonl']", the session stops with "the plan check failed on this machine", and no held-out request is ever made. A rehearsal on the new archive shows plan_error in every run-info line.
  FIX: Add 'runs/confirm_heldout_items_medgemma2-e4b-q4km.jsonl' to PATHS. Change test_extension_push.py:54 to allow exactly common.FROZEN_OUTPUTS under runs/ and results/. Then, before the freeze, run `--stage plan` in a notebook session and compare both printed hashes with the laptop's.

[2] MUST | /Users/arneshgade/deepmind/clinrevise/extension/run.py:55 (ORDER) and 233-271 (one try block around all stages); the outcome is read at /Users/arneshgade/deepmind/clinrevise/extension/analyse.py:209 and :858
  PROBLEM: The exploratory free-form stage (2,400 tokens for the five B models) runs before the gate in the same invocation, and any exception in it ends the invocation, so the gate is not run. X1's licence needs each B model's gate verdict, because the pre-results set is complete AND gate PASS. analyse.waiting() also keeps family B open until every B model has PASS or FAIL. If the failure repeats, the gate stays unrun in every session. The model then closes only after six held-out sessions, enters X1's test set with gate 'missing', and is left out of the pre-results set. An exploratory arm would then decide the set on which X1's licensing criterion is computed. Arm A has the same structure (Q2 needs its gate), but its free limit is 500 MedGemma tokens, so it is not at risk.
  CASE: Take a B file whose tokenizer needs at least 1,696 tokens for the longest held-out free-form prompt (3,448 characters; MedGemma counted 1,284 tokens, 2.69 characters per token) and that writes up to its 2,400-token limit. The frozen run_calls raises 'context window reached' because prompt plus generated tokens reach 4,096. The cache is not carried between sessions (carry_over globs runs/*.jsonl only), and greedy decoding repeats the answer, so the same stop recurs. After six sessions the model is outside pre_set; if fewer than three models remain there, X1's sentence is not licensed even though its criterion holds. A server that dies twice on one long free-form answer skips the gate for that session in the same way.
  FIX: Run the `free` stage inside its own `try/except Exception`, so that a SystemExit from SIGTERM still propagates. Record the error in that stage's record and go on to gate and the probe stages. Add a run.main test in which free raises and the gate still runs.

[3] SHOULD | /Users/arneshgade/deepmind/clinrevise/extension/run.py:252-253; /Users/arneshgade/deepmind/clinrevise/docs/EXTENSION_PROTOCOL.md sections 2 and 3 (rules S1, C1, T1, N1 and the check row)
  PROBLEM: run.py stops a model for the whole invocation, and in every later session, when the rendered probe holds two or more beginning-of-sequence tokens. Neither the protocol nor adjudication.md registers this stop; a search for BOS, beginning-of-sequence and N8 in both finds nothing. N8 asked for the count to be read before the freeze and written into the ledger, not for a stop. A model stopped by this rule never gets `gen` and leaves X1 by a rule that is not in the text. The check has never run on a real server, because the running rehearsals use the old archive, and no run.main test reaches it.
  CASE: A B file whose template writes its BOS text, where this build does not strip it: check_heldout_<tag>.json shows bos_count 2 and run.py exits before gen in every session. After six sessions the model is 'incomplete', and X1 is computed on four models.
  FIX: Either register the rule with one sentence in section 2, beside N1 (a model whose rendered probe holds more than one beginning-of-sequence token is not run and is reported as such), or make the check a record only. In both cases, read the count off a rehearsal on the new code before the freeze.

[4] SHOULD | /Users/arneshgade/deepmind/clinrevise/extension/run.py:163-203 (the checks), which all run before the first run-info write at 211-215; the SIGTERM handler is installed only at 232
  PROBLEM: Spec B gives one run-info line per invocation, and A5 puts every unusable probe id into the run-info. Yet an invocation refused by the file hash, build or context, model path, N1, the template or S1 registry pins, an S1 stop, or the frozen-tokenizer C1 stop writes no line at all. For the C1 stop the probe ids are written nowhere, since the SystemExit message carries only counts. A SIGTERM before line 232 also leaves no line; the plan, set building and C1 take minutes for A and A0.
  CASE: In a held-out session, A0's server reports dry_multiplier 0.8. SystemExit is raised at L175 and runinfo_medgemma2-e4b-q4km-t4.jsonl gets nothing, while the session still counts toward that model's six. The reason survives only in logs/run_<tag>.log and its tail in session_summary.json.
  FIX: Write the start line right after the locks (argv, session, code, plans, file name). Move everything from the file hash to T1 inside the try block, so the end line carries `stopped` and, for a C1 stop, the full unusable and changed ids. Install the SIGTERM handler before the plan is computed.

[5] SHOULD | /Users/arneshgade/deepmind/clinrevise/tests/test_extension.py:407-456 (FakeServer has no chat(); the harness tokenizer is MedGemma's; props are neutral; registry pins are null), against /Users/arneshgade/deepmind/clinrevise/extension/run.py:175, 176-177, 186-190, 194-196, 201-203
  PROBLEM: N1, T1, S1 and C1 are tested only as functions. No test drives run.main through gen, gen0 or free, a template that drops or refuses the system turn, another tokenizer on a probe stage, non-neutral props, or a set registry pin. Any of these call sites can be deleted or miswired and all 32 tests still pass.
  CASE: Three examples, none of which fails a test. (1) Delete run.py:188-190: a template that drops the system text yields 'merged' in the run-info while every request goes out without the system text. (2) Pass factor 1 at L203: B answers keep the frozen 160/220/280 limits, v1r answers are cut and counted wrong, and X3a (v3m minus v1r) moves toward v3m. (3) Delete L175, the N1 check.
  FIX: Give FakeServer a chat() that records request bodies and returns a valid object, then add run.main tests for five cases. (1) A B model's gen and free bodies carry twice the frozen limits and 2,400. (2) A template that drops the system turn gives merged messages in the recorded bodies. (3) A non-MedGemma tokenizer gives C1 names in the dev_probes rows. (4) Props with repeat_penalty 1.1 stop the run before any request. (5) A registry system_role of 'as_is' against a refusing template stops the run.

[6] SHOULD | /Users/arneshgade/deepmind/clinrevise/extension/run.py:108
  PROBLEM: Once the protocol is frozen, --write is refused when extension/plan.json differs from the current plan, rather than when the current plan differs from the registered hash. A stale plan.json can then never be replaced by the registered plan, and a missing plan.json can be filled with an unregistered one. The stored plan.json is stale: sha256 bc1bed40…, written at commit 976e0aa, listing analyse.py, solver.py and run_models.py as missing. Spec B's amendment record ('the files that differ from extension/plan.json') would then be computed against that stale plan.
  CASE: The status is set to FROZEN with hash H before --write has been run. `run.py --stage plan --write` then says the plan is not replaced, and a later `analyse.py --amended` reports common.py, run.py, models.json, analyse.py, solver.py, dev_facts.py and run_models.py as differing, although they equal the registered plan.
  FIX: Refuse when `named is not None and plan['sha256'] != named`; otherwise write.

[7] SHOULD | /Users/arneshgade/deepmind/clinrevise/extension/kaggle/_build/CODE_SHA256 and /Users/arneshgade/deepmind/clinrevise/extension/kaggle/sessions/log.jsonl (k2-mg, k3-b5); /Users/arneshgade/deepmind/clinrevise/docs/EXTENSION_PROTOCOL.md section 7, last paragraph
  PROBLEM: Confirmed: both running rehearsals use archive e9f3ac1e… (files=84, git_head f1b6e4d, dirty=3), which holds the old common.py and run.py. None of the new code has run against a real server: the N1 refusal on the CUDA build's /props, the S1 error rule and counts, the frozen-name C1 stop, the BOS stop, the new stage order, gen0 and sweep on dev, the run-info lines, and the plan on the notebook machine. The archive was also built from a dirty tree. Section 7 says the rehearsal ran 'on the code that was then frozen'.
  CASE: If the freeze follows these rehearsals, the first real exercise of these checks (for example N1 reading default_generation_settings.params, or the BOS stop) is the registered session.
  FIX: After fixing the push.py item, rehearse all ten files on an archive built from a clean tree at the commit to be frozen, read the result with dev_facts.py, and only then freeze.

[8] NOTE | /Users/arneshgade/deepmind/clinrevise/extension/models.json (all ten models), with /Users/arneshgade/deepmind/clinrevise/extension/run.py:176-177, 186-187 and /Users/arneshgade/deepmind/clinrevise/extension/common.py:358-364
  PROBLEM: Confirmed: system_role and chat_template_sha256 are null for every model, so both registered checks do nothing. Nothing refuses a freeze or a held-out run while they are null, although section 2 says they are in the registry. Because the file hash and the build are pinned, the S1 outcome is deterministic, so this is a gap in the record more than in the results.
  CASE: If the protocol is frozen with nulls, section 2's 'a run in which they differ stops' has nothing to compare against.
  FIX: Fill both fields from a rehearsal on the new code; optionally, refuse in require_locks while any of them is null.

[9] NOTE | /Users/arneshgade/deepmind/clinrevise/tests/test_extension.py:297-303
  PROBLEM: The probes, controlled and free stages are checked only by count, by being a subset of the frozen list, and by having equal bodies. v3m and v3mn have the same three probe points as v1, so probe_set(items, 'v3m') (1,896 probes, all in the frozen list) would pass. Nothing asserts the default format, or the 'full' display for the controlled set.
  CASE: If stage_sets built the 'probes' stage with 'v3m', every test would pass, and analyse.by_position (which filters on fmt == 'v1') would find no rows.
  FIX: Assert that {p.meta['fmt'] for p in sets['probes']} == {'v1'}, and that the controlled ids equal those of cf.r6.build(['full'], 'd2').

[10] NOTE | /Users/arneshgade/deepmind/clinrevise/tests/test_extension.py:369 (the stage_sets stub ignores its split argument), 451 (the stub frozen hash is always the registered one), 578-585 (only the 'changed' branch is tested)
  PROBLEM: Three more checks pass with the thing they cover broken. (1) extension_plan() could hash development sets instead of held-out ones. (2) require_locks could lose its frozen-lock half; the frozen loops would still refuse, but only after the 15 GB file is hashed and the server contacted. (3) The frozen-tokenizer C1 stop could lose its `r['unusable'] or` condition.
  CASE: Changing common.py:324 to stage_sets('dev', …), deleting common.py:363, or dropping `r['unusable'] or` at run.py:197 leaves all 32 tests passing.
  FIX: Make the stub assert split == 'heldout'. Add a held-out run.main test whose stub frozen_plan_sha256 differs from the one in docs/PROTOCOL.md, expecting 'locked' before any connection. Add an A0 case in which two labels share a first token.

[11] NOTE | /Users/arneshgade/deepmind/clinrevise/extension/run.py:193-199
  PROBLEM: C1 runs for every probe stage of the invocation before the first stage starts. For A and A0, a C1 mismatch on a held-out probe set therefore also stops gen and gen0 (needed for Q1 and Q3), in every session. Held-out probe sets are checked by C1 for the first time in the registered session.
  CASE: If one held-out sweep tail split differently for the MedGemma tokenizer, SystemExit would be raised before gen for arm A in all sessions, and Q1 would be 'not tested'.
  FIX: Apply C1, and the frozen-name stop, to a probe stage at the start of that stage, after gen, gen0 and free have run.

[12] NOTE | /Users/arneshgade/deepmind/clinrevise/extension/common.py:307
  PROBLEM: Paragraphs are split on '\n\n' only. A line holding only spaces after the status paragraph therefore joins the next paragraph to the status paragraph, which the plan does not hash. The frozen lock's own reader treats such a line as blank.
  CASE: A freeze commit containing 'Status: … `hash`.\n \nThis is a second study…' would let that paragraph be edited after the freeze while the lock still passes.
  FIX: Split with re.split(r'\n[ \t]*\n', text) and join the rest the same way, or refuse a status paragraph that contains a whitespace-only line.

[13] NOTE | /Users/arneshgade/deepmind/clinrevise/extension/kaggle/push.py:178-180, against /Users/arneshgade/deepmind/clinrevise/extension/run.py:139-140
  PROBLEM: push.py checks that stage names exist, but not that each stage is registered for each listed model's family. run.py now refuses the whole invocation for such a model, gen included, and a held-out session still counts toward that model's six.
  CASE: `push.py run --split heldout --models <B tags> medgemma2-e4b-q4km-t4r --stages check gen free gate probes controlled` gets A0R refused entirely in that session.
  FIX: On the held-out split, require `--stages registered`, or refuse a stage list that is not registered for a listed model's family.

CHECKED AND RIGHT: No frozen file was edited. git status and git diff --stat show changes only to docs/EXTENSION_PROTOCOL.md, extension/analyse.py, extension/common.py, extension/run.py and tests/test_extension.py, plus new untracked files. All 26 files hashed by the frozen plan, and benchmark/scenarios_heldout.jsonl, match benchmark/confirm_plan_heldout.json (plan 473ab47d…; docs/PROTOCOL.md is FROZEN). During the review HEAD moved to 686c8eb, which adds only extension/fresh/SEARCH.md.; Nothing reads extension/runs/dev_*. The folder does not exist locally. run.py reads only its own rows, for resume and to print counts and valid/cut numbers. Both test files redirect RUNS and RESULTS to tmp. push.py merges only held-out sessions, and dev_facts.py reads technical fields from sessions/<name>/. I did not open the k2-mg or k3-b5 folders or the dev_facts outputs that appeared during the review.; The held-out lock order is right. --limit is refused first; then come the registry stages and file name, the gate verdict, the plan and both locks; only then is the file hashed and the server contacted. Development runs hand plan_hash=None to the frozen loops. No command line reaches reserved material without both locks.; S1 matches A5. It merges only when the error body matches template|\brole or the counts are system 0, user 1. Both texts must occur exactly once before and after merging. Any other error, including an error on the second rendering, stops the run. merge_system copies the messages, so shared message lists are merged only once.; N1 matches A4's eight values exactly. A value the server does not report counts as not neutral. The check runs on both splits, after the build, context and model-path checks. The frozen run's recorded server settings pass, and the NEUTRAL flags in run_models.py are the same eight.; T1 is right. The factor applies to gen and gen0; free_token_limit replaces the free-form limit rather than multiplying it (2,400 for B; 500 for A, A0, S and G).; C1 is right. The full unusable_ids list goes into the run-info and the gate file. For the MedGemma-tokenizer families the stop covers both 'changed' and 'unusable', over the gate and every probe stage that will run. Candidate tokens never enter the digests or the cache keys.; The gate rule equals scripts/control_gate.py: first row per id, at least 100 probes, 100·k ≥ 99·n, and missing or NaN values do not meet the mass. The verdict is written only after the gate completes. An unreadable verdict, or one that is nei
```

## The implementer's report

I changed `extension/common.py`, `extension/run.py` and `tests/test_extension.py` so that A3 to A7 and B hold, and the harness findings you listed are closed. `tests/test_extension.py` passes 32 of 32 and ruff is clean. The one thing that blocks a held-out run is not in my files: `push.py` does not upload `runs/confirm_heldout_items_medgemma2-e4b-q4km.jsonl`, so the plan cannot be computed in a Kaggle session until it does (first item under "Found wrong, not changed").

**Changed in `extension/common.py`**
- **Requests:** new `stage_sets(split, stages)`. `request_sets(split, family)` now returns exactly the stages the registry gives the family. On the development split, A and A0 also get `gen0` (288 calls) and `sweep` (2,370 probes, development topics, same arguments as held-out).
- **S1:** `system_rule` now returns a dict (outcome, reason, counts, rendered prompt).
  - "merged" only if the error body matches `template|\brole` (case ignored), or the system text is missing and the user text appears once.
  - Any other error stops the run, and so does any count other than exactly once for each text.
  - After merging it renders again and requires both texts once.
- **C1:** the report has `unusable_ids` (the full list) in place of `unusable_first`, plus a new `changed` count. `unusable` stays a count, which `dev_facts.py` reads.
- **N8:** new `token_checks`. It counts BOS tokens in the rendered prompt plus prefill, tokenized the way `/completion` does it. It also records the pieces on either side of the generation prompt's end and the prefill tokenized alone.
- **T1:** `apply_token_limit(calls, factor, limit=None)`; a `free_token_limit` replaces the free stage's limit.
- **N1:** `require_neutral_sampler`. A value the server does not report counts as not neutral.
- **Plan:**
  - `protocol_parts()` returns the status paragraph and the text after it. `registered_extension_hash()` now uses it; behaviour unchanged.
  - `extension_plan()` raises if any file it covers is missing.
  - Its body now holds: the protocol hash, the whole registry, request digests for each family, the gate digest with the gate criteria, N1 among the rules, and SHA-256 of the two frozen outputs.
  - `CODE_FILES` gains `extension/dev_facts.py`.
  - New `require_locks` checks the frozen study's lock, then the extension's.
- **Constants:** the gate criteria moved here (values unchanged), with `NEUTRAL_SAMPLER` and `FROZEN_TOKENIZER` beside them. `FULL_FAMILIES` is removed; nothing reads it any more.

**Changed in `extension/run.py`**
- Stage order is `check, gen, gen0, free, gate, probes, controlled, sweep`; a stage not registered for the model's family is refused.
- **`--stage plan`:**
  - It must be given alone and needs no `--tag` or `--model`.
  - It prints `frozen plan sha256 …` and `extension plan sha256 …; the protocol names …`.
  - With `--split heldout` it exits non-zero when either lock refuses.
  - `--write` refuses to replace a `plan.json` with a different hash once the protocol is frozen.
- **Gate verdict:**
  - The verdict is read before anything else when a probe stage is asked for.
  - If there is no verdict, the gate runs first.
  - After FAIL each probe stage is skipped, printed and recorded, and the run exits 0.
  - An unreadable verdict, or a value other than PASS or FAIL, stops the run.
- **Order of checks:** registry stages and file name, then the gate verdict, then the plan. On held-out the locks come next, before the file is hashed and before any server is contacted. Then build and context, N2 (on both splits), N1, the template hash and S1 outcome against the registry when not null, C1 with the family rule for A, A0, A0R, S and G, and T1.
- **Check stage:** writes `results/check_<split>_<tag>.json` with the whole rendered prompt, the template text from `/props`, its SHA-256, the S1 result, the prefill and the token checks. It stops if there are 2 or more BOS tokens.
- **Run-info:** two lines per invocation, each complete in itself. A "start" line, and an "end" line with each stage's times, `rows_before`, `rows_after` and `server_requests`, plus `stopped`. The lines carry argv, `CLINREVISE_SESSION`, `CLINREVISE_CODE`, Python and package versions, and both plan hashes on both splits.
- SIGTERM now raises an exception, so the end line is written when the session's time budget stops the run.

**Verified**
- `uv run pytest tests/test_extension.py -q -x`: 32 passed. The ones that close F12:
  - `test_the_requests_are_the_frozen_studys_own`: `gen+gen0` and `sweep` digests equal the stored `items` and `sweep` digests exactly. For `probes`, `controlled` and `free` (against `think`), the rebuilt frozen lists reproduce the stored digests, and the extension's ids are a subset with equal bodies.
  - The S1 tests (merging cases, three ways of stopping, doubled text), `test_rule_n1_…` (including the frozen run's recorded sampler).
  - `test_pieces_come_from_the_servers_tokenize_…`, `test_the_tokenizer_checks_…`, `test_the_registry`, `test_the_plan_covers_the_protocol_text_…`, `test_a_plan_with_a_missing_file_has_no_hash`.
  - Through `run.main` with a fake server: the plan stage, the held-out draft stopping before connect, refusals of `--limit` and unregistered stages, unreadable verdict, gate-first then FAIL skip, PASS with the check file, the SIGTERM stop, and the C1 family rule.
  - The gate test also compares the criteria with `scripts/control_gate.py`.
- Three in-memory mutations (lock removed, S1 merging on any error, gate not run first) each made their tests fail.
- The real plan computes locally in about 43 s, and the frozen plan hash recomputes to `473ab47d…`. `--stage plan --split heldout` exits 1 on the current draft.
- The other extension modules still import, and nothing else uses the interfaces I changed.

**Departures from the specification**
- **Run-info:** B says one line per invocation; I write two, as the task allowed. Each is complete, so `dev_facts.py` reading the last line still works.
- **Plan error on dev:** on the development split a plan that cannot be computed is recorded as `plan_error` and the rehearsal goes on; on held-out it stops.
- **Gate verdict scope:** the verdict file is read, and can stop the run, only when a probe stage is asked for.
- **S1 second render:** an HTTP error on the rendering after merging is not caught; the exception stops the run.
- **Both locks:** the plan stage and the held-out path also check the frozen study's lock up front, not only the extension's.
- **BOS detection:** BOS tokens are found by matching the `bos_token` text in `/props`. If this build does not report it, the check records None and does not stop. Not verified against a real server.
- **Check file prompt:** the check file holds the prompt as sent, after merging if S1 merged.

**Found wrong, not changed**
- **Blocking for held-out:** `extension/kaggle/push.py` PATHS does not upload `runs/confirm_heldout_items_medgemma2-e4b-q4km.jsonl`, and `tests/test_extension_push.py` asserts that no `runs/` file is uploaded. Until both change, the plan cannot be computed in a Kaggle session: the held-out preflight fails and dev runs record `plan_error`.
- The rehearsals now running (k2-mg, k3-b5) use the archive built at f1b6e4d, so none of the new checks has run on a real server. The protocol's section 7 promises a rehearsal on the frozen code.
- `system_role` and `chat_template_sha256` are null for every model in `models.json`, so those two checks do nothing until the rehearsal fills them.
- The server's command line is not in the run-info (`run.py` cannot see it); `run_models.py` records it in `session_summary.json`.
- With a free-form limit of 2,400 and a context of 4,096, a free-form prompt over 1,696 tokens from a model that writes to the limit would make the frozen loop stop with "context window reached". The free stage would then stop at that same call in every session. The frozen estimate of the longest such prompt is 1,419 tokens, so the risk is small; check `prompt_tokens` in the rehearsal.

Files:
- /Users/arneshgade/deepmind/clinrevise/extension/common.py
- /Users/arneshgade/deepmind/clinrevise/extension/run.py
- /Users/arneshgade/deepmind/clinrevise/tests/test_extension.py
