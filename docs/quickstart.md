# Quick start

## Fit a Weibull, and be told which method to trust

```python
from reliwise.quantitative.fitting import fit_diagnostic

failures = [30, 49, 82, 90, 96]
right_censored = [10, 45, 100]

d = fit_diagnostic(failures, right_censored)
print(d.regime())                  # the physical reading of beta
print(d.recommendation())          # RRX or MLE, and why
print(d.report())                  # the whole diagnosis, in prose
```

`d.batch_suspected` is the one worth staring at: when the MLE shape parameter
comes in far below the regression one, the sample may mix more than one
population (*The New Weibull Handbook*, 5.3.3).

Plot both fits on Weibull paper:

```python
from reliwise.plot import weibull_plot

ax = weibull_plot(failures, right_censored)
ax.figure.savefig("weibull.png")
```

![Weibull plot of the rivet data](images/weibull_rivets.png)

The points are Benard median ranks with Johnson's adjustment for the three
suspensions; the suspensions themselves are not plotted, as in the handbook.

## Is this repairable system getting better or worse?

```python
from reliwise.quantitative.growth import crow_amsaa
from reliwise.plot import crow_amsaa_plot

times = [2.7, 10.3, 12.5, 30.6, 57.0, 61.3, 80.0, 109.5, 125.0, 128.6, 143.8,
         167.9, 229.2, 296.7, 320.6, 328.2, 366.2, 396.7, 421.1, 438.2, 501.2, 620.0]
fit = crow_amsaa(times)            # cumulative times; failure-terminated test
print(fit.verdict())               # beta < 1: improving; beta > 1: deteriorating
print(fit.instantaneous_mtbf())    # the MTBF you have now
crow_amsaa_plot(times, fit)
```

![Crow-AMSAA plot of the ReliaWiki example](images/crow_amsaa_reliawiki.png)

## System reliability from blocks

```python
from reliwise.quantitative.rbd import Component as C, KooN, Parallel, Series
from reliwise.quantitative.rbd import birnbaum_importance
from reliwise.plot import rbd_plot

system = Series(C("pump"), Parallel(C("valve A"), C("valve B")),
                KooN(2, C("sensor 1"), C("sensor 2"), C("sensor 3")), C("controller"))
r = {"pump": 0.95, "valve A": 0.90, "valve B": 0.90, "sensor 1": 0.97,
     "sensor 2": 0.97, "sensor 3": 0.97, "controller": 0.99}

print(system.reliability(r))
print(birnbaum_importance(system, r))
rbd_plot(system, r)
```

![Reliability block diagram](images/rbd_example.png)

## A fault tree that states its assumptions

```python
from reliwise.qualitative.fta import FaultTree

ft = FaultTree(
    top="TOP",
    gates={"TOP": ("OR", ["power_loss", "G1"]),
           "G1":  ("AND", ["pump_fails", "standby_fails"])},
)
print(ft.minimal_cut_sets())
print(ft.top_probability({"power_loss": 0.01, "pump_fails": 0.02, "standby_fails": 0.05}))
```

The docstring of `top_probability` says plainly that independence is an
assumption: under common cause this number underestimates an AND gate and
overestimates an OR gate.
