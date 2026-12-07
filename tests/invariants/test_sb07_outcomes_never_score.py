"""SB-07 (leakage rules L-3 and L-4): deals and lifecyclestage never reach a score or a reason, and a model
that names a field outside the allowlist is rejected."""

from __future__ import annotations

import copy
import shutil
import string
import tempfile
from pathlib import Path
from typing import Any

import pytest
import yaml
from hypothesis import find, given
from hypothesis import strategies as st

from scorebook.errors import InputErrors
from scorebook.model import ALLOWLIST, load_model

from ..conftest import DATA, MODEL_A, MODEL_B
from ._common import envelope_bytes
from .strategies import read_csv, ts, write_csv

CONTACTS = read_csv(DATA / "contacts.csv")
DEALS = read_csv(DATA / "deals.csv")
IDS = [r[0] for r in CONTACTS[1:]]
text = st.text(alphabet=string.ascii_letters + " -", max_size=20)
any_time = st.integers(1_700_000_000, 1_900_000_000).map(ts)


@st.composite
def deals(draw: st.DrawFn) -> list[list[str]]:
    rows = []
    for i in range(draw(st.integers(0, 8))):
        stage = draw(st.sampled_from(["closedwon", "closedlost", "appointmentscheduled", "contractsent"]))
        closed = (
            draw(any_time) if stage.startswith("closed") else draw(st.sampled_from(["", ts(1_800_000_000)]))
        )
        people = ";".join(draw(st.lists(st.sampled_from(IDS), unique=True, max_size=4)))
        rows.append(
            [f"G{i}", draw(text), stage, draw(any_time), closed, people, draw(st.sampled_from(["", "C01"]))]
        )
    return rows


@given(deals(), st.lists(text, min_size=len(IDS), max_size=len(IDS)))
def test_deals_and_lifecyclestage_change_nothing(new_deals: list[list[str]], stages: list[str]) -> None:
    with tempfile.TemporaryDirectory() as tmp:
        folder = Path(tmp) / "data"
        shutil.copytree(DATA, folder)
        write_csv(folder / "deals.csv", [DEALS[0], *new_deals])
        write_csv(
            folder / "contacts.csv",
            [CONTACTS[0], *[[*r[:7], s] for r, s in zip(CONTACTS[1:], stages, strict=True)]],
        )
        for model in (MODEL_A, MODEL_B):
            assert envelope_bytes(folder, model) == envelope_bytes(DATA, model)


BASE: dict[str, Any] = yaml.safe_load(MODEL_A.read_text(encoding="utf-8"))
OUTSIDE = st.sampled_from(
    ["contact.lifecyclestage", "contact.createdate", "contact.firstname", "deal.dealstage", "deal.amount",
     "company.createdate", "company.domain"]
) | text.filter(lambda f: f not in ALLOWLIST)  # fmt: skip


@given(OUTSIDE)
def test_a_field_outside_the_allowlist_is_rejected(field: str) -> None:
    data = copy.deepcopy(BASE)
    data["fit"]["attributes"][0]["field"] = field
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "m.yaml"
        path.write_text(yaml.safe_dump(data), encoding="utf-8")
        with pytest.raises(InputErrors) as caught:
            load_model(path)
    assert ("fit.attributes[0].field", "field_not_allowed") in [
        (e.where, e.code) for e in caught.value.errors
    ]


def test_reach_closed_deals_and_new_stages() -> None:
    find(deals(), lambda d: any(r[2] == "closedwon" and r[5] for r in d) and len(d) > 2)
