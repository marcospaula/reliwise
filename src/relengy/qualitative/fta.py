"""Fault Tree Analysis: minimal cut sets and top event probability.

The bridge between qualitative and quantitative analysis. The tree is
qualitative (the logical structure of how failures combine); the minimal cut
sets are qualitative (which minimal combinations cause the top event); the top
event probability is quantitative and can be fed from Weibull fits:
P(basic event) = F(t) = 1 - exp(-(t/eta)^beta).

Built on plain Python structures: a fault tree is small enough that a heavy
dependency is not worth it, and the Boolean algebra here is straightforward.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from itertools import product
from typing import Literal

Gate = Literal["AND", "OR"]


@dataclass(frozen=True)
class Node:
    name: str


@dataclass
class FaultTree:
    """Tree defined by a dictionary: node -> (gate, [children]).

    Leaves (basic events) are the names that never appear as a key.
    """

    top: str
    gates: dict[str, tuple[Gate, list[str]]]

    def basic_events(self) -> set[str]:
        internal = set(self.gates)
        children = {c for _, kids in self.gates.values() for c in kids}
        return children - internal

    def _cut_sets(self, node: str) -> list[frozenset[str]]:
        if node not in self.gates:
            return [frozenset({node})]

        gate, children = self.gates[node]
        child_sets = [self._cut_sets(c) for c in children]

        if gate == "OR":
            # Union: any single child causes the parent.
            return [cs for sets in child_sets for cs in sets]
        if gate == "AND":
            # Cartesian product: all children must occur together.
            return [frozenset().union(*combo) for combo in product(*child_sets)]
        raise ValueError(f"unknown gate: {gate!r}")

    def minimal_cut_sets(self) -> list[frozenset[str]]:
        """Cut sets after removing supersets (minimization by absorption)."""
        cuts = self._cut_sets(self.top)
        # Sort by size: a set can only be absorbed by one that is smaller or equal.
        cuts = sorted(set(cuts), key=len)
        minimal: list[frozenset[str]] = []
        for c in cuts:
            if not any(m <= c for m in minimal):
                minimal.append(c)
        return minimal

    def top_probability(self, probs: dict[str, float], exact: bool = True) -> float:
        """Top event probability, given INDEPENDENT basic events.

        Independence is an assumption. Items from the same batch, in the same
        environment or maintained by the same crew fail together. Under common
        cause, this result **underestimates** the top event through an AND gate
        and **overestimates** it through an OR gate. Modelling dependence means
        leaving fault tree algebra: a Bayesian network over the same events
        reproduces this value exactly when there is no common cause, and departs
        from it when there is.

        `exact=True` applies inclusion-exclusion over the minimal cut sets. It
        is exact but **exponential in the number of cut sets**: the loop runs
        over 2^(number of cut sets) − 1 terms. The practical ceiling is about
        20–25 cut sets (25 already means ~33 million iterations). Beyond that,
        the industry's scalable standard is to convert the tree into a BDD
        (binary decision diagram), which gives the exact probability without
        expanding the union term by term. This module stays with
        inclusion-exclusion on purpose: trees within that ceiling are small, and
        the code stays transparent.
        `exact=False` uses the rare-event approximation (the sum of the cut set
        probabilities), which OVERESTIMATES the top event and is acceptable only
        for small probabilities. The sum can exceed 1.0; the result is then
        capped at 1.0 and carries no information beyond being an upper bound.
        """
        missing = self.basic_events() - set(probs)
        if missing:
            raise ValueError(f"no probability given for basic events: {sorted(missing)}")

        mcs = self.minimal_cut_sets()

        def p_cut(cut: frozenset[str]) -> float:
            p = 1.0
            for e in cut:
                p *= probs[e]
            return p

        if not exact:
            return min(1.0, sum(p_cut(c) for c in mcs))

        # Inclusion-exclusion: P(U Ci) = sum P(Ci) - sum P(Ci n Cj) + ...
        total = 0.0
        n = len(mcs)
        for mask in range(1, 1 << n):
            union: set[str] = set()
            bits = 0
            for i in range(n):
                if mask >> i & 1:
                    union |= mcs[i]
                    bits += 1
            p = 1.0
            for e in union:
                p *= probs[e]
            total += p if bits % 2 else -p
        return total


def weibull_cdf(t: float, beta: float, eta: float) -> float:
    """F(t), to feed basic events from Weibull fits."""
    return 1.0 - math.exp(-((t / eta) ** beta))
