# Check of the stats changes (independent checker, 2026-12-11, after the implementers applied adjudication.md)

```
TESTS: Ran `uv run pytest tests/test_extension_analysis.py -q` once: 13 passed, exit code 0. Separately I ran one read-only script, /private/tmp/claude-501/-Users-arneshgade-deepmind/b8637cf7-f47b-4667-9275-3c86ff7e5099/scratchpad/checker_p.py, on the frozen study's stored rows. It shows that the p-values the share test compares are 0.205 and 0.231 (v1r minus v1) and 0.000 (the other two contrasts), far from 1.25%. With another seed they are 0.201, 0.228, 0 and 0, so that test passes whatever draws are used. Nothing else was run and nothing in the repository was written. I found no MUST: I found no path by which the code, as the adjudication is written, gives a registered verdict that differs from the specification or gets past the lock.

[1] SHOULD | extension/analyse.py:184-187 (progress: session count and closed_by); outcome lock at 598-617
  PROBLEM: A model counts as closed as soon as push.py logs the sixth held-out session that lists it. That happens when the session starts, before its rows are fetched. If analyse.py runs in that window, it takes the partial rows as final, finds the family ready and writes the family's outcome. The outcome lock then refuses the outcome computed later on the full rows. The code follows the letter of A2 (a session counts from its start). The rule still lets the verdict depend on when analyse.py was run, which is the interim look A2 is meant to prevent.
  CASE: II-Medical-8B has 2,400 of 2,528 gen rows after five held-out sessions. Session h6 is pushed and logged. While h6 runs, `analyse.py --split heldout` sees "listed in 6 heldout sessions", treats family B as ready, computes X1 and X2 over four models and writes families/B. After h6 is fetched, gen is complete. The next run would compute X1 over five models and stops with "an outcome already written would change". The registered X1 stays the four-model one.
  FIX: Count a session toward MAX_SESSIONS only once its outputs are in, for example once SESSIONS/<name>/session_summary.json exists (fetch writes it). Alternatively, refuse to compute outcomes while any logged held-out session has no fetched folder. State the rule in A2 and in section 6.

[2] SHOULD | extension/analyse.py:209 (family B also waits for each gate verdict); 807-811 and 823 (--status prints sessions and closure); docs/EXTENSION_PROTOCOL.md:306-309
  PROBLEM: The registered text and the registered code disagree. Section 6 says family B is analysed once each of the five models "has its 2,528 answers or is closed", and "until then it reports rows per stage only". The code also waits for every gate verdict (departure 3), and --status prints sessions and the reason for closure. The closure reason can reveal a failed gate: "its registered stages are complete" next to 0 of 1896 probes. Both files are hashed into the plan, and the adjudication requires the protocol, the harness and the analysis to say the same thing.
  CASE: All five B models have their 2,528 answers and one has no gate verdict yet. By the text, family B is ready and X1's pre-results set has four models. The code reports family B as open. Once all verdicts are in, both give the same answer, but anyone checking the outputs against section 6 finds the analysis did not do what the protocol says.
  FIX: Before the freeze, add the tightening to section 6 and to A2 ("... and, for X1's pre-results set, each model's gate verdict"), or remove it from the code. Either describe in section 6 what --status prints, or have --status print rows per stage only.

[3] SHOULD | extension/analyse.py:511-555 (family_a stores no reading) and 866-867 (descriptive arms: paired comparisons only); docs/EXTENSION_PROTOCOL.md:247-255 and 287-290
  PROBLEM: Section 5 fixes what family A's outcomes mean (an abstract sentence that depends on A0) and one sentence for arm G. analyse.py computes neither, so a reader applies them after seeing the results. The text also leaves two inputs open. First, the level for "A0's own difference v3m minus v1 has its lower end above zero": the summaries carry flags at both 97.5% and 95%. Second, which pattern verdict counts: "verdict", which has passed the read-out check, or "verdict_by_the_frozen_definitions". X3a's fallback wording was computed and stored precisely so it would not be left to the reader.
  CASE: Q1 is not confirmed and arm A gives "applies the rule". A0's lower end is above zero at 95% but not at 97.5%. Or A0's verdict is "no conclusion (read-out)" while its frozen-definition verdict is "applies the rule". One reader writes the abstract's "artefact of 4-bit conversion" sentence; another writes "did not reproduce on this machine", or nothing.
  FIX: In section 5, fix the level (97.5%, the family's) and the field ("verdict", after the read-out check). In analyse.py, compute and store families.A.reading (once A and A0 are closed) and the sentence for arm G.

[4] SHOULD | tests/test_extension_analysis.py:102-109 (test_holm); the family-B tests use p-values of 0, about 1, or NaN
  PROBLEM: No test checks Holm's step-down stop. Every test_holm case gives the same result under Holm, under Holm without the stop and under Hochberg's step-up, and no family-B p-value lies near a threshold. A version of `holm` without the stop, or a step-up version, would pass all 13 tests.
  CASE: p = {a: 0.007, b: 0.0125} with alpha 1.25% and m = 2. Holm rejects neither, because 0.007 > 0.00625. Without the stop, b is rejected; Hochberg rejects both. The current tests pass with any of the three.
  FIX: Add `assert analyse.holm({"a": 0.007, "b": 0.0125}) == {"a": False, "b": False}`.

[5] SHOULD | tests/test_extension_analysis.py:221-247; extension/analyse.py:530 (Q2 criterion) and 393-403 (Q3 margin rule)
  PROBLEM: In the frozen rows both H2 and H3 are met, so "Q2 is confirmed only if both are" is never tested: replacing `and` with `or` passes every test. Every case where Q3 is confirmed compares identical tables, so only the exact rule ever runs. The interval branch (`end_above(d, -5) and end_below(d, 5)`) is never asserted, nor is the "fewer than 86 units: not decided" branch.
  CASE: Mutating the Q3 interval branch to `inside = True`, or the Q2 criterion to `or`, leaves all 13 tests passing. In both cases a registered verdict would come out wrong.
  FIX: In test_family_a: (i) a sweep in which H3 fails (set p["true"] to 0.9 on the b-rows where required > upper); assert Q2 "not confirmed" and Q3 "reported without a test". (ii) Arm A as the frozen table with ok_v1 flipped in cluster C12; assert Q3_v1 is not inside, decided by the interval. (iii) A few flipped items; assert inside by the interval, not by the exact rule. (iv) A table with fewer than 86 clusters; assert "not decided".

[6] SHOULD | tests/test_extension_analysis.py:250-277 and 318-363; extension/analyse.py:458-466 (X1's two criteria) and 481-482 (X3a fallback)
  PROBLEM: In every test, X1 either holds on both sets or the pre-results set has fewer than three models. Removing `an.end_above(x1p, 0.0)` from pre_met, or removing the test-set criterion from X1["criterion"], passes every test. The X3a fallback ("less accurate" or "not distinguished") is never computed in any test.
  CASE: The test set is three frozen tables plus two tables with every v3m answer wrong; the pre-results set is the three frozen tables. The code gives X1 "not confirmed". A mutant that ignores the test set gives "confirmed", and the tests cannot tell them apart. The reverse case: a pre-results set of three flat models inside a passing five-model test set.
  FIX: Add both family_b cases, asserting each criterion_met_* flag and the X1 and X2 statuses. Add an X3a case that is reached and fails (ok_R = ok_F gives "not distinguished"; ok_R all true with a lowered ok_F gives "less accurate").

[7] SHOULD | extension/analyse.py:863-864 (frozen_requests); tests/test_extension_analysis.py:280-291 (counts only) and 318-363 (all keys equal)
  PROBLEM: Nothing tests how main() turns A0's keys into Q3's precondition. test_family_a passes the flag in directly, and in the end-to-end test every key is equal.
  CASE: `frozen_requests = True`, or comparing key_equal with with_a_frozen_row instead of rows, passes all tests. Q3 would then be tested even though A0's requests were not the frozen ones.
  FIX: Add a main()-level case in which one A0 gen row has key '0'*64. Assert families.A.Q3_v1.status == "not tested: A0's requests were not the frozen ones".

[8] SHOULD | extension/analyse.py:578-580 (files_differing_from_plan_json); report at 678-679
  PROBLEM: Section B asks the amended analysis to record "the files that differ from extension/plan.json". The code compares body.code_sha256 only. The plan body also holds protocol_sha256, frozen_outputs_sha256 (the frozen rows Q3 reads and the frozen summary), the registry, the requests, the gate and frozen_plan_sha256. The code also never checks that plan.json is the registered plan.
  CASE: After the freeze a typo is corrected in the protocol text. The plan hash changes, the registered analysis refuses, and the amended run's report says "Code files that differ from extension/plan.json: none".
  FIX: Compare the body key by key, file by file within code_sha256 and frozen_outputs_sha256, and list every entry that differs. Record plan.json's own sha256 and whether it equals the registered hash.

[9] NOTE | extension/analyse.py:208 (family A is ready on gen + sweep without a gate condition) and 504-505
  PROBLEM: Family A counts as ready when A's gen and sweep are complete, whatever the gate file says. Q2 then reads the gate file separately. A missing or not-yet-merged gate_<A>.json therefore makes Q2 "not tested" permanently.
  CASE: push.py fetch merges the rows (L284-289) before it copies results (L290-298). If the copy fails, or analyse.py runs in between, Q2 is written as "not tested: the gate's verdict for A is missing" and can never be replaced.
  FIX: Use `done(t, "gen", "sweep", gate=("PASS",)) or done(t, "gen", gate=("FAIL",))`, mirroring family B's tightening.

[10] NOTE | extension/analyse.py:182 and 295 (complete means the set of ids equals the plan exactly)
  PROBLEM: A single unplanned call id in a stage file makes that stage incomplete for good.
  CASE: A stray row of another request set lands in heldout_gen_<tag>.jsonl. The model never becomes complete, is closed after six sessions as "incomplete" and leaves X1. If this happens after families/B was written, every later run is refused.
  FIX: Treat a stage as complete when plan[s] <= ids[s], and report unplanned ids separately (or refuse loudly).

[11] NOTE | extension/analyse.py:603-617 (overwrites parses the old file; write is not atomic)
  PROBLEM: Each output is written with write_text in place. A kill during the write leaves truncated JSON, and the next run crashes in json.loads inside overwrites().
  CASE: The process dies while writing pooled_heldout.json. The only way on is to delete a registered output by hand, which is exactly what the outcome lock is meant to prevent.
  FIX: Write to a temporary file in RESULTS and os.replace it.

[12] NOTE | extension/analyse.py:823 (--status skips the lock); docs/EXTENSION_PROTOCOL.md:37-43
  PROBLEM: `--split dev --status` runs without the lock and parses whole rows of extension/runs/dev_* (only the call ids are used). That contradicts section 0's statement that dev_facts.py is the only reader of rehearsal rows before the freeze. No such files exist today: rehearsal rows stay under extension/kaggle/sessions/<name>/runs and are merged nowhere. For the same reason, `--split dev` after the freeze would report every model as "not run".
  CASE: A rehearsal file copied into extension/runs and then `analyse.py --split dev --status` before the freeze.
  FIX: Refuse --status on the dev split until the freeze, or point the dev analysis at the session folders by name.

[13] NOTE | extension/analyse.py:131 (status words), 681 (report header) and 768-803 (per-model section); docs/EXTENSION_PROTOCOL.md:276-277
  PROBLEM: Three points of wording and one missing table. The protocol says X3 not reached is "marked as not tested"; the code writes "reported without a test". The protocol asks for "the count of each verdict" of the pattern verdicts; the report gives verdicts per model only. The report header says "Every test is one-sided at 1.25%", but Q2's two tests are at 0.625%. Finally, section 5 does not say that "X1 confirmed", which gates X2, means "holds on both sets"; the code takes that strict reading.
  CASE: A reader of the report cannot find the registered verdict count, and the text alone does not tell two analysts whether X2 is reached when only the test-set criterion holds.
  FIX: Add a table counting each verdict. Align the status words with the protocol, or the protocol with the code. Add Q2's level to the header. Write into section 5: "X1 is confirmed only if it holds on both sets".

[14] NOTE | tests/test_extension_analysis.py:173-182; extension/analyse.py:76-84
  PROBLEM: The share test does not fix the draws: the p-values are 0.205 and 0.231, or 0, and with seed 12345 the test still passes. No test makes the unit minimum, or a NaN interval end, produce "not tested" for Q1, X1, X3 or Q3; only the NaN p-value case for X2 is tested.
  CASE: share_at_or_below_zero built on different draws would pass. Dropping an.bsra_units_ok from untestable() would pass.
  FIX: Assert that p equals the count of resamples at or below zero in stats.boot's own draws (same seed and size). Add one case with fewer than 20 clusters and one with a NaN interval end.

[15] NOTE | extension/analyse.py:215-222 (by_position) and 347-351 (frozen_path); 329
  PROBLEM: Three small points. (i) Probes that C1 could not name keep all-zero p and are scored by dict order (hat = first key). They are counted by the read-out check but not excluded, although V5 (i), accepted wholesale by the adjudication, says "count and exclude" while the protocol says "counted". (ii) frozen_path ignores the split for the controlled stage, so on dev A0's keys are compared against the frozen held-out d2 file; this is description only. (iii) tokens_per_correct_decision divides by max(correct, 1) where the frozen cost_row gives NaN.
  CASE: A B model with 0.8% unusable probes passes the read-out check, yet those probes still move its position rates for the pattern verdict, which is descriptive for family B.
  FIX: Decide between excluding and counting in the protocol, and use run-info's unusable_ids if excluding. Use the split in frozen_path. Return NaN when no answer is correct.

CHECKED AND RIGHT: No frozen file was edited. git diff shows only LEDGER.md, EXTENSION_PROTOCOL.md, analyse.py, common.py, run.py and test_extension.py changed; there are no untracked or ignored files under src, experiments, analysis, benchmark, scripts/serve.sh or docs/PROTOCOL.md; the last commit touching frozen code is 9aa797d (2026-12-09).; Nothing reads extension/runs/dev_*. The tests point RUNS at temporary folders. analyse.py reads dev rows only with --split dev, which is locked except for --status. Rehearsal rows live under extension/kaggle/sessions/<name>/runs and are merged nowhere, and extension/runs does not exist locally.; Lock: check_lock runs before any row is read. heldout and dev both refuse on a draft protocol or a plan hash that does not match. --amended requires the frozen study to be reported and the protocol to be frozen, validates the label, and writes only files suffixed _amended-LABEL, recording both hashes.; Levels: tests at 97.5% with 20,000 resamples (TEST). Holm at alpha 0.0125. Q2 through the frozen h2/h3 at 98.75%. Q3 at 97.5%, with units_for_none(0.05, 0.0125) = 86. Descriptions at 95% with 4,000 resamples. Seed 20261209 throughout.; decide() goes through an.fixed_sequence: an entry that cannot be computed is 'not tested: <reason>' and stops the sequence, an entry not reached is 'reported without a test', and every entry carries criterion_met, reached and licensed.; Family B order is X1, X2 (Holm over the m models with complete gen; each p is the larger of the two units' shares at or below zero), then X3a and X3b. X3 is reached only if Holm rejects in all m. Per-model sentences are licensed only if X1 is confirmed and X2 is not 'not tested'.; X1's test set is the B models with complete gen; the pre-results set is those with gate PASS. The licence needs the criterion on both sets with at least 3 models in each. Fewer than 3 models in the test set makes all of X1 to X3 not tested.; The pooled X1 resamples the units once for all models, matches items by id, and does not depend on row order. It equals bsra_diff_ci on the averaged answers under both units (asserted at 20,000 resamples in the end-to-end test).; share_at_or_below_zero uses the same rng, seed, n_boot, statistic and 90%-defined rule as stats.boot (by reading). larger() never passes over a NaN. holm() is a correct step-down by reading: smallest p against alpha/m, stops at the first failure, NaN sorted last and failing.; Q1: v3m minus v1 at 97.5% with the unit minimum. Q2: frozen h2/h3 o
```

