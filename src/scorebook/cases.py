"""Golden cases (``fixtures/README.md``): kinds ``score``, ``reject``, ``backtest``, ``compare``, ``train``.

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

from scorebook import backtest, canonical, clock, compare, logistic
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
    kind: Literal["score", "reject", "backtest", "compare", "train"]
    synthetic: bool
    description: str
    dataset: str
    model: str | None = None
    model_a: str | None = None
    model_b: str | None = None
    as_of: str | None = None
    cutoff: str | None = None
    window_days: int | None = None
    covers: list[str]
    expect: dict[str, Any]

    @property
    def first_model(self) -> str:
        return str(self.model or self.model_a)

    @property
    def clock_value(self) -> str:
        return str(self.as_of or self.cutoff)


# The keys each kind must have; every other optional key must be absent. No defaults (fixtures/README.md).
_KIND_KEYS = {
    "score": {"model", "as_of"},
    "reject": {"model", "as_of"},
    "backtest": {"model", "cutoff", "window_days"},
    "compare": {"model_a", "model_b", "cutoff", "window_days"},
    "train": {"model", "cutoff", "window_days", "as_of"},
}
_OPTIONAL = {"model", "model_a", "model_b", "as_of", "cutoff", "window_days"}


_RESULT_KEYS = {"we", "contact_id", "score", "grade", "fit", "engagement", "reasons", "gaps"}
_SCORE_EXPECT = {"result_count", "absent", "absent_events", "results"}
_REJECT_EXPECT = {"exit_code", "errors", "no_results"}
_BACKTEST_EXPECT = {
    "window_end",
    "contacts_in_file",
    "population",
    "excluded",
    "ranked",
    "by_grade",
    "overall",
    "hot",
    "pairs",
}
_COMPARE_EXPECT = {"deltas", "grade_movement", "hot_only_a", "hot_only_b", "reason_difference"}
_TRAIN_EXPECT = {"won", "lost", "excluded", "features", "intercept", "coefficients", "points", "results"}
_EXPECT = {"score": _SCORE_EXPECT, "reject": _REJECT_EXPECT, "backtest": _BACKTEST_EXPECT,
           "compare": _COMPARE_EXPECT, "train": _TRAIN_EXPECT}  # fmt: skip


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
    given = {k for k in _OPTIONAL if getattr(case, k) is not None}
    if given != _KIND_KEYS[case.kind]:
        raise CaseError(f"{path.name}: a {case.kind} case has exactly {sorted(_KIND_KEYS[case.kind])}")
    if extra := set(case.expect) - _EXPECT[case.kind]:
        raise CaseError(f"{path.name}: unknown expect keys {sorted(extra)}")
    required = (
        _EXPECT[case.kind] - {"reason_difference"} if case.kind in ("backtest", "compare", "train") else set()
    )
    if missing := required - set(case.expect):
        raise CaseError(f"{path.name}: expect lacks {sorted(missing)}")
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
        dataset, model = load_inputs(base / case.dataset, base / case.first_model)
    except InputErrors as exc:
        return [f"input errors: {e}" for e in exc.errors]
    if why := logistic.refusal(model, dataset.meta.id, None):
        return [f"refused: {why}"]
    results = score_dataset(dataset, model, clock.parse(case.clock_value))
    text = canonical.dumps(envelope(dataset.meta, model, case.clock_value, results)).decode("utf-8")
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
        load_inputs(base / case.dataset, base / case.first_model)
    except InputErrors as exc:
        actual = [{k: v for k, v in vars(e).items() if v is not None} for e in exc.errors]
        return _compare_list("errors", exp["errors"], actual)
    return ["expected the inputs to be refused (exit 2); they loaded"]


def _differ(what: str, expected: object, actual: object) -> list[str]:
    return [] if expected == actual else [f"{what}: expected {expected!r}, got {actual!r}"]


def _run_backtest(case: Case, base: Path) -> list[str]:
    try:
        dataset, model = load_inputs(base / case.dataset, base / case.first_model)
    except InputErrors as exc:
        return [f"input errors: {e}" for e in exc.errors]
    if why := logistic.refusal(model, dataset.meta.id, clock.parse(str(case.cutoff))):
        return [f"refused: {why}"]
    env, _, _ = backtest.run(dataset, model, str(case.cutoff), int(case.window_days or 0))
    exp = case.expect
    out = _differ("synthetic", case.synthetic, dataset.meta.synthetic)
    out += _differ("window_end", exp["window_end"], env["window_end"])
    out += _differ("contacts_in_file", exp["contacts_in_file"], env["contacts_in_file"])
    out += _differ("population", exp["population"], env["counts"]["population"])
    out += _compare_list("excluded", exp["excluded"], env["excluded"])
    out += _compare_list("ranked", exp["ranked"], env["ranked"])
    out += _compare_list("by_grade", exp["by_grade"], env["by_grade"])
    for key in ("overall", "hot", "pairs"):
        out += _compare_list(key, [exp[key]], [env[key]])
    return out


def _run_compare(case: Case, base: Path) -> list[str]:
    try:
        dataset, model_a = load_inputs(base / case.dataset, base / str(case.model_a))
        model_b = load_model(base / str(case.model_b))
    except InputErrors as exc:
        return [f"input errors: {e}" for e in exc.errors]
    for m in (model_a, model_b):
        if why := logistic.refusal(m, dataset.meta.id, clock.parse(str(case.cutoff))):
            return [f"refused: {why}"]
    exp = case.expect
    cutoff, window = str(case.cutoff), int(case.window_days or 0)
    env = compare.run(dataset, model_a, model_b, cutoff=cutoff, window_days=window)
    out = _differ("synthetic", case.synthetic, dataset.meta.synthetic)
    got = {r["contact_id"]: [r["score_a"], r["score_b"], r["delta"]] for r in env["contacts"]}
    out += _differ("deltas", list(exp["deltas"].items()), list(got.items()))
    out += _compare_list("grade_movement", exp["grade_movement"], env["grade_movement"])
    out += _compare_list("hot_only_a", exp["hot_only_a"], env["hot_only_a"])
    out += _compare_list("hot_only_b", exp["hot_only_b"], env["hot_only_b"])
    for cid, rows in exp.get("reason_difference", {}).items():
        one = compare.run(dataset, model_a, model_b, cutoff=cutoff, window_days=window, contact=cid)
        diff = one["reason_difference"]
        actual = [[r["id"], r["a"], r["b"], r["difference"]] for r in diff["rows"]]
        out += _differ(f"reason_difference.{cid}", rows, actual)
        out += _differ(f"reason_difference.{cid} sum", got[cid][2], sum(r[3] for r in actual))
    return out


def _run_train(case: Case, base: Path) -> list[str]:
    try:
        dataset = load_dataset(base / case.dataset)
        spec = logistic.load_spec(base / case.first_model)
    except InputErrors as exc:
        return [f"input errors: {e}" for e in exc.errors]
    try:
        tr = logistic.train(dataset, spec, str(case.cutoff), int(case.window_days or 0))
    except logistic.TrainError as exc:
        return [f"refused: {exc}"]
    t = tr.model.trained
    assert t is not None
    exp = case.expect
    points = {b.id: b.points for a in tr.model.fit.attributes for b in a.bands}
    points |= {r.id: r.points for r in tr.model.engagement.rules}
    out = _differ("synthetic", case.synthetic, dataset.meta.synthetic)
    for label in ("won", "lost"):
        out += _differ(label, exp[label], [c for c, o in tr.rows.items() if o.label == label])
    excluded = [{"contact_id": o.contact_id, "why": o.label, "deals": list(o.deals)} for o in tr.excluded]
    out += _compare_list("excluded", exp["excluded"], excluded)
    out += _differ("features", exp["features"], tr.features)
    out += _differ("intercept", exp["intercept"], t.intercept)
    out += _differ("coefficients", list(exp["coefficients"].items()), list(t.coefficients.items()))
    out += _differ("points", list(exp["points"].items()), list(points.items()))
    by_id = {r.contact_id: r for r in score_dataset(dataset, tr.model, clock.parse(str(case.as_of)))}
    for expected in exp["results"]:
        actual = by_id.get(expected.get("contact_id"))
        out += (
            [f"{expected.get('contact_id')}: no result"]
            if actual is None
            else _check_result(expected, actual)
        )
    return out


def case_label(case: Case, base: Path) -> str:
    """The label line from whichever of the case's files load (a reject case may break either)."""
    synthetic = illustrative = False
    try:
        synthetic = load_dataset(base / case.dataset).meta.synthetic
    except InputErrors:
        synthetic = case.synthetic
    with contextlib.suppress(InputErrors):
        load = logistic.load_spec if case.kind == "train" else load_model
        illustrative = load(base / case.first_model).illustrative
    return label_line(synthetic, illustrative)


def run_case(path: Path) -> tuple[Case, list[str]]:
    """Run one case. Returns the case and its mismatches (empty when it passes). Raises ``CaseError``."""
    case = load_case(path)
    try:
        clock.parse(case.clock_value)
    except ValueError as exc:
        raise CaseError(f"{path.name} as_of or cutoff: {exc}") from None
    runner = {"score": _run_score, "reject": _run_reject, "backtest": _run_backtest, "compare": _run_compare,
              "train": _run_train}  # fmt: skip
    return case, runner[case.kind](case, path.parent)
