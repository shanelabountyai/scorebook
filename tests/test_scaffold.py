"""Checks on the package itself. The import scan moved to tests/invariants/test_sb08_offline.py."""

from __future__ import annotations

import tomllib
from pathlib import Path

import scorebook

ROOT = Path(__file__).resolve().parent.parent


def test_version_matches_pyproject() -> None:
    project = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))["project"]
    assert scorebook.__version__ == project["version"]
