"""The points model as data (PRD 6). Loading is two passes: pydantic checks the shape and the types (strict,
unknown keys forbidden), then ``_check`` applies the rules of PRD 6.4. The second pass runs only when the
first found nothing, because it needs a well-formed model to walk.
"""

from __future__ import annotations

from pathlib import Path

from pydantic import BaseModel, ConfigDict

from scorebook import clock
from scorebook.dataset import EVENT_TYPES
from scorebook.errors import InputError, InputErrors
from scorebook.yamlio import load_yaml_model

# PRD 6.2: the only fields a band may read, and the ops allowed on each. Outcome fields are absent on purpose.
ALLOWLIST: dict[str, tuple[str, ...]] = {
    "contact.jobtitle": ("has_words", "in"),
    "contact.email": ("domain_in",),
    "company.industry": ("in",),
    "company.numberofemployees": ("int_between",),
    "company.country": ("in",),
}
RESERVED_IDS = ("fit", "engagement", "fit-cap", "fit-floor", "engagement-cap", "engagement-floor")
MAX_PERCENT = 100


class _Strict(BaseModel):
    model_config = ConfigDict(strict=True, extra="forbid", frozen=True)


class Grade(_Strict):
    id: str
    min_score: int


class Band(_Strict):
    id: str
    label: str
    op: str
    points: int
    values: list[str] | None = None
    min: int | None = None
    max: int | None = None


class Attribute(_Strict):
    id: str
    label: str
    field: str
    bands: list[Band]


class Fit(_Strict):
    cap: int
    attributes: list[Attribute]


class Bucket(_Strict):
    max_age_days: int
    percent: int


class Rule(_Strict):
    id: str
    label: str
    event_type: str
    points: int
    cap: int
    decays: bool


class Engagement(_Strict):
    cap: int
    decay: list[Bucket]
    rules: list[Rule]


class Trained(_Strict):
    """How a logistic model was trained (PRD 6.6). Present only on a model written by ``scorebook train``."""

    dataset: str
    cutoff: str
    window_days: int
    features_as_of: str
    rows: int
    won: int
    lost: int
    scale: int
    intercept: int
    coefficients: dict[str, int]


class Model(_Strict):
    id: str
    name: str
    illustrative: bool
    hot_threshold: int
    grades: list[Grade]
    fit: Fit
    engagement: Engagement
    trained: Trained | None = None


def _check(m: Model, file: str) -> list[InputError]:
    errors: list[InputError] = []

    def err(where: str, code: str, message: str) -> None:
        errors.append(InputError(file=file, code=code, message=message, where=where))

    if m.trained is not None:
        for key in ("cutoff", "features_as_of"):
            if not clock.is_timestamp(getattr(m.trained, key)):
                err(f"trained.{key}", "training", "a timestamp of the form YYYY-MM-DDTHH:MM:SSZ is required")
    if m.hot_threshold < 0:
        err("hot_threshold", "range", f"hot_threshold {m.hot_threshold} is below 0")

    grade_ids: set[str] = set()
    for i, g in enumerate(m.grades):
        if g.id in grade_ids:
            err(f"grades[{i}].id", "duplicate_id", f"grade {g.id} appears more than once")
        grade_ids.add(g.id)
        if i and g.min_score >= m.grades[i - 1].min_score:
            err(
                f"grades[{i}].min_score", "grades", "grades must be listed with min_score strictly descending"
            )
    if not m.grades or m.grades[-1].min_score != 0:
        err("grades", "grades", "the last grade must have min_score 0")

    ids: set[str] = set()

    def claim(where: str, value: str) -> None:
        if value in RESERVED_IDS:
            err(where, "reserved_id", f"{value} is reserved")
        elif value in ids:
            err(where, "duplicate_id", f"{value} appears more than once")
        ids.add(value)

    if m.fit.cap < 0:
        err("fit.cap", "cap", f"fit.cap {m.fit.cap} is below 0")
    for a_i, a in enumerate(m.fit.attributes):
        at = f"fit.attributes[{a_i}]"
        claim(f"{at}.id", a.id)
        ops = ALLOWLIST.get(a.field)
        if ops is None:
            err(
                f"{at}.field",
                "field_not_allowed",
                f"{a.field} is not on the allowlist of fields a band may read",
            )
        for b_i, b in enumerate(a.bands):
            bt = f"{at}.bands[{b_i}]"
            claim(f"{bt}.id", b.id)
            if ops is not None and b.op not in ops:
                err(f"{bt}.op", "op_not_allowed", f"op {b.op} is not allowed on {a.field}")
            if b.points == 0 and m.trained is None:  # training may give a feature 0 points (PRD 6.6)
                err(f"{bt}.points", "points", "a band's points cannot be 0")
            wanted = ("min", "max") if b.op == "int_between" else ("values",)
            for key in ("values", "min", "max"):
                if key in wanted and key not in b.model_fields_set:
                    err(f"{bt}.{key}", "missing_key", f"op {b.op} requires {key}")
                elif key not in wanted and key in b.model_fields_set:
                    err(f"{bt}.{key}", "unknown_key", f"op {b.op} does not take {key}")
            if "values" in wanted and b.values == []:
                err(f"{bt}.values", "empty_list", "values cannot be empty")
            if b.min is not None and b.max is not None and b.min > b.max:
                err(f"{bt}", "range", f"min {b.min} is greater than max {b.max}")

    e = m.engagement
    if e.cap < 0:
        err("engagement.cap", "cap", f"engagement.cap {e.cap} is below 0")
    for d_i, d in enumerate(e.decay):
        dt = f"engagement.decay[{d_i}]"
        if d.max_age_days < 0 or (d_i and d.max_age_days <= e.decay[d_i - 1].max_age_days):
            err(f"{dt}.max_age_days", "decay", "max_age_days must be 0 or more and strictly rise")
        if not 1 <= d.percent <= MAX_PERCENT or (d_i and d.percent > e.decay[d_i - 1].percent):
            err(f"{dt}.percent", "decay", "percent must be 1 to 100 and no higher than the bucket before")
    if not e.decay and any(r.decays for r in e.rules):
        err("engagement.decay", "decay", "decay cannot be empty while a rule has decays: true")
    types: set[str] = set()
    for r_i, r in enumerate(e.rules):
        rt = f"engagement.rules[{r_i}]"
        claim(f"{rt}.id", r.id)
        if r.event_type not in EVENT_TYPES:
            err(f"{rt}.event_type", "event_type", f"{r.event_type!r} is not an event type")
        elif r.event_type in types:
            err(f"{rt}.event_type", "duplicate_event_type", f"a second rule for {r.event_type}")
        types.add(r.event_type)
        if r.points == 0 and m.trained is None:
            err(f"{rt}.points", "points", "a rule's points cannot be 0")
        elif (r.cap > 0) != (r.points > 0) or abs(r.cap) < abs(r.points):
            err(
                f"{rt}.cap",
                "cap",
                f"cap {r.cap} must have the sign of points {r.points} and be at least as large",
            )
    return errors


def load_model(path: Path) -> Model:
    """Load and validate one model file. Raises ``InputErrors`` listing every problem (exit 2)."""
    errors: list[InputError] = []
    model = load_yaml_model(path, Model, errors)
    if model is not None:
        errors = _check(model, path.name)
    if errors or model is None:
        raise InputErrors(errors)
    return model
