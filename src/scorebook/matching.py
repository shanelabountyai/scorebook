"""Band ops (PRD 6.3). Each takes a field value that is already trimmed and not blank."""

from __future__ import annotations

import re

from scorebook.model import Band

_WORD = re.compile(r"[a-z0-9]+")


def words(text: str) -> list[str]:
    """Maximal runs of ASCII letters and digits after lower-casing (PRD 3.3)."""
    return _WORD.findall(text.lower())


def domain(email: str) -> str:
    return email.split("@", 1)[1].strip().lower() if "@" in email else ""


def has_words(value: str, entries: list[str]) -> bool:
    field = words(value)
    for entry in entries:
        run = words(entry)
        if run and any(field[i : i + len(run)] == run for i in range(len(field) - len(run) + 1)):
            return True
    return False


def matches(band: Band, value: str) -> bool:
    if band.op == "has_words":
        return has_words(value, band.values or [])
    if band.op == "in":
        return value.strip().lower() in {v.strip().lower() for v in band.values or []}
    if band.op == "domain_in":
        return domain(value) in {v.strip().lower() for v in band.values or []}
    if band.op == "int_between":
        if not value.isascii() or not value.isdigit():
            return False
        n = int(value)
        return (band.min is None or band.min <= n) and (band.max is None or n <= band.max)
    raise ValueError(f"unknown op {band.op}")  # unreachable after model validation
