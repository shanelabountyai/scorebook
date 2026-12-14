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


def _path_names(tree: ast.Module) -> set[str]:
    """Names annotated ``Path`` in a module: arguments, ``x: Path`` assignments and plain copies of them."""
    path_types = {"Path"}  # and aliases such as `DataOpt = Annotated[Path, typer.Option(...)]`
    for top in tree.body:
        if isinstance(top, ast.Assign) and ast.unparse(top.value).startswith("Annotated[Path,"):
            path_types.update(ast.unparse(t) for t in top.targets)

    def is_path(annotation: ast.expr) -> bool:
        text = ast.unparse(annotation)
        return text in path_types or text.startswith("Annotated[Path,")

    names: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.arg) and node.annotation is not None:
            if is_path(node.annotation):
                names.add(node.arg)
        elif isinstance(node, ast.AnnAssign) and is_path(node.annotation):
            target = ast.unparse(node.target)
            names.add(target)
            names.add(f"self.{target}")
    for copy in ast.walk(tree):  # `self.folder = folder`, where `folder` is annotated Path
        if isinstance(copy, ast.Assign) and isinstance(copy.value, ast.Name) and copy.value.id in names:
            names.update(ast.unparse(t) for t in copy.targets)
    return names


def _is_path_join(node: ast.BinOp, path_names: set[str]) -> bool:
    """``a / b`` is a path join when ``a`` is a name annotated ``Path`` in the same module."""
    return isinstance(node.left, ast.Name | ast.Attribute) and ast.unparse(node.left) in path_names


MODULES = sorted((ROOT / "src" / "scorebook").glob("*.py"))


def test_the_scan_covers_every_module() -> None:
    # PRD E: every module under src/scorebook/ is scanned; none is skipped by name.
    on_disk = sorted(p for p in (ROOT / "src" / "scorebook").iterdir() if p.suffix == ".py")
    assert on_disk == MODULES
    assert len(MODULES) >= 19
    assert {m.name for m in MODULES} >= {"scoring.py", "matching.py", "result.py", "model.py", "dataset.py"}


def test_no_float_or_true_division_in_the_engine() -> None:
    # Every module under src/scorebook/ (PRD E). A `/` whose left operand is a Path-annotated name is a path
    # join, not a division, and is the only `/` allowed.
    joins = 0
    for module in MODULES:
        name = module.name
        tree = ast.parse(module.read_text(encoding="utf-8"))
        path_names = _path_names(tree)
        for node in ast.walk(tree):
            assert not (
                isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id == "float"
            ), name
            assert not (isinstance(node, ast.Constant) and isinstance(node.value, float)), name
            is_div_assign = isinstance(node, ast.AugAssign) and isinstance(node.op, ast.Div)
            assert not is_div_assign, f"{name}:{getattr(node, 'lineno', '?')}"
            if isinstance(node, ast.BinOp) and isinstance(node.op, ast.Div):
                assert _is_path_join(node, path_names), f"{name}:{node.lineno}: {ast.unparse(node)}"
                joins += 1
    assert joins > 0  # the path-join rule is exercised, so it cannot pass by matching nothing


def test_the_scan_catches_a_true_division() -> None:
    tree = ast.parse("def f(base: Path, n: int) -> object:\n    return (base / 'x', n / 2)\n")
    names = _path_names(tree)
    found = [
        ast.unparse(n) for n in ast.walk(tree) if isinstance(n, ast.BinOp) and not _is_path_join(n, names)
    ]
    assert found == ["n / 2"]
