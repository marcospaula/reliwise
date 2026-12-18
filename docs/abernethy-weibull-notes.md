← [README](../README.md)

# The New Weibull Handbook (Abernethy, 5th ed.): working notes

**Source:** Robert B. Abernethy, *The New Weibull Handbook*, 5th ed., 2006.
Citations below give the handbook's section numbers.

> **Note on scanned copies.** Common digital copies of the book were scanned with
> OCR, and the text has systematic noise: `cOlTection` → *correction*, `fonnula`
> → *formula*, `11 is` → *It is*, and **`to` often stands for `t₀`**. When quoting
> the book, check the page image; when searching the text, use tolerant patterns.

---

## How reliwise uses the book

The handbook is the normative reference for the **quantitative** side of the
package. Wes Fulton and Carl Tarum's training slides (Hobbs Engineering, 2021) follow the **same
chapter numbering** and work as an executive summary: use them to find the
topic, then go to the book for the detail.

## Chapter map

| Ch. | Topic | Where it matters in reliwise |
|---|---|---|
| 1 | Overview of Weibull analysis | — |
| 2 | Plotting and interpretation (median ranks, β) | `quantitative.ranks`, `quantitative.fitting` |
| 3 | Dirty data, "bad Weibulls", t₀ correction, mixed modes | data screening |
| 4 | Failure forecasting = risk analysis | spare parts / warranty forecasts |
| 5 | MLE, MRR and the **RBA** (reduced bias adjustment) | **sets the default method** |
| 6 | Weibayes and substantiation tests; zero-failure; accelerated tests | small samples, `weibayes()` |
| 7 | Interval estimates (bounds) | uncertainty |
| 8 | Related models: binomial, Poisson, exponential, Kaplan-Meier | — |
| 9 | Crow-AMSAA, warranty, life cycle cost (LCC) | `quantitative.growth` |
| 10 | Summary + best-practice flowchart | final checklist |

---

## Technical decisions the book imposes on the package

### 1. The default fitting method is MRR (X on Y)

Verbatim quote (5.3.3):

> "Which is the best practice, MLE with RBA factors or Median Rank Regression, X on Y?
> For engineers, the author recommends **MRR as best practice** as it provides a good
> graphic plot and is the simplest method. […] **MLE is not recommended.**"

In practice, in the `reliability` package this means `method='RRX'` (rank
regression on X). The library's default is `method='MLE'`.

```python
from reliability.Fitters import Fit_Weibull_2P
fit = Fit_Weibull_2P(failures=data, method='RRX')   # Abernethy's best practice
```

See [Choosing the method](Choosing-the-Method.md) for where ReliaWiki disagrees.

### 2. Running MRR and MLE-RBA together is a diagnostic

> "Why not use both methods, MRR and MLE-RBA? If the results are similar this is
> additional evidence that the fit is good. **If the MLE-RBA beta is much less than the
> MRR beta, there may be a batch problem.**" (5.3.3)

The *disagreement* between the two methods is a physical signal: it points to a
**batch problem**. It shows up again in the list of symptoms under "Batch
Effects" (8.9): *"The MLE beta is shallow compared to the MRR beta. (Section
5.3.3)"*, followed by *"steep line followed by shallow line indicates a batch
problem"*. reliwise turns this into `WeibullDiagnosis.batch_suspected` and
`batch_margin`.

The `predictr` package implements the bias corrections of chapter 5, including
the RBA.

### 3. Median rank by Benard's approximation

Equation (2-6), section 2.10:

```
Benard's median rank = (i - 0.3) / (N + 0.4)
```

Stated accuracy: **~1% for N = 5 and 0.1% for N = 50**.

With **suspensions** (right-censored data), `i` is not the raw rank: it is the
*adjusted rank*. The method is Leonard Johnson's (1964); the handbook uses Drew
Auth's simplified formula (eq. 2-5, section 2.9), which gives the same result:

```
Adjusted Rank = [ (Reverse Rank) × (Previous Adjusted Rank) + (N + 1) ] / (Reverse Rank + 1)
```

Only then does the adjusted rank go into Benard's formula. The book's example:
adjusted rank 1.125 with N = 8 → `(1.125 - 0.3) × 100 / (8 + 0.4)` = **9.82%**.
reliwise: `quantitative.ranks.adjusted_ranks` and `benard_median_rank`.

> Suspensions **increase η** (section 2.11). Ignoring them biases life downwards.

### 4. Interpreting β (2.13–2.16): the physical reading

| β | Meaning | Bathtub curve regime |
|---|---|---|
| β < 1 | Infant mortality | Decreasing failure rate |
| β = 1 | Random failures (exponential) | Constant rate |
| 1 < β < 4 | Early wear-out | Increasing |
| β > 4 | Old-age (rapid) wear-out | Steeply increasing |

**Caution (2.17):** Weibull failure modes may be *"covered"*, masked by another,
dominant mode. A clean β does not prove a single mode.

More in [Interpreting β](Interpreting-Beta.md).

### 5. Small sample → Weibayes

The handbook (2.19):

> "If beta is known from prior experience, a method called Weibayes may be
> employed. For small samples, say 20 or less, Weibayes is much more accurate
> than Weibull and is best practice if beta is known."

The input β comes from earlier results on similar equipment failing in the same
mode. That is what a **Weibull library** is for (below). reliwise implements it as
`weibayes(times, beta, r)` (handbook eq. 6-1), with `r_for_confidence(C)` for a
lower confidence bound.

### 6. The Weibull library is the central idea

Fulton and Tarum's closing slide:

> "Save the results from every Weibull solution to start and maintain your
> 'Weibull Library' >>> **MOST IMPORTANT IDEA FOR WE!**"

Every finished analysis should record its β, η, failure mode and context, so
that future Weibayes analyses have a β to start from. Handbook 6.19 ("Weibull
Libraries and Lessons Learned").

---

## Data convention (handbook and SuperSMITH software)

Single-column input:
- **positive value** = failure (*occurrence*)
- **negative value** = suspension (*right-censored*), e.g. `-91`

The Python packages expect two lists (`failures=`, `right_censored=`).
reliwise's converter: `reliwise.io.censoring.split_signed` / `to_signed`.

---

## Not yet distilled

Only the contents, the preface, sections 2.9–2.11, 2.19, 5.3.3 and the slides'
wrap-up were read closely. Open on demand:

- Ch. 3: t₀ correction and Weibull-3P vs Lognormal discrimination (needs ≥ 20 failures)
- Ch. 4: failure forecast (with and without replacement), optimal replacement interval
- 5.7: **Dauser shift** (unknown suspension times)
- 5.8: five options for inspection/interval data (Probit, Kaplan-Meier, interval MLE)
- 6.10: *zero-failure* test plans; 6.14: *sudden death*
- 7.3: bounds (beta-binomial, Fisher matrix, likelihood ratio, pivotal Monte Carlo)
- Ch. 9: Crow-AMSAA (IEC 61649 solutions vs regression)
- 10.10: best-practice flowchart, worth transcribing as a checklist
