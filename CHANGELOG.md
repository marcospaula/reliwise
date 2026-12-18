# Changelog

All notable changes to this project are documented here. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and the project uses
[Semantic Versioning](https://semver.org/) (before 1.0, minor versions may
change the API).

## [0.1.1] - 2026-12-18

Documentation only; the code is unchanged.

### Changed
- README: new PyPI badge URL, so the project page on PyPI shows the current
  version.

## [0.1.0] - 2026-12-18

First public release.

### Life data
- `fit_diagnostic`: 2-parameter Weibull fitted by MRR (RRX) and by MLE, with
  the beta ratio, the distance to the batch-problem cutoff (`batch_margin`),
  the physical regime of beta and a method recommendation with its reason.
- `recommend_method`: RRX or MLE from sample size, censoring and data type,
  reconciling Abernethy (*The New Weibull Handbook*) and ReliaSoft.
- `weibayes` and `r_for_confidence`: one-parameter Weibull with fixed beta
  (handbook eq. 6-1).
- Median ranks: `benard_median_rank` and Johnson's adjusted ranks under
  suspensions (Auth's form, handbook eq. 2-5).
- `io.censoring`: the handbook/SuperSMITH signed single-column convention,
  converted to and from failures/suspensions.

### Reliability growth
- Crow-AMSAA (NHPP) by maximum likelihood, time- and failure-terminated,
  biased and unbiased beta; Duane as a descriptive fit.

### Accelerated life testing
- Arrhenius, Eyring, inverse power law, Coffin-Manson and Hallberg-Peck
  acceleration factors; a table of equivalent test time per load condition;
  the map from literature model names to the `reliability` fitters.

### Systems
- Reliability block diagrams: series, parallel, k-out-of-n; Birnbaum and
  criticality importance.
- Fault trees: minimal cut sets, exact (inclusion-exclusion) and rare-event
  top probability.

### FMEA / FMECA
- Schema validation, legacy RPN, AIAG-VDA Action Priority from a user-supplied
  table (with completeness and monotonicity checks), MIL-STD-1629A
  criticality numbers.

### Design of experiments
- Full and fractional factorials, Plackett-Burman, central composite;
  effects and coefficients in coded units.

### Plots (`reliwise[plot]`)
- Weibull probability paper with the MRR and MLE lines together,
  Crow-AMSAA, and RBD drawings, in one consistent style.

### Reports
- One report description rendered to Markdown and to Word (`reliwise[docx]`).

### Documentation
- Site at https://marcospaula.github.io/reliwise/ with a quick start, guides
  (choosing the method, interpreting beta, glossary, handbook notes) and an
  API reference.

### Deprecated
- `bernard_median_rank`: a misspelling kept as an alias of
  `benard_median_rank`; it emits `DeprecationWarning`.

[0.1.1]: https://github.com/marcospaula/reliwise/releases/tag/v0.1.1
[0.1.0]: https://github.com/marcospaula/reliwise/releases/tag/v0.1.0