## The implementer's report

I rewrote `extension/analyse.py` to the adjudication (A1, A2, A8, A9, A10, B) and extended its test file. `uv run pytest tests/test_extension_analysis.py -q -x` gives 13 passed in about 45 s (the baseline was 4 passed), and `ruff check` on both files is clean. No frozen file or other workstream's file was edited, and nothing was run against the real `extension/runs/`.

## What changed in `extension/analyse.py`, by function
- **`main(argv)`**:
  - Checks the lock first, unless `--status` is given.
  - Works out which families are still open, computes each model's own results, then family B, family A and the three descriptive arms.
  - Writes `summary_<split>_<tag>.json`, `pooled_<split>.json` and `report_<split>.md`, and returns the pooled document.
  - `--status` prints rows per stage per model, plus sessions and closure.
- **`check_lock`**: refuses unless `common.require_extension_frozen` passes for the current plan hash. `--amended LABEL` needs a frozen protocol, writes `..._amended-LABEL...` files, and records both hashes and the code files that differ from `extension/plan.json`.
- **`decide`**: runs each family through the frozen `an.fixed_sequence`. Every entry carries criterion_met, reached, licensed and a status: confirmed, not confirmed, reported without a test, or "not tested: <reason>".
- **`family_b`**:
  - X1 is tested on the models with all 2,528 answers; its sentence is licensed only if the criterion also holds on the pre-results set (answers complete and gate PASS) with at least three models.
  - X2 is Holm over the m models of X1, with m stated. X3a and X3b follow, with X3a's fallback wording computed and stored.
  - The unit minimum is applied before every test.
  - Described beside: the pre-results set's numbers, X1 without the largest cluster, X1 leaving each model out, and X1 without the two reasoning-trained models.
