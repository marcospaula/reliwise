"""DOE: Design of Experiments.

Convention: factors are always in **coded units, ±1** (never 0/1). With ±1,
the main-effect and interaction columns are orthogonal, the effects are
estimated independently, and a factor's effect is simply the mean response at
the high level minus the mean at the low level. `pyDOE3.fullfact` returns 0/1,
so we convert.

A relationship that confuses many people:

    effect = 2 x regression coefficient

The effect is the change in y from -1 to +1 (two coded units); the coefficient
is the change per unit. `effects_table` reports both.

Link to reliability: DOE plans **accelerated life tests (ALT)**: which stress
combinations (temperature, load, voltage) to run, and at what resolution the
interactions can be separated from the main effects.
"""

from __future__ import annotations

from dataclasses import dataclass
from itertools import combinations

import numpy as np
import pandas as pd
from pyDOE3 import ccdesign, fracfact, ff2n, pbdesign


# ---------------------------------------------------------------------------
# Design matrix generators
# ---------------------------------------------------------------------------

def full_factorial(names: list[str]) -> pd.DataFrame:
    """Full 2^k factorial in ±1. Costs 2^k runs."""
    m = ff2n(len(names))
    return pd.DataFrame(m, columns=names)


def fractional_factorial(generator: str) -> pd.DataFrame:
    """Fractional 2^(k-p) factorial from a pyDOE3 generator string.

    E.g. `fractional_factorial("a b c abc")` gives a 2^(4-1) design: 8 runs,
    4 factors, with the 4th factor aliased with the three-factor interaction ABC.

    Fractionating has a price: fewer runs are paid for with **aliasing**. The
    generator string states it: "abc" means D = ABC, so the defining relation
    is I = ABCD (resolution IV), and each main effect is aliased with a
    three-factor interaction.
    """
    m = fracfact(generator)
    names = generator.split()
    return pd.DataFrame(m, columns=[f"x{i+1}" if len(n) > 1 else n
                                     for i, n in enumerate(names)])


def plackett_burman(n_factors: int) -> pd.DataFrame:
    """Plackett-Burman: screening many factors with few runs.

    Resolution III: main effects are aliased with two-factor interactions.
    Use it to **screen** which factors matter; it cannot model interactions.
    """
    m = pbdesign(n_factors)
    return pd.DataFrame(m[:, :n_factors], columns=[f"x{i+1}" for i in range(n_factors)])


def central_composite(n_factors: int, alpha: str = "orthogonal",
                      face: str = "circumscribed") -> pd.DataFrame:
    """Central Composite Design (RSM): fits curvature (quadratic terms).

    A 2^k factorial cannot estimate curvature: with only two levels, every
    factor is a straight line (center points can reveal that curvature exists,
    but not which factor causes it). The CCD adds axial and center points to
    estimate the quadratic terms.
    """
    m = ccdesign(n_factors, center=(1, 1), alpha=alpha, face=face)
    return pd.DataFrame(m, columns=[f"x{i+1}" for i in range(n_factors)])


# ---------------------------------------------------------------------------
# Effects analysis
# ---------------------------------------------------------------------------

@dataclass
class Effect:
    term: str
    effect: float
    coefficient: float
    order: int


def _interaction_column(design: pd.DataFrame, cols: tuple[str, ...]) -> np.ndarray:
    out = np.ones(len(design))
    for c in cols:
        out = out * design[c].to_numpy()
    return out


def effects_table(design: pd.DataFrame, response, max_order: int = 2) -> pd.DataFrame:
    """Main effects and interactions up to `max_order`, for a balanced ±1 design.

    effect = mean(y | column = +1) - mean(y | column = -1)
    coefficient = effect / 2
    """
    y = np.asarray(response, dtype=float)
    if len(y) != len(design):
        raise ValueError(f"response has {len(y)} values, design has {len(design)} runs")

    vals = np.unique(design.to_numpy())
    if not np.all(np.isin(vals, [-1.0, 1.0])):
        raise ValueError(
            "design must be in coded units (±1); "
            f"found levels {vals.tolist()}. Use full_factorial()/code()."
        )

    rows: list[Effect] = []
    names = list(design.columns)
    for order in range(1, max_order + 1):
        for combo in combinations(names, order):
            col = _interaction_column(design, combo)
            hi, lo = y[col > 0], y[col < 0]
            if len(hi) == 0 or len(lo) == 0:
                continue  # degenerate column (aliased with the mean)
            eff = hi.mean() - lo.mean()
            rows.append(Effect(":".join(combo), eff, eff / 2, order))

    df = pd.DataFrame(rows)
    df["abs_effect"] = df.effect.abs()
    return df.sort_values("abs_effect", ascending=False).drop(columns="abs_effect")


def code(values, low: float, high: float) -> np.ndarray:
    """Converts natural units to ±1. The center maps to 0."""
    values = np.asarray(values, dtype=float)
    if high == low:
        raise ValueError("high and low cannot be equal")
    mid, half = (high + low) / 2.0, (high - low) / 2.0
    return (values - mid) / half


def decode(coded, low: float, high: float) -> np.ndarray:
    """Inverse of `code`."""
    coded = np.asarray(coded, dtype=float)
    mid, half = (high + low) / 2.0, (high - low) / 2.0
    return coded * half + mid


def pareto_of_effects(effects: pd.DataFrame, top: int = 10) -> pd.DataFrame:
    """Sorts by abs(effect). The standard reading: a few factors dominate."""
    return effects.reindex(effects.effect.abs().sort_values(ascending=False).index).head(top)


def is_orthogonal(design: pd.DataFrame) -> bool:
    """Orthogonal columns <=> X'X is diagonal.

    Otherwise the effect estimates contaminate each other.
    """
    x = design.to_numpy(dtype=float)
    gram = x.T @ x
    return np.allclose(gram, np.diag(np.diag(gram)))
