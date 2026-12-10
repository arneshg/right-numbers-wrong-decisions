# Form for the statistical reviewer

Please compute the ten evidence sets of `syntheses.md` before opening `answers.md`. Short answers are welcome.

**About you.** Field and experience with meta-analysis. Software used for this review. Any tie to the author or to
this project.

**What you were shown.** Please list the files you read.

## The reference computation

1. For each of the ten sets: do your pooled odds ratio and interval agree with the benchmark's to the digits shown?
   Where they do not, by how much, and what did you do differently?
2. The reference uses random effects with a restricted maximum-likelihood estimate of the between-study variance,
   taken as the global maximiser of the restricted likelihood, and the Hartung-Knapp interval with its variance
   factor never below one. Is that a defensible choice for evidence sets of 5 to 15 studies? What would you have
   chosen?
3. Two of the ten sets have a restricted likelihood with two local maxima. Did your software find the same
   estimate as the benchmark there? Is the benchmark's convention the right one?
4. Absolute effects are obtained by applying the pooled odds ratio and its limits to three assumed baseline
   risks. What does that leave out, and does it matter for a benchmark whose patients are hypothetical?
5. The decision rule is applied to numbers rounded for display, and no patient lies within 0.3 points of a
   boundary. Is that a sound way to keep rounding from deciding a reference label?

## The plan of analysis (`docs/PROTOCOL.md`, sections 5 to 7)

6. The primary endpoint is the mean of two rates (decisions that should change and do; decisions that should stay
   and do). Is it a sensible endpoint? What can it hide?
7. Topics that share a source review or a study name form a cluster; intervals are percentile bootstraps over
   clusters and, separately, over source reviews, and a criterion must hold under both. One cluster holds 44 of 159
   held-out topics. Is this handling adequate? What would you do instead?
8. Where a rate is exactly 0% or 100% the protocol decides by an exact bound on the number of contributing units,
   and it requires a minimum number of units for any criterion. Are these rules correct?
9. One primary hypothesis at a one-sided 2.5%, four secondary hypotheses at 0.625% each, and three further
   statements licensed in a fixed order. Is the control of error adequate? Is anything tested twice?
10. Criteria were changed after a rehearsal on development material had been seen and before any test output
    existed. The protocol lists each change. Does any of them worry you?
11. Anything else.

**Consent.** May your review be published with the paper? With your name, by role only, or not at all?
