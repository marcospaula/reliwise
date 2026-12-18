<p align="center">
  <img src="https://raw.githubusercontent.com/marcospaula/reliwise/main/docs/_static/logo.svg" alt="reliwise" width="360">
</p>

<p align="center">
  <b>Reliability engineering in Python, with the method decisions written down where the code makes them.</b>
</p>

<p align="center">
  <a href="https://github.com/marcospaula/reliwise/actions/workflows/ci.yml"><img src="https://github.com/marcospaula/reliwise/actions/workflows/ci.yml/badge.svg" alt="CI"></a>
  <a href="https://marcospaula.github.io/reliwise/"><img src="https://github.com/marcospaula/reliwise/actions/workflows/docs.yml/badge.svg" alt="Docs"></a>
  <a href="https://pypi.org/project/reliwise/"><img src="https://img.shields.io/pypi/v/reliwise.svg" alt="PyPI"></a>
  <img src="https://img.shields.io/badge/python-3.11%2B-blue" alt="Python 3.11+">
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-MIT-yellow.svg" alt="MIT license"></a>
</p>

<p align="center">
  <a href="https://marcospaula.github.io/reliwise/"><b>Documentation</b></a> ·
  <a href="https://marcospaula.github.io/reliwise/quickstart.html">Quick start</a> ·
  <a href="https://marcospaula.github.io/reliwise/api.html">API reference</a>
</p>

Life data analysis, reliability growth, accelerated testing, reliability block
diagrams, FMEA and fault trees.

Most reliability code answers *how*. This library also answers *why this way*:
where two authorities disagree (and in reliability they often do), the docstring
quotes the disagreement and the code takes a documented side.

<p align="center">
  <img src="https://raw.githubusercontent.com/marcospaula/reliwise/main/docs/images/weibull_rivets.png" alt="Weibull plot of the New Weibull Handbook rivet data, with the MRR and MLE lines" width="640">
</p>

---

## Why another one

