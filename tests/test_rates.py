"""PRD 3.1: a rate is a fraction first, then integer basis points with one round-half-up."""

from __future__ import annotations

import pytest

from scorebook.rates import percent, shown


@pytest.mark.parametrize(
    ("n", "d", "text"),
    [(2, 3, "66.67%"), (0, 0, "n/a"), (5, 8, "62.50%"), (1, 1, "100.00%"), (0, 2, "0.00%"), (1, 3, "33.33%"),
     (28, 30, "93.33%"), (25, 30, "83.33%"), (1, 8, "12.50%"), (1, 16, "6.25%"), (1, 32, "3.13%")],
)  # fmt: skip
def test_percent(n: int, d: int, text: str) -> None:
    assert percent(n, d) == text


def test_shown_puts_the_fraction_first() -> None:
    assert shown(2, 3) == "2 of 3, 66.67%"
    assert shown(0, 0) == "0 of 0, n/a"
