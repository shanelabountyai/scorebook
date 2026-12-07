"""AC-D2: the commands in the README and the demo are run from those pages and compared with transcripts.

Regenerate with `UPDATE_TRANSCRIPTS=1 uv run pytest tests/golden/test_transcripts.py`, then read the diff.
"""

from __future__ import annotations

import os
import re
import shlex
import shutil
import subprocess
from pathlib import Path

import pytest
from typer.testing import CliRunner

from scorebook.cli import app

from ..conftest import FIXTURES, ROOT

PAGES = [("README.md", "readme-transcript.txt"), ("docs/DEMO.md", "demo-transcript.txt")]
CLI = "uv run scorebook "
SHELL = ("grep ", "mkdir ", "sed ")


def commands(page: str) -> list[str]:
    blocks = re.findall(r"^```sh\n(.*?)^```", page, re.M | re.S)
    return [line for block in blocks for line in block.splitlines() if line.startswith((CLI, *SHELL))]


@pytest.mark.parametrize(("page", "name"), PAGES)
def test_page_commands_match_transcript(
    page: str, name: str, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """AC-D2."""
    text = (ROOT / page).read_text(encoding="utf-8")
    shutil.copytree(FIXTURES, tmp_path / "fixtures")
    monkeypatch.chdir(tmp_path)
    got = ""
    for line in commands(text):
        if line.startswith(CLI):
            result = CliRunner().invoke(app, shlex.split(line.removeprefix(CLI)))
            assert result.exit_code == 0, (line, result.output)
            out = result.stdout
        else:
            out = subprocess.run(line, shell=True, check=True, capture_output=True, text=True).stdout
        got += f"$ {line}\n{out}"
    expected = ROOT / "examples" / name
    if os.environ.get("UPDATE_TRANSCRIPTS"):
        expected.write_text(got, encoding="utf-8")
    assert got == expected.read_text(encoding="utf-8")
    for quoted in re.findall(r"^```text\n(.*?)^```", text, re.M | re.S):
        assert quoted in got, quoted


CLAIMS = re.compile(
    r"\b(live|launched|shipped|deployed|in production|customers|users|predicts|better)\b", re.I
)
NEGATION = re.compile(r"\b(no|not|never|nobody|nothing)\b", re.I)


@pytest.mark.parametrize("page", ["README.md", "docs/DEMO.md", "docs/RELEASE_NOTES.md"])
def test_no_forbidden_claim(page: str) -> None:
    """E4-3: a word from CLAUDE.md's honesty rules appears only in a sentence that denies it."""
    text = " ".join((ROOT / page).read_text(encoding="utf-8").split())
    bad = [s for s in re.split(r"(?<=[.!?|])\s", text) if CLAIMS.search(s) and not NEGATION.search(s)]
    assert bad == [], bad
