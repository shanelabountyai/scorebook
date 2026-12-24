from __future__ import annotations

import shutil
from pathlib import Path

import pytest
from hypothesis import HealthCheck, settings

ROOT = Path(__file__).resolve().parent.parent
FIXTURES = ROOT / "fixtures"
DATA = FIXTURES / "datasets" / "illustrative-12"
MODEL_A = FIXTURES / "models" / "illustrative-model-a.yaml"
MODEL_B = FIXTURES / "models" / "illustrative-model-b.yaml"
S = "2026-09-01T00:00:00Z"

# Property tests touch files; wall-clock deadlines would only make them flaky.
settings.register_profile(
    "scorebook", deadline=None, max_examples=60, suppress_health_check=[HealthCheck.function_scoped_fixture]
)
settings.load_profile("scorebook")


CASES = FIXTURES / "cases"


def case_in(tmp_path: Path, text: str, name: str = "case") -> Path:
    """Write a golden case under ``tmp_path``, never into ``fixtures/cases/`` (PRD E).

    The real cases name their data set and models relative to ``fixtures/cases/``; those paths are made
    absolute, so the copy resolves the same files from anywhere.
    """
    lines = []
    for line in text.splitlines(keepends=True):
        key, sep, rest = line.partition(": ../")
        if sep and key in ("dataset", "model", "model_a", "model_b"):
            line = f"{key}: {(CASES / ('../' + rest.rstrip())).resolve()}\n"
        lines.append(line)
    path = tmp_path / f"{name}.yaml"
    path.write_text("".join(lines), encoding="utf-8")
    return path


@pytest.fixture
def data_copy(tmp_path: Path) -> Path:
    """A writable copy of the illustrative data set."""
    target = tmp_path / "data"
    shutil.copytree(DATA, target)
    return target
