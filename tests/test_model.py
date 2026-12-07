"""Model loading (PRD 6.4). AC-M1: models A and B load, and every rule of 6.4 has a file that breaks it.
AC-M2: nothing about a model lives in ``src/``; change a number in the file and the result follows it."""

from __future__ import annotations

import ast
import copy
import re
from collections.abc import Callable
from pathlib import Path
from typing import Any

import pytest
import yaml

from scorebook import clock
from scorebook.dataset import load_dataset
from scorebook.errors import InputErrors
from scorebook.model import load_model
from scorebook.result import Result
from scorebook.scoring import score_dataset

from .conftest import DATA, MODEL_A, MODEL_B, ROOT, S

BASE: dict[str, Any] = yaml.safe_load(MODEL_A.read_text(encoding="utf-8"))


def _write(tmp_path: Path, data: dict[str, Any]) -> Path:
    path = tmp_path / "model.yaml"
    path.write_text(yaml.safe_dump(data, sort_keys=False), encoding="utf-8")
    return path


def test_models_a_and_b_load() -> None:
    """AC-M1: both illustrative models load."""
    assert load_model(MODEL_A).id == "model-a"
    assert load_model(MODEL_B).id == "model-b"


def _rule(i: int) -> Callable[[dict[str, Any]], dict[str, Any]]:
    return lambda m: m["engagement"]["rules"][i]


def _band(a: int, b: int) -> Callable[[dict[str, Any]], dict[str, Any]]:
    return lambda m: m["fit"]["attributes"][a]["bands"][b]


def _set(
    get: Callable[[dict[str, Any]], dict[str, Any]], key: str, value: object
) -> Callable[[dict[str, Any]], None]:
    def go(m: dict[str, Any]) -> None:
        get(m)[key] = value

    return go


def _drop(get: Callable[[dict[str, Any]], dict[str, Any]], key: str) -> Callable[[dict[str, Any]], None]:
    def go(m: dict[str, Any]) -> None:
        del get(m)[key]

    return go


def _top(m: dict[str, Any]) -> dict[str, Any]:
    return m


