# Adjudication of the three reviews (2026-12-11, 02:45), and the specification that follows from it

Every finding of `notes_statistics.md` (F1 to F12), `notes_harness.md` (F1 to F13, N1 to N9) and `notes_validity.md`
(V1 to V13) is accepted unless this file says otherwise. This file fixes the decisions, so that the protocol text,
the harness and the analysis say the same thing. Where a choice was open, the one that cannot favour a positive
result was taken (a tightening, or the pre-results wording read strictly).

The first rehearsal session (`k1-dev`) died in set-up from harness F6 before any model was served; nothing of it
exists. Two development sessions are running now on corrected session code (`k2-mg`, `k3-b5`).

## A. Decisions on the design

**A1. Levels and order.** Two families, each a fixed sequence; a step is tested only if every step before it was
confirmed, otherwise it is "reported without a test". "One-sided 1.25%" = the lower end of a 97.5% percentile
interval, 20,000 resamples, under both units of inference.

- Family A: Q1 (A's BSRA v3m minus v1, lower end above zero) -> Q2 (frozen H2 and H3 on A's sweep, by the frozen
  functions and their frozen level, each one-sided 0.625%; Q2 is confirmed only if both are; without gate PASS for
  A and a complete sweep Q2 is "not tested" and the sequence stops) -> Q3 for v1 -> Q3 for v3m.
- Q3 for a format: the 97.5% interval (not 95%; a tightening) of the paired BSRA difference lies inside -5 to +5
  points under both units, for A minus the frozen study's stored rows AND for A minus A0 (a second tightening).
  Decided by the same rule as the frozen study's own margin criterion (H5 (ii) in `analysis/confirm.py`: unit
  minimum, and the exact rule when no item differs), at level 0.975. If A0's `gen` is not complete: "not tested".
  The 95% intervals and the share of items with the same decision are reported beside it as description, for
  A minus frozen, A minus A0, A0 minus frozen, A0R minus A0.
- Family B: X1 -> X2 -> X3a (v3m minus v1r) -> X3b (v3m minus v3mn). The pre-results order is kept and read
  strictly: X2 is Holm over the m models that entered X1, at 1.25%, p = share of resamples at or below zero, the
  larger of the two units; each model in which Holm rejects has its sentence licensed (if X1 was confirmed);
  "X2 confirmed" means Holm rejects in every one of the m models, and only then is X3a reached. X3a/X3b that are
  not reached are still reported with their intervals, marked "not tested".
- X3a not confirmed: "less accurate" if the upper end of the same 97.5% interval is below zero under both units,
  otherwise "not distinguished" (computed and stored, not left to the reader).
- X1's set: all B models whose `gen` is complete (the test). The pre-results definition (complete AND gate PASS) is
  computed beside it, and X1's sentence is licensed only if the criterion holds on both sets and the second set
  has at least three models too. X2, X3 use the first set; the second set's numbers are reported as description.
- Unit minimum (`an.bsra_units_ok`) is applied before every test of both families, on the shared item table.
- A NaN p-value or interval end is never passed over: it makes the entry "not tested (not computable)".
- Per-model flags for contrasts that are not registered tests (B models: v3m minus v1r, v3m minus v3mn, and the
  unadjusted v3m minus v1) are stored under a key that says "description, not a test".

**A2. Completeness, sessions, no interim looks.**

- What each statement needs: Q1, X1, X2, X3: the model's `gen` stage complete (2,528 answers). Q2: gate PASS for A
  and `sweep` complete (9,834). Q3: `gen` of A and of A0 complete. Pattern verdict of a model: gate PASS and
  `probes` (1,896) and `controlled` (4,275) complete, else "not run (gate)" or "incomplete". Free-form arm: `free`
  complete (60). `gen0` is needed by nothing but its own description.
- A session is one notebook run started by `extension/kaggle/push.py`; a held-out session is written to
  `extension/kaggle/sessions/log.jsonl` when it starts. It counts for a model if the model is listed in it. Rows
  carry over from one session to the next; no stored row is replaced.
- A model is closed when its registered stages are complete, or it has been listed in `MAX_SESSIONS = 6` held-out
  sessions, or it is named in `extension/kaggle/sessions/closed.json` (`{tag: reason}`; "not run": file not
  fetched with its hash, or server not up, in two sessions).
- `analyse.py --split heldout` computes nothing about outcomes of a family while a model of that family that the
  statement needs is neither complete for it nor closed. Family B is ready when every B model has `gen` complete
  or is closed. Family A is ready when A has `gen` complete and (`sweep` complete or gate FAIL), or is closed, and
  A0 has `gen` complete or is closed. Until then the output for that family is `{"status": "open", "waiting":
[...]}` and no per-model outcome of that family is written. `--status` prints rows per stage and nothing else.
- Fewer than three B models with `gen` complete after closure: X1 not tested, family B descriptive.

**A3. The gate.** Text: no hypothesis of family B uses a probe; in family A, Q2 and the pattern verdict do. In
`run.py`: a probe stage with no gate verdict runs the gate first (it is development material); verdict FAIL skips
the probe stages with a recorded line and exit code 0; a verdict file that cannot be read is an error.

