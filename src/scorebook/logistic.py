"""The logistic model (PRD 6.6): a spec trained into an ordinary points model, in integers only.

Features are measured by the scoring engine itself, run with every band and rule worth 1 point, so
training and scoring cannot disagree about which band a contact gets or how an event decays. Labels come from
``outcomes`` with cut-off ``F = T - W`` and window end ``T``: nothing after ``T`` is read, and nothing after
``F`` is scored (L-7). Every division truncates toward zero; sums are exact first, so row order cannot change
a coefficient.
"""

from __future__ import annotations

from dataclasses import dataclass
from itertools import pairwise
from pathlib import Path
from typing import Any

import yaml

from scorebook import clock
from scorebook.dataset import Dataset
from scorebook.errors import InputError, InputErrors
from scorebook.model import Bucket, Grade, Model, _check, _Strict
from scorebook.outcomes import Outcome, population
from scorebook.scoring import score_dataset
from scorebook.yamlio import load_yaml_model

MILLION = 1_000_000
GOLDEN_SET = "illustrative-12"  # never trained on (D-024, D-043)
HEADER = (
    "# ILLUSTRATIVE. Written by `scorebook train` from invented records. Not a recommendation.\n"
    "# The weights below were computed, not chosen; the trained block says from what (PRD 6.6).\n"
)


class SpecBand(_Strict):
    id: str
    label: str
    op: str
    values: list[str] | None = None
    min: int | None = None
    max: int | None = None


class SpecAttribute(_Strict):
    id: str
    label: str
    field: str
    bands: list[SpecBand]


class SpecFit(_Strict):
    cap: int
    attributes: list[SpecAttribute]


class SpecRule(_Strict):
    id: str
    label: str
    event_type: str
    cap_events: int
    decays: bool


class SpecEngagement(_Strict):
    cap: int
    decay: list[Bucket]
    rules: list[SpecRule]


class Breakpoint(_Strict):
    z: int
    p: int


class Training(_Strict):
    iterations: int
    learning_rate: int
    l2: int
    scale: int
    sigmoid: list[Breakpoint]


class Spec(_Strict):
    id: str
    name: str
    illustrative: bool
    hot_threshold: int
    grades: list[Grade]
    fit: SpecFit
    engagement: SpecEngagement
    training: Training


class TrainError(Exception):
    """Training cannot run on these inputs (exit 2)."""


def tdiv(a: int, b: int) -> int:
    """``a / b`` truncated toward zero (PRD 6.6, as 7.3)."""
    q = abs(a) // abs(b)
    return q if (a >= 0) == (b > 0) else -q


def sigmoid(z: int, points: list[Breakpoint]) -> int:
    if z <= points[0].z:
        return points[0].p
    for lo, hi in pairwise(points):
        if lo.z <= z < hi.z:
            return lo.p + tdiv((hi.p - lo.p) * (z - lo.z), hi.z - lo.z)
    return points[-1].p


def _with_points(spec: Spec, points: dict[str, int]) -> dict[str, Any]:
    """The spec as a points model's dict: each band and rule given ``points[id]``, each rule its cap."""
    d = spec.model_dump(exclude_unset=True)
    del d["training"]
    for a in d["fit"]["attributes"]:
        for b in a["bands"]:
            b["points"] = points[b["id"]]
    for r in d["engagement"]["rules"]:
        r["points"] = points[r["id"]]
        r["cap"] = points[r["id"]] * r.pop("cap_events")
    return d


def feature_ids(spec: Spec) -> list[str]:
    return [b.id for a in spec.fit.attributes for b in a.bands] + [r.id for r in spec.engagement.rules]


def _check_spec(spec: Spec, file: str) -> list[InputError]:
    errors: list[InputError] = []

    def err(where: str, message: str) -> None:
        errors.append(InputError(file=file, code="training", message=message, where=where))

    for i, r in enumerate(spec.engagement.rules):
        if r.cap_events < 1:
            err(f"engagement.rules[{i}].cap_events", "cap_events must be 1 or more")
    t = spec.training
    for key, low in (("iterations", 1), ("learning_rate", 1), ("l2", 0), ("scale", 1)):
        if getattr(t, key) < low:
            err(f"training.{key}", f"{key} must be {low} or more")
    if len(t.sigmoid) < 2:
        err("training.sigmoid", "the sigmoid needs two or more breakpoints")
    for i, b in enumerate(t.sigmoid):
        if not 0 <= b.p <= MILLION:
            err(f"training.sigmoid[{i}].p", "p must be 0 to 1000000")
        if i and b.z <= t.sigmoid[i - 1].z:
            err(f"training.sigmoid[{i}].z", "z must strictly rise")
        if i and b.p < t.sigmoid[i - 1].p:
            err(f"training.sigmoid[{i}].p", "p must never fall")
    if errors:
        return errors
    # Every rule of PRD 6.4 that does not read points, by checking the spec with every weight set to 1.
    return _check(Model.model_validate(_with_points(spec, dict.fromkeys(feature_ids(spec), 1))), file)


def load_spec(path: Path) -> Spec:
    """Load and validate a spec file. Raises ``InputErrors`` listing every problem (exit 2)."""
    errors: list[InputError] = []
    spec = load_yaml_model(path, Spec, errors)
    if spec is not None:
        errors = _check_spec(spec, path.name)
    if errors or spec is None:
        raise InputErrors(errors)
    return spec


