"""Read one YAML file into a strict pydantic model, mapping pydantic's errors to scorebook's codes (P1-Q1)."""

from __future__ import annotations

import unicodedata
from pathlib import Path

import yaml
from pydantic import BaseModel, ValidationError

from scorebook.errors import InputError

_CODE = {
    "int_type": "integer_required",
    "int_parsing": "integer_required",
    "int_from_float": "integer_required",
    "missing": "missing_key",
    "extra_forbidden": "unknown_key",
}
_EXPECTED = {
    "string_type": "a string is required",
    "bool_type": "true or false is required",
    "list_type": "a list is required",
    "model_type": "a mapping is required",
    "dict_type": "a mapping is required",
}


# Input-safety bounds (D-071). Not model values: they bound what a hostile or broken file can make it do.
MAX_VALUES = 100_000  # values a file may expand to, counting each YAML alias every time it is used
MAX_SHOWN = 60  # characters of an offending value echoed in a message


def shown(value: object) -> str:
    """An offending value for a message, bounded: a list or mapping by its size, else a short repr."""
    if isinstance(value, list):
        return f"a list of {len(value)} items"
    if isinstance(value, dict):
        return f"a mapping of {len(value)} keys"
    text = repr(value)
    return text if len(text) <= MAX_SHOWN else text[: MAX_SHOWN - 3] + "..."


def control_character(text: str) -> str | None:
    """The first control character in ``text`` as ``U+000A``, or ``None`` (D-072)."""
    for ch in text:
        if unicodedata.category(ch) == "Cc":
            return f"U+{ord(ch):04X}"
    return None


def _expanded(value: object, memo: dict[int, int]) -> int:
    """How many values ``value`` holds once every alias is expanded. Linear in the file: shared nodes are
    counted once and multiplied, never walked again."""
    if not isinstance(value, list | dict):
        return 1
    if id(value) in memo:
        return memo[id(value)]
    items = value if isinstance(value, list) else [*value.keys(), *value.values()]
    total = 1
    for item in items:
        total += _expanded(item, memo)
        if total > MAX_VALUES:
            break
    memo[id(value)] = total
    return total


def _names(value: object, at: tuple[int | str, ...], found: list[tuple[str, str]]) -> None:
    """Every ``id`` or ``name`` string holding a control character, with where it is."""
    if isinstance(value, dict):
        for k, v in value.items():
            if k in ("id", "name") and isinstance(v, str) and (ch := control_character(v)):
                found.append((where((*at, k)), ch))
            _names(v, (*at, str(k)), found)
    elif isinstance(value, list):
        for i, v in enumerate(value):
            _names(v, (*at, i), found)


class _StrictLoader(yaml.SafeLoader):
    """``SafeLoader`` that refuses a key given twice in one mapping, instead of keeping the last value."""

    def construct_mapping(self, node: yaml.MappingNode, deep: bool = False) -> dict[object, object]:
        seen: set[object] = set()
        for key_node, _ in node.value:
            key = self.construct_object(key_node, deep=deep)
            if key in seen:
                raise yaml.constructor.ConstructorError(
                    None, None, f"key {key!r} appears twice in one mapping", key_node.start_mark
                )
            seen.add(key)
        return super().construct_mapping(node, deep=deep)


def where(loc: tuple[int | str, ...]) -> str:
    """``("engagement", "rules", 4, "points")`` -> ``engagement.rules[4].points``."""
    out = ""
    for part in loc:
        out += f"[{part}]" if isinstance(part, int) else (f".{part}" if out else part)
    return out or "(top level)"


def load_yaml_model[M: BaseModel](path: Path, cls: type[M], errors: list[InputError]) -> M | None:
    """Parse ``path`` with ``safe_load`` and validate it as ``cls``. Problems are appended to ``errors``."""
    name = path.name
    if not path.is_file():
        errors.append(InputError(file=name, code="missing_file", message=f"{path} not found"))
        return None
    try:
        text = path.read_bytes().decode("utf-8")
    except UnicodeDecodeError as exc:
        errors.append(InputError(file=name, code="encoding", message=f"not UTF-8 at byte {exc.start}"))
        return None
    try:
        data = yaml.load(text, Loader=_StrictLoader)  # safe_load, refusing duplicate keys (D-039)
        size = _expanded(data, {})
        controls: list[tuple[str, str]] = []
        if size <= MAX_VALUES:  # only then is walking every value cheap
            _names(data, (), controls)
    except yaml.YAMLError as exc:
        errors.append(InputError(file=name, code="yaml", message=f"not valid YAML: {exc}".replace("\n", " ")))
        return None
    except RecursionError:
        errors.append(InputError(file=name, code="yaml", message="not valid YAML: nested too deeply"))
        return None
    except ValueError as exc:  # for example an integer longer than Python will convert
        errors.append(InputError(file=name, code="yaml", message=f"not valid YAML: {shown(str(exc))}"))
        return None
    if size > MAX_VALUES:
        message = f"expands to more than {MAX_VALUES} values (YAML aliases used many times)"
        errors.append(InputError(file=name, code="yaml", message=message))
        return None
    if controls:
        for at, ch in controls:
            message = f"a control character ({ch}) is not allowed in an id or a name"
            errors.append(InputError(file=name, code="control_character", message=message, where=at))
        return None
    try:
        return cls.model_validate(data)
    except ValidationError as exc:
        for e in exc.errors():
            code = _CODE.get(e["type"], "type")
            if code == "integer_required":
                message = f"an integer is required, got {shown(e['input'])}"
            elif code == "missing_key":
                message = "this key is required"
            elif code == "unknown_key":
                message = "this key is not allowed here"
            else:
                message = f"{_EXPECTED.get(e['type'], e['msg'])}, got {shown(e['input'])}"
            errors.append(InputError(file=name, code=code, message=message, where=where(e["loc"])))
        return None
