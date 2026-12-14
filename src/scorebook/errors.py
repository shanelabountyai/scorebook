"""Input errors (PRD 4, 6.4). A run collects every error, then stops with exit code 2 (Q12)."""

from __future__ import annotations

from dataclasses import dataclass

# The closed list of codes (P1-Q4, D-028; `yaml` and `type` added by D-030, `encoding` by D-037,
# `training` by D-050; `control_character` and `duplicate_column` by D-072).
DATA_CODES = frozenset(
    {
        "missing_file", "missing_column", "fields", "blank", "duplicate_id", "unknown_id", "timestamp",
        "integer", "email", "event_type", "closedate_required", "duplicate_in_list", "multiline_field",
        "encoding", "control_character", "duplicate_column",
    }
)  # fmt: skip
MODEL_CODES = frozenset(
    {
        "integer_required", "unknown_key", "missing_key", "duplicate_id", "reserved_id", "field_not_allowed",
        "op_not_allowed", "grades", "decay", "cap", "points", "range", "duplicate_event_type", "event_type",
        "empty_list", "training",
    }
)  # fmt: skip
YAML_CODES = frozenset({"yaml", "type", "control_character"})
CODES = DATA_CODES | MODEL_CODES | YAML_CODES


@dataclass(frozen=True)
class InputError:
    """One problem in one input file. CSV problems carry ``line`` and ``column``; YAML ones ``where``."""

    file: str
    code: str
    message: str
    line: int | None = None
    column: str | None = None
    where: str | None = None

    def __post_init__(self) -> None:
        if self.code not in CODES:
            raise ValueError(f"unknown error code {self.code!r}")

    def __str__(self) -> str:
        place = self.file
        if self.line is not None:
            place += f" line {self.line}"
        if self.column is not None:
            place += f" column {self.column}"
        if self.where is not None:
            place += f" at {self.where}"
        return f"{place}: {self.code}: {self.message}"


class InputErrors(Exception):
    """Raised with every error found, in file order then line order (PRD 4)."""

    def __init__(self, errors: list[InputError]) -> None:
        super().__init__("\n".join(str(e) for e in errors))
        self.errors = errors
