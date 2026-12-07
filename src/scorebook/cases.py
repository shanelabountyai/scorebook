"""Golden cases (``fixtures/README.md``): kinds ``score`` and ``reject``. Backtest and compare are Phase 2.

The loader has no defaults. Every expected result lists all of its reasons and gaps in order; a reason or gap
that is produced and not listed is a mismatch, and so is one that is listed and not produced. Within one
reason or gap, each key the case names is compared (engagement keys such as ``hundredths`` live in the
reason's ``detail``).
"""

from __future__ import annotations

import contextlib
import re
from pathlib import Path
from typing import Any, Literal

import yaml
from pydantic import BaseModel, ConfigDict, ValidationError

from scorebook import canonical, clock
from scorebook.dataset import load_dataset
from scorebook.errors import InputErrors
from scorebook.model import load_model
from scorebook.result import Result, envelope, label_line
from scorebook.scoring import load_inputs, score_dataset
from scorebook.yamlio import where


class CaseError(Exception):
    """The case file itself is malformed (exit 2), as opposed to a case that does not match (exit 1)."""


class Case(BaseModel):
    model_config = ConfigDict(strict=True, extra="forbid", frozen=True)
    id: str
    kind: Literal["score", "reject"]
    synthetic: bool
    description: str
    dataset: str
    model: str
    as_of: str
    covers: list[str]
    expect: dict[str, Any]


_RESULT_KEYS = {"we", "contact_id", "score", "grade", "fit", "engagement", "reasons", "gaps"}
_SCORE_EXPECT = {"result_count", "absent", "absent_events", "results"}
_REJECT_EXPECT = {"exit_code", "errors", "no_results"}


def _no_floats(value: object, at: str) -> None:
    if isinstance(value, float):
        raise CaseError(f"{at}: {value!r} is a float; every number in a case is an integer")
    if isinstance(value, dict):
        for k, v in value.items():
            _no_floats(v, f"{at}.{k}")
    elif isinstance(value, list):
        for i, v in enumerate(value):
            _no_floats(v, f"{at}[{i}]")


def load_case(path: Path) -> Case:
    try:
        data = yaml.safe_load(path.read_text(encoding="utf-8"))
    except (OSError, yaml.YAMLError) as exc:
        raise CaseError(f"{path}: {exc}") from None
    _no_floats(data, path.name)
    try:
        case = Case.model_validate(data)
    except ValidationError as exc:
        raise CaseError(
            "; ".join(f"{path.name} {where(e['loc'])}: {e['msg']}" for e in exc.errors())
        ) from None
    allowed = _SCORE_EXPECT if case.kind == "score" else _REJECT_EXPECT
    if extra := set(case.expect) - allowed:
        raise CaseError(f"{path.name}: unknown expect keys {sorted(extra)}")
    return case


def _compare_list(what: str, expected: list[dict[str, Any]], actual: list[dict[str, Any]]) -> list[str]:
    out = []
    if len(expected) != len(actual):
        out.append(f"{what}: expected {len(expected)}, got {len(actual)}: {[a.get('id', a) for a in actual]}")
    for i, (exp, act) in enumerate(zip(expected, actual, strict=False)):
        for key, value in exp.items():
            if key not in act:
                out.append(f"{what}[{i}]: no key {key!r} in {act}")
            elif act[key] != value:
                out.append(f"{what}[{i}].{key}: expected {value!r}, got {act[key]!r}")
    return out


def _flat_reason(reason: dict[str, Any]) -> dict[str, Any]:
    top = {k: v for k, v in reason.items() if k != "detail"}
    return {**reason["detail"], **top}


def _check_result(exp: dict[str, Any], actual: Result) -> list[str]:
    if missing := (_RESULT_KEYS - {"we"}) - set(exp):
        raise CaseError(f"expected result for {exp.get('contact_id')} lacks {sorted(missing)}")
    if extra := set(exp) - _RESULT_KEYS:
        raise CaseError(f"expected result for {exp.get('contact_id')} has unknown keys {sorted(extra)}")
    if not isinstance(exp["reasons"], list) or not isinstance(exp["gaps"], list):
        raise CaseError(
            f"expected result for {exp['contact_id']}: reasons and gaps must be lists ([] for none)"
        )
    cid = actual.contact_id
    got = actual.to_json()
    out = [
        f"{cid}.{k}: expected {exp[k]!r}, got {got[k]!r}"
        for k in ("score", "grade", "fit", "engagement")
        if exp[k] != got[k]
    ]
    out += _compare_list(
        f"{cid}.reasons", exp["reasons"], [_flat_reason(r.to_json()) for r in actual.reasons]
    )
    out += _compare_list(f"{cid}.gaps", exp["gaps"], [g.to_json() for g in actual.gaps])
    return out


def _run_score(case: Case, base: Path) -> list[str]:
    try:
        dataset, model = load_inputs(base / case.dataset, base / case.model)
    except InputErrors as exc:
        return [f"input errors: {e}" for e in exc.errors]
    results = score_dataset(dataset, model, clock.parse(case.as_of))
    text = canonical.dumps(envelope(dataset.meta, model, case.as_of, results)).decode("utf-8")
    out = []
    if case.synthetic != dataset.meta.synthetic:
        out.append(f"synthetic: case says {case.synthetic}, dataset.yaml says {dataset.meta.synthetic}")
    exp = case.expect
    if "result_count" in exp and exp["result_count"] != len(results):
        out.append(f"result_count: expected {exp['result_count']}, got {len(results)}")
    for absent in [*exp.get("absent", []), *exp.get("absent_events", [])]:
        if re.search(rf"\b{re.escape(absent)}\b", text):
            out.append(f"{absent} must not appear in the output and does")
    by_id = {r.contact_id: r for r in results}
    for expected in exp.get("results", []):
        actual = by_id.get(expected.get("contact_id"))
        if actual is None:
            out.append(f"{expected.get('contact_id')}: no result")
        else:
            out += _check_result(expected, actual)
    return out


def _run_reject(case: Case, base: Path) -> list[str]:
    exp = case.expect
    if exp.get("exit_code") != 2 or exp.get("no_results") is not True or "errors" not in exp:
        raise CaseError("a reject case expects exit_code 2, no_results true and a list of errors")
    try:
        load_inputs(base / case.dataset, base / case.model)
    except InputErrors as exc:
        actual = [{k: v for k, v in vars(e).items() if v is not None} for e in exc.errors]
        return _compare_list("errors", exp["errors"], actual)
    return ["expected the inputs to be refused (exit 2); they loaded"]


def case_label(case: Case, base: Path) -> str:
    """The label line from whichever of the case's files load (a reject case may break either)."""
    synthetic = illustrative = False
    try:
        synthetic = load_dataset(base / case.dataset).meta.synthetic
    except InputErrors:
        synthetic = case.synthetic
    with contextlib.suppress(InputErrors):
        illustrative = load_model(base / case.model).illustrative
    return label_line(synthetic, illustrative)


def run_case(path: Path) -> tuple[Case, list[str]]:
    """Run one case. Returns the case and its mismatches (empty when it passes). Raises ``CaseError``."""
    case = load_case(path)
    try:
        clock.parse(case.as_of)
    except ValueError as exc:
        raise CaseError(f"{path.name} as_of: {exc}") from None
    runner = _run_score if case.kind == "score" else _run_reject
    return case, runner(case, path.parent)
