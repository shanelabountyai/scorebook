"""Write the seeded synthetic data set `fixtures/datasets/synthetic-300/` (PHASE-2-PLAN 5, D-026, D-051).

Outside `src/` on purpose: randomness is allowed here and never in the package. Every name is invented,
every address is under example.com, and who wins is decided by the invented rule in RULE below, which is also
printed in the data set's description. A backtest on this data measures how well a model recovers that rule,
nothing more.

    uv run python tools/generate_dataset.py [--out fixtures/datasets/synthetic-300]
"""

from __future__ import annotations

import argparse
import csv
import random
from datetime import UTC, datetime, timedelta
from pathlib import Path

SEED = 20261207
CONTACTS, COMPANIES = 300, 60
START = datetime(2026, 1, 5, tzinfo=UTC)
END = datetime(2026, 11, 30, tzinfo=UTC)  # nothing is dated after this
RULE = (
    "Invented rule: each contact gets an intent of low, medium or high, which sets how many events it has. A "
    "contact with a deal wins with chance 15% plus 25% for an executive title, 10% for a software or "
    "financial "
    "services company, 15% for medium or 30% for high intent, minus 20% for a free webmail address."
)

SYLLABLES = [
    "bra",
    "cor",
    "del",
    "fen",
    "gal",
    "hol",
    "ist",
    "jun",
    "kel",
    "lom",
    "mar",
    "nev",
    "orr",
    "pel",
    "quin",
    "ros",
    "sel",
    "tav",
    "ulm",
    "vor",
    "wex",
    "yar",
    "zel",
    "ath",
    "bel",
    "cam",
    "dun",
    "eva",
]
SUFFIXES = ["Systems", "Works", "Labs", "Partners", "Supply", "Group", "Analytics", "Freight"]
INDUSTRIES = [
    "COMPUTER_SOFTWARE",
    "FINANCIAL_SERVICES",
    "HOSPITAL_HEALTH_CARE",
    "RETAIL",
    "MACHINERY",
    "EDUCATION_MANAGEMENT",
]
COUNTRIES = ["United States", "Canada", "United Kingdom", "Germany", "Australia"]
EXEC = ["VP of Marketing", "Chief Revenue Officer", "Director of Sales", "Head of Growth", "VP Operations"]
MANAGER = ["Marketing Manager", "Sales Lead", "Operations Manager", "Demand Generation Lead"]
OTHER = ["Analyst", "Coordinator", "Marketing Specialist", "Associate", "Intern", ""]
EVENTS = {  # per intent: (event type, most events)
    "low": [("email_open", 3), ("page_view", 2), ("unsubscribe", 1)],
    "medium": [
        ("email_open", 5),
        ("email_click", 3),
        ("page_view", 4),
        ("webinar_attended", 1),
        ("form_submission", 1),
    ],
    "high": [
        ("email_open", 6),
        ("email_click", 4),
        ("pricing_page_view", 3),
        ("form_submission", 2),
        ("webinar_attended", 2),
        ("meeting_booked", 1),
    ],
}


def ts(d: datetime) -> str:
    return d.strftime("%Y-%m-%dT%H:%M:%SZ")


def name(rng: random.Random, parts: int) -> str:
    return "".join(rng.choice(SYLLABLES) for _ in range(parts)).capitalize()


