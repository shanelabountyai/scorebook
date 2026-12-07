"""P1-8: the files under examples/ are what the CLI writes today. Regenerate with the commands below."""

from __future__ import annotations

from pathlib import Path

import pytest
from typer.testing import CliRunner

from scorebook.cli import app

from ..conftest import DATA, MODEL_A, MODEL_B, ROOT, S

EXAMPLES = ROOT / "examples"
EXPLAIN = [
    ("K04", MODEL_A, "a"),
    ("K01", MODEL_A, "a"),
    ("K02", MODEL_A, "a"),
    ("K03", MODEL_A, "a"),
    ("K10", MODEL_B, "b"),
]


@pytest.mark.parametrize(("contact", "model", "tag"), EXPLAIN)
def test_explain_examples(contact: str, model: Path, tag: str) -> None:
    result = CliRunner().invoke(
        app, ["explain", contact, "--data", str(DATA), "--model", str(model), "--as-of", S]
    )
    assert result.exit_code == 0, result.output
    assert result.stdout == (EXAMPLES / f"explain-{contact}-model-{tag}.txt").read_text(encoding="utf-8")


def test_score_json_example(tmp_path: Path) -> None:
    out = tmp_path / "score.json"
    args = ["score", "--data", str(DATA), "--model", str(MODEL_A), "--as-of", S, "--json", str(out)]
    assert CliRunner().invoke(app, args).exit_code == 0
    assert out.read_bytes() == (EXAMPLES / "score-model-a.json").read_bytes()


TEXT = [
    ("backtest-model-a.txt", ["backtest", "--model", str(MODEL_A), "--cutoff", S]),
    ("backtest-model-b.txt", ["backtest", "--model", str(MODEL_B), "--cutoff", S]),
    ("compare-a-b-K10.txt", ["compare", "--model", str(MODEL_A), "--model-b", str(MODEL_B), "--cutoff", S,
                             "--contact", "K10"]),
]  # fmt: skip


@pytest.mark.parametrize(("name", "args"), TEXT, ids=[t[0] for t in TEXT])
def test_text_examples(name: str, args: list[str]) -> None:
    result = CliRunner().invoke(app, [*args, "--data", str(DATA)])
    assert result.exit_code == 0, result.output
    assert result.stdout == (EXAMPLES / name).read_text(encoding="utf-8")


def test_backtest_json_example(tmp_path: Path) -> None:
    out = tmp_path / "backtest.json"
    args = ["backtest", "--data", str(DATA), "--model", str(MODEL_A), "--cutoff", S, "--json", str(out)]
    assert CliRunner().invoke(app, args).exit_code == 0
    assert out.read_bytes() == (EXAMPLES / "backtest-model-a.json").read_bytes()