BREAKS: list[tuple[str, Callable[[dict[str, Any]], None], str, str]] = [
    ("float points", _set(_rule(4), "points", 2.5), "engagement.rules[4].points", "integer_required"),
    (
        "string points",
        _set(_band(0, 0), "points", "25"),
        "fit.attributes[0].bands[0].points",
        "integer_required",
    ),
    (
        "bool points",
        _set(_band(0, 0), "points", True),
        "fit.attributes[0].bands[0].points",
        "integer_required",
    ),
    ("float cap", _set(lambda m: m["fit"], "cap", 50.0), "fit.cap", "integer_required"),
    (
        "duplicate band id",
        _set(_band(0, 1), "id", "seniority-exec"),
        "fit.attributes[0].bands[1].id",
        "duplicate_id",
    ),
    ("rule id = band id", _set(_rule(0), "id", "industry-target"), "engagement.rules[0].id", "duplicate_id"),
    (
        "attribute id = rule id",
        _set(lambda m: m["fit"]["attributes"][3], "id", "eng-open"),
        "engagement.rules[5].id",
        "duplicate_id",
    ),
    ("reserved id", _set(_band(0, 0), "id", "fit-cap"), "fit.attributes[0].bands[0].id", "reserved_id"),
    ("reserved block id", _set(_rule(0), "id", "engagement"), "engagement.rules[0].id", "reserved_id"),
    ("duplicate grade id", _set(lambda m: m["grades"][1], "id", "A"), "grades[1].id", "duplicate_id"),
    (
        "field off the allowlist",
        _set(lambda m: m["fit"]["attributes"][0], "field", "contact.createdate"),
        "fit.attributes[0].field",
        "field_not_allowed",
    ),
    (
        "op not allowed on field",
        _set(_band(2, 0), "op", "has_words"),
        "fit.attributes[2].bands[0].op",
        "op_not_allowed",
    ),
    (
        "grades not descending",
        _set(lambda m: m["grades"][2], "min_score", 50),
        "grades[2].min_score",
        "grades",
    ),
    ("grades not ending at 0", _set(lambda m: m["grades"][3], "min_score", 5), "grades", "grades"),
    ("hot threshold below 0", _set(_top, "hot_threshold", -1), "hot_threshold", "range"),
    ("fit cap below 0", _set(lambda m: m["fit"], "cap", -1), "fit.cap", "cap"),
    ("engagement cap below 0", _set(lambda m: m["engagement"], "cap", -1), "engagement.cap", "cap"),
    (
        "decay ages not rising",
        _set(lambda m: m["engagement"]["decay"][1], "max_age_days", 7),
        "engagement.decay[1].max_age_days",
        "decay",
    ),
    (
        "decay percent 0",
        _set(lambda m: m["engagement"]["decay"][2], "percent", 0),
        "engagement.decay[2].percent",
        "decay",
    ),
    (
        "decay percent 101",
        _set(lambda m: m["engagement"]["decay"][0], "percent", 101),
        "engagement.decay[0].percent",
        "decay",
    ),
    (
        "decay percent rising",
        _set(lambda m: m["engagement"]["decay"][2], "percent", 60),
        "engagement.decay[2].percent",
        "decay",
    ),
    ("empty decay", _set(lambda m: m["engagement"], "decay", []), "engagement.decay", "decay"),
    ("empty values", _set(_band(2, 0), "values", []), "fit.attributes[2].bands[0].values", "empty_list"),
    ("band points 0", _set(_band(3, 0), "points", 0), "fit.attributes[3].bands[0].points", "points"),
    (
        "two rules for one type",
        _set(_rule(1), "event_type", "meeting_booked"),
        "engagement.rules[1].event_type",
        "duplicate_event_type",
    ),
    (
        "unknown event type",
        _set(_rule(0), "event_type", "demo_request"),
        "engagement.rules[0].event_type",
        "event_type",
    ),
    ("rule points 0", _set(_rule(0), "points", 0), "engagement.rules[0].points", "points"),
    ("rule cap other sign", _set(_rule(6), "cap", 15), "engagement.rules[6].cap", "cap"),
    ("rule cap smaller", _set(_rule(0), "cap", 19), "engagement.rules[0].cap", "cap"),
    ("negative rule cap smaller", _set(_rule(6), "cap", -14), "engagement.rules[6].cap", "cap"),
    ("min above max", _set(_band(1, 0), "min", 3000), "fit.attributes[1].bands[0]", "range"),
    ("unknown key", _set(_rule(0), "weight", 1), "engagement.rules[0].weight", "unknown_key"),
    ("unknown top key", _set(_top, "owner", "x"), "owner", "unknown_key"),
    ("missing key", _drop(_top, "hot_threshold"), "hot_threshold", "missing_key"),
    ("missing decays", _drop(_rule(0), "decays"), "engagement.rules[0].decays", "missing_key"),
    ("missing values", _drop(_band(2, 0), "values"), "fit.attributes[2].bands[0].values", "missing_key"),
    ("missing max", _drop(_band(1, 2), "max"), "fit.attributes[1].bands[2].max", "missing_key"),
    (
        "values on int_between",
        _set(_band(1, 0), "values", ["x"]),
        "fit.attributes[1].bands[0].values",
        "unknown_key",
    ),
    ("string label", _set(_band(0, 0), "label", 5), "fit.attributes[0].bands[0].label", "type"),
    ("illustrative as string", _set(_top, "illustrative", "true"), "illustrative", "type"),
]


@pytest.mark.parametrize(("why", "mutate", "where", "code"), BREAKS, ids=[b[0] for b in BREAKS])
def test_each_rule_of_6_4_rejects(
    tmp_path: Path, why: str, mutate: Callable[[dict[str, Any]], None], where: str, code: str
) -> None:
    """AC-M1: one broken model per rule of PRD 6.4, each rejected with its location and code."""
    data = copy.deepcopy(BASE)
    mutate(data)
    with pytest.raises(InputErrors) as caught:
        load_model(_write(tmp_path, data))
    assert [(e.where, e.code) for e in caught.value.errors] == [(where, code)], why


def test_empty_attributes_and_rules_are_allowed(tmp_path: Path) -> None:
    data = copy.deepcopy(BASE)
    data["fit"]["attributes"] = []
    data["engagement"]["rules"] = []
    data["engagement"]["decay"] = []
    assert load_model(_write(tmp_path, data)).fit.attributes == []


