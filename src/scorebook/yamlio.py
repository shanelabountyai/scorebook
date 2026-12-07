"""Read one YAML file into a strict pydantic model, mapping pydantic's errors to scorebook's codes (P1-Q1)."""

from __future__ import annotations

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
    except yaml.YAMLError as exc:
        errors.append(InputError(file=name, code="yaml", message=f"not valid YAML: {exc}".replace("\n", " ")))
        return None
    try:
        return cls.model_validate(data)
    except ValidationError as exc:
        for e in exc.errors():
            code = _CODE.get(e["type"], "type")
            if code == "integer_required":
                message = f"an integer is required, got {e['input']!r}"
            elif code == "missing_key":
                message = "this key is required"
            elif code == "unknown_key":
                message = "this key is not allowed here"
            else:
                message = f"{_EXPECTED.get(e['type'], e['msg'])}, got {e['input']!r}"
            errors.append(InputError(file=name, code=code, message=message, where=where(e["loc"])))
        return None
