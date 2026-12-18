# reliwise

**Reliability engineering in Python, with the method decisions written down where
the code makes them.**

Life data analysis, reliability growth, accelerated testing, reliability block
diagrams, FMEA and fault trees.

The excellent [`reliability`](https://reliability.readthedocs.io/) package fits
distributions. `reliwise` sits one layer up, on the decisions that surround the
fit: which estimation method to trust, whether the sample is one population, and
whether the number survives contact with the physics. Where two authorities
disagree (and in reliability they often do), the docstring quotes the
disagreement and the code takes a documented side.

![Weibull plot of the handbook's rivet data, with the MRR and MLE lines](images/weibull_rivets.png)

```bash
pip install reliwise            # core
pip install "reliwise[plot]"    # + plots (matplotlib)
pip install "reliwise[all]"     # + plots, design of experiments, Word reports
```

```{toctree}
:maxdepth: 2
:caption: Getting started

quickstart
```

```{toctree}
:maxdepth: 2
:caption: Guides

Choosing-the-Method
Interpreting-Beta
Glossary
abernethy-weibull-notes
```

```{toctree}
:maxdepth: 2
:caption: Reference

api
```
