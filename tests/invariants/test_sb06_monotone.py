"""SB-06: one more event of a positive rule's type, at or before as_of, never lowers the score; one of a
negative rule's type never raises it."""

from __future__ import annotations

from hypothesis import assume, find, given
from hypothesis import strategies as st

from scorebook.dataset import Event

from .strategies import Scenario, known_time, scenarios


@st.composite
def with_one_more(draw: st.DrawFn) -> tuple[Scenario, Event, int]:
    s = draw(scenarios())
    assume(s.model.engagement.rules)
    rule = draw(st.sampled_from(s.model.engagement.rules))
    contact = draw(st.sampled_from(s.contacts))
    return s, Event("NEW", contact.id, rule.event_type, draw(known_time())), rule.points


def _scores(s: Scenario, extra: tuple[Event, ...]) -> dict[str, int]:
    return {r.contact_id: r.score for r in s.score(extra)}


@given(with_one_more())
def test_one_more_event(case: tuple[Scenario, Event, int]) -> None:
    s, event, points = case
    before, after = _scores(s, ()), _scores(s, (event,))
    assert before.keys() == after.keys()
    for cid in before:
        if points > 0:
            assert after[cid] >= before[cid]
        else:
            assert after[cid] <= before[cid]


def test_reach_strict_changes() -> None:
    def moved(sign: int) -> object:
        def check(case: tuple[Scenario, Event, int]) -> bool:
            s, event, points = case
            before, after = _scores(s, ()), _scores(s, (event,))
            return points * sign > 0 and any((after[c] - before[c]) * sign > 0 for c in before)

        return check

    find(with_one_more(), moved(1))  # type: ignore[arg-type]
    find(with_one_more(), moved(-1))  # type: ignore[arg-type]
