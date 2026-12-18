← [README](../README.md)

# Glossary

**Adjusted rank**: the rank order corrected for the presence of suspensions
(Leonard Johnson's method, in Drew Auth's simplified formula). It replaces the
raw rank in Benard's approximation.

**ALT**: *Accelerated Life Testing*. Testing under elevated stress (temperature,
load, voltage) to make failures happen sooner, then extrapolating to normal
conditions through Arrhenius, Eyring or the Inverse Power Law.

**AP**: *Action Priority*. Replaces the RPN in the AIAG-VDA FMEA Handbook (2019).
A decision table S×O×D → {H, M, L}; it is not a formula.

**B life**: B10 is the age by which 10% of the population has failed. B50 is
the median (≠ η).

**Batch problem**: batches of different quality mixed in one sample. Signs:
β_MLE ≪ β_MRR, or a steep line followed by a shallow line on the plot.

**Benard's approximation**: median rank ≈ (i − 0.3)/(N + 0.4). Accurate to ~1%
for N = 5 and 0.1% for N = 50.

**β (beta)**: the Weibull **shape** parameter. It tells *how* the item fails.
See [Interpreting β](Interpreting-Beta.md).

**Bowtie**: a diagram that joins a fault tree (causes) and an event tree
(consequences) around a top event, with barriers on both sides.

**Cm / Cr**: the *criticality numbers* of MIL-STD-1629A. `Cm = β·α·λp·t` per
failure mode; `Cr = Σ Cm` per item. Here β is the conditional probability of
mission loss. It has nothing to do with the Weibull β: same symbol, different
concepts.

**Crow-AMSAA (NHPP)**: reliability growth model for repairable systems, a
non-homogeneous Poisson process with a power-law intensity. Duane's model is
the earlier, graphical form of the same power law.

**Cut set (minimal)**: the smallest combination of basic events whose joint
occurrence causes the top event of a fault tree.

**Dauser shift**: correction for suspensions whose times are unknown (handbook
5.7).

**Dogleg**: a bend in the Weibull plot. It points to a mixture of failure modes.

**η (eta)**: the **characteristic** life. The age by which **63.2%** of the
population has failed, for any β.

**FMECA**: FMEA plus criticality analysis (the "C"). MIL-STD-1629A.

**Infant mortality**: β < 1, decreasing failure rate. Time-based preventive
maintenance makes things **worse**.

**Interval censoring**: the failure is only known to have happened between two
inspections. Requires MLE.

**λp (lambda_p)**: part failure rate. λ = 1/η **only** when β = 1.

**MLE-RBA**: MLE with a *Reduced Bias Adjustment*. Corrects the small-sample bias
of the MLE β (handbook 5.3). Implemented in the `predictr` package.

**MRR / RRX / RRY**: *Median Rank Regression*. RRX regresses X on Y ("X on Y" in
the handbook); RRY the other way round. They give different results.

**Right censoring**: see *suspension*.

**RPN**: *Risk Priority Number* = S × O × D. Legacy; see the docstring of
[`reliwise.qualitative.fmea`](../src/reliwise/qualitative/fmea.py).

**Sudden death**: a test plan in which groups of units are run until the first
failure in each group (handbook 6.14).

**Suspension**: an item that had **not** failed at its observed age (right
censoring). SuperSMITH notation: a negative value. Suspensions **increase η**.

**t₀**: location parameter of the 3-parameter Weibull. Positive: a guaranteed
failure-free period. Negative: parts that were already "old" when put in
service (e.g. shelf aging).

**Weibayes**: one-parameter Weibull with β fixed and only η estimated; the
handbook's answer for small samples. Needs β from an outside source, typically
a Weibull library of past analyses. In reliwise: `weibayes()` in
`reliwise.quantitative.fitting`.
