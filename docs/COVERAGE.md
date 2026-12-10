# What was asked for and what exists

The owner's directive (`MedGemma_2_Final_Research_Prompt.md`, 30 sections) against the state of this directory on
2026-12-10, during the confirmatory run (protocol frozen on 2026-12-09). "Done" means run and recorded in `LEDGER.md`. "In the run" means part of
the frozen confirmatory run. Where something was not done, the reason is given; nothing is left unsaid to look
complete.

## The eight conditions of the decisive experiment (directive section 10)

| Condition                                        | What it became here                                                                                                                                                                 | State                                                                                   |
| ------------------------------------------------ | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | --------------------------------------------------------------------------------------- |
| A. Evidence recognition                          | The model is shown the study table and the update notice and asked what kind of change it is, which studies it touches and whether the evidence changes                             | Done on development topics (36 of 36 correct); in the run                               |
| B. Evidence synthesis by the model               | Not run. The model is never asked to pool studies; a 4B model cannot compute a random-effects synthesis, and the directive's own condition C isolates what follows from the numbers | Not done, by design. The benchmark can render this level (L3) if someone wants it       |
| C. Oracle scientific knowledge                   | Every scored condition: the pooled estimate and the absolute effects come from the deterministic reference                                                                          | Done; in the run                                                                        |
| D. Full recomputation without earlier decisions  | The "fresh" condition, at the earlier and at the revised version                                                                                                                    | Done; in the run (primary endpoint)                                                     |
| E. Sequential revision with the earlier decision | Earlier evidence, the model's own earlier answer, the notice and the revised evidence in one conversation                                                                           | Done on development topics; in the run (hypothesis H5)                                  |
| F. Explicit dependency intervention              | The response format that makes the model write each condition of the rule with its numbers before evaluating it (v3m), with controls for its ingredients                            | Done on development topics; in the run (hypothesis H1 and two contrasts)                |
| G. Reversal                                      | The benchmark has reversal scenarios (withdrawn, then reinstated). They are not run: three versions of an evidence table do not fit the 4,096-token context this machine can hold   | Not done. Stated in `LIMITATIONS.md`                                                    |
| H. Irrelevant update                             | Two kinds of control notice (a corrected affiliation; a retraction in another topic), about one scenario in five                                                                    | Done on development topics (6 of 6 recognised; no decision moved under v3m); in the run |

## The seven candidate mechanisms (section 11)

| Hypothesis                                | What the evidence says so far (development material)                                                                                                                                                                                  |
| ----------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| 1. Pretrained knowledge dominance         | Supported in one specific form: the conventional reading of a trial result (significant, and the estimate is large enough) replaces the stated rule. Not tested: whether agreement with what the model believes about a topic matters |
| 2. Decision anchoring                     | Not supported. Decisions that fail to change are recomputed, not remembered: they fail equally in separate prompts, and having the earlier answer in context does not make them worse                                                 |
| 3. Dependency blindness                   | Not supported. The model recognises what changed in 36 of 36 scenarios                                                                                                                                                                |
| 4. Uncertainty propagation failure        | Supported. The interval is used as a significance gate and otherwise ignored: the answer follows the point estimate and not the limits                                                                                                |
| 5. Reasoning depth                        | Not tested. Only the one-step level (absolute effects displayed) was run                                                                                                                                                              |
| 6. Patient-specific applicability failure | Partly. Decisions do depend on the patient's requirement, but through the wrong comparison                                                                                                                                            |
| 7. Contextual interference                | Supported for one factor nobody asked about: in the default format "comparator" is reached only when "insufficient" is the first of the rule's three lines (30 of 80 against 0 of 155 in the development sweep). Irrelevant notices and history do not interfere under v3m                             |

## The twelve baselines (section 15)

