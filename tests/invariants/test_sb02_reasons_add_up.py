"""SB-02: for every result the reasons add up to the score, fit reasons plus fit adjustment to fit, and
engagement reasons plus engagement adjustment to engagement."""

from __future__ import annotations

from hypothesis import find, given

from scorebook.result import Result

from .strategies import Scenario, scenarios


def _adds_up(r: Result) -> bool:
    fit = sum(x.points for x in r.reasons if x.kind == "fit" or x.id.startswith("fit-"))
    engagement = sum(x.points for x in r.reasons if x.kind == "engagement" or x.id.startswith("engagement-"))
    return sum(x.points for x in r.reasons) == r.score and fit == r.fit and engagement == r.engagement


@given(scenarios())
def test_reasons_add_up(s: Scenario) -> None:
    for r in s.score():
        assert _adds_up(r), r


def _has(reason_id: str) -> object:
    return lambda s: any(x.id == reason_id for r in s.score() for x in r.reasons)


def test_reach_every_adjustment() -> None:
    for rid in ("fit-cap", "fit-floor", "engagement-cap", "engagement-floor"):
        find(scenarios(), _has(rid))  # type: ignore[arg-type]
