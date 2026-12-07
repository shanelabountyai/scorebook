"""``scorebook``: the command-line entry point (PRD 11).

Exit codes: 0 done; 1 a golden case did not match (``check`` only); 2 bad input or bad usage. Every output
made from the files starts with the label line (PRD 3.5). Backtest, compare and report arrive in later phases.
"""

from __future__ import annotations

from pathlib import Path
from typing import Annotated, NoReturn

import typer

from scorebook import __version__, canonical, clock
from scorebook.cases import CaseError, case_label, run_case
from scorebook.dataset import Dataset, load_dataset
from scorebook.errors import InputErrors
from scorebook.matching import matches
from scorebook.model import Model, load_model
from scorebook.result import envelope, explain_text, label_line, score_table
from scorebook.scoring import load_inputs, score_dataset

SCOPE_LINE = "Synthetic data only. Illustrative models. Not deployed. No network, no model call."

app = typer.Typer(
    help=f"scorebook: explainable lead scoring lab. {SCOPE_LINE}",
    no_args_is_help=True,
    add_completion=False,
)

DataOpt = Annotated[Path, typer.Option("--data", help="A data set folder (PRD 4).")]
ModelOpt = Annotated[Path, typer.Option("--model", help="A model file (PRD 6).")]
AsOfOpt = Annotated[str, typer.Option("--as-of", help="Score as of this time, YYYY-MM-DDTHH:MM:SSZ.")]


def _fail(lines: list[str]) -> NoReturn:
    for line in lines:
        typer.echo(line, err=True)
    raise typer.Exit(2)


def _as_of(value: str) -> int:
    try:
        return clock.parse(value)
    except ValueError as exc:
        _fail([f"--as-of: {exc}"])


def _load(data: Path, model: Path) -> tuple[Dataset, Model]:
    try:
        return load_inputs(data, model)
    except InputErrors as exc:
        _fail([f"error: {e}" for e in exc.errors])


@app.callback()
def main() -> None:
    """Keep ``scorebook`` a command group."""


@app.command()
def version() -> None:
    """Print the version and the scope line."""
    typer.echo(f"scorebook {__version__}")
    typer.echo(SCOPE_LINE)


def _notes(dataset: Dataset, model: Model | None) -> list[str]:
    """Non-fatal notes after ``ok`` (P1-Q8): they never change the exit code."""
    notes = []
    no_company = [c.id for c in dataset.contacts.values() if not c.company_id]
    if no_company:
        notes.append(f"note: {len(no_company)} contacts have no company: {', '.join(no_company)}")
    if model is None:
        return notes
    ruled = {r.event_type for r in model.engagement.rules}
    unruled: dict[str, int] = {}
    for e in dataset.events:
        if e.event_type not in ruled:
            unruled[e.event_type] = unruled.get(e.event_type, 0) + 1
    for event_type, count in sorted(unruled.items()):
        notes.append(f"note: {count} {event_type} events, and {model.id} has no rule for {event_type}")
    for a in model.fit.attributes:
        if a.field != "contact.jobtitle":
            continue
        missed = [
            c.id
            for c in dataset.contacts.values()
            if c.jobtitle and not any(matches(b, c.jobtitle) for b in a.bands)
        ]
        if missed:
            notes.append(
                f"note: job titles matched no band of {a.id} on {len(missed)} contacts: {', '.join(missed)}"
            )
    return notes


@app.command()
def validate(
    data: DataOpt,
    model: Annotated[Path | None, typer.Option("--model", help="Also validate this model file.")] = None,
) -> None:
    """Check a data set (and a model) and list every problem."""
    errors = []
    dataset = loaded_model = None
    try:
        dataset = load_dataset(data)
    except InputErrors as exc:
        errors += exc.errors
    if model is not None:
        try:
            loaded_model = load_model(model)
        except InputErrors as exc:
            errors += exc.errors
    if errors or dataset is None:
        _fail([f"error: {e}" for e in errors])
    illustrative = loaded_model.illustrative if loaded_model else False
    label = label_line(dataset.meta.synthetic, illustrative)
    if label:
        typer.echo(label)
    typer.echo(
        f"ok: data set {dataset.meta.id}: {len(dataset.contacts)} contacts, "
        f"{len(dataset.companies)} companies, {len(dataset.deals)} deals, {len(dataset.events)} events"
    )
    if loaded_model is not None:
        typer.echo(f"ok: model {loaded_model.id}")
    for note in _notes(dataset, loaded_model):
        typer.echo(note)


@app.command()
def score(
    data: DataOpt,
    model: ModelOpt,
    as_of: AsOfOpt,
    json_out: Annotated[
        Path | None, typer.Option("--json", help="Write the JSON envelope to this file.")
    ] = None,
) -> None:
    """Score every contact created by --as-of."""
    at = _as_of(as_of)
    dataset, loaded = _load(data, model)
    results = score_dataset(dataset, loaded, at)
    label = label_line(dataset.meta.synthetic, loaded.illustrative)
    if json_out is not None:
        json_out.write_bytes(canonical.dumps(envelope(dataset.meta, loaded, as_of, results)))
        typer.echo((label + "\n" if label else "") + f"wrote {len(results)} results to {json_out}")
        return
    typer.echo(score_table(results, dataset.meta.id, loaded.id, as_of, label), nl=False)


@app.command()
def explain(contact_id: str, data: DataOpt, model: ModelOpt, as_of: AsOfOpt) -> None:
    """Show one contact's score with every reason and gap."""
    at = _as_of(as_of)
    dataset, loaded = _load(data, model)
    result = next((r for r in score_dataset(dataset, loaded, at) if r.contact_id == contact_id), None)
    if result is None:
        _fail([f"no result for {contact_id} at {as_of}"])
    label = label_line(dataset.meta.synthetic, loaded.illustrative)
    typer.echo(explain_text(result, dataset.contacts[contact_id], loaded, as_of, label), nl=False)


@app.command()
def check(case_file: Path) -> None:
    """Run one golden case. Exit 1 on any difference."""
    try:
        case, mismatches = run_case(case_file)
    except CaseError as exc:
        _fail([f"case error: {exc}"])
    label = case_label(case, case_file.parent)
    if label:
        typer.echo(label)
    if mismatches:
        typer.echo(f"FAIL {case.id}: {len(mismatches)} differences")
        for m in mismatches:
            typer.echo(f"  {m}")
        raise typer.Exit(1)
    typer.echo(f"ok {case.id} ({', '.join(case.covers)})")
