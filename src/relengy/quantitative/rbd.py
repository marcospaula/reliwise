"""RBD: Reliability Block Diagrams and importance measures.

The gap this fills: the `reliability` package covers life data analysis, ALT
and repairable systems, but **has no RBD**.

Configurations (ReliaWiki, *RBDs and Analytical System Reliability*):

    Series     R = Π Rᵢ                    every block must work
    Parallel   R = 1 − Π (1 − Rᵢ)          one working block is enough
    k-out-of-n at least k of the n work    (parallel is 1-out-of-n; series is n-out-of-n)

**Birnbaum importance** = ∂R_sys/∂Rᵢ: how much system reliability changes per
unit change in the reliability of component i. Computed exactly by pivotal
decomposition, with no numerical derivative:

    R_sys = Rᵢ·R_sys(Rᵢ=1) + (1−Rᵢ)·R_sys(Rᵢ=0)
    ⟹ ∂R_sys/∂Rᵢ = R_sys(Rᵢ=1) − R_sys(Rᵢ=0)

Birnbaum importance **does not depend on Rᵢ**, so a component that is already
highly reliable can still score high. It measures structural *potential*. It
says nothing about where the risk lies today. To prioritize improvements, use
`criticality_importance`, which weights Birnbaum by the current state.

⚠ Assumes **independent** components, as all RBD algebra does. Under common
cause the results no longer hold; model the dependence explicitly instead,
with a Bayesian network or a common-cause factor (beta-factor model).
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Sequence


class Node:
    """Base class. An RBD is a tree of Series/Parallel/KooN nodes with Component leaves."""

    def reliability(self, r: dict[str, float]) -> float:
        raise NotImplementedError

    def components(self) -> set[str]:
        raise NotImplementedError


@dataclass(frozen=True)
class Component(Node):
    name: str

    def reliability(self, r: dict[str, float]) -> float:
        try:
            return r[self.name]
        except KeyError:
            raise KeyError(f"no reliability for component {self.name!r}") from None

    def components(self) -> set[str]:
        return {self.name}


@dataclass(frozen=True)
class Series(Node):
    children: tuple[Node, ...]

    def __init__(self, *children: Node):
        if not children:
            raise ValueError("Series needs at least one block")
        object.__setattr__(self, "children", tuple(children))

    def reliability(self, r: dict[str, float]) -> float:
        out = 1.0
        for c in self.children:
            out *= c.reliability(r)
        return out

    def components(self) -> set[str]:
        return set().union(*(c.components() for c in self.children))


@dataclass(frozen=True)
class Parallel(Node):
    children: tuple[Node, ...]

    def __init__(self, *children: Node):
        if not children:
            raise ValueError("Parallel needs at least one block")
        object.__setattr__(self, "children", tuple(children))

    def reliability(self, r: dict[str, float]) -> float:
        out = 1.0
        for c in self.children:
            out *= 1.0 - c.reliability(r)
        return 1.0 - out

    def components(self) -> set[str]:
        return set().union(*(c.components() for c in self.children))


@dataclass(frozen=True)
class KooN(Node):
    """k-out-of-n: the system works if at least `k` of its `n` blocks work.

    When the blocks have different reliabilities there is no simple closed
    form, so we use dynamic programming over the distribution of the number of
    working blocks (Poisson binomial). Exact, O(n²).
    """

    k: int
    children: tuple[Node, ...]

    def __init__(self, k: int, *children: Node):
        n = len(children)
        if n == 0:
            raise ValueError("KooN needs blocks")
        if not 1 <= k <= n:
            raise ValueError(f"k={k} outside 1..{n}")
        object.__setattr__(self, "k", k)
        object.__setattr__(self, "children", tuple(children))

    def reliability(self, r: dict[str, float]) -> float:
        probs = [c.reliability(r) for c in self.children]
        # dist[j] = P(exactly j blocks working)
        dist = [1.0]
        for p in probs:
            nxt = [0.0] * (len(dist) + 1)
            for j, d in enumerate(dist):
                nxt[j] += d * (1.0 - p)
                nxt[j + 1] += d * p
            dist = nxt
        return sum(dist[self.k:])

    def components(self) -> set[str]:
        return set().union(*(c.components() for c in self.children))


# ---------------------------------------------------------------------------
# Importance measures
# ---------------------------------------------------------------------------

def _with(r: dict[str, float], name: str, value: float) -> dict[str, float]:
    d = dict(r)
    d[name] = value
    return d


def birnbaum_importance(system: Node, r: dict[str, float]) -> dict[str, float]:
    """∂R_sys/∂Rᵢ by pivotal decomposition. Exact, with no numerical derivative.

    Independent of Rᵢ. It measures structural potential; for current risk, use
    `criticality_importance`.
    """
    _validate(system, r)
    return {
        name: system.reliability(_with(r, name, 1.0))
        - system.reliability(_with(r, name, 0.0))
        for name in sorted(system.components())
    }


def criticality_importance(system: Node, r: dict[str, float]) -> dict[str, float]:
    """I_C(i) = I_B(i) · (1 − Rᵢ) / (1 − R_sys).

    Probability that component i has failed **and** caused the system failure,
    given that the system has failed. Use it to prioritize where to invest: it
    weights the structural potential (Birnbaum) by the current state.
    """
    _validate(system, r)
    r_sys = system.reliability(r)
    if math.isclose(r_sys, 1.0):
        raise ValueError(
            "R_sys = 1: no component can be critical; criticality importance is "
            "undefined (division by zero)"
        )
    ib = birnbaum_importance(system, r)
    return {n: ib[n] * (1.0 - r[n]) / (1.0 - r_sys) for n in sorted(ib)}


def _validate(system: Node, r: dict[str, float]) -> None:
    missing = system.components() - set(r)
    if missing:
        raise KeyError(f"no reliability given for: {sorted(missing)}")
    bad = {n: v for n, v in r.items() if not 0.0 <= v <= 1.0}
    if bad:
        raise ValueError(f"reliabilities outside [0,1]: {bad}")


# ---------------------------------------------------------------------------
# Bridge from Weibull fits
# ---------------------------------------------------------------------------

def weibull_reliability(t: float, beta: float, eta: float) -> float:
    """R(t) = e^(−(t/η)^β). Feeds the RBD from Weibull fits."""
    if t < 0:
        raise ValueError("t < 0")
    if beta <= 0 or eta <= 0:
        raise ValueError("beta and eta must be positive")
    return math.exp(-((t / eta) ** beta))


def reliabilities_at(t: float, params: dict[str, tuple[float, float]]) -> dict[str, float]:
    """Converts {component: (beta, eta)} into {component: R(t)}."""
    return {n: weibull_reliability(t, b, e) for n, (b, e) in params.items()}


def mission_reliability(system: Node, t: float,
                        params: dict[str, tuple[float, float]]) -> float:
    """R_sys(t) from the β/η of each component."""
    return system.reliability(reliabilities_at(t, params))


def series_of(names: Sequence[str]) -> Series:
    return Series(*(Component(n) for n in names))


def parallel_of(names: Sequence[str]) -> Parallel:
    return Parallel(*(Component(n) for n in names))
