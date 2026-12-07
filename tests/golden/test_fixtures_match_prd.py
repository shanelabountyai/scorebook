"""P1-5: the fixture files equal PRD sections 4.5, 5 and 6, value for value. A change starts in the PRD."""

from __future__ import annotations

import csv
import re

import pytest
import yaml

from ..conftest import DATA, MODEL_A, MODEL_B, ROOT

PRD = (ROOT / "docs" / "scorebook" / "PRD.md").read_text(encoding="utf-8")


def _table(heading: str) -> list[list[str]]:
    lines = PRD.split(heading, 1)[1].lstrip("\n").split("\n")
    rows = []
    for line in lines:
        if line.startswith("|"):
            rows.append([c.strip() for c in line.strip("|").split("|")])
        elif rows:
            break
    header, _, *body = rows
    return [header, *[["" if c == "(blank)" else c for c in r] for r in body]]


@pytest.mark.parametrize(
    ("heading", "name", "drop"),
    [
        ("### 5.1 Companies", "companies.csv", 0),
        ("### 5.2 Contacts", "contacts.csv", 0),
        ("### 5.3 Events", "events.csv", 1),  # the age column is not in the file
        ("### 5.4 Deals", "deals.csv", 0),
    ],
)
def test_csv_equals_prd_table(heading: str, name: str, drop: int) -> None:
    expected = [r[: len(r) - drop] for r in _table(heading)]
    with (DATA / name).open(encoding="utf-8", newline="") as handle:
        assert list(csv.reader(handle)) == expected


def test_models_and_dataset_yaml_equal_prd_listings() -> None:
    blocks = [yaml.safe_load(b) for b in re.findall(r"```yaml\n(.*?)```", PRD, re.S)]
    assert yaml.safe_load((DATA / "dataset.yaml").read_text(encoding="utf-8")) == blocks[0]
    assert yaml.safe_load(MODEL_A.read_text(encoding="utf-8")) == blocks[1]
    assert yaml.safe_load(MODEL_B.read_text(encoding="utf-8")) == blocks[2]


def test_model_files_start_with_the_illustrative_line() -> None:
    for path in (MODEL_A, MODEL_B):
        assert path.read_text(encoding="utf-8").startswith(
            "# ILLUSTRATIVE. Invented weights for the worked examples. Not a recommendation.\n"
        )
