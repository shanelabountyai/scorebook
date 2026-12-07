from __future__ import annotations

import pytest

from scorebook.matching import domain, has_words, matches, words
from scorebook.model import Band


def test_words() -> None:
    assert words("VP, Marketing & Ops") == ["vp", "marketing", "ops"]
    assert words("  ") == []
    # Non-ASCII characters only separate words.
    assert words("Directeur général") == ["directeur", "g", "n", "ral"]


@pytest.mark.parametrize(
    ("title", "entries", "expected"),
    [
        ("Head of Demand Generation", ["head of"], True),
        ("Demand Generation Lead", ["lead"], True),
        ("Leadership Coach", ["lead"], False),
        ("Chief Revenue Officer", ["chief"], True),
        ("Vice-President, Sales", ["vice president"], True),
        ("President", ["vice president"], False),
        ("Head Office Manager", ["head of"], False),
        ("anything", [""], False),
    ],
)
def test_has_words(title: str, entries: list[str], expected: bool) -> None:
    assert has_words(title, entries) is expected


def _band(op: str, **kw: object) -> Band:
    return Band.model_validate({"id": "b", "label": "b", "op": op, "points": 1, **kw})


def test_in_is_trimmed_and_case_blind() -> None:
    assert matches(_band("in", values=[" computer_software "]), "COMPUTER_SOFTWARE")
    assert not matches(_band("in", values=["RETAIL"]), "RETAILER")


def test_int_between_bounds() -> None:
    band = _band("int_between", min=200, max=1999)
    assert [matches(band, v) for v in ("199", "200", "1999", "2000")] == [False, True, True, False]
    assert matches(_band("int_between", min=2000, max=None), "3200")
    assert matches(_band("int_between", min=None, max=10), "0")


def test_domain_in_is_exact() -> None:
    band = _band("domain_in", values=["freemail.example.com"])
    assert domain("A.B@FreeMail.Example.com") == "freemail.example.com"
    assert matches(band, "x@freemail.example.com")
    assert not matches(band, "x@mail.freemail.example.com")  # a subdomain is a different domain
