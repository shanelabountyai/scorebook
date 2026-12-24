"""PRD D: bad input and bad paths end with exit 2 and one ``error:`` line, never a traceback.

Every input here is invented, and every file is written under ``tmp_path``.
"""

from __future__ import annotations

import re
import shutil
import time
from pathlib import Path

import pytest
from typer.testing import CliRunner, Result

from scorebook import backtest
from scorebook.cli import app
from scorebook.dataset import load_dataset
from scorebook.scoring import load_inputs

from .conftest import DATA, FIXTURES, MODEL_A, S

runner = CliRunner()
SYNTH = FIXTURES / "datasets" / "synthetic-300"
SPEC = FIXTURES / "models" / "illustrative-logistic-spec.yaml"


def _run(args: list[str | Path]) -> Result:
    return runner.invoke(app, [str(a) for a in args])


def _clean_exit_2(result: Result, *fragments: str) -> list[str]:
    """Exit 2 from the CLI's own path (no uncaught exception), nothing on stdout, every line ``error:``."""
    assert result.exit_code == 2, result.output
    assert isinstance(result.exception, SystemExit), repr(result.exception)
    assert result.stdout == ""
    lines = result.stderr.splitlines()
    assert lines and all(line.startswith("error: ") for line in lines), lines
    assert "Traceback" not in result.stderr
    for fragment in fragments:
        assert fragment in result.stderr, (fragment, result.stderr)
    return lines


# 1. Output paths: a missing folder, and an output that is one of the inputs.


@pytest.mark.parametrize(
    "args",
    [
        ["score", "--data", DATA, "--model", MODEL_A, "--as-of", S, "--json"],
        ["backtest", "--data", DATA, "--model", MODEL_A, "--cutoff", S, "--json"],
        ["train", "--data", SYNTH, "--spec", SPEC, "--cutoff", S, "--out"],
    ],
    ids=["score", "backtest", "train"],
)
def test_an_output_in_a_missing_folder_is_exit_2(tmp_path: Path, args: list[str | Path]) -> None:
    out = tmp_path / "nope" / "x.out"
    [line] = _clean_exit_2(_run([*args, out]), f"cannot write {out}")
    assert line.startswith(("error: --json: ", "error: --out: "))


def test_json_over_an_input_file_is_refused_and_the_file_is_unchanged(data_copy: Path) -> None:
    target = data_copy / "contacts.csv"
    before = target.read_bytes()
    result = _run(["score", "--data", data_copy, "--model", MODEL_A, "--as-of", S, "--json", target])
    _clean_exit_2(result, "is one of the input files")
    assert target.read_bytes() == before


def test_train_out_over_its_spec_is_refused(tmp_path: Path) -> None:
    spec = tmp_path / "spec.yaml"
    shutil.copyfile(SPEC, spec)
    result = _run(["train", "--data", SYNTH, "--spec", spec, "--cutoff", S, "--out", spec])
    _clean_exit_2(result, "--out: ", "is one of the input files")
    assert spec.read_bytes() == SPEC.read_bytes()


# 2. Times: a training window that would start before year 1.


def test_train_with_a_cutoff_in_year_1_is_exit_2(tmp_path: Path) -> None:
    result = _run(
        [
            "train",
            "--data",
            SYNTH,
            "--spec",
            SPEC,
            "--cutoff",
            "0001-01-05T00:00:00Z",
            "--out",
            tmp_path / "t",
        ]
    )
    _clean_exit_2(result, "starts before 0001-01-01T00:00:00Z")
    assert not (tmp_path / "t").exists()


# 3. Messages: a missing case file, the one-of rule in compare's help, and the error: prefix.


def test_check_a_missing_case_file_names_it() -> None:
    [line] = _clean_exit_2(_run(["check", "nope.yaml"]))
    assert line == "error: nope.yaml: missing_file: case file not found"


def test_compare_help_states_the_one_of_rule() -> None:
    result = _run(["compare", "--help"])
    assert result.exit_code == 0
    # Rich may colour and box the help (CI does): drop escape codes and box edges, then join the words.
    plain = re.sub(r"\x1b\[[0-9;]*m", "", result.output).replace("│", " ")
    assert "exactly one of --as-of (scores only) and --cutoff" in " ".join(plain.split()).lower()


def test_hand_written_failures_start_with_error() -> None:
    args: list[str | Path] = ["compare", "--data", DATA, "--model", MODEL_A, "--model-b", MODEL_A]
    [line] = _clean_exit_2(_run(args))
    assert line.startswith("error: give exactly one of --as-of and --cutoff")


def test_one_pair_is_singular() -> None:
    dataset, model = load_inputs(DATA, MODEL_A)
    env = backtest.run(dataset, model, S, 90)[0]
    env["pairs"] = {**env["pairs"], "total": 1, "in_order": 1, "out_of_order": 0, "tied": 0}
    text = backtest.text(env)
    assert "Pair ordering, 1 won-lost pair: in order 1," in text


# 4. Hostile or broken data files.


