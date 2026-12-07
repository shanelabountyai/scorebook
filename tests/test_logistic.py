"""The logistic model (PRD 6.6). AC-T1 is the golden case ``t01`` (WE-38 to WE-41). AC-T2: L-7 by name,
row order and repeat runs give a byte-identical trained model, and a trained model is refused on another data
set and at an earlier cut-off. P2-6: the larger data set is what the seeded generator writes."""

from __future__ import annotations

import shutil
import subprocess
import sys
from pathlib import Path

import pytest
from typer.testing import CliRunner

from scorebook import logistic
from scorebook.cases import run_case
from scorebook.cli import app
from scorebook.dataset import load_dataset
from scorebook.errors import InputErrors
from scorebook.logistic import Breakpoint, load_spec, sigmoid, tdiv, train
from scorebook.model import load_model

from .conftest import DATA, FIXTURES, MODEL_A, ROOT, S

WORKED = FIXTURES / "datasets" / "logistic-worked"
WORKED_SPEC = FIXTURES / "models" / "worked-logistic-spec.yaml"
BIG = FIXTURES / "datasets" / "synthetic-300"
SPEC = FIXTURES / "models" / "illustrative-logistic-spec.yaml"
TRAINED = FIXTURES / "models" / "trained-logistic-a.yaml"
T = "2026-06-01T00:00:00Z"


def trained_text(data: Path, spec: Path = WORKED_SPEC, cutoff: str = T, window: int = 30) -> str:
    return train(load_dataset(data), load_spec(spec), cutoff, window).text


def append(path: Path, *lines: str) -> None:
    with path.open("a", encoding="utf-8") as f:
        f.writelines(line + "\n" for line in lines)


def test_tdiv_truncates_toward_zero() -> None:
    assert [tdiv(7, 2), tdiv(-7, 2), tdiv(7, -2), tdiv(-7, -2), tdiv(0, 5)] == [3, -3, -3, 3, 0]


def test_sigmoid_holds_at_the_ends_and_is_linear_between() -> None:
    points = [Breakpoint(z=-10, p=100), Breakpoint(z=0, p=500), Breakpoint(z=10, p=900)]
    assert [sigmoid(z, points) for z in (-99, -10, -5, 0, 3, 10, 99)] == [100, 100, 300, 500, 620, 900, 900]


def test_l7_nothing_after_the_cutoff_reaches_a_coefficient(tmp_path: Path) -> None:
    """L-7: a deal closing after T, an event after F, and a contact and a company created after F change no
    byte of the trained model."""
    data = tmp_path / "data"
    shutil.copytree(WORKED, data)
    before = trained_text(data)
    append(
        data / "companies.csv",
        "LC9,Laterwick Group,laterwick.example.com,RETAIL,90,Canada,2026-05-03T00:00:00Z",
    )
    append(data / "contacts.csv",
           "L08,vera.ost@laterwick.example.com,Vera,Ost,VP Sales,LC9,"
           "2026-05-03T00:00:00Z,customer")  # fmt: skip
    append(
        data / "deals.csv",
        "M09,Brennick late win,closedwon,2026-05-01T00:00:00Z,2026-06-01T00:00:01Z,L05,",
        "M10,Ost order,closedwon,2026-05-04T00:00:00Z,2026-05-20T00:00:00Z,L08,LC9",
    )
    append(
        data / "events.csv",
        "E07,L04,form_submission,2026-05-02T00:00:01Z",
        "E08,L08,meeting_booked,2026-05-05T00:00:00Z",
    )
    assert trained_text(data) == before


def test_row_order_and_repeat_runs_change_nothing(tmp_path: Path) -> None:
    """AC-T2: every file's rows reversed, and a second run, give the same bytes."""
    data = tmp_path / "data"
    shutil.copytree(BIG, data)
    for csv_file in data.glob("*.csv"):
        header, *rows = csv_file.read_text(encoding="utf-8").splitlines()
        csv_file.write_text("\n".join([header, *reversed(rows)]) + "\n", encoding="utf-8")
    first = trained_text(data, SPEC, S, 90)
    assert first == trained_text(BIG, SPEC, S, 90) == trained_text(BIG, SPEC, S, 90)


def test_the_committed_trained_model_is_what_train_writes(tmp_path: Path) -> None:
    out = tmp_path / "trained.yaml"
    args = ["train", "--data", str(BIG), "--spec", str(SPEC), "--cutoff", S, "--out", str(out)]
    result = CliRunner().invoke(app, args)
    assert result.exit_code == 0, result.output
    assert out.read_bytes() == TRAINED.read_bytes()
    assert load_model(out).trained is not None


def test_a_trained_feature_may_hold_zero_points() -> None:
    model = load_model(TRAINED)
    assert any(b.points == 0 for a in model.fit.attributes for b in a.bands)


