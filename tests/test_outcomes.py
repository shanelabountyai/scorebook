"""Outcome labels and the backtest population (PRD 8.2, 8.3): leakage rules L-5 and L-6 by name."""

from __future__ import annotations

from scorebook import clock
from scorebook.dataset import Contact, Deal
from scorebook.outcomes import label, population, window_end

CUT = clock.parse("2026-09-01T00:00:00Z")
END = window_end(CUT, 90)


def contact(cid: str = "K", created: int = CUT - 1) -> Contact:
    return Contact(cid, "x@example.com", "", "", "", "", created, "")


def deal(did: str, stage: str, closed: int | None, cid: str = "K") -> Deal:
    return Deal(did, "", stage, CUT - 100, closed, (cid,), "")


def test_window_end_is_90_days_after_s() -> None:
    assert clock.format_ts(END) == "2026-11-30T00:00:00Z"


def test_l6_window_is_closed_on_the_right() -> None:
    """L-6: a deal closing at window_end counts; one closing a second later is not an outcome."""
    assert label(contact(), [deal("D1", "closedwon", END)], CUT, END).label == "won"
    late = label(contact(), [deal("D1", "closedwon", END + 1)], CUT, END)
    assert (late.label, late.deals) == ("no_outcome", ())


def test_l5_decided_before_cutoff_is_left_out_of_the_population() -> None:
    """L-5: a contact whose outcome was known at the cut-off is excluded, with the deal that excluded it."""
    deals = {"D2": deal("D2", "closedwon", CUT + 10), "D1": deal("D1", "closedlost", CUT)}
    kept, excluded = population({"K": contact()}, deals, CUT, END)
    assert kept == {}
    assert [(o.contact_id, o.label, o.deals) for o in excluded] == [("K", "decided_before_cutoff", ("D1",))]


def test_won_beats_lost_inside_the_window_and_lists_only_its_own_deals() -> None:
    o = label(contact(), [deal("D9", "closedlost", CUT + 5), deal("D10", "closedwon", CUT + 9)], CUT, END)
    assert (o.label, o.deals) == ("won", ("D10",))


def test_deals_behind_a_label_sort_as_text() -> None:
    o = label(contact(), [deal("D9", "closedlost", CUT + 5), deal("D10", "closedlost", CUT + 9)], CUT, END)
    assert o.deals == ("D10", "D9")


def test_open_deal_never_counts_even_with_a_closedate() -> None:
    assert label(contact(), [deal("D1", "contractsent", CUT - 5)], CUT, END).label == "no_outcome"


def test_other_contacts_deals_do_not_count() -> None:
    assert label(contact(), [deal("D1", "closedwon", CUT + 5, cid="OTHER")], CUT, END).label == "no_outcome"


def test_created_after_cutoff_whatever_its_deals_say() -> None:
    o = label(contact(created=CUT + 1), [deal("D1", "closedwon", CUT + 5)], CUT, END)
    assert (o.label, o.deals) == ("created_after_cutoff", ())


def test_created_at_the_cutoff_is_in_the_population() -> None:
    assert label(contact(created=CUT), [], CUT, END).label == "no_outcome"


def test_l6_a_lost_deal_closing_at_window_end_is_lost() -> None:
    """PRD E boundary 3: the window is closed on the right for lost deals too, not only won ones."""
    assert label(contact(), [deal("D1", "closedlost", END)], CUT, END).label == "lost"
    late = label(contact(), [deal("D1", "closedlost", END + 1)], CUT, END)
    assert (late.label, late.deals) == ("no_outcome", ())
