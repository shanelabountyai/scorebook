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


@pytest.fixture
def data_copy(tmp_path: Path) -> Path:
    """A writable copy of the illustrative data set."""
    target = tmp_path / "data"
    shutil.copytree(DATA, target)
    return target
