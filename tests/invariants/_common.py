"""Run the same path the CLI runs: load the files, score, write the canonical envelope."""

from __future__ import annotations

from pathlib import Path

from scorebook import canonical, clock
from scorebook.result import envelope
from scorebook.scoring import load_inputs, score_dataset

from .strategies import S


def envelope_bytes(data: Path, model: Path, as_of: str = S) -> bytes:
    dataset, loaded = load_inputs(data, model)
    return canonical.dumps(
        envelope(dataset.meta, loaded, as_of, score_dataset(dataset, loaded, clock.parse(as_of)))
    )
