"""SB-01: the same inputs give the same bytes, and the order of rows in any file changes nothing (AC-I3).

AC-S2 is this folder: SB-01 to SB-08 in their Phase 1 (scoring) form, each with a reach check."""

from __future__ import annotations

import shutil
import tempfile
from pathlib import Path

from hypothesis import find, given
from hypothesis import strategies as st

from ..conftest import DATA, MODEL_A, MODEL_B
from ._common import envelope_bytes
from .strategies import read_csv, write_csv

FILES = ("contacts.csv", "companies.csv", "deals.csv", "events.csv")
ROWS = {name: read_csv(DATA / name) for name in FILES}
BASELINE = {m: envelope_bytes(DATA, m) for m in (MODEL_A, MODEL_B)}

shuffles = st.fixed_dictionaries({name: st.permutations(ROWS[name][1:]) for name in FILES})


@given(shuffles)
def test_shuffled_rows_give_identical_bytes(order: dict[str, list[list[str]]]) -> None:
    with tempfile.TemporaryDirectory() as tmp:
        folder = Path(tmp) / "data"
        shutil.copytree(DATA, folder)
        for name, rows in order.items():
            write_csv(folder / name, [ROWS[name][0], *rows])
        for model, expected in BASELINE.items():
            assert envelope_bytes(folder, model) == expected


def test_twice_gives_identical_bytes() -> None:
    assert envelope_bytes(DATA, MODEL_A) == envelope_bytes(DATA, MODEL_A) == BASELINE[MODEL_A]


def test_reach_a_shuffle_moves_every_file() -> None:
    found = find(shuffles, lambda o: all(o[n] != ROWS[n][1:] for n in FILES))
    assert found["events.csv"] != ROWS["events.csv"][1:]