@pytest.mark.parametrize(("text", "expected"), [("1e3", "1e3"), ("yes", True), ("0x3", 3)])
def test_yaml_surprises_are_caught_by_types(tmp_path: Path, text: str, expected: object) -> None:
    """PyYAML reads 1e3 as a string and yes as a boolean; neither passes as points. 0x3 is the integer 3."""
    raw = MODEL_A.read_text(encoding="utf-8").replace(
        "event_type: email_click, points: 3,", f"event_type: email_click, points: {text},"
    )
    path = tmp_path / "m.yaml"
    path.write_text(raw, encoding="utf-8")
    assert yaml.safe_load(raw)["engagement"]["rules"][4]["points"] == expected
    if isinstance(expected, int) and not isinstance(expected, bool):
        assert load_model(path).engagement.rules[4].points == 3
    else:
        with pytest.raises(InputErrors) as caught:
            load_model(path)
        assert caught.value.errors[0].code == "integer_required"


# ---- AC-M2 ----


def _score(tmp_path: Path, mutate: Callable[[dict[str, Any]], None]) -> dict[str, Result]:
    data = copy.deepcopy(BASE)
    mutate(data)
    model = load_model(_write(tmp_path, data))
    return {r.contact_id: r for r in score_dataset(load_dataset(DATA), model, clock.parse(S))}


def test_results_follow_the_numbers_in_the_file(tmp_path: Path) -> None:
    """AC-M2: change a weight, a decay percent, a cap, a grade or a word list; the result follows."""
    base = _score(tmp_path, lambda m: None)
    assert base["K04"].score == 40

    def weight(m: dict[str, Any]) -> None:
        m["fit"]["attributes"][0]["bands"][0]["points"] = 26

    assert _score(tmp_path, weight)["K04"].score == 41

    def decay(m: dict[str, Any]) -> None:
        m["engagement"]["decay"][0]["percent"] = (
            99  # K02's four clicks: 4 x 3 x 99 = 1188 h -> 11, still capped at 9
        )

    k02 = _score(tmp_path, decay)["K02"]
    click = next(r for r in k02.reasons if r.id == "eng-click")
    assert (click.detail["hundredths"], click.detail["uncapped"], click.points) == (1188, 11, 9)

    def cap(m: dict[str, Any]) -> None:
        m["engagement"]["rules"][4]["cap"] = 12

    assert _score(tmp_path, cap)["K02"].score == 53

    def grades(m: dict[str, Any]) -> None:
        m["grades"][2]["min_score"] = 41

    assert _score(tmp_path, grades)["K04"].grade == "D"

    def words(m: dict[str, Any]) -> None:
        m["fit"]["attributes"][4]["bands"][0]["values"] = ["gmail.com"]

    assert "free-email" not in [r.id for r in _score(tmp_path, words)["K05"].reasons]


def test_no_model_value_is_written_in_src() -> None:
    """AC-M2: no band value, label, field-value word list or weight from the model files appears in src/."""
    source = "\n".join(
        p.read_text(encoding="utf-8") for p in sorted((ROOT / "src" / "scorebook").glob("*.py"))
    )
    for model_path in (MODEL_A, MODEL_B):
        model = load_model(model_path)
        texts = {v for a in model.fit.attributes for b in a.bands for v in b.values or []}
        texts |= {b.label for a in model.fit.attributes for b in a.bands}
        texts |= {r.label for r in model.engagement.rules}
        for text in sorted(texts):
            assert not re.search(rf"['\"]{re.escape(text)}['\"]", source, re.IGNORECASE), text
    # Integer literals in the engine are limited to 0, 1 and 100 (percent to points).
    for name in ("scoring.py", "matching.py", "model.py"):
        tree = ast.parse((ROOT / "src" / "scorebook" / name).read_text(encoding="utf-8"))
        literals = {n.value for n in ast.walk(tree) if isinstance(n, ast.Constant) and type(n.value) is int}
        assert literals <= {0, 1, 100}, (name, literals)


def test_a_key_given_twice_is_refused(tmp_path: Path) -> None:
    """D-039: PyYAML would keep the last value; scorebook refuses the file."""
    raw = MODEL_A.read_text(encoding="utf-8").replace("points: 3, cap: 9,", "points: 3, points: 30, cap: 9,")
    path = tmp_path / "m.yaml"
    path.write_text(raw, encoding="utf-8")
    with pytest.raises(InputErrors) as caught:
        load_model(path)
    [error] = caught.value.errors
    assert error.code == "yaml" and "'points' appears twice" in error.message


def test_a_model_that_is_not_utf8_is_refused(tmp_path: Path) -> None:
    path = tmp_path / "m.yaml"
    path.write_bytes(MODEL_A.read_bytes() + b"# \xff\n")
    with pytest.raises(InputErrors) as caught:
        load_model(path)
    assert [e.code for e in caught.value.errors] == ["encoding"]
