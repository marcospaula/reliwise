"""Converts the handbook/SuperSMITH data convention to what Python packages expect.

Abernethy and SuperSMITH use a single column where the sign carries the meaning:
a positive value is a failure, a negative value is a suspension (right-censored).
The Python packages (`reliability`, `predictr`, `surpyval`) expect two lists.
"""

from __future__ import annotations

import numpy as np


def split_signed(values) -> tuple[np.ndarray, np.ndarray]:
    """Splits the signed single-column convention into (failures, suspensions).

    Suspensions come in negative and are returned as absolute values.

    >>> f, s = split_signed([504, -91, 1200, -300])
    >>> f.tolist(), s.tolist()
    ([504.0, 1200.0], [91.0, 300.0])
    """
    arr = np.asarray(values, dtype=float)

    if np.any(arr == 0):
        raise ValueError(
            "age zero is ambiguous in this convention: the sign cannot tell a "
            "failure from a suspension at t=0. Handle those records explicitly."
        )
    if np.any(np.isnan(arr)):
        raise ValueError("NaN values present; clean the data before converting.")

    failures = arr[arr > 0]
    censored = -arr[arr < 0]
    return failures, censored


def to_signed(failures, right_censored=()) -> np.ndarray:
    """Inverse operation: back to the signed single column."""
    f = np.asarray(failures, dtype=float)
    c = np.asarray(right_censored, dtype=float)
    if np.any(f <= 0) or np.any(c <= 0):
        raise ValueError("ages must be strictly positive.")
    return np.concatenate([f, -c])