- **`family_a`**: Q1, then Q2 (frozen `an.h2`/`an.h3` at their frozen level, confirmed only if both are), then Q3 for v1, then Q3 for v3m.
- **`margin_rule`**: Q3's test, by the frozen rule for H5 (ii) at level 0.975 (the unit minimum works out to 86 units). It must hold for A minus the frozen rows and A minus A0.
- **`paired` and `describe_pair`**: the 95% descriptions and the share of items with the same decision.
- **`keys_against_frozen`**: per stage, how many of A0's (and A0R's) rows carry the frozen row's key. Any mismatch on a `gen` row makes Q3 "not tested: A0's requests were not the frozen ones".
- **`progress` and `waiting`**: completeness, session count from `log.jsonl`, `closed.json`, `MAX_SESSIONS = 6`, and the open families.
- **`model_summary`**: formats, solver columns, contrasts with flags kept under `description_not_a_test`, the free-form arm (cut answers counted apart from wrong ones), read-out, pattern verdict, earlier version, "same way", and H2/H3 on A0's sweep.
- **`readout`**: the gate's own criterion applied to held-out probes; a miss gives "no conclusion (read-out)".
- **`same_way`**: the A9 table, with the frozen row computed from its stored rows as the reference.
- **`larger`**: fixes the NaN fault of F11 (NaN is never passed over).
- **`write` and `overwrites`**: refuse to replace an outcome already written.
- **`report`**: the readable report, laid out in tables.

