"""P1-7: each Phase 1 acceptance criterion and invariant is named in a test docstring."""

from __future__ import annotations

import ast

from .conftest import ROOT

IDS = ["AC-I1", "AC-I2", "AC-I3", "AC-M1", "AC-M2", "AC-S1", "AC-S2", "AC-S3",
       *(f"SB-0{n}" for n in range(1, 9))]  # fmt: skip


def test_every_phase_1_id_is_named_in_a_docstring() -> None:
    docs = ""
    for path in sorted((ROOT / "tests").rglob("test_*.py")):
        tree = ast.parse(path.read_text(encoding="utf-8"))
        for node in [tree, *ast.walk(tree)]:
            if isinstance(node, ast.Module | ast.FunctionDef):
                docs += (ast.get_docstring(node) or "") + "\n"
    missing = [i for i in IDS if i not in docs]
    assert missing == [], missing