@dataclass(frozen=True)
class Trained:
    model: Model
    text: str  # the model file, as written
    rows: dict[str, Outcome]  # won and lost only, by contact id
    excluded: list[Outcome]
    features: dict[str, list[int]]  # by contact id: intercept, then feature_ids order, in hundredths


def features_at(dataset: Dataset, spec: Spec, at: int) -> dict[str, list[int]]:
    """Each contact's features at ``at``, from the scoring engine with every weight 1 (PRD 6.6)."""
    ones = Model.model_validate(_with_points(spec, dict.fromkeys(feature_ids(spec), 1)))
    held = {r.id: 100 * r.cap_events for r in spec.engagement.rules}
    out = {}
    for result in score_dataset(dataset, ones, at):
        x = {r.id: 100 if r.kind == "fit" else min(r.detail["hundredths"], held[r.id]) for r in result.reasons
             if r.kind != "adjustment"}  # fmt: skip
        out[result.contact_id] = [100, *(x.get(f, 0) for f in feature_ids(spec))]
    return out


def train(dataset: Dataset, spec: Spec, cutoff: str, window_days: int) -> Trained:
    if dataset.meta.id == GOLDEN_SET:
        raise TrainError(f"{GOLDEN_SET} is the golden set and is never trained on (D-024)")
    end = clock.parse(cutoff)
    at = end - window_days * clock.SECONDS_PER_DAY
    outcomes, excluded = population(dataset.contacts, dataset.deals, at, end)
    rows = {cid: o for cid, o in outcomes.items() if o.label in ("won", "lost")}
    if not rows:
        raise TrainError(f"no contact was won or lost between {clock.format_ts(at)} and {cutoff}")
    x = {cid: f for cid, f in features_at(dataset, spec, at).items() if cid in rows}
    y = {cid: MILLION if o.label == "won" else 0 for cid, o in rows.items()}
    n, t = len(rows), spec.training

    w = [0] * (1 + len(feature_ids(spec)))
    for _ in range(t.iterations):
        e = {cid: sigmoid(tdiv(sum(wj * xj for wj, xj in zip(w, xi, strict=True)), 100), t.sigmoid) - y[cid]
             for cid, xi in x.items()}  # fmt: skip
        g = [tdiv(sum(e[cid] * xi[j] for cid, xi in x.items()), 100 * n)
             + (tdiv(t.l2 * w[j], MILLION) if j else 0)
             for j in range(len(w))]  # fmt: skip
        w = [wj - tdiv(t.learning_rate * gj, MILLION) for wj, gj in zip(w, g, strict=True)]

    coefficients = dict(zip(feature_ids(spec), w[1:], strict=True))
    d = _with_points(spec, {f: tdiv(c * t.scale, MILLION) for f, c in coefficients.items()})
    won = sum(o.label == "won" for o in rows.values())
    d["trained"] = {
        "dataset": dataset.meta.id, "cutoff": cutoff, "window_days": window_days,
        "features_as_of": clock.format_ts(at), "rows": n, "won": won, "lost": n - won, "scale": t.scale,
        "intercept": w[0], "coefficients": coefficients,
    }  # fmt: skip
    model = Model.model_validate(d)
    if errors := _check(model, f"{spec.id} (trained)"):
        raise InputErrors(errors)
    text = HEADER + yaml.safe_dump(d, sort_keys=False, allow_unicode=True, width=120)
    return Trained(model, text, rows, excluded, x)


def refusal(model: Model, dataset_id: str, cutoff: int | None) -> str | None:
    """Why a trained model may not be used here, or ``None`` (PRD 6.6, L-7). Points models never are."""
    t = model.trained
    if t is None:
        return None
    if t.dataset != dataset_id:
        return f"{model.id} was trained on {t.dataset} and is shown only on it, not on {dataset_id}"
    if cutoff is not None and cutoff < clock.parse(t.cutoff):
        return (
            f"{model.id} was trained on outcomes up to {t.cutoff}; a backtest before then would grade it "
            "on outcomes it was trained on (L-7)"
        )
    return None


def text(tr: Trained, label: str, notice: str) -> list[str]:
    t = tr.model.trained
    assert t is not None
    ids = list(t.coefficients)
    points = {b.id: b.points for a in tr.model.fit.attributes for b in a.bands}
    points |= {r.id: r.points for r in tr.model.engagement.rules}
    w = max([12, *(len(i) for i in ids)])
    lines = [line for line in (label, notice) if line]
    lines += [
        f"Trained {tr.model.id} on {t.dataset}: features as of {t.features_as_of}, "
        f"outcomes from deals closing after it up to {t.cutoff}",
        f"Rows {t.rows}: won {t.won}, lost {t.lost}; excluded {len(tr.excluded)}",
        f"{'feature':<{w}}  coefficient  points",
        *(f"{i:<{w}}  {t.coefficients[i]:>11}  {points[i]:>6}" for i in ids),
        f"{'intercept':<{w}}  {t.intercept:>11}  not scored",
        "Coefficients are in millionths. Points are coefficient x scale / 1000000, truncated "
        f"(scale {t.scale}).",
    ]
    return lines
