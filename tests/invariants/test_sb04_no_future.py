"""SB-04 (scoring form, leakage rules L-1 and L-2): rows dated after as_of change no byte of the output."""

from __future__ import annotations

import shutil
import tempfile
from pathlib import Path

from hypothesis import find, given
from hypothesis import strategies as st

from scorebook.dataset import EVENT_TYPES, Event

from ..conftest import DATA, MODEL_A, MODEL_B
from ._common import envelope_bytes
from .strategies import AS_OF, DAY, Scenario, read_csv, scenarios, ts, write_csv

later = st.integers(1, 400 * DAY).map(lambda ahead: AS_OF + ahead)
CONTACTS = [r[0] for r in read_csv(DATA / "contacts.csv")[1:]]
COMPANIES = [r[0] for r in read_csv(DATA / "companies.csv")[1:]]


@st.composite
def later_rows(draw: st.DrawFn) -> dict[str, list[list[str]]]:
    n_companies = draw(st.integers(0, 2))
    companies = [
        [f"LC{i}", "Late Co", "", "RETAIL", "100", "Canada", ts(draw(later))] for i in range(n_companies)
    ]
    new_companies = [c[0] for c in companies]
    contacts = [
        [f"LK{i}", "x@example.com", "", "", "VP", draw(st.sampled_from(["", *COMPANIES, *new_companies])),
         ts(draw(later)), "customer"]
        for i in range(draw(st.integers(0, 2)))
    ]  # fmt: skip
    everyone = CONTACTS + [c[0] for c in contacts]
    events = [
        [f"LE{i}", draw(st.sampled_from(everyone)), draw(st.sampled_from(EVENT_TYPES)), ts(draw(later))]
        for i in range(draw(st.integers(0, 6)))
    ]
    deals = [
        [
            f"LD{i}",
            "Late deal",
            "closedwon",
            ts(draw(later)),
            ts(draw(later)),
            draw(st.sampled_from(everyone)),
            "",
        ]
        for i in range(draw(st.integers(0, 2)))
    ]
    return {"companies.csv": companies, "contacts.csv": contacts, "events.csv": events, "deals.csv": deals}


@given(later_rows())
def test_later_rows_change_no_byte(rows: dict[str, list[list[str]]]) -> None:
    with tempfile.TemporaryDirectory() as tmp:
        folder = Path(tmp) / "data"
        shutil.copytree(DATA, folder)
        for name, extra in rows.items():
            write_csv(folder / name, read_csv(folder / name) + extra)
        for model in (MODEL_A, MODEL_B):
            assert envelope_bytes(folder, model) == envelope_bytes(DATA, model)


@given(scenarios(), st.lists(later, max_size=5), st.data())
def test_later_events_change_nothing_generated(s: Scenario, times: list[int], data: st.DataObject) -> None:
    extra = tuple(
        Event(
            f"Z{i}",
            data.draw(st.sampled_from([c.id for c in s.contacts])),
            data.draw(st.sampled_from(EVENT_TYPES)),
            t,
        )
        for i, t in enumerate(times)
    )
    assert s.score(extra) == s.score()


def test_reach_rows_in_every_file() -> None:
    find(later_rows(), lambda r: all(r[n] for n in r))
