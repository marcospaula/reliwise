← [README](../README.md)

# Choosing the method: MRR or MLE?

The two central references of this package **disagree**, and the disagreement
changes the β you report.

## Abernethy: categorical

> "For engineers, the author recommends MRR as best practice […] **MLE is not
> recommended.**"
> (*The New Weibull Handbook*, 5.3.3)

## ReliaWiki (ReliaSoft): conditional

> "our recommendation is to use **rank regression** when the sample sizes are
> **small and without heavy censoring**. When **heavy or uneven censoring** is
> present, when a high proportion of **interval data** is present and/or when the
> **sample size is sufficient**, **MLE should be preferred**."
> (ReliaWiki, *Parameter Estimation*)

## Where they agree

Both distrust MLE on small samples, and ReliaWiki explains why:

> "MLE estimates of the shape parameter for the Weibull distribution are **badly
> biased for small sample sizes**, and the effect can be increased depending on
> the amount of censoring."

And both acknowledge what MLE does better:

> "MLE can handle suspensions and interval data better than rank regression […]
> It can also provide estimates with **one or no observed failures**, which rank
> regression cannot do."

## Synthesis

Abernethy's "MLE is not recommended" holds for **his case**: exact failure times
and moderate censoring. It does not cover heavy censoring or inspection data.
MRR relies on *plotting positions*; under heavy censoring the adjusted ranks
carry little information, and MLE wins.

| Situation | Method | Why |
|---|---|---|
| 0 failures | MLE / Weibayes | MRR has no ranks to fit |
| Interval data | MLE | MRR needs exact times |
| Censoring ≥ 50% or uneven | MLE | plotting positions lose information |
| the row above **and** a small sample | MLE + **RBA** | the MLE β is biased; use `predictr` or Weibayes |
| Small sample, light censoring | **RRX** | both sources agree |
| Large sample, light censoring | RRX | best practice; MLE also works |

```python
from reliwise.quantitative.fitting import recommend_method

recommend_method(n_failures=8, n_censored=1)
# RRX: small sample (8 failures) and light censoring: exactly the case where
#      Abernethy and ReliaSoft agree

recommend_method(n_failures=3, n_censored=17)
# MLE: heavy censoring (85% suspensions): the MRR plotting positions lose information
#   CAUTION: small sample (3 failures): the MLE beta is notoriously biased here.
#   Use a reduced bias adjustment (RBA) — the `predictr` package implements one — or Weibayes.
```

## Two honest caveats

**The thresholds are ours.** Neither Abernethy nor ReliaWiki puts a number on
"heavy censoring"; both just say *"heavy"*. The 50% lives in
`HEAVY_CENSORING_FRACTION`, a named constant, so you can calibrate it against
your own Weibull library. The same goes for `BATCH_SUSPICION_RATIO = 0.75`.

**`uneven_censoring` cannot be inferred from the counts.** Twenty suspensions
bunched at the end of a test are qualitatively different from twenty spread
among the failures, and the censored/total ratio is identical in both cases.
It is the analyst's judgement, so it is an explicit parameter.

## In the `reliability` package

The library's default is `method='MLE'`. Pass the method explicitly:

```python
from reliability.Fitters import Fit_Weibull_2P
Fit_Weibull_2P(failures=f, right_censored=c, method='RRX')
```

`RRX` = rank regression on X (what Abernethy calls "X on Y"). `RRY` regresses
the other way and gives a different result; the handbook (5.4) discusses when
to use each.
