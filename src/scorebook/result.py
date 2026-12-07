"""Results, reasons and gaps (PRD 7.5, 7.6), as JSON objects and as text."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from scorebook.dataset import Contact, DatasetMeta
from scorebook.model import Model


@dataclass(frozen=True)
class Reason:
    id: str
    kind: str  # fit, engagement or adjustment
    label: str
    points: int
    detail: dict[str, Any]
    sources: tuple[str, ...]

    def to_json(self) -> dict[str, object]:
        return {
            "detail": self.detail,
            "id": self.id,
            "kind": self.kind,
            "label": self.label,
            "points": self.points,
            "sources": list(self.sources),
        }


@dataclass(frozen=True)
class Gap:
    why: str  # blank, no_company, no_band_matched or no_rule_for_event_type
    attribute: str | None = None
    field: str | None = None
    event_type: str | None = None
    events: int | None = None

    def to_json(self) -> dict[str, object]:
        return {k: v for k, v in vars(self).items() if v is not None}


@dataclass(frozen=True)
class Result:
    contact_id: str
    score: int
    grade: str
    fit: int
    engagement: int
    reasons: tuple[Reason, ...]
    gaps: tuple[Gap, ...]

    def to_json(self) -> dict[str, object]:
        return {
            "contact_id": self.contact_id,
            "engagement": self.engagement,
            "fit": self.fit,
            "gaps": [g.to_json() for g in self.gaps],
            "grade": self.grade,
            "reasons": [r.to_json() for r in self.reasons],
            "score": self.score,
        }


def label_line(synthetic: bool, illustrative: bool) -> str:
    """PRD 3.5: built per flag, joined by one space."""
    return " ".join(
        p for p, on in (("Synthetic data.", synthetic), ("Illustrative model.", illustrative)) if on
    )


def envelope(meta: DatasetMeta, model: Model, as_of: str, results: list[Result]) -> dict[str, object]:
    return {
        "as_of": as_of,
        "dataset": meta.id,
        "label": label_line(meta.synthetic, model.illustrative),
        "model": model.id,
        "results": [r.to_json() for r in results],
    }


# ---- text -------------------------------------------------------------------------------------------------

_WHY = {"blank": "blank", "no_company": "no company", "no_band_matched": "no band matched"}


def _days(n: int) -> str:
    return f"{n} day old" if n == 1 else f"{n} days old"


def _detail_text(r: Reason, model: Model) -> str:
    d = r.detail
    if r.kind == "fit":
        column = str(d["field"]).split(".", 1)[1]
        value = str(d["value"])
        if column == "email":
            return f"email domain {value}"
        return f'{column} "{value}"' if any(c.isspace() for c in value) else f"{column} {value}"
    if r.kind == "adjustment":
        return f"raw {d['raw']}, held at {d['held_at']}"
    events = d["events"]
    decays = next(rule.decays for rule in model.engagement.rules if rule.id == r.id)
    parts = []
    for e in events:
        if not decays:
            parts.append(f"{e['id']} {_days(e['age_days'])}, does not decay")
        elif e["percent"] == 0:
            parts.append(f"{e['id']} {_days(e['age_days'])}, expired")
        else:
            parts.append(f"{e['id']} {_days(e['age_days'])} at {e['percent']}%")
    text = f"{len(events)} event{'s' if len(events) != 1 else ''}: " + ", ".join(parts)
    if d["uncapped"] != r.points:
        text += f" = {d['uncapped']}, capped at {d['cap']}"
    return text


def _sources_text(r: Reason) -> str:
    data = [s for s in r.sources if s.split("#", 1)[0].endswith(".csv")]
    return "[" + " ".join(data or r.sources) + "]"


def explain_text(result: Result, contact: Contact, model: Model, as_of: str, label: str) -> str:
    """The text form of one result (PRD 7.5). Column widths grow to fit; minimums match the PRD's sketch."""
    model_id = model.id
    name = f"{contact.firstname} {contact.lastname}".strip() or "(no name)"
    lines = [label] if label else []
    lines.append(
        f"{result.contact_id}  {name}  score {result.score}  grade {result.grade}  "
        f"(fit {result.fit} + engagement {result.engagement})  {model_id} as of {as_of}"
    )
    label_w = max([31, *(len(r.label) for r in result.reasons)])
    details = [_detail_text(r, model) for r in result.reasons]
    detail_w = max([43, *(len(d) for d in details)])
    for r, detail in zip(result.reasons, details, strict=True):
        lines.append(f"  {r.points:>+3d}  {r.label:<{label_w}}  {detail:<{detail_w}}  {_sources_text(r)}")
    lines.append("  ---")
    lines.append(f"  {result.score:>3d}")
    if result.gaps:
        gaps = []
        for g in result.gaps:
            if g.why == "no_rule_for_event_type":
                gaps.append(
                    f"{g.event_type} ({g.events} event{'s' if g.events != 1 else ''}, no rule in {model_id})"
                )
            else:
                gaps.append(f"{g.attribute} ({_WHY[g.why]})")
        lines.append("  Not scored: " + ", ".join(gaps))
    return "\n".join(lines) + "\n"


def score_table(results: list[Result], dataset_id: str, model_id: str, as_of: str, label: str) -> str:
    lines = [label] if label else []
    lines.append(f"{model_id} over {dataset_id} as of {as_of}: {len(results)} contacts scored")
    lines.append("rank  contact  score  grade  fit  engagement")
    for rank, r in enumerate(results, 1):
        lines.append(
            f"{rank:>4}  {r.contact_id:<7}  {r.score:>5}  {r.grade:<5}  {r.fit:>3}  {r.engagement:>10}"
        )
    return "\n".join(lines) + "\n"