## Tests (all pass)
`test_holm`, `test_the_read_out_check_is_the_frozen_gate_s_criterion`, `test_the_analysis_reproduces_the_frozen_study_from_its_own_rows` (key paths adapted, no assertion weakened), `test_the_share_of_resamples_at_or_below_zero_agrees_with_the_frozen_interval`, `test_an_incomplete_model_enters_nothing`, `test_probes_that_miss_the_gate_s_criterion_give_no_conclusion`, `test_family_a_in_its_fixed_order`, `test_family_b_in_its_fixed_order`, `test_the_control_s_requests_are_compared_with_the_frozen_keys`, `test_the_whole_analysis_on_stand_in_rows_at_the_registered_levels`, `test_a_closed_incomplete_model_leaves_x1_to_the_others_and_no_outcome_is_overwritten`, `test_an_open_family_writes_no_outcome_and_status_prints_rows_only`, `test_the_lock_and_the_amendment_that_writes_beside`.

- **End-to-end run**: uses the registered constants; X1 matches a hand computation through the frozen `bsra_diff_ci` under both units.
- **Other cases**: run with resamples lowered to 2,000.
- **Cases asserted**: every sequence case you listed, plus gate FAIL, the control incomplete, and a pre-results set under three.
- **Report read**: I ran `main()` on the same stand-in rows in the scratchpad and read the output.

