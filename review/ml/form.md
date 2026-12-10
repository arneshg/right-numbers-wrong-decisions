# Form for the machine-learning reviewer

Please read the protocol and the manuscript's sections 1 to 6 and 8 before anything else, and section 7 (the
confirmatory results), if it exists by then, only after you have answered questions 1 to 8. Short answers are
welcome.

**About you.** Field and experience with evaluation of language models, structured output or interpretability. Any
tie to the author, to this project or to the developers of the models studied.

**What you were shown.** Please list the files you read, and say whether you had read any result on the test
material before answering questions 1 to 8.

## Design

1. Development used 36 topics; the test topics were held out and used once under a protocol frozen by one hash.
   Can you find a path by which information about the test material could have reached the design: through the
   prompts, the formats, the criteria, the choice of the worked example, or the analysis code?
2. The default condition is an answer-first JSON object decoded greedily under a grammar with reasoning off, a
   configuration known to be weak for reasoning. Does that make the study's main contrast uninteresting? Which
   comparator would change your mind in either direction?
3. The comparators are: a generic reasoning field before the answer; the same numbers side by side without the
   condition; on a subsample, a free-form answer, the same object without a grammar, and the model's reasoning mode
   under two decodings. What is missing?
4. Teacher-forced probes give the probability of each step given correct text before it. Where could conclusions
   drawn from them differ from what free generation shows?
5. Every generated answer comes from one model in one 4-bit conversion; two other models are only probed. What can
   and cannot be concluded? Would the extension (`docs/EXTENSION_PROTOCOL.md`) answer your objection?

## Claims

6. The paper claims an instance of a known class (a stated rule that loses to a familiar reading), not a new
   phenomenon. Is that the right size of claim? Is there prior work it should have cited or that already shows
   the instance?
7. Section 8 reports read-outs, patching at one position and the strength of the answer, and calls them
   descriptive. Is any sentence there stronger than its evidence? Which further experiment, with which control,
   would let it say more?
8. What would you need to see before you believed the main result? What would make you disbelieve it?

## After reading the results, if available

9. Do the results section and the abstract say more than the pre-specified hypotheses license? Where?
10. Anything else.

**Consent.** May your review be published with the paper? With your name, by role only, or not at all?
