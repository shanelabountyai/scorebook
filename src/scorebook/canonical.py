"""Canonical JSON bytes (PRD 3.4): UTF-8, keys sorted, no insignificant whitespace, one trailing newline."""

from __future__ import annotations

import json


def _refuse_floats(value: object) -> None:
    if isinstance(value, float):
        raise TypeError(f"refusing to serialise a float: {value!r}")
    if isinstance(value, dict):
        for item in value.values():
            _refuse_floats(item)
    elif isinstance(value, list | tuple):
        for item in value:
            _refuse_floats(item)


def dumps(value: object) -> bytes:
    _refuse_floats(value)
    text = json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False)
    return (text + "\n").encode("utf-8")