## Where I departed from the specification, and why
1. **The lock also covers `--split dev`.** Before the freeze it refuses, because protocol section 0 says no accuracy is computed before the freeze. `--status` is not locked.
2. **"No silent overwrite" protects outcomes, not whole files.** An outcome once written (a family's entry, a model's own outcome) can never change. Parts that said "open", and the rows per stage, may be filled in later. The literal "identical content" rule would block the open-then-filled sequence that A2 requires.
3. **Family B also waits for each model's gate verdict.** X1's pre-results set needs it, and otherwise the timing of a run would decide the licence. This is a tightening of A2.
4. **On held-out, a model's own summary is written only once the model is closed.** This stops its pattern verdict from being sealed while its probes are still owed. Family outcomes are unaffected.
5. **H2/H3 on A0's sweep live in A0's summary (`sweep_h2_h3`)**, rendered beside Q2 in the report. Family A's readiness under A2 does not wait for A0's sweep, so it cannot sit in family A's sealed entry.
6. **Readings of the rules where the spec was open:**
   - X1's step criterion is "holds on both sets"; that is what makes X2 reachable.
   - Any NaN p-value makes all of X2 "not tested" and licenses no per-model sentence.
   - The companions of X1 and Q1 use 97.5% under both units, the level of their primary, as the frozen study did for its own companion.
   - The two-run comparisons are given for v1 and v3m only.
   - An invalid answer counts as the decision "no valid answer".
7. **Not done:**
   - V5(i)'s "count and exclude" of probes that rule C1 could not name. I did not read the run-info's list; the read-out check catches its effect.
   - The protocol's reading of family A and arm G's fixed sentence. They are not in the adjudication, but the numbers they need are in the outputs.
8. **Dependency on the harness's new `common.py`**: I use `common.stage_sets` and `common.MIN_MASS`/`MIN_SHARE_PERCENT`/`MIN_PROBES`. A rename there breaks the import loudly.

## Found but not changed
- `ruff format --check` reports my files, and also HEAD's `analyse.py`, `common.py`, `run.py` and `analysis/confirm.py`. The repository writes 200-character lines while `pyproject.toml` sets line-length 110.
- A real run needs about 60 s for `common.extension_plan()` plus about 20 s to build the held-out request sets.

Files are in `/Users/arneshgade/deepmind/clinrevise`:
- `extension/analyse.py`
- `tests/test_extension_analysis.py`

A sample report from the stand-in rows is at `/private/tmp/claude-501/-Users-arneshgade-deepmind/b8637cf7-f47b-4667-9275-3c86ff7e5099/scratchpad/e2e/results/report_heldout.md`.