def between(rng: random.Random, a: datetime, b: datetime) -> datetime:
    return a + timedelta(hours=rng.randrange(max(1, int((b - a).total_seconds() // 3600))))


def generate(out: Path) -> None:
    rng = random.Random(SEED)
    out.mkdir(parents=True, exist_ok=True)

    companies = []
    used: set[str] = set()
    for i in range(1, COMPANIES + 1):
        base = name(rng, 2)
        while base in used:
            base = name(rng, 2)
        used.add(base)
        companies.append(
            {
                "hs_object_id": f"C{i:03d}",
                "name": f"{base} {rng.choice(SUFFIXES)}",
                "domain": f"{base.lower()}.example.com",
                "industry": rng.choice(INDUSTRIES),
                "numberofemployees": str(
                    rng.choice(
                        [
                            rng.randint(10, 49),
                            rng.randint(50, 199),
                            rng.randint(200, 1999),
                            rng.randint(2000, 9000),
                        ]
                    )
                ),
                "country": rng.choice(COUNTRIES),
                "createdate": ts(between(rng, START - timedelta(days=365), START)),
            }
        )

    contacts, deals, events = [], [], []
    for i in range(1, CONTACTS + 1):
        company = rng.choice(companies)
        first, last = name(rng, 2), name(rng, 2)
        free = rng.random() < 0.15
        domain = "freemail.example.com" if free else company["domain"]
        kind = rng.choices(["exec", "manager", "other"], weights=[3, 3, 4])[0]
        title = rng.choice({"exec": EXEC, "manager": MANAGER, "other": OTHER}[kind])
        created = between(rng, START, datetime(2026, 9, 30, tzinfo=UTC))
        intent = rng.choices(["low", "medium", "high"], weights=[5, 3, 2])[0]
        cid = f"K{i:03d}"

        closed = None
        if rng.random() < 0.45:
            deal_created = between(rng, created, min(created + timedelta(days=120), END))
            close = deal_created + timedelta(days=rng.randint(20, 80))
            p = (
                0.15
                + 0.25 * (kind == "exec")
                + 0.10 * (company["industry"] in INDUSTRIES[:2])
                + {"low": 0.0, "medium": 0.15, "high": 0.30}[intent]
                - 0.20 * free
            )
            won = rng.random() < p
            if close <= END:
                stage, closed = ("closedwon" if won else "closedlost"), close
            else:
                stage = "contractsent"
            deals.append(
                {
                    "hs_object_id": f"D{len(deals) + 1:03d}",
                    "dealname": f"{company['name']} {last}",
                    "dealstage": stage,
                    "createdate": ts(deal_created),
                    "closedate": ts(closed) if closed else "",
                    "associated_contact_ids": cid,
                    "associated_company_id": company["hs_object_id"],
                }
            )

        last_event = min(closed or END, END)
        for event_type, most in EVENTS[intent]:
            for _ in range(rng.randint(0, most)):
                events.append([cid, event_type, ts(between(rng, created, last_event))])

        contacts.append(
            {
                "hs_object_id": cid,
                "email": f"{first.lower()}.{last.lower()}{i}@{domain}",
                "firstname": first,
                "lastname": last,
                "jobtitle": title,
                "associatedcompanyid": company["hs_object_id"],
                "createdate": ts(created),
                "lifecyclestage": "customer" if closed and won else "lead",
            }
        )

    def write(file: str, rows: list[dict[str, str]]) -> None:
        with (out / file).open("w", encoding="utf-8", newline="") as f:
            w = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
            w.writeheader()
            w.writerows(rows)

    write("companies.csv", companies)
    write("contacts.csv", contacts)
    write("deals.csv", deals)
    write(
        "events.csv",
        [
            {"event_id": f"E{n:04d}", "contact_id": c, "event_type": t, "occurred_at": at}
            for n, (c, t, at) in enumerate(sorted(events, key=lambda e: (e[2], e[0], e[1])), 1)
        ],
    )
    (out / "dataset.yaml").write_text(
        f"id: synthetic-300\nsynthetic: true\ndescription: >-\n  {CONTACTS} invented contacts and "
        f"{COMPANIES} "
        f"invented companies written by tools/generate_dataset.py with seed {SEED}. {RULE} Backtests on it "
        "describe that rule and nothing else.\n",
        encoding="utf-8",
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument(
        "--out", type=Path, default=Path(__file__).parent.parent / "fixtures/datasets/synthetic-300"
    )
    generate(parser.parse_args().out)