**A4. Greedy decoding pinned (rule N1).** The session script starts every server with the neutral sampler values
as flags. `run.py` refuses every stage on both splits unless `/props` reports repeat_penalty 1.0,
presence_penalty 0, frequency_penalty 0, dry_multiplier 0, typical_p 1.0, xtc_probability 0, dynatemp_range 0,
mirostat 0.

**A5. Rules S1, C1, T1.** S1: "merged" only if the server's error names the template or the role, any other error
stops the run; each of the two text slices must occur exactly once in the rendered prompt, before and (if merged)
after merging; the whole rendered development prompt and the template text go into the check file. The registry
gets, per model, `system_role` and `chat_template_sha256` from the rehearsal; when they are not null a run whose
outcome differs stops. C1: every unusable probe id is written to the run-info; for families A, A0, A0R, S, G (the
MedGemma tokenizer) the rule must give back the frozen names on every probe, else stop. T1: unchanged; a model
may carry `free_token_limit` (2,400 for the five B models, the frozen study's limit for reasoning answers), which
replaces the limit of the `free` stage only.

**A6. Stage order** `check, gen, gen0, free, gate, probes, controlled, sweep`. The development split gets
development analogues of `gen0` and `sweep` for families A and A0, so that a rehearsal reaches them.

**A7. Plan hash.** Adds: SHA-256 of the protocol text after its status paragraph; a digest of the gate's requests;
SHA-256 of the frozen rows Q3 compares against and of the frozen summary; `extension/kaggle/run_models.py`,
`extension/dev_facts.py`. A plan with missing code files has no hash. `push.py` is a tool of the author's machine
and is not hashed.

**A8. Further arms, descriptive (no hypothesis, no error rate).** A0R (the A0 file asked a second time in another
session: what a repeat changes), S (MedGemma 2 26B-A4B, 4-bit), G (Gemma 4 E4B, the base model, full precision).
Stages by family are in `extension/models.json` under `"stages"`.

**A9. "Fails in the same way".** For every model: accuracy of the default format in free generation by position
of the requirement (the frozen item table's `stratum_label`), and the direction of its errors (the table of the
frozen H4). "The same way" is a fixed description, not a test: below 50% at each position where the frozen study's
default format was below 50%, and at or above 90% at each position where it was at or above 90%.

**A10. Companions of X1 and Q1, descriptive:** without the largest cluster; X1 leaving each model out; X1 without
the two models trained to reason (HuatuoGPT-o1, II-Medical-8B).

**A11. Not done, stated as limits:** a sampled-decoding arm; numbers inside the strings of v3m/v3mn against the
fields; a variation of the rule or its wording.

## B. Interfaces (fixed; all three workstreams rely on them)

- Registry `extension/models.json`: `server_build`, `n_ctx`, `site`, `stages` (`{family: [stage, ...]}`),
  `models` (each: `tag`, `family` in B, A, A0, A0R, S, G; `file`, `save_as`?, `sha256` (never null), `repo`,
  `revision`, `token_limit_factor`, `free_token_limit`?, `gpus`?, `system_role`?, `chat_template_sha256`?).
- Files: rows `extension/runs/<split>_<stage>_<tag>.jsonl`; gate rows `extension/runs/gate_<tag>.jsonl`; gate
  verdict `extension/results/gate_<tag>.json`; run-info `extension/runs/runinfo_<tag>.jsonl` (one line per
  invocation); check `extension/results/check_<split>_<tag>.json`.
- Environment of `run.py` in a session: `CLINREVISE_SESSION` (session name), `CLINREVISE_CODE` (archive stamp).
- Session log `extension/kaggle/sessions/log.jsonl`: one JSON object per line with `name`, `time`, `kind`
  ("models" or "mech"), `split`, `models`, `stages`, `stages_for`, `resume_from`, `code`, `git_head`.
- `run.py --stage plan [--split heldout] [--write]`: prints `frozen plan sha256 <hash>` and
  `extension plan sha256 <hash>; the protocol names <hash or None>`; with `--split heldout` exits non-zero when
  the lock would refuse. It asks nothing of a model and runs on any machine.
- `analyse.py --split heldout|dev [--status] [--amended LABEL]`: writes
  `extension/results/summary_<split>_<tag>.json`, `extension/results/pooled_<split>.json` and a readable
  `extension/results/report_<split>.md`. If the plan hash is not the registered one it refuses, unless
  `--amended LABEL` is given: then it writes beside the registered outputs (`..._amended-LABEL...`), never over
  them, and records both hashes and the files that differ from `extension/plan.json`.

## C. Who writes what

- Protocol text, registry, session script, push/fetch tool, `extension/dev_facts.py`: the author's session.
- `extension/common.py`, `extension/run.py`, `tests/test_extension.py`: harness workstream.
- `extension/analyse.py`, `tests/test_extension_analysis.py`: statistics workstream.
- Nobody edits a frozen file (`src/clinrevise/*.py`, `experiments/confirm.py`, `r2_sweep.py`,
  `r5_recognition.py`, `r6_controlled.py`, `analysis/confirm.py`, `analysis/r6_controlled.py`, `benchmark/*`,
  `scripts/serve.sh`, `docs/PROTOCOL.md`).