| Baseline                                             | State                                                                                                                                             |
| ---------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------- |
| 1. Standard updated-context inference                | The default format, fresh. Done; in the run                                                                                                       |
| 2. Conversational revision keeping earlier answers   | Sequential, default format. Done; in the run                                                                                                      |
| 3. Fresh full recomputation                          | The same as 1 in this design; in both formats                                                                                                     |
| 4, 5. Retrieval-augmented generation                 | Not applicable: the whole evidence base fits in the prompt and nothing is retrieved                                                               |
| 6. With deterministic statistical tools              | Every condition (the synthesis is the tool's)                                                                                                     |
| 7. Explicit instruction to reconsider every decision | Not run. With v3m the sequential condition already equals fresh on development topics, so there was nothing for it to repair                      |
| 8. Structured reasoning and verification             | Four forms: a generic reasoning field (v1r), numbers side by side (v3mn), the model's reasoning mode under two decodings, a free-form explanation |
| 9, 11. Dependency tracking, conventional and oracle  | Not built. In this benchmark every patient of a topic depends on the same pooled estimate, so tracking is one lookup                              |
| 10. Selective revision as a method                   | Not evaluated: its accuracy would restate the recognition result and its saving is bounded by the share of control notices (protocol section 6)   |
| 12. The deterministic reference policy               | It is the reference: 100% by construction. A rule like this is better applied by code, and the documents say so                                   |

## Metrics (section 17)

Reported by the frozen analysis: revision, preservation and BSRA end to end and conditional on a correct earlier
answer; decisions kept that should have changed and decisions changed without reason, fresh and sequential;
direction of errors; the first failing step of each wrong answer; numbers read correctly; results by kind of
change, by distance from a decision boundary and by position of the requirement; invalid answers; prompt and
generated tokens, seconds and generated tokens per correct decision for every way of answering; recognition of the
change, its kind and the studies it touches. Not measured: peak memory (the model process holds about 5.6 GB
throughout), recovery after reversal and cumulative error over chains (not run, see G), dependency depth, calibration
beyond the mean probability of the reference token.

## Open weights (section 12)

Done: residual-stream extraction at the answer position on a factorial grid of controlled intervals and on the
development sweep, checked against the server's probabilities; layer-wise linear read-outs with a lower limit held
out of training and shuffled-label controls (ledger R8a); residual patching from matched donors with a same-answer
control (R8b); and the finding that the strength of the model's answer already follows the rule's comparison, which
corrects the first reading of the read-outs (R8c). Prepared and not run: steering along a difference of means. A
review of the prepared design found that its direction is confounded with the size of the requirement and that at
two of its five layers the patching result already predicts no effect, so it would not answer its question as it
stands. All descriptive. No sparse autoencoders exist for Gemma 4, and the 26B checkpoint cannot be run here.

## Scaling of selective revision (section 18)

Not investigated as a scaling study. The reasons are in the protocol: on this benchmark selective revision reduces
to recognising whether a notice changes the evidence, which the model does without error on development topics,
and the saving is bounded by how many notices are controls. What is reported instead is the cost of an answer in
each format, which turned out to matter more: the format that follows the rule costs fewer tokens per correct
decision than the default.

## Deliverables (section 27)

| #   | Deliverable                                | Where                                            | State                                                               |
| --- | ------------------------------------------ | ------------------------------------------------ | ------------------------------------------------------------------- |
| 1 | Research protocol | `docs/PROTOCOL.md` | Frozen 2026-12-09 (commit `55fe44d`, plan `473ab47de7cb92ea…`) after two rounds of review |
| 2   | Novelty assessment                         | `docs/NOVELTY.md`, `docs/literature/`            | Second pass, then 29 of the 31 cited works read in full (`docs/literature/fulltext/`, `docs/NOVELTY.md` section 4c); two read from abstracts only |
| 3   | Formal problem definition                  | `docs/FRAMEWORK.md`                              | Done, fixed before any model output                                 |
| 4   | Benchmark                                  | `benchmark/`                                     | Done: 195 topics, 2,082 scenarios, checksums                        |
| 5   | Data documentation                         | `docs/DATA.md`                                   | Done                                                                |
| 6   | Verified statistical reference             | `src/clinrevise/meta.py`, `r/`, `verification/`  | Done: every reference number recomputed in R                        |
| 7   | Local inference pipeline                   | `src/clinrevise/`, `scripts/`                    | Done                                                                |
| 8   | Baselines                                  | See the table above                              | Those that apply                                                    |
| 9   | Results                                    | `LEDGER.md`, `results/`                          | Confirmatory run complete (2026-12-11): `results/confirm_heldout_report_*.txt`, ledger entry "The confirmatory run: end, and the analysis". H1 to H5 met; the replication of the functional form not met |
| 10 | Failure analyses | Ledger R1, R2, R6, R6b, R7 and its addendum | Done on development material; H2 to H4 confirmed on held-out topics (manuscript section 7.3) |
| 11 | Mechanistic analysis | `mech/`, `results/mech_*`, ledger R8 to R8c | Read-outs and patching done on development material; descriptive |
| 12  | Intervention                               | `src/clinrevise/formats.py` (v3m)                | Confirmed on held-out topics: H1 and its three further sentences (manuscript section 7.2) |
| 13  | Ablations                                  | v1m, v3mn, v1r, v2, v3, wording arms             | Done on development material; v3mn and v1r on every held-out item (section 7.2), the others on a subsample (section 7.7) |
| 14  | Statistics                                 | `src/clinrevise/stats.py`, `analysis/confirm.py` | Done, tested on planted results                                     |
| 15  | Figures                                    | `figures/`                                       | Four on development data; three drawn from the held-out run (`fig_results_heldout_*`, `fig_case_T138-withdraw_hi`, `fig_sweep_confirm_heldout_sweep_*`) |
| 16 | Manuscript | `paper/manuscript.md` | Complete draft: title, abstract and section 7 generated from the analysis (`paper/assemble.py`); section 9.1 written from the licensed sentences |
| 17  | Interactive demonstration                  | `demo/`                                          | Rebuilt from the held-out outputs: 158 scenarios, 632 decisions (`demo/index.html`) |
| 18 | Two-page summary | `paper/summary.py`, `paper/summary_template.md` | `paper/SUMMARY_heldout.md`, generated from the held-out analysis |
| 19  | README                                     | `README.md`                                      | Updated with the confirmatory result |
| 20  | Ledger                                     | `LEDGER.md`                                      | Current                                                             |
| 21  | Model and dataset documentation            | `docs/MODEL.md`, `docs/DATA.md`                  | Done                                                                |
| 22  | Limitations and what outside review is due | `docs/LIMITATIONS.md`                            | Done                                                                |
|     | For DeepMind: researcher list              | `docs/outreach/RESEARCHERS.md`                   | Done from verified author lists                                     |
|  | Abstract, presentation, outreach email | `paper/ABSTRACT_heldout.md`, `paper/TALK_heldout.md` and `paper/slides_heldout.html`, `paper/EMAIL_heldout.md` | Generated from the held-out analysis; the deck is one offline HTML file; the email is a draft that nothing sends |

## What only someone else can do

- Run the same probes on the official full-precision weights, and on the 26B checkpoint (about 24 GB and 60 GB of
  memory).
- Have a clinician and a statistician read the benchmark, the rule and the claims.
- Repeat the confirmatory run on other hardware from the frozen plan.
- Obtain and read in full the two cited articles that were read from abstracts only (Guyatt; Sousa-Pinto).
