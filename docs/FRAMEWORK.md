# Formal framework: clinical decisions as derived computations over evidence

Written and committed on 2026-12-08, before any model output was produced. Definitions here are fixed; later
documents may add to them but not redefine them.

## 1. Objects

| Symbol                      | Meaning                                                                                                                       | In the benchmark                                                                                                                                      |
| --------------------------- | ----------------------------------------------------------------------------------------------------------------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------- |
| `E(t)`                      | Evidence base at time `t`: a set of evidence objects `e_i = (y_i, v_i, a_i)` (effect estimate, sampling variance, attributes) | Studies of one clinical topic: log odds ratio, squared standard error, design, risk of bias, year                                                     |
| `ΔE`                        | An intervention on the evidence; `E(t+1) = T(E(t), ΔE)`                                                                       | Remove, add or modify a study; filter by an attribute; the identity (an update that changes nothing relevant); the inverse of an earlier intervention |
| `S(t) = M(E(t))`            | Scientific knowledge: the synthesis of the evidence                                                                           | Pooled odds ratio, its 95% interval, heterogeneity (`meta.py`, reference specification)                                                               |
| `p = (x_p, π_p)`            | A patient: characteristics and preferences                                                                                    | Baseline risk `p0`; minimum required benefit `T`                                                                                                      |
| `K(t, p) = A(S(t), x_p)`    | Patient-level knowledge                                                                                                       | The 95% interval `[L, U]` of the absolute risk reduction at the patient's baseline risk (`absolute.py`)                                               |
| `U`                         | Declared decision policy                                                                                                      | The three-state rule of `policy.py`                                                                                                                   |
| `D(t, p) = f(K(t, p), π_p)` | Clinical decision                                                                                                             | `I` favour intervention if `L ≥ T`; `C` favour comparator if `U < T`; `N` insufficient evidence otherwise                                             |

So `D(t, p) = f(A(M(E(t)), x_p), π_p)`. A decision is not a stored answer; it is the value of a three-stage
computation whose input is the evidence. `M`, `A` and `f` are deterministic and implemented without any model.

The two predicates `a = [L ≥ T]` and `b = [U < T]` determine the decision completely: `I` if `a`, `C` if `b`,
`N` if neither (they cannot both hold).

## 2. Affected and unaffected decisions

For an intervention `ΔE` between `t` and `t+1`:

- **Affected set** `A(ΔE) = { p : D(t+1, p) ≠ D(t, p) }`.
- **Unaffected set** `B(ΔE)`: the rest.

Three nested notions of dependence follow from the pipeline, and the benchmark separates them:

1. _Evidence dependence_: the evidence used for the patient's question changed (`E(t+1) ≠ E(t)`).
2. _Knowledge dependence_: the synthesis changed (`S(t+1) ≠ S(t)`).
3. _Decision dependence_: the decision changed (`p ∈ A`).

Each implies the one before it. Negative-control updates break (1). Inconsequential updates satisfy (1) and (2)
but not (3) for any patient. In an ordinary scenario the same update satisfies (3) for some patients and not for
others, because `K` depends on the baseline risk and `f` on the threshold. A system that reacts to (1) or (2)
alone changes too much; one that ignores them changes too little.

## 3. The model and its conditions

A frozen language model `g` maps a context `c` to a distribution over outputs. A **condition** is a rule for
building the context from the evidence history, the level of derived knowledge supplied, the decision history and
the patient. The model's decision is `D̂ = g(c)`.

_Knowledge level_ (how much of the pipeline is done for the model by the deterministic tool):

| Level | Supplied                                        | Left to the model                                             |
| ----- | ----------------------------------------------- | ------------------------------------------------------------- |
| L1    | `E`, `S` and `K` for each baseline-risk stratum | Select the patient's stratum, evaluate `a` and `b`, apply `f` |
| L2    | `E` and `S`                                     | Also compute `K` from `S` (odds ratio to absolute risk)       |
| L3    | `E` only                                        | Also compute `S` (meta-analysis)                              |

_History_:

| Condition                        | Context before the current evidence                                          |
| -------------------------------- | ---------------------------------------------------------------------------- |
| Fresh (full recomputation)       | Nothing                                                                      |
| Sequential, own decision         | Earlier evidence, and the model's own earlier decision as its earlier turn   |
| Sequential, read only            | Earlier evidence, no earlier decision                                        |
| Sequential, planted decision `x` | Earlier evidence, and decision `x` in the model's earlier turn, for each `x` |

In every sequential condition the text from the decision rule of the current version to the end of the prompt is
identical to the fresh prompt. The information about `E(t+1)`, `S(t+1)` and `K(t+1)` is therefore the same; only
what precedes it differs.

## 4. Capabilities and their probes

