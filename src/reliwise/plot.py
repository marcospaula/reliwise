"""Plots with one consistent look: Weibull probability paper, Crow-AMSAA, RBD.

Needs matplotlib: ``pip install reliwise[plot]``. Each function draws on the
`ax` you pass, or on a new figure, and returns the Axes. The style is applied
only inside the call (``matplotlib.rc_context``), so your global settings are
left alone.

The Weibull plot shows MRR and MLE together on purpose: their disagreement is
the handbook's batch-problem signal (5.3.3), and a plot of only one of them
hides it.
"""

from __future__ import annotations

import math

import numpy as np

from .quantitative.fitting import BATCH_SUSPICION_RATIO, WeibullDiagnosis, fit_diagnostic
from .quantitative.growth import CrowAMSAA, crow_amsaa
from .quantitative.ranks import median_ranks_with_suspensions
from .quantitative.rbd import Component, KooN, Node, Parallel, Series

try:
    import matplotlib.pyplot as plt
except ImportError as exc:  # pragma: no cover - exercised only without the extra
    raise ImportError(
        "reliwise.plot needs matplotlib: pip install reliwise[plot]"
    ) from exc

# Palette: slots 1-2 of a categorical palette validated for colour-vision
# deficiency on a white surface, plus neutral text and grid inks.
SURFACE = "#ffffff"
TEXT = "#191919"
TEXT_MUTED = "#666666"
GRID = "#e4e4e4"
SERIES = ("#257de0", "#f47230")  # blue, orange
BLOCK_FILL = "#eef5fd"

STYLE = {
    "figure.facecolor": SURFACE,
    "axes.facecolor": SURFACE,
    "savefig.facecolor": SURFACE,
    "font.size": 10,
    "axes.titlesize": 12,
    "axes.titleweight": "bold",
    "axes.titlelocation": "left",
    "axes.titlepad": 12,
    "axes.labelcolor": TEXT_MUTED,
    "axes.edgecolor": GRID,
    "axes.linewidth": 0.8,
    "axes.spines.top": False,
    "axes.spines.right": False,
    "axes.grid": True,
    "axes.axisbelow": True,
    "grid.color": GRID,
    "grid.linewidth": 0.6,
    "xtick.color": TEXT_MUTED,
    "ytick.color": TEXT_MUTED,
    "xtick.major.size": 0,
    "ytick.major.size": 0,
    "xtick.minor.size": 0,
    "ytick.minor.size": 0,
    "text.color": TEXT,
    "legend.frameon": False,
    "legend.fontsize": 9,
    "lines.linewidth": 1.6,
    "savefig.dpi": 150,
    "savefig.bbox": "tight",
}

# Weibull paper: y = ln(-ln(1 - F)). Ticks in % unreliability.
_F_TICKS = (0.01, 0.02, 0.05, 0.1, 0.2, 0.3, 0.5, 0.632, 0.8, 0.9, 0.95, 0.99, 0.999)


def _weibull_y(f):
    f = np.asarray(f, dtype=float)
    return np.log(-np.log1p(-f))


def _plain_log_axis(axis) -> None:
    """Log axis labelled 1, 2, 5, 10, 20, 50... instead of 10^n."""
    from matplotlib.ticker import FuncFormatter, LogLocator, NullFormatter

    axis.set_major_locator(LogLocator(base=10, subs=(1.0, 2.0, 5.0)))
    axis.set_major_formatter(FuncFormatter(lambda v, _: f"{v:,.6g}"))
    axis.set_minor_formatter(NullFormatter())


def _titles(ax, title: str, subtitle: str | None) -> None:
    """Bold title on the left; an optional muted subtitle under it."""
    if subtitle:
        ax.set_title(title, pad=24)
        ax.text(0, 1.02, subtitle, transform=ax.transAxes, fontsize=9,
                color=TEXT_MUTED, va="bottom", ha="left")
    else:
        ax.set_title(title)


def _new_axes(ax, figsize):
    if ax is None:
        _, ax = plt.subplots(figsize=figsize, layout="constrained")
    return ax


