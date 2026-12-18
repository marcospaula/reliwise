"""Plots: the right content, and a style that does not leak into global matplotlib."""

import pytest

mpl = pytest.importorskip("matplotlib")
mpl.use("Agg")

import matplotlib.pyplot as plt  # noqa: E402

from reliwise.plot import crow_amsaa_plot, rbd_plot, weibull_plot  # noqa: E402
from reliwise.quantitative.fitting import WeibullDiagnosis  # noqa: E402
from reliwise.quantitative.rbd import Component as C  # noqa: E402
from reliwise.quantitative.rbd import KooN, Parallel, Series  # noqa: E402

# Handbook Table 2-3 (rivets): failures and suspensions.
FAILURES = [30, 49, 82, 90, 96]
SUSPENSIONS = [10, 45, 100]


@pytest.fixture(autouse=True)
def _close():
    yield
    plt.close("all")


def test_weibull_plot_shows_both_methods_and_only_the_failures():
    ax = weibull_plot(FAILURES, SUSPENSIONS)
    labels = [t.get_text() for t in ax.get_legend().get_texts()]
    assert labels[0].startswith("MRR (RRX)")
    assert labels[1].startswith("MLE")
    assert "n = 5, suspensions = 3" in labels[2]
    points = [ln for ln in ax.get_lines() if ln.get_linestyle() == "None"]
    assert len(points) == 1 and len(points[0].get_xdata()) == 5  # suspensions are not plotted


def test_weibull_plot_notes_batch_only_when_suspected():
    ok = WeibullDiagnosis(2.0, 95.0, 1.9, 96.0, 5, 3)
    bad = WeibullDiagnosis(2.0, 95.0, 1.2, 110.0, 5, 3)
    texts_ok = [t.get_text() for t in weibull_plot(FAILURES, SUSPENSIONS, ok).texts]
    texts_bad = [t.get_text() for t in weibull_plot(FAILURES, SUSPENSIONS, bad).texts]
    assert not any("batch" in t for t in texts_ok)
    assert any("possible batch problem" in t for t in texts_bad)


def test_crow_amsaa_plot_counts_failures_and_states_the_verdict():
    times = [100, 180, 320, 610, 1200]
    ax = crow_amsaa_plot(times)
    points = [ln for ln in ax.get_lines() if ln.get_linestyle() == "None"][0]
    assert list(points.get_ydata()) == [1, 2, 3, 4, 5]
    assert any("IMPROVING" in t.get_text() or "DETERIORATING" in t.get_text()
               for t in ax.texts)


def test_rbd_plot_draws_one_block_per_component_and_system_r():
    system = Series(C("pump"), Parallel(C("A"), C("B")), KooN(2, C("s1"), C("s2"), C("s3")))
    r = {"pump": 0.95, "A": 0.9, "B": 0.9, "s1": 0.97, "s2": 0.97, "s3": 0.97}
    ax = rbd_plot(system, r)
    assert len(ax.patches) == 6
    assert f"{system.reliability(r):.4g}" in ax.get_title(loc="left")
    assert any(t.get_text() == "2-out-of-3" for t in ax.texts)


def test_style_does_not_leak_into_global_rcparams():
    before = dict(mpl.rcParams)
    weibull_plot(FAILURES, SUSPENSIONS)
    assert dict(mpl.rcParams) == before
