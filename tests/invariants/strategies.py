"""Hypothesis strategies for contacts, companies, events and models (PHASE-1-PLAN section 3).

Vocabularies are small on purpose so that bands match often, caps and floors bind, events expire and decay
leaves remainders. Each property test has a reach check (``hypothesis.find``) that proves it.
"""

from __future__ import annotations

import csv
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from hypothesis import strategies as st

from scorebook import clock
from scorebook.dataset import EVENT_TYPES, Company, Contact, Event
from scorebook.model import ALLOWLIST, Model, _check
from scorebook.result import Result
from scorebook.scoring import score_all

S = "2026-09-01T00:00:00Z"
AS_OF = clock.parse(S)
DAY = 86400

TITLES = [
    "VP of Sales",
    "Marketing Manager",
    "Owner",
    "Head of Growth",
    "",
    "Chief Lead Officer",
    "Coordinator",
]
WORDS = ["vp", "manager", "head of", "lead", "chief", "owner"]
INDUSTRIES = ["RETAIL", "COMPUTER_SOFTWARE", "", "FINANCE"]
COUNTRIES = ["Canada", "United States", "", "France"]
EMAILS = ["a@freemail.example.com", "b@acme.example.com", ""]
SIZES = ["", "0", "35", "120", "450", "3200"]
_VALUES = {
    "contact.jobtitle": [w for w in WORDS] + [t for t in TITLES if t],
    "contact.email": ["freemail.example.com", "acme.example.com"],
    "company.industry": [i for i in INDUSTRIES if i],
    "company.country": [c for c in COUNTRIES if c],
}


def ts(seconds: int) -> str:
    return datetime.fromtimestamp(seconds, UTC).strftime("%Y-%m-%dT%H:%M:%SZ")


nonzero = st.integers(-30, 30).filter(bool)


@st.composite
def bands(draw: st.DrawFn, field: str, prefix: str) -> list[dict[str, Any]]:
    out = []
    for j in range(draw(st.integers(1, 3))):
        op = draw(st.sampled_from(ALLOWLIST[field]))
        band: dict[str, Any] = {
            "id": f"{prefix}-b{j}",
            "label": f"band {j}",
            "op": op,
            "points": draw(nonzero),
        }
        if op == "int_between":
            low = draw(st.none() | st.integers(0, 3500))
            band["min"] = low
            band["max"] = draw(st.none() | st.integers(low or 0, 4000))
        else:
            band["values"] = draw(
                st.lists(st.sampled_from(_VALUES[field]), min_size=1, max_size=3, unique=True)
            )
        out.append(band)
    return out


@st.composite
def models(draw: st.DrawFn) -> Model:
    fields = draw(st.lists(st.sampled_from(sorted(ALLOWLIST)), unique=True, max_size=5))
    attributes = [
        {"id": f"a{i}", "label": f"attribute {i}", "field": f, "bands": draw(bands(f, f"a{i}"))}
        for i, f in enumerate(fields)
    ]
    ages = sorted(draw(st.sets(st.integers(0, 120), max_size=3)))
    percents = sorted(
        draw(st.lists(st.integers(1, 100), min_size=len(ages), max_size=len(ages))), reverse=True
    )
    rules = []
    for k, event_type in enumerate(draw(st.lists(st.sampled_from(EVENT_TYPES), unique=True, max_size=8))):
        points = draw(st.integers(-20, 30).filter(bool))
        extra = draw(st.integers(0, 20))
        rules.append(
            {
                "id": f"r{k}",
                "label": f"rule {k}",
                "event_type": event_type,
                "points": points,
                "cap": points + extra if points > 0 else points - extra,
                "decays": bool(ages) and draw(st.booleans()),
            }
        )
    minimums = sorted(draw(st.sets(st.integers(1, 150), max_size=3)) | {0}, reverse=True)
    data = {
        "id": "gen",
        "name": "generated",
        "illustrative": True,
        "hot_threshold": draw(st.integers(0, 100)),
        "grades": [{"id": f"G{i}", "min_score": m} for i, m in enumerate(minimums)],
        "fit": {"cap": draw(st.integers(0, 80)), "attributes": attributes},
        "engagement": {
            "cap": draw(st.integers(0, 80)),
            "decay": [{"max_age_days": a, "percent": p} for a, p in zip(ages, percents, strict=True)],
            "rules": rules,
        },
    }
    model = Model.model_validate(data)
    assert _check(model, "generated") == [], _check(model, "generated")
    return model


@dataclass(frozen=True)
class Scenario:
    model: Model
    contacts: tuple[Contact, ...]
    companies: dict[str, Company]
    events: tuple[Event, ...]

    def score(self, extra_events: tuple[Event, ...] = ()) -> list[Result]:
        return score_all(self.contacts, self.companies, self.events + extra_events, self.model, AS_OF)


def known_time() -> st.SearchStrategy[int]:
    """At or before AS_OF, out to 200 days, with second-level edges."""
    return st.integers(0, 200 * DAY).map(lambda back: AS_OF - back)


@st.composite
def scenarios(draw: st.DrawFn) -> Scenario:
    companies = {
        f"C{i}": Company(
            f"C{i}",
            f"Company {i}",
            draw(st.sampled_from(INDUSTRIES)),
            draw(st.sampled_from(SIZES)),
            draw(st.sampled_from(COUNTRIES)),
            AS_OF + draw(st.integers(-400 * DAY, 30 * DAY)),
        )
        for i in range(draw(st.integers(0, 3)))
    }
    contacts = tuple(
        Contact(
            f"K{i}",
            draw(st.sampled_from(EMAILS)),
            "First",
            "Last",
            draw(st.sampled_from(TITLES)),
            draw(st.sampled_from(["", *companies])),
            draw(known_time()),
            "",
        )
        for i in range(draw(st.integers(1, 5)))
    )
    events = tuple(
        Event(
            f"E{n:03d}",
            draw(st.sampled_from([c.id for c in contacts])),
            draw(st.sampled_from(EVENT_TYPES)),
            t,
        )
        for n, t in enumerate(draw(st.lists(known_time(), max_size=20)))
    )
    return Scenario(draw(models()), contacts, companies, events)


def write_csv(path: Path, rows: list[list[str]]) -> None:
    with path.open("w", encoding="utf-8", newline="") as handle:
        csv.writer(handle, lineterminator="\n").writerows(rows)


def read_csv(path: Path) -> list[list[str]]:
    with path.open(encoding="utf-8", newline="") as handle:
        return list(csv.reader(handle))