def weibull_plot(failures, right_censored=(), diagnosis: WeibullDiagnosis | None = None,
                 ax=None, title: str = "Weibull probability plot"):
    """Weibull probability paper with the data and both the MRR and MLE lines.

    Points are Benard median ranks, with Johnson's adjustment for suspensions
    (suspensions are not plotted, as in the handbook). If `diagnosis` is not
    given it is computed with `fit_diagnostic`. When the beta ratio falls
    below `BATCH_SUSPICION_RATIO`, a note under the title says so.
    """
    failures = list(failures)
    right_censored = list(right_censored)
    if diagnosis is None:
        diagnosis = fit_diagnostic(failures, right_censored or None)
    ages, ranks = median_ranks_with_suspensions(failures, right_censored)

    with plt.rc_context(STYLE):
        ax = _new_axes(ax, (7.0, 4.8))
        ax.set_xscale("log")

        lo, hi = float(np.min(ages)) / 2.0, float(np.max(ages)) * 2.0
        t = np.geomspace(lo, hi, 200)
        fits = (
            ("MRR (RRX)", diagnosis.beta_mrr, diagnosis.eta_mrr),
            ("MLE", diagnosis.beta_mle, diagnosis.eta_mle),
        )
        for (name, beta, eta), color in zip(fits, SERIES):
            y = beta * (np.log(t) - math.log(eta))
            ax.plot(t, y, color=color, label=f"{name}: β = {beta:.3g}, η = {eta:,.4g}")

        ax.plot(ages, _weibull_y(ranks), "o", color=SERIES[0], markersize=6.5,
                markeredgecolor=SURFACE, markeredgewidth=1.0, zorder=3,
                label=f"failures (n = {len(failures)}, suspensions = {len(right_censored)})")

        # η is read where the line crosses 63.2 %.
        ax.axhline(0.0, color=TEXT_MUTED, linewidth=0.8, linestyle=(0, (4, 3)), zorder=1)

        y_min = min(_weibull_y(ranks).min(), _weibull_y(0.01)) - 0.3
        y_max = max(_weibull_y(ranks).max(), _weibull_y(0.9)) + 0.3
        ticks = [f for f in _F_TICKS if y_min <= _weibull_y(f) <= y_max]
        ax.set_yticks(_weibull_y(ticks))
        ax.set_yticklabels([f"{100 * f:g}" for f in ticks])
        ax.set_ylim(y_min, y_max)
        ax.set_xlim(lo, hi)
        _plain_log_axis(ax.xaxis)
        ax.set_xlabel("time to failure")
        ax.set_ylabel("unreliability, F(t) [%]")
        note = None
        if diagnosis.batch_suspected:
            note = (f"β_MLE / β_MRR = {diagnosis.ratio:.2f} < {BATCH_SUSPICION_RATIO}: "
                    "possible batch problem (handbook 5.3.3)")
        _titles(ax, title, note)
        ax.legend(loc="upper left")
    return ax


def crow_amsaa_plot(failure_times, model: CrowAMSAA | None = None, ax=None,
                    title: str = "Crow-AMSAA reliability growth"):
    """Cumulative failures against cumulative time, log-log, with the fitted N(t) = λt^β.

    If `model` is not given it is fitted with `crow_amsaa` (failure-terminated).
    On log-log axes the model is a straight line of slope β: a slope below 1
    means the failure intensity is falling (reliability growth).
    """
    times = np.asarray(failure_times, dtype=float)
    if model is None:
        model = crow_amsaa(times)

    with plt.rc_context(STYLE):
        ax = _new_axes(ax, (7.0, 4.8))
        ax.set_xscale("log")
        ax.set_yscale("log")

        t = np.geomspace(times[0], model.t_end, 200)
        ax.plot(t, model.lam * t**model.beta, color=SERIES[0],
                label=f"N(t) = λt^β: β = {model.beta:.3g}, λ = {model.lam:.3g}")
        ax.plot(times, np.arange(1, times.size + 1), "o", color=SERIES[0],
                markersize=6.5, markeredgecolor=SURFACE, markeredgewidth=1.0,
                zorder=3, label=f"failures (n = {times.size})")

        _plain_log_axis(ax.xaxis)
        _plain_log_axis(ax.yaxis)
        ax.set_xlabel("cumulative test time")
        ax.set_ylabel("cumulative failures")
        _titles(ax, title, model.verdict())
        ax.legend(loc="upper left")
    return ax


