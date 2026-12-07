"""SB-05: 0 <= fit <= fit.cap, 0 <= engagement <= engagement.cap, the score within their sum, and each rule's
points between 0 and its cap."""

from __future__ import annotations

from hypothesis import find, given

from .strategies import Scenario, scenarios


@given(scenarios())
def test_bounds(s: Scenario) -> None:
    m = s.model
    caps = {r.id: r.cap for r in m.engagement.rules}
    for r in s.score():
        assert 0 <= r.fit <= m.fit.cap
        assert 0 <= r.engagement <= m.engagement.cap
        assert 0 <= r.score <= m.fit.cap + m.engagement.cap
        for x in r.reasons:
            if x.kind == "engagement":
                assert min(0, caps[x.id]) <= x.points <= max(0, caps[x.id])


def _reaches(pred: object) -> None:
    find(scenarios(), lambda s: any(pred(x) for r in s.score() for x in r.reasons))  # type: ignore[operator]


def test_reach_rule_cap_binds_expiry_and_truncation() -> None:
    _reaches(lambda x: x.kind == "engagement" and x.detail["uncapped"] != x.points)  # a rule cap binds
    _reaches(lambda x: x.kind == "engagement" and x.detail["expired"] > 0)  # an expired event
    _reaches(
        lambda x: x.kind == "engagement" and x.detail["hundredths"] % 100 != 0
    )  # truncation with a remainder
