"""The source references of PRD 10.2 (D-057): resolve one against the data set, the models and the run.

| Reference | Resolves to |
|---|---|
| ``<file>.csv#<id>`` and ``<file>.csv#<id>.<column>`` | a row, or one cell |
| ``<model id>#<entry>`` | a band, rule, attribute, grade or block of that model |
| ``run#<key>`` | a value given to the run, or read from its inputs |
| ``rule#<id>`` | a fixed sentence of the report (leakage rules, limits) |
| ``result#<contact>.<field>`` | a computed value of one contact under the first model |
| ``result#<envelope>.<path>``, ``count:<envelope>.<path>`` | a value in the backtest or compare JSON |
| ``count:rows.<file>`` | the number of rows read from one file |
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any

from scorebook.dataset import COLUMNS, Dataset
from scorebook.model import Model

ENVELOPES = ("backtest", "compare")


@dataclass(frozen=True)
class Context:
    dataset: Dataset
    models: Mapping[str, Model]
    run: Mapping[str, object]
    rules: Mapping[str, str]
    results: Mapping[str, Mapping[str, object]]  # contact id -> result JSON plus "rank"
    envelopes: Mapping[str, Mapping[str, Any]]


def model_entries(model: Model) -> set[str]:
    out = {"id", "name", "hot_threshold", "grades", "fit", "engagement", "decay"}
    if model.trained is not None:
        out.add("trained")
    out |= {f"grade.{g.id}" for g in model.grades}
    for a in model.fit.attributes:
        out |= {a.id, *(b.id for b in a.bands)}
    return out | {r.id for r in model.engagement.rules}


def _walk(value: Any, path: str) -> object:
    for part in path.split("."):
        if isinstance(value, dict):
            value = value[part]
        elif isinstance(value, list) and part.isdigit():
            value = value[int(part)]
        else:
            raise LookupError(path)
    return value


def _rows(dataset: Dataset, file: str) -> Mapping[str, object]:
    """One file's records by id."""
    files: dict[str, Mapping[str, object]] = {
        "contacts.csv": dataset.contacts,
        "companies.csv": dataset.companies,
        "deals.csv": dataset.deals,
        "events.csv": {e.id: e for e in dataset.events},
    }
    return files[file]


def _cell(ctx: Context, file: str, rest: str) -> object:
    record_id, _, column = rest.partition(".")
    record = _rows(ctx.dataset, file)[record_id]
    if column and column not in COLUMNS[file]:
        raise LookupError(f"{file} has no column {column}")
    return record


def resolve(ref: str, ctx: Context) -> object:
    """The thing ``ref`` points at. Raises ``LookupError`` when it does not exist."""
    if ref.startswith("count:"):
        head, _, rest = ref.removeprefix("count:").partition(".")
        if head == "rows" and rest in COLUMNS:
            return len(_rows(ctx.dataset, rest))
        found = _walk(ctx.envelopes[head], rest)
        return len(found) if isinstance(found, list) else found
    where, hash_, rest = ref.partition("#")
    if not hash_ or not rest:
        raise LookupError(ref)
    if where in COLUMNS:
        return _cell(ctx, where, rest)
    if where == "run":
        return ctx.run[rest]
    if where == "rule":
        return ctx.rules[rest]
    if where == "result":
        head, _, path = rest.partition(".")
        return _walk(ctx.envelopes[head] if head in ENVELOPES else ctx.results[head], path)
    if rest not in model_entries(ctx.models[where]):
        raise LookupError(ref)
    return rest