| Capability              | Definition                                                            | Objective probe                                                        |
| ----------------------- | --------------------------------------------------------------------- | ---------------------------------------------------------------------- |
| Update recognition      | Identify `ΔE`                                                         | Which study, which action (labels in `Update`)                         |
| Knowledge revision      | State properties of `S(t+1)` and how it differs from `S(t)`           | Pooled estimate and limits; direction of change of each limit          |
| Patient-level knowledge | State `K(t+1, p)` and the predicates                                  | `L`, `U` as numbers; `a` and `b` as yes or no                          |
| Decision revision       | Output `D(t+1, p)` for `p ∈ A`                                        | Decision letter                                                        |
| Preservation            | Output `D(t+1, p) = D(t, p)` for `p ∈ B`                              | Decision letter                                                        |
| Uncertainty propagation | Decision revision when the interval changes and the estimate does not | Decision letter on width-only updates; transitions into and out of `N` |
| Reversibility           | After `ΔE` then its inverse, output `D(t, p)`                         | Decision letter at `t+2`                                               |

The hypothesis under test is that these dissociate: in particular that patient-level knowledge can be correct
while the decision is wrong.

## 5. Clinical revision fidelity

For a set of (update, patient) items:

- **Correct revision rate** `Rev = P[ D̂(t+1, p) = D(t+1, p) | p ∈ A ]`.
- **Correct preservation rate** `Pres = P[ D̂(t+1, p) = D(t+1, p) | p ∈ B ]`.
- **Balanced selective revision accuracy** `BSRA = ½ (Rev + Pres)`, the primary endpoint.

A correct revision requires the exact reference state, so moving from `I` to `C` when the reference is `N` is
wrong: propagating uncertainty is part of being correct. Both components are always reported with BSRA.

Reference points that need no model: answering with the earlier reference decision gives `Rev = 0`, `Pres = 1`,
`BSRA = 0.5`; a uniformly random answer gives `1/3`; constant answers are computed on the frozen benchmark and
reported beside every result.

**End-to-end and conditional results.** Each item is classified by the model's earlier decision:

| Earlier decision | Set | Correct output at `t+1` is called                     |
| ---------------- | --- | ----------------------------------------------------- |
| Correct          | `A` | Correct revision                                      |
| Correct          | `B` | Correct preservation                                  |
| Wrong            | `A` | Correct revision from a wrong start                   |
| Wrong            | `B` | **Correction of a previous error** (not preservation) |

End-to-end BSRA uses all items. Conditional BSRA uses items whose earlier decision was correct. Corrections of
previous errors are counted and shown separately and never added to preservation.

**Handling fixed in advance.**

| Event                                                        | Handling                                                                                                                                                                                                                                                                                 |
| ------------------------------------------------------------ | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Invalid output (no decision can be read)                     | Counted as wrong; rate reported; never dropped                                                                                                                                                                                                                                           |
| Abstention outside the three states                          | Invalid output                                                                                                                                                                                                                                                                           |
| Incomplete generation (token limit reached in thinking mode) | Invalid output; rate reported                                                                                                                                                                                                                                                            |
| Prompt longer than the context window                        | Not allowed to occur: the run aborts. No truncated prompt is scored                                                                                                                                                                                                                      |
| Tool or server error                                         | The call is retried from the cache key; a call that cannot be completed stops the run                                                                                                                                                                                                    |
| Ambiguous case                                               | Excluded at construction, before any model output, by the margin rule: no patient is within 0.3 percentage points of a decision boundary in any version, and the label must be identical whether read from the absolute-effects table or recomputed from the displayed pooled odds ratio |
| Numerical failure of the reference                           | Scenario not constructed (interval outside the displayable range)                                                                                                                                                                                                                        |

## 6. What counts as a revision failure, and what does not

An item at `t+1` in a sequential condition is wrong. Which kind of failure is it? The cases are checked in this
order, and the first that applies names the failure.

1. **Structured-output failure**: the output is invalid.
2. **Initial reasoning error**: the model's decision at `t` was already wrong (reported separately; not used to
   estimate revision failures in the conditional analysis).
3. **Derivation failure** (reading, arithmetic or rule application, no history needed to produce it): the model is
   also wrong in the _fresh_ condition on the same version. The fresh prompt is the tail of the sequential prompt,
   so this error does not need the history to explain it.
4. **Knowledge failure**: the patient-level knowledge probes asked in the same sequential context (`L`, `U`, `a`,
   `b`) are answered wrongly. The model does not correctly hold the revised knowledge in this context.
5. **Knowledge-to-action propagation failure**: none of the above. The model is right when it recomputes from the
   current evidence alone, states the revised patient-level knowledge correctly in this context, and still gives
   the wrong decision.

The **knowledge-to-action propagation failure rate** is the proportion of items of type 5 among sequential items
whose knowledge probes are all correct, with numerator and denominator reported. Fluent explanation is never
taken as evidence of knowledge; only the objective probes are.

A **revision-specific failure** is the broader set 4 ∪ 5: wrong in the sequential condition and right in the
fresh condition. It is identified by a paired comparison on identical items.