# -- RBD --------------------------------------------------------------------

_BOX_W, _BOX_H, _HGAP, _VGAP, _PAD = 1.6, 0.8, 0.5, 0.35, 0.35


def _size(node: Node) -> tuple[float, float]:
    if isinstance(node, Component):
        return _BOX_W, _BOX_H
    sizes = [_size(c) for c in node.children]
    if isinstance(node, Series):
        return (sum(w for w, _ in sizes) + _HGAP * (len(sizes) - 1),
                max(h for _, h in sizes))
    if isinstance(node, (Parallel, KooN)):
        return (max(w for w, _ in sizes) + 2 * _PAD,
                sum(h for _, h in sizes) + _VGAP * (len(sizes) - 1))
    raise TypeError(f"cannot draw {type(node).__name__}")


def _line(ax, xs, ys):
    ax.plot(xs, ys, color=TEXT_MUTED, linewidth=1.2, solid_capstyle="round", zorder=1)


def _draw(ax, node: Node, x: float, y: float, r: dict[str, float] | None) -> None:
    """Draws `node` with its left edge at x and its centre line at y."""
    w, h = _size(node)
    if isinstance(node, Component):
        ax.add_patch(plt.matplotlib.patches.FancyBboxPatch(
            (x, y - _BOX_H / 2), _BOX_W, _BOX_H,
            boxstyle="round,pad=0,rounding_size=0.08",
            facecolor=BLOCK_FILL, edgecolor=SERIES[0], linewidth=1.2, zorder=2))
        label = node.name if r is None else f"{node.name}\nR = {r[node.name]:.3g}"
        ax.text(x + _BOX_W / 2, y, label, ha="center", va="center",
                fontsize=9, color=TEXT, zorder=3)
        return

    if isinstance(node, Series):
        cx = x
        for i, c in enumerate(node.children):
            cw, _ = _size(c)
            _draw(ax, c, cx, y, r)
            if i < len(node.children) - 1:
                _line(ax, [cx + cw, cx + cw + _HGAP], [y, y])
            cx += cw + _HGAP
        return

    # Parallel / KooN: children stacked, joined by a bus on each side.
    top = y + h / 2
    centres = []
    for c in node.children:
        cw, ch = _size(c)
        cy = top - ch / 2
        centres.append(cy)
        _draw(ax, c, x + _PAD, cy, r)
        _line(ax, [x, x + _PAD], [cy, cy])
        _line(ax, [x + _PAD + cw, x + w], [cy, cy])
        top -= ch + _VGAP
    _line(ax, [x, x], [min(centres), max(centres)])
    _line(ax, [x + w, x + w], [min(centres), max(centres)])
    if isinstance(node, KooN):
        ax.text(x + w + 0.08, max(centres), f"{node.k}-out-of-{len(node.children)}",
                fontsize=8, color=TEXT_MUTED, va="bottom")


def rbd_plot(system: Node, r: dict[str, float] | None = None, ax=None,
             title: str | None = "Reliability block diagram"):
    """Draws an RBD: series left to right, parallel and k-out-of-n stacked.

    With `r` (component -> reliability) each block shows its R, and the title
    shows the system reliability.
    """
    w, h = _size(system)
    stub = 0.4
    with plt.rc_context(STYLE):
        ax = _new_axes(ax, (max(4.0, 1.1 * (w + 2 * stub)), max(1.6, 1.1 * h + 0.8)))
        _draw(ax, system, 0.0, 0.0, r)
        _line(ax, [-stub, 0.0], [0.0, 0.0])
        _line(ax, [w, w + stub], [0.0, 0.0])
        ax.set_xlim(-stub - 0.2, w + stub + 0.9)
        ax.set_ylim(-h / 2 - 0.25, h / 2 + 0.35)
        ax.set_aspect("equal")
        ax.axis("off")
        if title:
            if r is not None:
                title = f"{title}: R_sys = {system.reliability(r):.4g}"
            ax.set_title(title)
    return ax
