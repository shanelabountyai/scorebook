"""Outcome labels, the backtest population and its exclusions (PRD 8.2, 8.3).

Read beside scoring, never inside it: deals reach this module and no other (leakage rule L-3).
"""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from dataclasses import dataclass

from scorebook.clock import SECONDS_PER_DAY
from scorebook.dataset import CLOSED_STAGES, Contact, Deal

LABELS = ("won", "lost", "no_outcome")


@dataclass(frozen=True)
class Outcome:
    contact_id: str
    label: str  # won, lost or no_outcome for the population; created_after_cutoff or decided_before_cutoff
    deals: tuple[str, ...]  # the deals behind the label, by id as text


def window_end(cutoff: int, window_days: int) -> int:
    return cutoff + window_days * SECONDS_PER_DAY


def label(contact: Contact, deals: Iterable[Deal], cutoff: int, end: int) -> Outcome:
    """PRD 8.2: the first rule that applies. ``deals`` may hold every deal; only this contact's closed
    ones count."""
    if contact.created > cutoff:
        return Outcome(contact.id, "created_after_cutoff", ())
    closed = [
        (d.id, d.dealstage, d.closed)
        for d in deals
        if contact.id in d.contact_ids and d.dealstage in CLOSED_STAGES and d.closed is not None
    ]  # an open deal never counts, whatever its closedate says (PRD 4.3)
    for name, behind in (
        ("decided_before_cutoff", [i for i, _, at in closed if at <= cutoff]),
        ("won", [i for i, stage, at in closed if stage == "closedwon" and cutoff < at <= end]),
        ("lost", [i for i, stage, at in closed if stage == "closedlost" and cutoff < at <= end]),
    ):
        if behind:
            return Outcome(contact.id, name, tuple(sorted(behind)))
    return Outcome(contact.id, "no_outcome", ())


def population(
    contacts: Mapping[str, Contact], deals: Mapping[str, Deal], cutoff: int, end: int
) -> tuple[dict[str, Outcome], list[Outcome]]:
    """(the population's outcomes by contact id, the excluded contacts by id) (PRD 8.3, L-5)."""
    kept: dict[str, Outcome] = {}
    excluded: list[Outcome] = []
    for cid in sorted(contacts):
        o = label(contacts[cid], deals.values(), cutoff, end)
        if o.label in LABELS:
            kept[cid] = o
        else:
            excluded.append(o)
    return kept, excluded
