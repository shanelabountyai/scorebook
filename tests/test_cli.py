from __future__ import annotations

from typer.testing import CliRunner

from scorebook import __version__
from scorebook.cli import SCOPE_LINE, app

runner = CliRunner()


def test_version_prints_version_and_scope_line() -> None:
    result = runner.invoke(app, ["version"])
    assert result.exit_code == 0, result.output
    assert result.output == f"scorebook {__version__}\n{SCOPE_LINE}\n"


def test_no_arguments_shows_help() -> None:
    result = runner.invoke(app, [])
    assert "version" in result.output
    assert "Synthetic data only" in result.output


def test_unknown_command_exits_2() -> None:
    assert runner.invoke(app, ["score"]).exit_code == 2