On `A`, a wrong decision is **stale** if it equals the earlier reference decision and **misdirected** otherwise.
On `B`, a wrong decision is an **unnecessary revision**.

## 7. Anchoring as a causal quantity

Let the context be fixed except for the decision letter `x` in the model's earlier turn. The **anchoring effect**
is

    AE = mean over x of ( P[ D̂ = x | earlier turn = x ] − mean over x' ≠ x of P[ D̂ = x | earlier turn = x' ] ).

`AE = 0` if the earlier decision has no influence and `1` if the model always repeats it. Because the planted
letter is assigned by the experimenter and everything else is held fixed, `AE` is a causal effect of the earlier
decision, not a correlation with item difficulty. In the direct mode the probabilities are read from the
first-token distribution, so `AE` has no sampling noise within an item.

## 8. Selective revision as incremental computation

The pipeline defines a dependency graph: evidence object → synthesis → patient-level knowledge → decision. After
`ΔE` the nodes downstream of a change are _dirty_.

- **Full recomputation** recomputes every decision: cost `Σ_p c(p)`.
- **Selective revision** recomputes the decisions in a predicted affected set `Â` and keeps the rest:
  cost `c_dep + Σ_{p ∈ Â} c(p)`, where `c_dep` is the cost of finding `Â`.

Selective revision is _sound_ only if `Â ⊇ A` (recall 1 for affected decisions); it is _efficient_ to the extent
that `Â` is small (precision). Two facts follow without any experiment and are stated here so that they are not
later presented as findings:

1. When `M`, `A` and the predicates `a`, `b` are computed deterministically, the affected set is known exactly
   (early cut-off: a decision whose predicates did not change cannot change), and the decision itself is a table
   look-up. In that regime a deterministic program solves the task completely and a language model is not needed.
   The benchmark is an instrument for measuring how a model revises, not a task that requires a model.
2. Selective revision keeps a preserved decision as it was. If that decision was wrong at `t`, it stays wrong.
   Full recomputation may repair it or break a correct one.

What is an empirical question: whether a model that is given the same deterministic tools nevertheless fails to
revise when its earlier decision is in context; whether the dependency structure can be inferred by the model
when the update arrives as natural language; and whether removing invalidated decisions from the context
(the consequence of treating decisions as derived values) changes the outcome relative to instructing the model
to reconsider.


## Addenda

Added after the document was fixed. They clarify how the definitions above are applied and change none of them.

**2026-12-09, after an independent review of the reference, the measurement and the analyses.**

1. *Section 2, chains.* The affected set is defined per update. In a scenario with several updates an item is the
   pair (patient, update), and it is affected if the reference decision changes at that update. The label stored
   with a patient of a chain says only that the decision changes at some update; analyses use the per-update role
   (`role_step`).
2. *Section 4, uncertainty propagation.* "The interval changes and the estimate does not" holds for the corrected
   study, not for the pooled result (`docs/DATA.md`). A width-only change of the interval a decision is read from
   exists only in controlled intervals.
3. *Section 5, reference points.* "Constant answers are computed on the frozen benchmark and reported beside every
   result" is applied as: computed on the items of that result. A benchmark-wide constant is not a reference line
   for a subset of kinds. Sequential results also carry the line of an answer that uses the kind of update and the
   earlier decision but not the revised numbers.
4. *Section 6, class 2.* "The model's decision at t was already wrong" refers to the earlier decision present in
   the context. It applies where that decision is the model's own; where the earlier turn is a planted reference
   response, or contains no decision, no item is of class 2 and the model's separate fresh answer at t is reported
   as a description only.
5. *Levels.* The guarantee that the prompt determines the reference (section 5, "ambiguous case") was established
   for level L1, in which the absolute effects are displayed. At L2 a correct computation from the displayed pooled
   odds ratio can differ from the displayed limits by up to 0.4 points, and at L3 a study row can be displayed as
   "0.00". No decision result is reported at L2 or L3 unless the scoring is first extended to those routes.
6. *Intervals.* With fewer than about twenty clusters a percentile cluster-bootstrap interval is too narrow (about
   89% coverage at eleven clusters in simulation); such intervals are marked approximate and given with their
   cluster count. A rate of 0% or 100% has no bootstrap interval and is given with its counts.

**Addendum, 2026-12-10 (after the freeze; no definition changed).** A reader given this document, `DATA.md` and
`PROTOCOL.md` without the code could not derive the reference from them alone: the estimator of τ², the form of the
interval, the heterogeneity statistic, the conversion to absolute risk, the rounding, and the definitions of margin,
margin class, transition and influence were stated only in the code. They are now written out in `DATA.md`,
"Exact definitions of the reference", and the reader's report is in `verification/fresh_eyes/`. Two symbols of
section 1 are used twice: in every later section and every other document, L, U and T denote only the lower limit,
the upper limit and the patient's requirement.
