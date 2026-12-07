"""Leakage rules L-1 to L-4 by name (L-5 and L-6 are in ``tests/test_outcomes.py``), and SB-04 in its
backtest form: each population contact's result in a backtest is the result ``score --as-of <cutoff>``
gives (AC-B2)."""

from __future__ import annotations

import json
import shutil
import tempfile
from pathlib import Path
from typing import Any

import pytest
from hypothesis import given, settings
from typer.testing import CliRunner

from scorebook import backtest
from scorebook.cli import app
from scorebook.errors import InputErrors
from scorebook.model import load_model
from scorebook.scoring import load_inputs

from ..conftest import DATA, FIXTURES, MODEL_A, MODEL_B, S
from .strategies import read_csv, write_csv
from .test_sb04_no_future import later_rows


def run(data: Path, model: Path) -> dict[str, Any]:
    dataset, loaded = load_inputs(data, model)
    env, _, _ = backtest.run(dataset, loaded, S, 90)
    return env


@pytest.mark.parametrize("model", [MODEL_A, MODEL_B])
def test_sb04_backtest_results_equal_score_at_the_cutoff(model: Path, tmp_path: Path) -> None:
    """SB-04, backtest form: the result object of every population contact equals ``score --as-of`` byte for
    byte. There is no second scoring path."""
    out = tmp_path / "score.json"
    args = ["score", "--data", str(DATA), "--model", str(model), "--as-of", S, "--json", str(out)]
    assert CliRunner().invoke(app, args).exit_code == 0
    scored = {r["contact_id"]: r for r in json.loads(out.read_text(encoding="utf-8"))["results"]}
    env = run(DATA, model)
    assert len(env["results"]) == env["counts"]["population"] == 10
    for r in env["results"]:
        assert r == scored[r["contact_id"]]


@settings(max_examples=25)
@given(later_rows())
def test_l1_l2_rows_after_the_cutoff_change_no_backtest_score(rows: dict[str, list[list[str]]]) -> None:
    """L-1 and L-2: events, contacts and companies dated after the cut-off never reach a score, a reason or a
    gap in a backtest. (Later deals may only change labels, which is L-6's business.)"""
    with tempfile.TemporaryDirectory() as tmp:
        folder = Path(tmp) / "data"
        shutil.copytree(DATA, folder)
        for name, extra in rows.items():
            write_csv(folder / name, read_csv(folder / name) + extra)
        for model in (MODEL_A, MODEL_B):
            assert run(folder, model)["results"] == run(DATA, model)["results"]


def test_l2_contact_created_after_the_cutoff_is_not_scored() -> None:
    """L-2: K08 (created 2026-09-05T09:00:00Z) is excluded as created_after_cutoff and has no result."""
    env = run(DATA, MODEL_A)
    assert {"contact_id": "K08", "why": "created_after_cutoff", "deals": []} in env["excluded"]
    assert "K08" not in {r["contact_id"] for r in env["results"]}


def test_l3_deals_never_feed_a_backtest_score(data_copy: Path) -> None:
    """L-3: deleting every deal changes no score in a backtest, only the labels."""
    before = run(DATA, MODEL_A)
    deals = data_copy / "deals.csv"
    write_csv(deals, read_csv(deals)[:1])
    after = run(data_copy, MODEL_A)
    by_id = {r["contact_id"]: r for r in before["results"]}
    # K06 joins the population: without D06 its outcome is no longer known at the cut-off.
    assert {r["contact_id"] for r in after["results"]} == set(by_id) | {"K06"}
    for r in after["results"]:
        if r["contact_id"] in by_id:
            assert r == by_id[r["contact_id"]]
    assert {r["label"] for r in after["ranked"]} == {"no_outcome"}


@pytest.mark.parametrize("field", ["contact.lifecyclestage", "deal.dealstage", "deal.closedate"])
def test_l4_outcome_fields_are_refused_at_load(field: str, tmp_path: Path) -> None:
    """L-4: a model that names an outcome field is rejected at load (allowlist, PRD 6.2)."""
    text = MODEL_A.read_text(encoding="utf-8").replace("field: contact.jobtitle", f"field: {field}", 1)
    assert field in text
    path = tmp_path / "model.yaml"
    path.write_text(text, encoding="utf-8")
    with pytest.raises(InputErrors) as exc:
        load_model(path)
    assert "field_not_allowed" in {e.code for e in exc.value.errors}


def test_l4_fixture_is_refused() -> None:
    """L-4: the WE-35 fixture is the same rule on a checked-in file."""
    with pytest.raises(InputErrors):
        load_model(FIXTURES / "invalid" / "model-a-lifecyclestage.yaml")
