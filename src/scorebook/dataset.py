"""Load a data set folder (PRD 4): four CSV files and ``dataset.yaml``, strict, every error collected.

Errors come out in file order (``dataset.yaml``, contacts, companies, deals, events) and then by line.
"""

from __future__ import annotations

import csv
import io
import re
from dataclasses import dataclass
from pathlib import Path

from pydantic import BaseModel, ConfigDict

from scorebook import clock
from scorebook.errors import InputError, InputErrors
from scorebook.yamlio import control_character, load_yaml_model

EVENT_TYPES = (
    "email_open", "email_click", "form_submission", "page_view", "pricing_page_view",
    "webinar_attended", "meeting_booked", "unsubscribe",
)  # fmt: skip
CLOSED_STAGES = ("closedwon", "closedlost")
_DIGITS = re.compile(r"[0-9]+")

# Columns that hold an id or a name: a control character in one is refused, so it cannot rewrite the terminal
# (D-072). Other columns are not checked (D-072 says why).
ID_AND_NAME_COLUMNS = frozenset(
    {
        "hs_object_id", "event_id", "contact_id", "associatedcompanyid", "associated_contact_ids",
        "associated_company_id", "firstname", "lastname", "name", "dealname",
    }
)  # fmt: skip
MAX_DIGITS = 18  # an input-safety bound on numberofemployees (D-071), not a model value

COLUMNS = {
    "contacts.csv": (
        "hs_object_id", "email", "firstname", "lastname", "jobtitle", "associatedcompanyid", "createdate",
        "lifecyclestage",
    ),
    "companies.csv": (
        "hs_object_id", "name", "domain", "industry", "numberofemployees", "country", "createdate",
    ),
    "deals.csv": (
        "hs_object_id", "dealname", "dealstage", "createdate", "closedate", "associated_contact_ids",
        "associated_company_id",
    ),
    "events.csv": ("event_id", "contact_id", "event_type", "occurred_at"),
}  # fmt: skip


class DatasetMeta(BaseModel):
    model_config = ConfigDict(strict=True, extra="forbid", frozen=True)
    id: str
    synthetic: bool
    description: str


@dataclass(frozen=True)
class Contact:
    id: str
    email: str
    firstname: str
    lastname: str
    jobtitle: str
    company_id: str
    created: int
    lifecyclestage: str


@dataclass(frozen=True)
class Company:
    id: str
    name: str
    industry: str
    numberofemployees: str
    country: str
    created: int


@dataclass(frozen=True)
class Deal:
    id: str
    dealname: str
    dealstage: str
    created: int
    closed: int | None
    contact_ids: tuple[str, ...]
    company_id: str


@dataclass(frozen=True)
class Event:
    id: str
    contact_id: str
    event_type: str
    occurred: int


@dataclass(frozen=True)
class Dataset:
    meta: DatasetMeta
    contacts: dict[str, Contact]
    companies: dict[str, Company]
    deals: dict[str, Deal]
    events: tuple[Event, ...]


Row = tuple[int, dict[str, str]]  # (line the record starts on, trimmed cells by column)


class _Reader:
    def __init__(self, folder: Path) -> None:
        self.folder = folder
        self.errors: list[InputError] = []

    def err(
        self, file: str, code: str, message: str, line: int | None = None, column: str | None = None
    ) -> None:
        self.errors.append(InputError(file=file, code=code, message=message, line=line, column=column))

    def read(self, name: str) -> list[Row] | None:
        """Rows with the right number of fields, or ``None`` when the file cannot be read at all."""
        path = self.folder / name
        if not path.is_file():
            self.err(name, "missing_file", f"{name} not found in {self.folder}")
            return None
        raw = path.read_bytes()
        try:
            text = raw.decode("utf-8-sig")  # drops a byte-order mark (P1-Q2)
        except UnicodeDecodeError as exc:
            line = raw[: exc.start].count(b"\n") + 1
            self.err(name, "encoding", f"not UTF-8: byte {raw[exc.start]:#04x} cannot be read", line)
            return None
        reader = csv.reader(io.StringIO(text, newline=""))
        try:
            header = next(reader, [])
            missing = [c for c in COLUMNS[name] if c not in header]
            for column in missing:
                self.err(name, "missing_column", f"required column {column} is missing", 1, column)
            twice = [c for c in COLUMNS[name] if header.count(c) > 1]
            for column in twice:
                self.err(name, "duplicate_column", f"column {column} appears more than once", 1, column)
            if missing or twice:
                return None
            index = {c: header.index(c) for c in COLUMNS[name]}
            rows: list[Row] = []
            end = reader.line_num
            for record in reader:
                start, end = end + 1, reader.line_num
                if not record:
                    continue  # an empty line is not a record (D-038)
                if end != start:
                    self.err(name, "multiline_field", "a field holds a line break", start)
                elif len(record) != len(header):
                    self.err(name, "fields", f"{len(record)} fields, the header has {len(header)}", start)
                else:
                    row = {c: record[i].strip() for c, i in index.items()}
                    for column in sorted(ID_AND_NAME_COLUMNS & row.keys(), key=COLUMNS[name].index):
                        if ch := control_character(row[column]):
                            message = f"a control character ({ch}) is not allowed in an id or a name"
                            self.err(name, "control_character", message, start, column)
                    rows.append((start, row))
        except csv.Error as exc:
            self.err(name, "fields", f"the file cannot be read as CSV: {exc}", reader.line_num)
            return None
        return rows

    def ids(self, name: str, rows: list[Row], key: str) -> set[str]:
        seen: set[str] = set()
        for line, row in rows:
            value = row[key]
            if not value:
                self.err(name, "blank", f"{key} is blank", line, key)
            elif value in seen:
                self.err(name, "duplicate_id", f"{value} appears more than once", line, key)
            seen.add(value)
        return seen

    def timestamp(
        self, name: str, line: int, row: dict[str, str], key: str, required: bool = True
    ) -> int | None:
        value = row[key]
        if not value:
            if required:
                self.err(name, "blank", f"{key} is blank", line, key)
            return None
        try:
            return clock.parse(value)
        except ValueError as exc:
            self.err(name, "timestamp", str(exc), line, key)
            return None


