"""Scoring rules not reached by a worked example. AC-S3: ``explain`` prints the text form of PRD 7.5 and
``score --json`` writes canonical JSON (see also tests/test_cli.py and tests/golden/)."""

from __future__ import annotations

import re
from dataclasses import replace

from scorebook import clock
from scorebook.dataset import load_dataset
from scorebook.model import load_model
from scorebook.result import Gap, label_line
from scorebook.scoring import _truncate, score_all, score_dataset

from .conftest import DATA, MODEL_A, MODEL_B, ROOT, S


def test_truncate_toward_zero() -> None:
    assert [_truncate(h) for h in (0, 99, 100, 1050, -99, -100, -150)] == [0, 0, 1, 10, 0, -1, -1]


def test_a_company_created_after_as_of_is_no_company() -> None:
    """PRD 6.3: K04's company C02, re-dated after S, counts as absent: no_company gaps, no company bands."""
    d = load_dataset(DATA)
    companies = {
        **d.companies,
        "C02": replace(d.companies["C02"], created=clock.parse("2026-09-02T00:00:00Z")),
    }
    [k04] = [
        r
        for r in score_all(d.contacts.values(), companies, d.events, load_model(MODEL_A), clock.parse(S))
        if r.contact_id == "K04"
    ]
    assert [r.id for r in k04.reasons if r.kind == "fit"] == ["seniority-exec"]
    assert k04.gaps == (
        Gap("no_company", "company-size", "company.numberofemployees"),
        Gap("no_company", "industry", "company.industry"),
        Gap("no_company", "country", "company.country"),
    )


def test_penalty_only_attribute_never_gaps() -> None:
    """PRD 7.6: email-domain (all bands negative) gives no gap for a work address."""
    results = score_dataset(load_dataset(DATA), load_model(MODEL_A), clock.parse(S))
    assert all(g.attribute != "email-domain" for r in results for g in r.gaps)


def test_negative_rule_does_not_decay_and_caps_toward_zero() -> None:
    """Two unsubscribes: -3000 h, uncapped -30, held at the rule cap -15."""
    d = load_dataset(DATA)
    second = replace(
        next(e for e in d.events if e.id == "E022"), id="E999", occurred=clock.parse("2025-01-01T00:00:00Z")
    )
    results = score_all(
        d.contacts.values(), d.companies, (*d.events, second), load_model(MODEL_A), clock.parse(S)
    )
    [unsub] = [x for r in results if r.contact_id == "K04" for x in r.reasons if x.id == "eng-unsubscribe"]
    assert (unsub.detail["hundredths"], unsub.detail["uncapped"], unsub.points) == (-3000, -30, -15)
    assert [e["percent"] for e in unsub.detail["events"]] == [100, 100]


def test_label_line_per_flag() -> None:
    assert label_line(True, True) == "Synthetic data. Illustrative model."
    assert label_line(True, False) == "Synthetic data."
    assert label_line(False, True) == "Illustrative model."
    assert label_line(False, False) == ""


def test_explain_k04_equals_the_prd_text() -> None:
    """AC-S3: the checked-in K04 explanation is, byte for byte, the text block in PRD 7.5."""
    prd = (ROOT / "docs" / "scorebook" / "PRD.md").read_text(encoding="utf-8")
    block = re.search(r"The same result as text.*?```text\n(.*?)```", prd, re.S)
    assert block is not None
    assert (ROOT / "examples" / "explain-K04-model-a.txt").read_text(encoding="utf-8") == block.group(1)


def test_result_order_with_a_tie() -> None:
    """PRD 3.4: score descending, then contact id. Model B at S has K04 and K12 tied on 20 (WE-16, WE-17);
    the full order follows from the WE-14 to WE-18 scores."""
    results = score_dataset(load_dataset(DATA), load_model(MODEL_B), clock.parse(S))
    assert [(r.contact_id, r.score) for r in results] == [
        ("K01", 100), ("K11", 72), ("K05", 45), ("K07", 40), ("K02", 38), ("K10", 32),
        ("K06", 30), ("K04", 20), ("K12", 20), ("K09", 15), ("K03", 0),
    ]  # fmt: skip


def test_a_contact_created_exactly_at_as_of_is_scored() -> None:
    """PRD E boundary 1: a contact created at the second of ``as_of`` is scored; a second later it is not."""
    d = load_dataset(DATA)
    at = clock.parse(S)
    k04 = d.contacts["K04"]
    for created, scored in ((at, True), (at + 1, False)):
        contacts = {**d.contacts, "K04": replace(k04, created=created)}
        ids = {
            r.contact_id for r in score_all(contacts.values(), d.companies, d.events, load_model(MODEL_A), at)
        }
        assert ("K04" in ids) is scored, created


def test_a_company_created_exactly_at_as_of_counts() -> None:
    """PRD E boundary 2: a company created at the second of ``as_of`` still counts; one second later it is no
    company (the other side of the test above)."""
    d = load_dataset(DATA)
    at = clock.parse(S)
    gaps: dict[int, set[str]] = {}
    for created in (at, at + 1):
        companies = {**d.companies, "C02": replace(d.companies["C02"], created=created)}
        [k04] = [
            r
            for r in score_all(d.contacts.values(), companies, d.events, load_model(MODEL_A), at)
            if r.contact_id == "K04"
        ]
        gaps[created] = {g.why for g in k04.gaps}
    assert "no_company" not in gaps[at]
    assert gaps[at + 1] == {"no_company"}
