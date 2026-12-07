"""AC-S1: WE-01 to WE-18 reproduced by golden cases (score, grade, subtotals, every reason, every engagement
detail, every gap). WE-35 to WE-37 refused with exit 2 and the listed errors (AC-S3)."""

from __future__ import annotations

from pathlib import Path

import pytest

from scorebook.cases import load_case, run_case

from ..conftest import FIXTURES

CASES = sorted((FIXTURES / "cases").glob("*.yaml"))


@pytest.mark.parametrize("path", CASES, ids=[p.stem for p in CASES])
def test_case(path: Path) -> None:
    _, mismatches = run_case(path)
    assert mismatches == []


def test_cases_cover_the_phase_1_worked_examples() -> None:
    covered = {we for p in CASES for we in load_case(p).covers}
    expected = {f"WE-{n:02d}" for n in [*range(1, 19), 35, 36, 37]}
    assert covered == expected