def load_dataset(folder: Path) -> Dataset:
    """Load and validate a data set folder. Raises ``InputErrors`` listing every problem."""
    if not folder.is_dir():
        raise InputErrors([InputError(str(folder), "missing_file", "data folder not found")])
    r = _Reader(folder)
    meta = load_yaml_model(folder / "dataset.yaml", DatasetMeta, r.errors)

    raw = {name: r.read(name) for name in COLUMNS}
    present = {
        name: {row["hs_object_id" if name != "events.csv" else "event_id"] for _, row in rows}
        for name, rows in raw.items()
        if rows is not None
    }
    company_ids = present.get("companies.csv")
    contact_ids = present.get("contacts.csv")

    def ref(name: str, line: int, row: dict[str, str], key: str, known: set[str] | None, what: str) -> None:
        value = row[key]
        if value and known is not None and value not in known:
            r.err(name, "unknown_id", f"{value} is not a {what} id", line, key)

    contacts: dict[str, Contact] = {}
    if (rows := raw["contacts.csv"]) is not None:
        name = "contacts.csv"
        r.ids(name, rows, "hs_object_id")
        for line, row in rows:
            if row["email"] and row["email"].count("@") != 1:
                r.err(name, "email", f"{row['email']!r} does not hold exactly one @", line, "email")
            ref(name, line, row, "associatedcompanyid", company_ids, "company")
            created = r.timestamp(name, line, row, "createdate")
            if row["hs_object_id"] and created is not None:
                contacts.setdefault(
                    row["hs_object_id"],
                    Contact(
                        row["hs_object_id"], row["email"], row["firstname"], row["lastname"], row["jobtitle"],
                        row["associatedcompanyid"], created, row["lifecyclestage"],
                    ),
                )  # fmt: skip

    companies: dict[str, Company] = {}
    if (rows := raw["companies.csv"]) is not None:
        name = "companies.csv"
        r.ids(name, rows, "hs_object_id")
        for line, row in rows:
            size = row["numberofemployees"]
            if size and not _DIGITS.fullmatch(size):
                shown = repr(size) if len(size) <= 40 else repr(size[:37] + "...")
                r.err(name, "integer", f"{shown} is not a whole number of digits", line, "numberofemployees")
            elif len(size) > MAX_DIGITS:
                message = f"{len(size)} digits; at most {MAX_DIGITS} are read"
                r.err(name, "integer", message, line, "numberofemployees")
            created = r.timestamp(name, line, row, "createdate")
            if row["hs_object_id"] and created is not None:
                companies.setdefault(
                    row["hs_object_id"],
                    Company(row["hs_object_id"], row["name"], row["industry"], size, row["country"], created),
                )

    deals: dict[str, Deal] = {}
    if (rows := raw["deals.csv"]) is not None:
        name = "deals.csv"
        r.ids(name, rows, "hs_object_id")
        for line, row in rows:
            stage = row["dealstage"].lower()
            if not stage:
                r.err(name, "blank", "dealstage is blank", line, "dealstage")
            created = r.timestamp(name, line, row, "createdate")
            closed = r.timestamp(name, line, row, "closedate", required=False)
            if stage in CLOSED_STAGES and not row["closedate"]:
                r.err(name, "closedate_required", f"a {stage} deal needs a closedate", line, "closedate")
            pieces = [p.strip() for p in row["associated_contact_ids"].split(";")]
            listed: list[str] = []
            for piece in filter(None, pieces):
                if piece in listed:
                    r.err(
                        name, "duplicate_in_list", f"{piece} is listed twice", line, "associated_contact_ids"
                    )
                elif contact_ids is not None and piece not in contact_ids:
                    r.err(name, "unknown_id", f"{piece} is not a contact id", line, "associated_contact_ids")
                listed.append(piece)
            ref(name, line, row, "associated_company_id", company_ids, "company")
            if row["hs_object_id"] and created is not None:
                deals.setdefault(
                    row["hs_object_id"],
                    Deal(
                        row["hs_object_id"], row["dealname"], stage, created, closed, tuple(listed),
                        row["associated_company_id"],
                    ),
                )  # fmt: skip

    events: dict[str, Event] = {}
    if (rows := raw["events.csv"]) is not None:
        name = "events.csv"
        r.ids(name, rows, "event_id")
        for line, row in rows:
            if not row["contact_id"]:
                r.err(name, "blank", "contact_id is blank", line, "contact_id")
            ref(name, line, row, "contact_id", contact_ids, "contact")
            if row["event_type"] not in EVENT_TYPES:
                r.err(name, "event_type", f"{row['event_type']!r} is not an event type", line, "event_type")
            occurred = r.timestamp(name, line, row, "occurred_at")
            if row["event_id"] and occurred is not None:
                events.setdefault(
                    row["event_id"], Event(row["event_id"], row["contact_id"], row["event_type"], occurred)
                )

    if r.errors or meta is None:
        order = ["dataset.yaml", *COLUMNS]
        raise InputErrors(sorted(r.errors, key=lambda e: (order.index(e.file), e.line or 0)))
    return Dataset(
        meta=meta,
        contacts=dict(sorted(contacts.items())),
        companies=dict(sorted(companies.items())),
        deals=dict(sorted(deals.items())),
        events=tuple(sorted(events.values(), key=lambda e: (e.occurred, e.id))),
    )
