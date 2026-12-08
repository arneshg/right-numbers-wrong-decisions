"""ClinRevise: evidence revision and downstream clinical decisions in frozen medical foundation models.

The package has three deterministic layers that contain no model calls and define the ground truth:

* ``meta``      - evidence synthesis (fixed- and random-effects meta-analysis of log odds ratios);
* ``absolute``  - conversion of a relative effect and a baseline risk into absolute effects;
* ``policy``    - the declared three-state decision rule applied to one patient.

Everything a language model is scored against is produced by these layers.
"""

__version__ = "0.1.0"