The excellent [`reliability`](https://reliability.readthedocs.io/) package fits
distributions. `reliwise` sits one layer up, on the decisions that surround the fit:

- **Which estimation method?** Abernethy (*The New Weibull Handbook*, 5.3.3) says
  median rank regression, flatly: *"MLE is not recommended."* ReliaSoft qualifies:
  MLE when the sample is large, or censoring is heavy or uneven. Both are right about
  different data. `recommend_method()` decides, and tells you why.
- **Is my sample even one population?** When the MLE β comes in far below the
  regression β, the handbook reads it as a batch problem. `reliwise` reports the
  ratio, and how far it sits from the cutoff.
- **Does the number survive contact with the physics?** A fitted initial thickness of
  54,631 mm is a belt 54 metres thick. The library is built by someone who once
  printed that number and did not look at it.

---

## Install

```bash
pip install reliwise                # core: fitting, ranks, growth, alt, rbd, fmea, fta
pip install "reliwise[plot]"        # + plots (matplotlib)
pip install "reliwise[doe]"         # + design of experiments (pyDOE3)
pip install "reliwise[docx]"        # + Word report output (python-docx)
pip install "reliwise[all]"
```

Core dependencies are deliberately few: `numpy`, `pandas`, `reliability`. A library
should not drag JupyterLab into the environment of someone who only wants to fit a
Weibull.

---

## Quick start

### Fit a Weibull, and be told which method to trust

```python
from reliwise.quantitative.fitting import fit_diagnostic
from reliwise.plot import weibull_plot

failures       = [30, 49, 82, 90, 96]
right_censored = [10, 45, 100]

d = fit_diagnostic(failures, right_censored)
print(d.regime())                    # 'early wear-out (1 < beta < 4)'
print(d.recommendation().method)     # 'RRX'
print(d.recommendation().reason)     # 'small sample (5 failures) and light censoring:
                                     #  exactly the case where Abernethy and ReliaSoft agree'
print(d.report())                    # the whole diagnosis, in prose

weibull_plot(failures, right_censored)   # the figure above
```

`d.batch_suspected` is the one worth staring at: when the MLE shape parameter comes
in far below the regression one, the cause is rarely numerical noise. It hints that
the sample mixes more than one population.

### Is this repairable system getting better or worse?

```python
from reliwise.quantitative.growth import crow_amsaa

# cumulative operating times of successive failures on one system
fit = crow_amsaa([100, 180, 320, 610, 1200], termination="failure")

print(fit.beta)                    # < 1 → improving,  > 1 → deteriorating
print(fit.instantaneous_mtbf())    # the MTBF you have now
print(fit.cumulative_mtbf())       # the average of the past: a different question
print(fit.verdict())
```

### A fault tree that states its assumptions

```python
from reliwise.qualitative.fta import FaultTree

ft = FaultTree(
    top="TOP",
    gates={"TOP": ("OR", ["power_loss", "G1"]),
           "G1":  ("AND", ["pump_fails", "standby_fails"])},
)

print(ft.minimal_cut_sets())   # [frozenset({'power_loss'}), frozenset({'pump_fails', 'standby_fails'})]
print(ft.top_probability({"power_loss": 0.01, "pump_fails": 0.02, "standby_fails": 0.05}))
```

The docstring for that last call says plainly that independence is an assumption:
items from the same batch, in the same environment, maintained by the same crew fail
together, and under common cause this number underestimates an AND gate and
overestimates an OR gate.

<p align="center">
  <img src="https://raw.githubusercontent.com/marcospaula/reliwise/main/docs/images/crow_amsaa_reliawiki.png" alt="Crow-AMSAA plot of the ReliaWiki worked example" width="420">
  <img src="https://raw.githubusercontent.com/marcospaula/reliwise/main/docs/images/rbd_example.png" alt="Reliability block diagram with series, parallel and 2-out-of-3 blocks" width="420">
</p>

---

## What's inside

| Module | What it does |
|---|---|
| `quantitative.fitting` | Weibull fitting; RRX / RRY / MLE, and which one to use; Weibayes |
| `quantitative.ranks` | Median ranks, Benard's approximation, adjusted ranks under suspensions |
| `quantitative.growth` | Crow-AMSAA / Duane; time- and failure-terminated, biased and unbiased |
| `quantitative.alt` | Accelerated life testing: Arrhenius, Eyring, inverse power law, Coffin-Manson, Hallberg-Peck |
| `quantitative.rbd` | Reliability block diagrams: series, parallel, k-out-of-n; Birnbaum and criticality importance |
| `quantitative.doe` | Full and fractional factorials, Plackett-Burman, central composite |
| `qualitative.fmea` | FMEA/FMECA as tabular data with a schema: RPN, AIAG-VDA AP, MIL-STD-1629A criticality |
| `qualitative.fta` | Fault trees, minimal cut sets, exact and rare-event top probability |
| `io.censoring` | Right-censored data, without silently dropping the suspensions |
| `plot` | Weibull paper (MRR and MLE together), Crow-AMSAA, RBD; one consistent style |
| `report` | Describe the analysis once; render Markdown and Word from the same source |

---

## Status and scope

**v0.1, alpha.** 142 tests passing. The API may still move.

Everything is in English: the public API, the error messages, the explanatory prose
returned by `regime()`, `verdict()`, `report()` and `recommendation().reason`, and the
docstrings, which are where the method arguments live.

Deliberately not published yet: a knowledge-graph module (failure mechanisms as
first-class nodes) and failure-mode similarity. They work, but the design has not
settled, and an unstable module in a small library costs more than it gives.

---

## Method references

- Abernethy, R. B. *The New Weibull Handbook*, 5th ed.
- ReliaSoft ReliaWiki: Life Data Analysis, ALT, Reliability Growth, System Analysis, DOE.
- MIL-STD-1629A (FMECA), AIAG-VDA FMEA Handbook (2019), ISO 14224 (taxonomy of failure data).

Guides, on the [documentation site](https://marcospaula.github.io/reliwise/) and in
[`docs/`](docs/): [choosing the method](docs/Choosing-the-Method.md),
[interpreting β](docs/Interpreting-Beta.md), a [glossary](docs/Glossary.md), and
[reading notes on the handbook](docs/abernethy-weibull-notes.md), including where it
conflicts with ReliaWiki and how this library resolves the conflict.

---

## License

MIT. See [LICENSE](LICENSE).

Built by [Marcos de Paula](https://www.linkedin.com/in/marcospaula/), reliability
engineer with 20+ years across aerospace, mining and subsea oil & gas.
