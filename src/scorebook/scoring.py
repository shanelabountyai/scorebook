"""Scoring one contact (PRD 7). Pure: contacts, companies, events, a model and ``as_of`` in; results out.

The scoring function is never given the deals (leakage rule L-3), and nothing dated after ``as_of`` reaches
a number, a reason or a gap (L-1, L-2).
"""

from __future__ import annotations

from collections import defaultdict
from collections.abc import Iterable, Mapping
from pathlib import Path

from scorebook import clock
from scorebook.dataset import Company, Contact, Dataset, Event, load_dataset
from scorebook.errors import InputError, InputErrors
from scorebook.matching import domain, matches
from scorebook.model import Attribute, Model, Rule, load_model
from scorebook.result import Gap, Reason, Result

ADJUSTMENT_LABELS = {
    "fit-cap": "Fit cannot go above its cap",
    "fit-floor": "Fit cannot go below 0",
    "engagement-cap": "Engagement cannot go above its cap",
    "engagement-floor": "Engagement cannot go below 0",
}


def _truncate(hundredths: int) -> int:
    """Hundredths of a point to points, toward zero (PRD 7.3, Q3)."""
    return hundredths // 100 if hundredths >= 0 else -((-hundredths) // 100)


def _field_value(field: str, contact: Contact, company: Company | None) -> tuple[str, str, str] | None:
    """(value, source cell, shown value), or ``None`` when a company field is read and there is no company."""
    entity, column = field.split(".", 1)
    if entity == "company":
        if company is None:
            return None
        value = str(getattr(company, column))
        return value, f"companies.csv#{company.id}.{column}", value
    value = str(getattr(contact, column))
    shown = domain(value) if column == "email" else value
    return value, f"contacts.csv#{contact.id}.{column}", shown


def _fit_attribute(
    a: Attribute, model_id: str, contact: Contact, company: Company | None
) -> tuple[Reason | None, Gap | None]:
    read = _field_value(a.field, contact, company)
    penalties_only = all(b.points < 0 for b in a.bands)
    if read is None:
        return None, None if penalties_only else Gap("no_company", a.id, a.field)
    value, source, shown = read
    if not value:
        return None, None if penalties_only else Gap("blank", a.id, a.field)
    for band in a.bands:
        if matches(band, value):
            detail = {"attribute": a.id, "field": a.field, "value": shown}
            return Reason(
                band.id, "fit", band.label, band.points, detail, (source, f"{model_id}#{band.id}")
            ), None
    return None, None if penalties_only else Gap("no_band_matched", a.id, a.field)


def _percent(rule: Rule, model: Model, age: int) -> int:
    if not rule.decays:
        return 100
    return next((b.percent for b in model.engagement.decay if b.max_age_days >= age), 0)


def _engagement_rule(rule: Rule, model: Model, events: list[Event], as_of: int) -> Reason:
    rows = []
    hundredths = 0
    for e in events:  # already in occurred_at, event_id order
        age = clock.age_days(as_of, e.occurred)
        percent = _percent(rule, model, age)
        hundredths += rule.points * percent
        rows.append({"id": e.id, "age_days": age, "percent": percent})
    uncapped = _truncate(hundredths)
    points = min(uncapped, rule.cap) if rule.points > 0 else max(uncapped, rule.cap)
    detail = {
        "event_type": rule.event_type,
        "point_value": rule.points,
        "cap": rule.cap,
        "hundredths": hundredths,
        "uncapped": uncapped,
        "expired": sum(1 for r in rows if r["percent"] == 0),
        "events": rows,
    }
    sources = (*(f"events.csv#{e.id}" for e in events), f"{model.id}#{rule.id}")
    return Reason(rule.id, "engagement", rule.label, points, detail, sources)


def _hold(raw: int, cap: int, block: str, model_id: str) -> tuple[int, Reason | None]:
    """Hold a subtotal between 0 and its cap; the difference becomes an adjustment reason (PRD 7.1, 7.4)."""
    held = min(max(raw, 0), cap)
    if held == raw:
        return held, None
    rid = f"{block}-cap" if held < raw else f"{block}-floor"
    detail = {"raw": raw, "held_at": held}
    return held, Reason(
        rid, "adjustment", ADJUSTMENT_LABELS[rid], held - raw, detail, (f"{model_id}#{block}",)
    )


def score_contact(
    contact: Contact, company: Company | None, events: list[Event], model: Model, as_of: int
) -> Result:
    """``company`` is ``None`` when absent at ``as_of``; ``events`` holds only those known at ``as_of``."""
    reasons: list[Reason] = []
    gaps: list[Gap] = []
    for a in model.fit.attributes:
        reason, gap = _fit_attribute(a, model.id, contact, company)
        reasons += [reason] if reason else []
        gaps += [gap] if gap else []
    fit, adjust = _hold(sum(r.points for r in reasons), model.fit.cap, "fit", model.id)
    reasons += [adjust] if adjust else []

    by_type: dict[str, list[Event]] = defaultdict(list)
    for e in events:
        by_type[e.event_type].append(e)
    engagement_reasons = [
        _engagement_rule(rule, model, by_type[rule.event_type], as_of)
        for rule in model.engagement.rules
        if by_type[rule.event_type]
    ]
    ruled = {rule.event_type for rule in model.engagement.rules}
    for event_type in sorted(set(by_type) - ruled):
        if by_type[event_type]:
            gaps.append(Gap("no_rule_for_event_type", event_type=event_type, events=len(by_type[event_type])))
    engagement, adjust = _hold(
        sum(r.points for r in engagement_reasons), model.engagement.cap, "engagement", model.id
    )
    reasons += engagement_reasons + ([adjust] if adjust else [])

    score = fit + engagement
    grade = next(g.id for g in model.grades if g.min_score <= score)
    return Result(contact.id, score, grade, fit, engagement, tuple(reasons), tuple(gaps))


def score_all(
    contacts: Iterable[Contact],
    companies: Mapping[str, Company],
    events: Iterable[Event],
    model: Model,
    as_of: int,
) -> list[Result]:
    """One result per contact created by ``as_of``, by score descending then contact id (PRD 3.4)."""
    known: dict[str, list[Event]] = defaultdict(list)
    for e in sorted(events, key=lambda e: (e.occurred, e.id)):
        if e.occurred <= as_of:
            known[e.contact_id].append(e)
    results = []
    for c in contacts:
        if c.created > as_of:
            continue
        company = companies.get(c.company_id) if c.company_id else None
        if company is not None and company.created > as_of:
            company = None
        results.append(score_contact(c, company, known[c.id], model, as_of))
    return sorted(results, key=lambda r: (-r.score, r.contact_id))


def load_inputs(data: Path, model_path: Path) -> tuple[Dataset, Model]:
    """Load a data set and a model; on any problem raise every error of both, data set first (PRD 4)."""
    errors: list[InputError] = []
    dataset = model = None
    try:
        dataset = load_dataset(data)
    except InputErrors as exc:
        errors += exc.errors
    try:
        model = load_model(model_path)
    except InputErrors as exc:
        errors += exc.errors
    if dataset is None or model is None:
        raise InputErrors(errors)
    return dataset, model


def score_dataset(dataset: Dataset, model: Model, as_of: int) -> list[Result]:
    """Score a loaded data set. The deals stay behind: only contacts, companies and events go in."""
    return score_all(dataset.contacts.values(), dataset.companies, dataset.events, model, as_of)
