"""The ``backtest`` and ``compare`` commands (PRD 8, 9, 11). AC-B3: both limits and the synthetic sentence on
every backtest output. AC-C1: reason differences add up to the delta for every contact. AC-C2: no output of
``compare`` says better, worse, winner or best."""

from __future__ import annotations

import json
import re
from pathlib import Path

import pytest
from typer.testing import CliRunner

from scorebook import backtest, compare
from scorebook.cli import app
from scorebook.model import load_model
from scorebook.scoring import load_inputs

from .conftest import DATA, MODEL_A, MODEL_B, S

runner = CliRunner()
LABEL = "Synthetic data. Illustrative model."
BASE = ["--data", str(DATA), "--model", str(MODEL_A)]
COMPARE = ["compare", *BASE, "--model-b", str(MODEL_B)]
CUT = ["--cutoff", S]
COMPARE_RUNS = [
    [*COMPARE, "--as-of", S],
    [*COMPARE, *CUT],
    [*COMPARE, *CUT, "--contact", "K10"],
    [*COMPARE, "--as-of", S, "--contact", "K06"],
    [*COMPARE, *CUT, "--window-days", "30"],
    [*COMPARE, *CUT, "--contact", "K06"],
]


def _json_run(args: list[str], tmp_path: Path) -> tuple[str, str]:
    out = tmp_path / "out.json"
    result = runner.invoke(app, [*args, "--json", str(out)])
    assert result.exit_code == 0, result.output
    # The temporary path carries the test's name, which is not scorebook's output.
    return result.stdout.replace(str(out), "<json>"), out.read_text(encoding="utf-8")


@pytest.mark.parametrize("model", [MODEL_A, MODEL_B])
@pytest.mark.parametrize("as_json", [False, True])
def test_every_backtest_output_carries_label_notice_and_limits(
    model: Path, as_json: bool, tmp_path: Path
) -> None:
    """AC-B3 and PRD 8.4: label line first, then the synthetic sentence; both 8.5 limits on every output."""
    args = ["backtest", "--data", str(DATA), "--model", str(model), *CUT]
    outputs = []
    if as_json:
        stdout, text = _json_run(args, tmp_path)
        env = json.loads(text)
        assert (
            env["label"] == LABEL
            and env["notice"] == backtest.NOTICE
            and env["limits"] == list(backtest.LIMITS)
        )
        outputs.append(stdout)
    else:
        result = runner.invoke(app, args)
        assert result.exit_code == 0, result.output
        outputs.append(result.stdout)
    for out in outputs:
        assert out.splitlines()[:2] == [LABEL, backtest.NOTICE]
        for limit in backtest.LIMITS:
            assert limit in out


@pytest.mark.parametrize("args", COMPARE_RUNS[1:3])
def test_compare_with_a_cutoff_carries_notice_and_limits(args: list[str]) -> None:
    """AC-B3: ``compare --cutoff`` shows backtest figures, so it carries the same sentence and limits."""
    out = runner.invoke(app, args).stdout
    assert out.splitlines()[:2] == [LABEL, backtest.NOTICE]
    assert all(limit in out for limit in backtest.LIMITS)


def test_compare_as_of_covers_every_scored_contact_and_no_outcomes() -> None:
    """PRD 9: with --as-of the lists cover all 11 contacts scored at S (K06 too); no outcome, no limits."""
    out = runner.invoke(app, COMPARE_RUNS[0]).stdout
    assert out.splitlines()[0] == LABEL
    assert backtest.NOTICE not in out and "won" not in out
    assert not any(limit in out for limit in backtest.LIMITS)
    assert re.search(r"^K06 ", out, re.M)


@pytest.mark.parametrize("args", COMPARE_RUNS)
def test_compare_names_no_winner(args: list[str], tmp_path: Path) -> None:
    """AC-C2 (D-021): no compare output, text or JSON, contains better, worse, winner or best."""
    text = runner.invoke(app, args).stdout
    stdout, js = _json_run(args, tmp_path)
    for out in (text, stdout, js):
        assert not re.search(r"better|worse|winner|best", out, re.I)


def test_reason_differences_add_up_to_the_delta_for_every_contact() -> None:
    """AC-C1: for every scored contact, the reason differences sum to score_b - score_a."""
    dataset, a = load_inputs(DATA, MODEL_A)
    b = load_model(MODEL_B)
    env = compare.run(dataset, a, b, as_of=S)
    assert len(env["contacts"]) == 11
    for row in env["contacts"]:
        one = compare.run(dataset, a, b, as_of=S, contact=row["contact_id"])["reason_difference"]
        assert sum(r["difference"] for r in one["rows"]) == one["delta"] == row["delta"]


def test_compare_backtest_columns_equal_the_backtest_command() -> None:
    """The side-by-side figures are the backtest's own, not a second computation that could drift."""
    dataset, a = load_inputs(DATA, MODEL_A)
    b = load_model(MODEL_B)
    env = compare.run(dataset, a, b, cutoff=S)
    for side, model in (("a", a), ("b", b)):
        figures = backtest.run(dataset, model, S, 90)[0]
        assert env["backtest"][side] == {k: figures[k] for k in env["backtest"][side]}


@pytest.mark.parametrize(
    ("args", "message"),
    [
        ([*COMPARE], "give exactly one of --as-of and --cutoff"),
        ([*COMPARE, "--as-of", S, *CUT], "give exactly one of --as-of and --cutoff"),
        ([*COMPARE, "--as-of", S, "--contact", "K08"], f"no result for K08 at {S}"),
        ([*COMPARE, "--as-of", S, "--contact", "NOPE"], f"no result for NOPE at {S}"),
        (["backtest", *BASE, "--cutoff", "2026-09-01"], "--cutoff: '2026-09-01' is not a timestamp"),
        ([*COMPARE, "--cutoff", "yesterday"], "--cutoff: 'yesterday' is not a timestamp"),
        ([*COMPARE, "--as-of", S, "--window-days", "5"], "--window-days needs --cutoff"),
        (["backtest", *BASE, *CUT, "--window-days", "99999999"], "ends after 9999-12-31T23:59:59Z"),
        (["backtest", *BASE, "--cutoff", "9999-12-31T00:00:00Z"], "ends after 9999-12-31T23:59:59Z"),
        ([*COMPARE, "--cutoff", "9999-12-31T00:00:00Z"], "ends after 9999-12-31T23:59:59Z"),
    ],
)
def test_bad_usage_exits_2(args: list[str], message: str) -> None:
    result = runner.invoke(app, args)
    assert result.exit_code == 2
    assert result.stdout == ""
    assert message in result.stderr


def test_contact_outside_the_population_still_gets_its_reasons() -> None:
    """D-046: K06 is scored at S but left out of the population; --contact K06 shows its reason difference."""
    out = runner.invoke(app, [*COMPARE, *CUT, "--contact", "K06"]).stdout
    assert "Reason difference for K06" in out
    assert not re.search(r"^K06 ", out, re.M)


def test_window_days_must_be_positive() -> None:
    assert runner.invoke(app, ["backtest", *BASE, *CUT, "--window-days", "0"]).exit_code == 2


def test_bad_model_b_exits_2() -> None:
    bad = DATA.parent.parent / "invalid" / "model-a-float-points.yaml"
    result = runner.invoke(app, [*COMPARE[:-1], str(bad), "--as-of", S])
    assert result.exit_code == 2
    assert "error:" in result.stderr
