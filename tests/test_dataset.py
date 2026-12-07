"""Data set loading (PRD 4). AC-I1: every rule of section 4 has a file that breaks it, and the run names file,
line and column. AC-I2: every error in one run, file order then line order. AC-I3: row order is irrelevant."""

from __future__ import annotations

from pathlib import Path

import pytest

from scorebook.dataset import load_dataset
from scorebook.errors import InputErrors

from .conftest import DATA


def _edit(folder: Path, name: str, old: str, new: str) -> None:
    path = folder / name
    text = path.read_text(encoding="utf-8")
    assert old in text, f"{old!r} not in {name}"
    path.write_text(text.replace(old, new, 1), encoding="utf-8")


def _errors(folder: Path) -> list[tuple[str, int | None, str | None, str]]:
    with pytest.raises(InputErrors) as caught:
        load_dataset(folder)
    return [(e.file, e.line, e.column, e.code) for e in caught.value.errors]


def test_valid_data_set_loads() -> None:
    """AC-I1: the illustrative data set loads."""
    d = load_dataset(DATA)
    assert (len(d.contacts), len(d.companies), len(d.deals), len(d.events)) == (12, 5, 11, 48)
    assert d.meta.id == "illustrative-12" and d.meta.synthetic is True
    assert d.deals["D07"].contact_ids == ("K07", "K10")
    assert d.deals["D11"].closed is None


BREAKS = [
    # contacts.csv
    ("contacts.csv", "K01,maren", ",maren", ("contacts.csv", 2, "hs_object_id", "blank")),
    ("contacts.csv", "K02,tobias", "K01,tobias", ("contacts.csv", 3, "hs_object_id", "duplicate_id")),
    ("contacts.csv", "maren.voss@quill", "maren@voss@quill", ("contacts.csv", 2, "email", "email")),
    ("contacts.csv", "maren.voss@quill", "maren.voss.quill", ("contacts.csv", 2, "email", "email")),
    (
        "contacts.csv",
        ",C01,2026-03-02",
        ",C99,2026-03-02",
        ("contacts.csv", 2, "associatedcompanyid", "unknown_id"),
    ),
    ("contacts.csv", "2026-03-02T14:00:00Z", "", ("contacts.csv", 2, "createdate", "blank")),
    ("contacts.csv", "2026-03-02T14:00:00Z", "2026-03-02", ("contacts.csv", 2, "createdate", "timestamp")),
    ("contacts.csv", ",customer\nK02", ",customer,extra\nK02", ("contacts.csv", 2, None, "fields")),
    ("contacts.csv", "Maren,Voss", '"Maren\nAnn",Voss', ("contacts.csv", 2, None, "multiline_field")),
    # companies.csv
    ("companies.csv", ",450,", ",450.0,", ("companies.csv", 2, "numberofemployees", "integer")),
    ("companies.csv", ",450,", ',"1,200",', ("companies.csv", 2, "numberofemployees", "integer")),
    ("companies.csv", ",450,", ",~500,", ("companies.csv", 2, "numberofemployees", "integer")),
    ("companies.csv", ",450,", ",-5,", ("companies.csv", 2, "numberofemployees", "integer")),
    ("companies.csv", "C02,Brindle", "C01,Brindle", ("companies.csv", 3, "hs_object_id", "duplicate_id")),
    (
        "companies.csv",
        "2025-03-10T09:00:00Z",
        "2025-03-10T09:00Z",
        ("companies.csv", 2, "createdate", "timestamp"),
    ),
    # deals.csv
    ("deals.csv", ",closedwon,2026-07-10", ",,2026-07-10", ("deals.csv", 2, "dealstage", "blank")),
    ("deals.csv", "2026-10-15T16:00:00Z", "", ("deals.csv", 2, "closedate", "closedate_required")),
    ("deals.csv", "2026-10-15T16:00:00Z", "soon", ("deals.csv", 2, "closedate", "timestamp")),
    ("deals.csv", "Z,,K09,C01", "Z,someday,K09,C01", ("deals.csv", 12, "closedate", "timestamp")),
    ("deals.csv", ",K07;K10,", ",K07;K07,", ("deals.csv", 8, "associated_contact_ids", "duplicate_in_list")),
    ("deals.csv", ",K07;K10,", ",K07;K99,", ("deals.csv", 8, "associated_contact_ids", "unknown_id")),
    ("deals.csv", ",K01,C01", ",K01,C99", ("deals.csv", 2, "associated_company_id", "unknown_id")),
    ("deals.csv", "D02,Tansy", "D01,Tansy", ("deals.csv", 3, "hs_object_id", "duplicate_id")),
    # events.csv
    ("events.csv", "E001,K01", ",K01", ("events.csv", 2, "event_id", "blank")),
    ("events.csv", "E002,K01", "E001,K01", ("events.csv", 3, "event_id", "duplicate_id")),
    ("events.csv", "E001,K01", "E001,K99", ("events.csv", 2, "contact_id", "unknown_id")),
    ("events.csv", "E001,K01", "E001,", ("events.csv", 2, "contact_id", "blank")),
    (
        "events.csv",
        "E001,K01,meeting_booked",
        "E001,K01,demo_request",
        ("events.csv", 2, "event_type", "event_type"),
    ),
    ("events.csv", "2026-08-29T15:00:00Z", "2026-08-29 15:00", ("events.csv", 2, "occurred_at", "timestamp")),
]


@pytest.mark.parametrize(("name", "old", "new", "expected"), BREAKS)
def test_each_rule_has_a_breaking_file(
    data_copy: Path, name: str, old: str, new: str, expected: tuple[str, int, str | None, str]
) -> None:
    """AC-I1: one broken file per rule of PRD section 4."""
    _edit(data_copy, name, old, new)
    errors = _errors(data_copy)
    assert expected in errors
    # A broken id row leaves references to that id unknown, which is reported too.
    assert all(e == expected or e[3] == "unknown_id" for e in errors), errors


