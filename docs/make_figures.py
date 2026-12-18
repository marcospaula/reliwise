"""Builds the figures used by the README and the documentation site.

Run from the repository root:  python docs/make_figures.py
All data are published reference cases, cited next to each figure.
"""

from pathlib import Path

import matplotlib

matplotlib.use("Agg")

from reliwise.plot import crow_amsaa_plot, rbd_plot, weibull_plot  # noqa: E402
from reliwise.quantitative.rbd import Component as C  # noqa: E402
from reliwise.quantitative.rbd import KooN, Parallel, Series  # noqa: E402

OUT = Path(__file__).parent / "images"

# The New Weibull Handbook, Table 2-3 ("rivet failures"): 5 failures, 3 suspensions.
RIVET_FAILURES = [30, 49, 82, 90, 96]
RIVET_SUSPENSIONS = [10, 45, 100]

# ReliaWiki, Crow-AMSAA (NHPP) worked example: 22 failures, failure-terminated at 620 h.
RELIAWIKI_CROW = [2.7, 10.3, 12.5, 30.6, 57.0, 61.3, 80.0, 109.5, 125.0, 128.6, 143.8,
                  167.9, 229.2, 296.7, 320.6, 328.2, 366.2, 396.7, 421.1, 438.2, 501.2,
                  620.0]


def main() -> None:
    OUT.mkdir(exist_ok=True)

    ax = weibull_plot(RIVET_FAILURES, RIVET_SUSPENSIONS,
                      title="Rivet failures (New Weibull Handbook, Table 2-3)")
    ax.figure.savefig(OUT / "weibull_rivets.png")

    ax = crow_amsaa_plot(RELIAWIKI_CROW,
                         title="Crow-AMSAA (ReliaWiki worked example)")
    ax.figure.savefig(OUT / "crow_amsaa_reliawiki.png")

    system = Series(C("pump"), Parallel(C("valve A"), C("valve B")),
                    KooN(2, C("sensor 1"), C("sensor 2"), C("sensor 3")), C("controller"))
    r = {"pump": 0.95, "valve A": 0.90, "valve B": 0.90, "sensor 1": 0.97,
         "sensor 2": 0.97, "sensor 3": 0.97, "controller": 0.99}
    ax = rbd_plot(system, r, title="Illustrative system")
    ax.figure.savefig(OUT / "rbd_example.png")


if __name__ == "__main__":
    main()