def _company_size(data: Path, size: str) -> None:
    path = data / "companies.csv"
    lines = path.read_text(encoding="utf-8").splitlines(keepends=True)
    header = lines[0].strip().split(",")
    row = lines[1].rstrip("\n").split(",")
    row[header.index("numberofemployees")] = size
    lines[1] = ",".join(row) + "\n"
    path.write_text("".join(lines), encoding="utf-8")


def test_a_5000_digit_company_size_is_refused_at_load(data_copy: Path) -> None:
    _company_size(data_copy, "9" * 5000)
    for command in (["validate"], ["score", "--as-of", S]):
        result = _run([*command, "--data", data_copy, "--model", MODEL_A])
        [line] = _clean_exit_2(result, "companies.csv line 2 column numberofemployees: integer: 5000 digits")
        assert len(line) < 200


def test_an_18_digit_company_size_still_loads(data_copy: Path) -> None:
    _company_size(data_copy, "9" * 18)
    assert load_dataset(data_copy).companies


def test_a_duplicated_required_column_is_refused(data_copy: Path) -> None:
    path = data_copy / "contacts.csv"
    lines = path.read_text(encoding="utf-8").splitlines()
    path.write_text("\n".join([lines[0] + ",jobtitle", *(f"{x},Spare" for x in lines[1:])]) + "\n", "utf-8")
    result = _run(["validate", "--data", data_copy])
    _clean_exit_2(result, "contacts.csv line 1 column jobtitle: duplicate_column")


@pytest.mark.parametrize(
    ("file", "old", "new", "fragment"),
    [
        ("dataset.yaml", "id: illustrative-12", 'id: "illustrative-12\\nok: forged line"',
         "dataset.yaml at id: control_character: a control character (U+000A)"),
        ("contacts.csv", ",Bao,", ",B\x1b[2Jao,", "contacts.csv line 9 column firstname: control_character"),
        ("companies.csv", "C01,", "C01\x07,", "companies.csv line 2 column hs_object_id: control_character"),
    ],
)  # fmt: skip
def test_a_control_character_in_an_id_or_name_is_refused(
    data_copy: Path, file: str, old: str, new: str, fragment: str
) -> None:
    path = data_copy / file
    text = path.read_text(encoding="utf-8")
    assert text.count(old) == 1
    path.write_text(text.replace(old, new), encoding="utf-8")
    result = _run(["score", "--data", data_copy, "--model", MODEL_A, "--as-of", S])
    _clean_exit_2(result, fragment)
    assert "\x1b" not in result.stderr and "\x07" not in result.stderr


# 5. Hostile or broken model files.


def test_a_model_nested_5000_lists_deep_is_exit_2(tmp_path: Path) -> None:
    model = tmp_path / "deep.yaml"
    model.write_text("id: " + "[" * 5000 + "]" * 5000 + "\n", encoding="utf-8")
    [line] = _clean_exit_2(_run(["validate", "--data", DATA, "--model", model]), "deep.yaml: yaml:")
    assert len(line) < 200


def _alias_model(tmp_path: Path, levels: int) -> Path:
    """The review's shape: a small file whose aliases expand nine-fold per level, fed to an integer field."""
    anchors = ['  a0: &a0 ["' + "x" * 400 + '", "' + "y" * 400 + '"]']
    anchors += [f"  a{i}: &a{i} [{', '.join([f'*a{i - 1}'] * 9)}]" for i in range(1, levels + 1)]
    text = MODEL_A.read_text(encoding="utf-8")
    text = text.replace("hot_threshold: 50 ", f"hot_threshold: *a{levels} ", 1)
    text = text.replace("illustrative: true", "illustrative: true\nbomb:\n" + "\n".join(anchors), 1)
    model = tmp_path / f"alias-{levels}.yaml"
    model.write_text(text, encoding="utf-8")
    return model


@pytest.mark.parametrize("levels", [7, 12])
def test_an_alias_bomb_ends_in_bounded_time_and_output(tmp_path: Path, levels: int) -> None:
    """Bounds stated as measured values (PRD D): under 5 seconds and under 1,000 bytes of output. On `main`
    before this change, seven levels was killed for lack of memory in this run's sandbox."""
    model = _alias_model(tmp_path, levels)
    assert model.stat().st_size < 6000
    start = time.monotonic()
    result = _run(["validate", "--data", DATA, "--model", model])
    elapsed = time.monotonic() - start
    _clean_exit_2(result, "yaml: expands to more than 100000 values")
    assert elapsed < 5
    assert len(result.stderr.encode()) < 1000


def test_a_long_value_is_echoed_short(tmp_path: Path) -> None:
    model = tmp_path / "long.yaml"
    text = MODEL_A.read_text(encoding="utf-8").replace(
        "hot_threshold: 50 ", f"hot_threshold: {'z' * 5000} ", 1
    )
    model.write_text(text, encoding="utf-8")
    [line] = _clean_exit_2(_run(["validate", "--data", DATA, "--model", model]), "hot_threshold")
    assert line.endswith("got '" + "z" * 56 + "...")  # 60 characters of repr in all
    assert len(line) < 200
