"""SB-03: integers only. Every number in a result is an int and never a bool; the engine source holds no
float() call and no true division."""

from __future__ import annotations

import ast

from hypothesis import given

from scorebook import canonical

from ..conftest import ROOT
from .strategies import Scenario, scenarios

INT_KEYS = {"points", "hundredths", "uncapped", "cap", "score", "fit", "engagement", "age_days", "percent",
            "point_value", "expired", "raw", "held_at", "events"}  # fmt: skip


def _walk(value: object, key: str = "") -> None:
    assert not isinstance(value, float), key
    if key in INT_KEYS and not isinstance(value, list):  # "events" is a count in a gap, a list in a reason
        assert type(value) is int, (key, value)
    if isinstance(value, dict):
        for k, v in value.items():
            _walk(v, k)
    elif isinstance(value, list):
        for v in value:
            _walk(v)


@given(scenarios())
def test_every_number_is_an_int(s: Scenario) -> None:
    for r in s.score():
        data = r.to_json()
        _walk(data)
        canonical.dumps(data)  # refuses a float


def test_no_float_or_true_division_in_the_engine() -> None:
    # dataset.py is not scanned: it joins paths with /, which the AST cannot tell from division.
    for name in ("scoring.py", "matching.py", "result.py", "model.py"):
        tree = ast.parse((ROOT / "src" / "scorebook" / name).read_text(encoding="utf-8"))
        for node in ast.walk(tree):
            assert not (
                isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id == "float"
            ), name
            assert not isinstance(node, ast.Div), f"{name}:{getattr(node, 'lineno', '?')}"
            assert not (isinstance(node, ast.Constant) and isinstance(node.value, float)), name
