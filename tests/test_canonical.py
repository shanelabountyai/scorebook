from __future__ import annotations

import pytest

from scorebook.canonical import dumps


def test_sorted_compact_utf8_one_newline() -> None:
    assert dumps({"b": 1, "a": ["é", {"d": 2, "c": 3}]}) == '{"a":["é",{"c":3,"d":2}],"b":1}\n'.encode()


@pytest.mark.parametrize("value", [1.0, {"a": 0.5}, [1, [2.5]]])
def test_refuses_floats(value: object) -> None:
    with pytest.raises(TypeError):
        dumps(value)