@pytest.mark.parametrize(
    ("args", "message"),
    [
        (["score", "--data", str(DATA), "--model", str(TRAINED), "--as-of", S], "shown only on it"),
        (["backtest", "--data", str(BIG), "--model", str(TRAINED), "--cutoff", "2026-08-31T23:59:59Z"],
         "L-7"),
        (["compare", "--data", str(BIG), "--model", str(MODEL_A), "--model-b", str(TRAINED),
          "--cutoff", "2026-08-31T23:59:59Z"], "L-7"),
        (["compare", "--data", str(DATA), "--model", str(MODEL_A), "--model-b", str(TRAINED), "--as-of", S],
         "shown only on it"),
        (["train", "--data", str(DATA), "--spec", str(SPEC), "--cutoff", S, "--out", "unused.yaml"],
         "golden set"),
        (["train", "--data", str(WORKED), "--spec", str(WORKED_SPEC), "--cutoff", "2026-03-02T00:00:00Z",
          "--out", "unused.yaml"], "no contact was won or lost"),
    ],
)  # fmt: skip
def test_refusals_exit_2(args: list[str], message: str) -> None:
    """AC-T2: a trained model on another data set or graded before its cut-off; training on the golden set or
    on no rows."""
    result = CliRunner().invoke(app, args)
    assert result.exit_code == 2
    assert message in result.output
    assert not Path("unused.yaml").exists()


def test_a_trained_model_is_graded_at_its_own_cutoff() -> None:
    args = ["backtest", "--data", str(BIG), "--model", str(TRAINED), "--cutoff", S]
    result = CliRunner().invoke(app, args)
    assert result.exit_code == 0, result.output
    assert "say nothing about any real funnel" in result.output


@pytest.mark.parametrize(
    ("old", "new", "where"),
    [
        ("cap_events: 2, decays", "cap_events: 0, decays", "engagement.rules[0].cap_events"),
        ("iterations: 3", "iterations: 0", "training.iterations"),
        ("{z: 0, p: 500000}", "{z: -4000000, p: 500000}", "training.sigmoid[2].z"),
        ("{z: 2000000, p: 880797}", "{z: 2000000, p: 400000}", "training.sigmoid[3].p"),
        ("field: contact.jobtitle", "field: contact.lifecyclestage", "fit.attributes[0].field"),
        ("op: has_words, values", "op: has_words, points: 5, values", "fit.attributes[0].bands[0].points"),
    ],
)
def test_bad_specs_are_refused(tmp_path: Path, old: str, new: str, where: str) -> None:
    text = WORKED_SPEC.read_text(encoding="utf-8")
    assert old in text
    bad = tmp_path / "spec.yaml"
    bad.write_text(text.replace(old, new), encoding="utf-8")
    with pytest.raises(InputErrors) as exc:
        load_spec(bad)
    assert where in [e.where for e in exc.value.errors]


def test_the_golden_set_is_never_trained_on() -> None:
    with pytest.raises(logistic.TrainError):
        train(load_dataset(DATA), load_spec(SPEC), S, 90)


def test_p2_6_the_larger_data_set_is_what_the_generator_writes(tmp_path: Path) -> None:
    """P2-6: the generator, re-run with its seed, writes the committed files byte for byte."""
    script = ROOT / "tools" / "generate_dataset.py"
    subprocess.run([sys.executable, "-I", str(script), "--out", str(tmp_path)], check=True)
    for f in sorted(BIG.iterdir()):
        assert (tmp_path / f.name).read_bytes() == f.read_bytes(), f.name
    assert sorted(p.name for p in tmp_path.iterdir()) == sorted(p.name for p in BIG.iterdir())


def test_a_malformed_trained_cutoff_is_an_input_error(tmp_path: Path) -> None:
    bad = tmp_path / "trained.yaml"
    bad.write_text(
        TRAINED.read_text(encoding="utf-8").replace("cutoff: '2026-09-01T00:00:00Z'", "cutoff: junk")
    )
    with pytest.raises(InputErrors) as exc:
        load_model(bad)
    assert "trained.cutoff" in [e.where for e in exc.value.errors]


def test_the_case_runner_applies_the_same_refusals(tmp_path: Path) -> None:
    """AC-T2 for ``scorebook check``: a backtest case before the training cut-off is refused, not graded."""
    case = tmp_path / "case.yaml"
    case.write_text(
        "id: x\nkind: backtest\nsynthetic: true\ndescription: x\n"
        f"dataset: {BIG}\nmodel: {TRAINED}\n"
        "cutoff: '2026-08-01T00:00:00Z'\nwindow_days: 90\ncovers: []\n"
        "expect: {window_end: x, contacts_in_file: 0, population: 0, excluded: [], ranked: [],\n"
        "  by_grade: [],\n"
        "  overall: {}, hot: {}, pairs: {}}\n",
        encoding="utf-8",
    )
    _, mismatches = run_case(case)
    assert len(mismatches) == 1
    assert mismatches[0].startswith("refused:")
    assert "L-7" in mismatches[0]
