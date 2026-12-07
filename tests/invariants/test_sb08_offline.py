"""SB-08: src/scorebook/ imports no network, randomness or subprocess module, reads no environment variable,
and only clock.py imports a time library (tightened from Phase 0's scan; never loosened)."""

from __future__ import annotations

import ast
from pathlib import Path

from ..conftest import ROOT

SRC = ROOT / "src" / "scorebook"
FORBIDDEN = {
    "socket", "ssl", "http", "urllib", "urllib3", "requests", "httpx", "aiohttp", "ftplib", "smtplib",
    "asyncio", "random", "secrets", "uuid", "subprocess", "multiprocessing", "os", "anthropic", "openai",
}  # fmt: skip
TIME = {"time", "datetime", "calendar", "zoneinfo"}


def _imported_roots(path: Path) -> set[str]:
    roots: set[str] = set()
    for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
        if isinstance(node, ast.Import):
            roots.update(alias.name.split(".")[0] for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module and node.level == 0:
            roots.add(node.module.split(".")[0])
    return roots


def test_no_network_randomness_subprocess_or_stray_time() -> None:
    files = sorted(SRC.rglob("*.py"))
    assert len(files) >= 10
    for path in files:
        roots = _imported_roots(path)
        assert not roots & FORBIDDEN, f"{path.name} imports {sorted(roots & FORBIDDEN)}"
        if path.name != "clock.py":
            assert not roots & TIME, f"{path.name} imports {sorted(roots & TIME)}"
    assert _imported_roots(SRC / "clock.py") & TIME  # the one exception is real


def test_no_environment_read_or_clock_read() -> None:
    for path in sorted(SRC.rglob("*.py")):
        text = path.read_text(encoding="utf-8")
        for needle in ("environ", "getenv", ".now(", ".today(", "utcnow", "time.time"):
            assert needle not in text, f"{path.name} contains {needle}"
