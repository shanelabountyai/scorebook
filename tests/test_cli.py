"""The command line (PRD 11). P1-9 / SB-10 (Phase 1 part): every output made from the files starts with the
label line. AC-S3: ``explain`` and ``score --json``; WE-35 to WE-37 exit 2."""

from __future__ import annotations

import json
from pathlib import Path

import pytest
from typer.testing import CliRunner

from scorebook import __version__
from scorebook.cli import SCOPE_LINE, app

from .conftest import DATA, FIXTURES, MODEL_A, MODEL_B, S, case_in

runner = CliRunner()
LABEL = "Synthetic data. Illustrative model."


def test_version_prints_version_and_scope_line() -> None:
    result = runner.invoke(app, ["version"])
    assert result.exit_code == 0, result.output
    assert result.output == f"scorebook {__version__}\n{SCOPE_LINE}\n"


def test_no_arguments_shows_help() -> None:
    result = runner.invoke(app, [])
    assert "version" in result.output
    assert "Synthetic data only" in result.output


def test_unknown_command_exits_2() -> None:
    assert runner.invoke(app, ["report"]).exit_code == 2  # Phase 3


@pytest.mark.parametrize(
    "args",
    [
        ["validate", "--data", str(DATA), "--model", str(MODEL_A)],
        ["score", "--data", str(DATA), "--model", str(MODEL_A), "--as-of", S],
        ["explain", "K10", "--data", str(DATA), "--model", str(MODEL_B), "--as-of", S],
        ["check", str(FIXTURES / "cases" / "s01-model-a-at-s.yaml")],
        ["check", str(FIXTURES / "cases" / "r03-bad-rows.yaml")],
    ],
)
def test_label_line_comes_first(args: list[str]) -> None:
    """P1-9: the label line is the first line of every output."""
    result = runner.invoke(app, args)
    assert result.exit_code == 0, result.output
    assert result.stdout.splitlines()[0] == LABEL


def test_validate_without_model_and_notes() -> None:
    result = runner.invoke(app, ["validate", "--data", str(DATA)])
    assert result.exit_code == 0
    assert result.stdout.splitlines()[:3] == [
        "Synthetic data.",
        "ok: data set illustrative-12: 12 contacts, 5 companies, 11 deals, 48 events",
        "note: 2 contacts have no company: K05, K06",
    ]
    notes = runner.invoke(app, ["validate", "--data", str(DATA), "--model", str(MODEL_B)]).stdout
    assert "note: 14 email_open events, and model-b has no rule for email_open" in notes
    assert "note: job titles matched no band of seniority on 2 contacts: K03, K06" in notes


def test_score_json_is_the_envelope(tmp_path: Path) -> None:
    """AC-S3: canonical JSON envelope, ids only (P1-Q6)."""
    out = tmp_path / "s.json"
    result = runner.invoke(
        app, ["score", "--data", str(DATA), "--model", str(MODEL_A), "--as-of", S, "--json", str(out)]
    )
    assert result.exit_code == 0
    data = json.loads(out.read_bytes())
    assert sorted(data) == ["as_of", "dataset", "label", "model", "results"]
    assert data["label"] == LABEL
    assert [r["contact_id"] for r in data["results"]][:3] == ["K01", "K11", "K07"]
    assert "Maren" not in out.read_text(encoding="utf-8")
    assert (
        out.read_bytes()
        == json.dumps(data, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode() + b"\n"
    )


@pytest.mark.parametrize(
    ("contact", "why"),
    [
        ("K08", "K08 was created at 2026-09-05T09:00:00Z; use a later time"),
        ("K99", "no contact K99 in contacts.csv (ids are matched exactly, case included)"),
        ("k04", "no contact k04 in contacts.csv (ids are matched exactly, case included)"),
    ],
)
def test_explain_without_result_exits_2(contact: str, why: str) -> None:
    """PRD D: an unknown id and a contact created later get different reasons, both after ``error:``."""
    result = runner.invoke(
        app, ["explain", contact, "--data", str(DATA), "--model", str(MODEL_A), "--as-of", S]
    )
    assert result.exit_code == 2
    assert result.output == f"error: no result for {contact} at {S}: {why}\n"


@pytest.mark.parametrize(
    ("data", "model", "fragments"),
    [
        (DATA, FIXTURES / "invalid" / "model-a-lifecyclestage.yaml", ["contact.lifecyclestage", "allowlist"]),
        (DATA, FIXTURES / "invalid" / "model-a-float-points.yaml", ["engagement.rules[4].points", "integer"]),
        (
            FIXTURES / "invalid" / "bad-rows",
            MODEL_A,
            ["companies.csv line 2 column numberofemployees", "events.csv line 2 column occurred_at"],
        ),
    ],
)
def test_refused_inputs_exit_2_and_write_nothing(
    tmp_path: Path, data: Path, model: Path, fragments: list[str]
) -> None:
    """AC-S3: WE-35 to WE-37 exit 2, name the problem, and no result is written."""
    out = tmp_path / "s.json"
    result = runner.invoke(
        app, ["score", "--data", str(data), "--model", str(model), "--as-of", S, "--json", str(out)]
    )
    assert result.exit_code == 2
    assert all(f in result.output for f in fragments), result.output
    assert not out.exists()


def test_bad_as_of_exits_2() -> None:
    result = runner.invoke(
        app, ["score", "--data", str(DATA), "--model", str(MODEL_A), "--as-of", "2026-09-01"]
    )
    assert result.exit_code == 2


def test_check_exit_codes(tmp_path: Path) -> None:
    case = (FIXTURES / "cases" / "s02-model-a-later.yaml").read_text(encoding="utf-8")
    wrong = case_in(tmp_path, case.replace("score: 74", "score: 75"), "wrong")
    broken = case_in(tmp_path, case.replace("score: 74", "score: 74.0"), "broken")
    assert runner.invoke(app, ["check", str(FIXTURES / "cases" / "s02-model-a-later.yaml")]).exit_code == 0
    result = runner.invoke(app, ["check", str(wrong)])
    assert result.exit_code == 1 and "K07.score: expected 75, got 74" in result.output
    assert runner.invoke(app, ["check", str(broken)]).exit_code == 2


@pytest.mark.parametrize(
    "command", ["version", "validate", "score", "explain", "backtest", "compare", "train", "report", "check"]
)
def test_help_cites_no_prd_section(command: str) -> None:
    result = CliRunner().invoke(app, [command, "--help"])
    assert result.exit_code == 0 and "PRD" not in result.output
