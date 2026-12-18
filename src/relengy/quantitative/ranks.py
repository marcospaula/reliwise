"""Median ranks with suspensions — New Weibull Handbook, ch. 2.9-2.11.

Benard (eq. 2-6):    median rank = (i - 0.3) / (N + 0.4)
Auth/Johnson (2-5):  adjusted rank = [rev * prev + (N + 1)] / (rev + 1)

`rev` is the reverse rank and `prev` the adjusted rank of the previous failure.
The adjustment method is Leonard Johnson's (The Statistical Treatment of
Fatigue Experiments, 1964); eq. 2-5 is Drew Auth's simplification of Johnson's
formula, which the handbook says "gives exactly the same adjustment".
With suspensions, `i` in Benard's equation is the *adjusted* rank, not the raw
rank.
"""

from __future__ import annotations

import warnings

import numpy as np


def benard_median_rank(i, n: int) -> np.ndarray:
    """Benard's approximation. Accurate to ~1% for n=5 and ~0.1% for n=50.

    Benard & Bos-Levenbach (1953), "The Plotting of Observations on Probability
    Paper", Statistica Neerlandica 7, 163-173, as cited in the New Weibull
    Handbook (5th ed.), whose text spells the name "Benard".
    """
    return (np.asarray(i, dtype=float) - 0.3) / (n + 0.4)


def bernard_median_rank(i, n: int) -> np.ndarray:
    """Deprecated misspelling of :func:`benard_median_rank`."""
    warnings.warn(
        "bernard_median_rank is deprecated; use benard_median_rank (the method is Benard's, 1953)",
        DeprecationWarning,
        stacklevel=2,
    )
    return benard_median_rank(i, n)


def adjusted_ranks(failures, right_censored=()) -> tuple[np.ndarray, np.ndarray]:
    """Johnson adjusted ranks for data with suspensions, via Auth's eq. 2-5.

    Returns (sorted failure ages, adjusted ranks). Suspensions get no rank of
    their own — they only push the ranks of the failures that follow them
    upward, which is the mechanism behind "suspensions increase eta"
    (handbook 2.11).
    """
    f = np.asarray(failures, dtype=float)
    c = np.asarray(right_censored, dtype=float)
    n = f.size + c.size

    # Sort everything together, marking which entries are failures.
    ages = np.concatenate([f, c])
    is_failure = np.concatenate([np.ones(f.size, bool), np.zeros(c.size, bool)])
    order = np.argsort(ages, kind="stable")
    ages, is_failure = ages[order], is_failure[order]

    out_ages, out_ranks = [], []
    prev = 0.0
    for pos, (age, failed) in enumerate(zip(ages, is_failure)):
        if not failed:
            continue
        reverse_rank = n - pos          # pos is 0-indexed; the reverse rank is 1-indexed
        adj = (reverse_rank * prev + (n + 1)) / (reverse_rank + 1)
        out_ages.append(age)
        out_ranks.append(adj)
        prev = adj

    return np.array(out_ages), np.array(out_ranks)


def median_ranks_with_suspensions(failures, right_censored=()):
    """Convenience: returns (ages, median ranks as a fraction) ready to plot."""
    n = len(failures) + len(right_censored)
    ages, adj = adjusted_ranks(failures, right_censored)
    return ages, benard_median_rank(adj, n)
