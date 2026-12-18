"""Checks the median ranks against Table 2-3 of the New Weibull Handbook (p. 2-7).

"RIVET FAILURES" data: suspensions at 10, 45, 100; failures at 30, 49, 82, 90, 96.
N = 8. The book publishes the adjusted ranks and the median ranks; they are the reference.
"""

import numpy as np
import pytest

from reliwise.io.censoring import split_signed
from reliwise.quantitative.ranks import (
    adjusted_ranks,
    benard_median_rank,
    bernard_median_rank,
    median_ranks_with_suspensions,
)

FAILURES = [30, 49, 82, 90, 96]
SUSPENSIONS = [10, 45, 100]

# Table 2-3, column "Adjusted Rank (i)"
EXPECTED_ADJ = [1.125, 2.438, 3.750, 5.063, 6.375]

# Table 2-3, column "Median Rank", as PRINTED in the book.
# The second value (25.5) is wrong in the book: with adjusted rank 2.4375 and N=8,
# Benard gives (2.4375 - 0.3)/8.4 = 25.446%, which rounds to 25.4.
# The other four match. A typographical erratum (or OCR noise: 4 read as 5).
# The book's value stays visible here, and the test checks the correct value.
BOOK_MR_PCT = [9.8, 25.5, 41.1, 56.7, 72.3]
CORRECT_MR_PCT = [9.8, 25.4, 41.1, 56.7, 72.3]
BOOK_ERRATUM_INDEX = 1


def test_adjusted_ranks_match_table_2_3():
    ages, adj = adjusted_ranks(FAILURES, SUSPENSIONS)
    assert ages.tolist() == FAILURES
    np.testing.assert_allclose(adj, EXPECTED_ADJ, atol=1e-3)


def test_median_ranks_match_table_2_3():
    _, mr = median_ranks_with_suspensions(FAILURES, SUSPENSIONS)
    np.testing.assert_allclose(mr * 100, CORRECT_MR_PCT, atol=0.05)


def test_book_table_2_3_has_a_rounding_erratum():
    """Pins the known discrepancy, so it is not 'rediscovered' as a bug of ours."""
    _, mr = median_ranks_with_suspensions(FAILURES, SUSPENSIONS)
    i = BOOK_ERRATUM_INDEX
    ours = mr[i] * 100
    assert ours == pytest.approx(25.446, abs=1e-3)
    assert round(ours, 1) == CORRECT_MR_PCT[i] == 25.4
    assert BOOK_MR_PCT[i] == 25.5  # what is printed, and what we deliberately do not reproduce


def test_benard_worked_example_from_page_2_8():
    """The book: adjusted rank 1.125, N=8 -> 9.82%."""
    assert benard_median_rank(1.125, 8) * 100 == pytest.approx(9.82, abs=0.01)


def test_suspensions_do_not_shift_ranks_before_they_occur():
    """Handbook 2.9: 'suspended items do not affect rank numbers until after they occur.'

    The suspension at 10 precedes every failure, so the first adjusted rank
    must NOT stay at 1.0: the suspension counts in N and in the reverse rank.
    A suspension after all the failures cannot change anything before it.
    """
    _, adj_with = adjusted_ranks([30, 49], [100])
    _, adj_without = adjusted_ranks([30, 49], [])
    # The suspension at 100 comes after both failures: their ranks
    # stay 1 and 2 (unchanged), even though N goes from 2 to 3.
    np.testing.assert_allclose(adj_with, [1.0, 2.0], atol=1e-9)
    np.testing.assert_allclose(adj_without, [1.0, 2.0], atol=1e-9)


def test_split_signed_roundtrip():
    f, s = split_signed([504, -91, 1200, -300])
    assert f.tolist() == [504.0, 1200.0]
    assert s.tolist() == [91.0, 300.0]


def test_split_signed_rejects_zero():
    with pytest.raises(ValueError, match="ambiguous"):
        split_signed([100, 0, -50])


def test_bernard_alias_is_deprecated_but_still_works():
    """The old name (a misspelling, #9) still works, with a warning."""
    with pytest.warns(DeprecationWarning, match="benard_median_rank"):
        old = bernard_median_rank(1.125, 8)
    assert old == benard_median_rank(1.125, 8)
