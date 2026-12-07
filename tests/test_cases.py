"""The golden-case runner catches what it is for: a wrong value, a missing or extra reason, a float."""

from __future__ import annotations

from pathlib import Path

import pytest

from scorebook.cases import CaseError, run_case

from .conftest import FIXTURES

S01 = (FIXTURES / "cases" / "s01-model-a-at-s.yaml").read_text(encoding="utf-8")


def _case(tmp_path: Path, text: str) -> Path:
    # Keep relative paths working: the case sits where the real ones do.
    path = FIXTURES / "cases" / f"_tmp_{tmp_path.name}.yaml"
    path.write_text(text, encoding="utf-8")
    return path


@pytest.fixture
def write_case(tmp_path: Path):  # type: ignore[no-untyped-def]
    made: list[Path] = []

    def go(text: str) -> Path:
        made.append(_case(tmp_path, text))
        return made[-1]

    yield go
    for p in made:
        p.unlink()


@pytest.mark.parametrize(
    ("old", "new", "needle"),
    [
        ("      score: 40\n", "      score: 41\n", "K04.score"),
        ("hundredths: 375,", "hundredths: 376,", "K01.reasons[9].hundredths"),
        (
            "{id: E021, age_days: 91, percent: 0}",
            "{id: E021, age_days: 90, percent: 0}",
            "K03.reasons[1].events",
        ),
        (
            "      gaps:\n        - {attribute: seniority, why: blank}\n",
            "      gaps: []\n",
            "K09.gaps: expected 0, got 1",
        ),
        (
            "        - {id: country-target, kind: fit, points: 5}\n"
            "      gaps:\n        - {attribute: seniority",
            "      gaps:\n        - {attribute: seniority",
            "K09.reasons: expected 2, got 3",
        ),
        ("absent: [K08]", "absent: [K07]", "K07 must not appear"),
        ("result_count: 11", "result_count: 12", "result_count"),
    ],
)
def test_a_wrong_case_is_reported(write_case, old: str, new: str, needle: str) -> None:  # type: ignore[no-untyped-def]
    assert old in S01
    _, mismatches = run_case(write_case(S01.replace(old, new, 1)))
    assert any(needle in m for m in mismatches), mismatches


@pytest.mark.parametrize(
    ("old", "new"),
    [
        ("      score: 40\n", "      score: 40.0\n"),
        ("  result_count: 11\n", "  result_count: 11\n  surprise: 1\n"),
        ("      grade: C\n      fit: 40\n", "      fit: 40\n"),
        ("kind: score", "kind: backtest"),
        ("      gaps:\n        - {attribute: seniority, why: blank}\n", "      gaps:\n"),
    ],
)
def test_a_malformed_case_is_an_error(write_case, old: str, new: str) -> None:  # type: ignore[no-untyped-def]
    with pytest.raises(CaseError):
        run_case(write_case(S01.replace(old, new, 1)))
