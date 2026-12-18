← [README](../README.md)

# Interpreting β (and η)

## β: the shape parameter

It tells **how** the item fails. It is the physical reading of the fit
(handbook 2.13–2.16).

| β | Name | Regime | What to do |
|---|---|---|---|
| β < 1 | Infant mortality | **decreasing** failure rate | burn-in; review the process or the assembly. Replacing parts with new ones makes things **worse**. |
| β = 1 | Random failures | **constant** rate (exponential) | time-based preventive maintenance **does not help**. Look for an external cause. |
| 1 < β < 4 | Early wear-out | increasing | preventive replacement starts to make sense |
| β > 4 | Old-age (rapid) wear-out | steeply increasing | there is a well-defined life; scheduled replacement works |

The most expensive practical consequence is about time-based preventive
maintenance. With β < 1 it is counterproductive: replacing an item halfway
through its life puts in a new item with a *higher* failure rate. With β = 1 it
buys nothing: the new item has the same failure rate as the old one (the
handbook, 2.14: "overhauls are not appropriate"). Many maintenance plans get
this wrong.

## η: the characteristic life

The age by which **63.2%** of the population has failed, always, whatever β is,
because F(η) = 1 − e^(−1) = 0.632. It is neither the mean nor the median.

```python
from reliwise.qualitative.fta import weibull_cdf
weibull_cdf(100, beta=2.0, eta=100)   # 0.632
weibull_cdf(100, beta=0.5, eta=100)   # 0.632  (same value)
```

## Pitfalls

**A clean β does not prove a single mode.** Modes can be *"covered"*, masked by
a dominant one (handbook 2.17). If there is a physical reason for two
mechanisms, look for the dogleg.

**β belongs to the failure mode.** A pump has one β for seal leakage and another
for bearing failure. Fitting both together yields an intermediate β that
describes neither.

**Suspensions increase η and barely affect β** (handbook 2.11). If η looks too
low, check that the suspensions went in.

**Compare β from the same method.** A β from MLE is not comparable to a β from
MRR, and a large gap between them (MLE much lower) is the handbook's
batch-problem signal (5.3.3, 8.9), which `WeibullDiagnosis.batch_suspected`
checks. See [Choosing the method](Choosing-the-Method.md).

## "B lives"

B10 = the age by which 10% of the population has failed. B1, B10 and B50 are the
language of life specifications in bearings and aerospace. B50 ≠ η (B50 is the
median).
