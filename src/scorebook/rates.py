"""Rates (PRD 3.1): a fraction first, then integer basis points with one round-half-up. No float anywhere."""

from __future__ import annotations


def percent(numerator: int, denominator: int) -> str:
    """``66.67%`` for 2 of 3; ``n/a`` for a zero denominator, never ``0.00%``."""
    if denominator == 0:
        return "n/a"
    basis_points = (2 * numerator * 10000 + denominator) // (2 * denominator)
    return f"{basis_points // 100}.{basis_points % 100:02d}%"


def shown(numerator: int, denominator: int) -> str:
    """``2 of 3, 66.67%``."""
    return f"{numerator} of {denominator}, {percent(numerator, denominator)}"