def test_missing_file_and_missing_column(data_copy: Path) -> None:
    """AC-I1: a missing file and a missing column."""
    (data_copy / "deals.csv").unlink()
    _edit(data_copy, "events.csv", "event_id,contact_id", "id,contact_id")
    assert _errors(data_copy) == [
        ("deals.csv", None, None, "missing_file"),
        ("events.csv", 1, "event_id", "missing_column"),
    ]


@pytest.mark.parametrize(
    ("text", "code", "where"),
    [
        ("id: x\ndescription: y\n", "missing_key", "synthetic"),
        ("id: x\nsynthetic: 'true'\ndescription: y\n", "type", "synthetic"),
        ("id: x\nsynthetic: true\ndescription: y\nowner: z\n", "unknown_key", "owner"),
        ("id: [x\n", "yaml", None),
    ],
)
def test_dataset_yaml(data_copy: Path, text: str, code: str, where: str | None) -> None:
    (data_copy / "dataset.yaml").write_text(text, encoding="utf-8")
    with pytest.raises(InputErrors) as caught:
        load_dataset(data_copy)
    [error] = caught.value.errors
    assert (error.file, error.code, error.where) == ("dataset.yaml", code, where)


def test_all_errors_in_file_then_line_order(data_copy: Path) -> None:
    """AC-I2: errors from several files in one run, file order then line order."""
    _edit(data_copy, "events.csv", "2026-08-29T15:00:00Z", "bad")  # E001, line 2
    _edit(data_copy, "events.csv", "E048,K12,email_open", "E048,K12,fax")  # line 49
    _edit(data_copy, "companies.csv", ",450,", ",1.0,")
    _edit(data_copy, "contacts.csv", "K12,jasper", "K11,jasper")  # K12's events and deal now dangle
    _edit(data_copy, "contacts.csv", "K01,maren.voss@quill", "K01,x@y@quill")
    assert _errors(data_copy) == [
        ("contacts.csv", 2, "email", "email"),
        ("contacts.csv", 13, "hs_object_id", "duplicate_id"),
        ("companies.csv", 2, "numberofemployees", "integer"),
        ("deals.csv", 11, "associated_contact_ids", "unknown_id"),
        ("events.csv", 2, "occurred_at", "timestamp"),
        ("events.csv", 47, "contact_id", "unknown_id"),
        ("events.csv", 48, "contact_id", "unknown_id"),
        ("events.csv", 49, "contact_id", "unknown_id"),
        ("events.csv", 49, "event_type", "event_type"),
    ]


def test_shuffled_rows_load_the_same(data_copy: Path) -> None:
    """AC-I3: reversing the rows of every file gives the same loaded data set."""
    for name in ("contacts.csv", "companies.csv", "deals.csv", "events.csv"):
        header, *rows = (data_copy / name).read_text(encoding="utf-8").splitlines()
        (data_copy / name).write_text("\n".join([header, *reversed(rows)]) + "\n", encoding="utf-8")
    assert load_dataset(data_copy) == load_dataset(DATA)


def test_byte_order_mark_and_crlf_accepted(data_copy: Path) -> None:
    """P1-Q2: a byte-order mark is dropped. Windows line endings read the same."""
    path = data_copy / "contacts.csv"
    path.write_bytes(b"\xef\xbb\xbf" + path.read_bytes().replace(b"\n", b"\r\n"))
    assert load_dataset(data_copy) == load_dataset(DATA)


def test_lenient_where_the_prd_allows(data_copy: Path) -> None:
    """An empty piece in a contact list is ignored, and dealstage is compared lower-cased."""
    _edit(
        data_copy,
        "deals.csv",
        ",closedwon,2026-07-10T09:00:00Z,2026-10-15T16:00:00Z,K01,",
        ",ClosedWon,2026-07-10T09:00:00Z,2026-10-15T16:00:00Z, K01 ;;,",
    )
    d = load_dataset(data_copy)
    assert d.deals["D01"].contact_ids == ("K01",) and d.deals["D01"].dealstage == "closedwon"


def test_a_file_that_is_not_utf8_is_an_input_error(data_copy: Path) -> None:
    """Exit 2 with a listed error, never a traceback (review finding, D-037)."""
    with (data_copy / "events.csv").open("ab") as handle:
        handle.write(b"E999,K01,email_open,2026-08-01T00:00:00Z\xff\n")
    (data_copy / "dataset.yaml").write_bytes(b"id: x\xff\nsynthetic: true\ndescription: y\n")
    assert _errors(data_copy) == [
        ("dataset.yaml", None, None, "encoding"),
        ("events.csv", 50, None, "encoding"),
    ]


def test_a_field_over_the_csv_size_limit_is_an_input_error(data_copy: Path) -> None:
    _edit(data_copy, "contacts.csv", "VP of Marketing", "x" * 200_000)
    assert _errors(data_copy)[0][::3] == ("contacts.csv", "fields")


def test_empty_lines_are_not_records(data_copy: Path) -> None:
    """D-038: an empty line, at the end or between records, is skipped; line numbers stay physical."""
    path = data_copy / "events.csv"
    path.write_text(
        path.read_text(encoding="utf-8").replace("\nE002,", "\n\nE002,", 1) + "\n\n", encoding="utf-8"
    )
    assert load_dataset(data_copy) == load_dataset(DATA)
    _edit(data_copy, "events.csv", "E002,K01,form_submission", "E002,K01,fax")
    assert _errors(data_copy) == [("events.csv", 4, "event_type", "event_type")]
