from __future__ import annotations

import pytest

from scorebook import clock


def test_parse_the_one_form() -> None:
    assert clock.parse("1970-01-01T00:00:00Z") == 0
    assert clock.parse("2026-09-01T00:00:00Z") - clock.parse("2026-08-31T00:00:00Z") == 86400


@pytest.mark.parametrize(
    "bad",
    [
        "2026-09-01T00:00:00",  # missing Z
        "2026-09-01T00:00:00+00:00",  # an offset
        "2026-09-01T00:00:00.5Z",  # fractional seconds
        "2026-09-01 00:00:00Z",  # a space separator
        "2026-13-01T00:00:00Z",  # month 13
        "2026-02-30T00:00:00Z",  # no such day
        "2026-08-29 15:00",  # WE-37's bad cell
        "",
        "\uff12\uff10\uff12\uff16-09-01T00:00:00Z",  # full-width digits
    ],
)
def test_parse_rejects(bad: str) -> None:
    with pytest.raises(ValueError):
        clock.parse(bad)


def test_age_boundaries_of_e024_and_e025() -> None:
    s = clock.parse("2026-09-01T00:00:00Z")
    assert s - clock.parse("2026-08-24T00:00:01Z") == 691_199
    assert clock.age_days(s, clock.parse("2026-08-24T00:00:01Z")) == 7
    assert clock.age_days(s, clock.parse("2026-08-24T00:00:00Z")) == 8
    assert clock.age_days(s, s) == 0
