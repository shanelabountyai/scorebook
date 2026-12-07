"""Phase 0 checks on the package itself. The engine's own invariants arrive in Phase 1."""

from __future__ import annotations

import ast
import tomllib
from pathlib import Path

import scorebook

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "src" / "scorebook"

# Modules the package must never import: network, randomness, real time. ``clock.py`` (Phase 1) will be the
# one file allowed to read real time, and this list is tightened there, never loosened.
FORBIDDEN = {
    "socket", "ssl", "http", "urllib", "urllib3", "requests", "httpx", "aiohttp", "ftplib", "smtplib",
    "random", "secrets", "uuid", "time", "subprocess",
    "anthropic", "openai",
}  # fmt: skip


def _imported_roots(path: Path) -> set[str]:
    roots: set[str] = set()
    for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
        if isinstance(node, ast.Import):
            roots.update(alias.name.split(".")[0] for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module and node.level == 0:
            roots.add(node.module.split(".")[0])
    return roots


def test_version_matches_pyproject() -> None:
    project = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))["project"]
    assert scorebook.__version__ == project["version"]


def test_package_imports_no_network_random_or_time_module() -> None:
    files = sorted(SRC.rglob("*.py"))
    assert files, "no source files found"
    for path in files:
        bad = _imported_roots(path) & FORBIDDEN
        assert not bad, f"{path.relative_to(ROOT)} imports {sorted(bad)}"


def test_package_reads_no_environment_variable() -> None:
    for path in sorted(SRC.rglob("*.py")):
        text = path.read_text(encoding="utf-8")
        assert "os.environ" not in text and "getenv" not in text, str(path.relative_to(ROOT))
