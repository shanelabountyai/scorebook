"""``scorebook``: the command-line entry point (PRD 11).

Exit codes: 0 done; 1 a golden case did not match (``check`` only); 2 bad input or bad usage. Every output
made from the files starts with the label line (PRD 3.5).
"""

from __future__ import annotations

from pathlib import Path
from typing import Annotated, NoReturn

import typer

from scorebook import __version__, backtest, canonical, clock, compare, logistic, report
from scorebook.cases import CaseError, case_label, run_case
from scorebook.dataset import Dataset, load_dataset
from scorebook.errors import InputErrors
from scorebook.matching import matches
from scorebook.model import Model, load_model
from scorebook.outcomes import window_end
from scorebook.result import envelope, explain_text, label_line, score_table
from scorebook.scoring import load_inputs, score_dataset

SCOPE_LINE = "Synthetic data only. Illustrative models. Not deployed. No network, no model call."

app = typer.Typer(
    help=f"scorebook: explainable lead scoring lab. {SCOPE_LINE}",
    no_args_is_help=True,
    add_completion=False,
)

DataOpt = Annotated[Path, typer.Option("--data", help="A data set folder.")]
ModelOpt = Annotated[Path, typer.Option("--model", help="A model file.")]
CutoffOpt = Annotated[str, typer.Option("--cutoff", help="The cut-off, YYYY-MM-DDTHH:MM:SSZ.")]
WindowOpt = Annotated[int, typer.Option("--window-days", min=1, help="Days after the cut-off that count.")]
JsonOpt = Annotated[Path | None, typer.Option("--json", help="Write the JSON envelope to this file.")]
AsOfOpt = Annotated[str, typer.Option("--as-of", help="Score as of this time, YYYY-MM-DDTHH:MM:SSZ.")]


def _fail(lines: list[str]) -> NoReturn:
    for line in lines:
        typer.echo(line, err=True)
    raise typer.Exit(2)


def _as_of(value: str, flag: str = "--as-of") -> int:
    try:
        return clock.parse(value)
    except ValueError as exc:
        _fail([f"{flag}: {exc}"])


def _window(cutoff: str, window_days: int) -> None:
    """Refuse a window that ends past the last timestamp scorebook can write (exit 2, not a traceback)."""
    try:
        clock.format_ts(window_end(_as_of(cutoff, "--cutoff"), window_days))
    except (ValueError, OverflowError, OSError):
        _fail([f"--window-days: a {window_days}-day window from {cutoff} ends after 9999-12-31T23:59:59Z"])


def _emit(env: dict[str, object], text: str, json_out: Path | None, what: str) -> None:
    """Text to stdout, or the canonical JSON to a file with the opening lines on stdout."""
    if json_out is None:
        typer.echo(text, nl=False)
        return
    json_out.write_bytes(canonical.dumps(env))
    opening = backtest.opening(env)
    typer.echo("\n".join([*opening, f"wrote the {what} to {json_out}", *backtest_limits(env)]))


def backtest_limits(env: dict[str, object]) -> list[str]:
    limits = env.get("limits", [])
    return [str(x) for x in limits] if isinstance(limits, list) else []


def _load(data: Path, model: Path, cutoff: str | None = None) -> tuple[Dataset, Model]:
    try:
        dataset, loaded = load_inputs(data, model)
    except InputErrors as exc:
        _fail([f"error: {e}" for e in exc.errors])
    _usable(loaded, dataset, cutoff)
    return dataset, loaded


def _usable(model: Model, dataset: Dataset, cutoff: str | None) -> None:
    """Refuse a trained model on another data set, or graded before its own cut-off (PRD 6.6, L-7)."""
    why = logistic.refusal(model, dataset.meta.id, None if cutoff is None else clock.parse(cutoff))
    if why:
        _fail([f"error: {why}"])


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
def explain(
    contact_id: Annotated[str, typer.Argument(help="The contact's hs_object_id in contacts.csv.")],
    data: DataOpt,
    model: ModelOpt,
    as_of: AsOfOpt,
) -> None:
    """Show one contact's score with every reason and gap."""
    at = _as_of(as_of)
    dataset, loaded = _load(data, model)
    result = next((r for r in score_dataset(dataset, loaded, at) if r.contact_id == contact_id), None)
    if result is None:
        _fail([f"no result for {contact_id} at {as_of}"])
    label = label_line(dataset.meta.synthetic, loaded.illustrative)
    typer.echo(explain_text(result, dataset.contacts[contact_id], loaded, as_of, label), nl=False)


@app.command(name="backtest")
def backtest_cmd(
    data: DataOpt, model: ModelOpt, cutoff: CutoffOpt, window_days: WindowOpt = 90, json_out: JsonOpt = None
) -> None:
    """Score at --cutoff, then show how each grade ended up inside the window."""
    _window(cutoff, window_days)
    dataset, loaded = _load(data, model, cutoff)
    env, _, _ = backtest.run(dataset, loaded, cutoff, window_days)
    _emit(env, backtest.text(env), json_out, "backtest")


@app.command(name="compare")
def compare_cmd(
    data: DataOpt,
    model: ModelOpt,
    model_b: Annotated[Path, typer.Option("--model-b", help="The second model file.")],
    as_of: Annotated[
        str | None, typer.Option("--as-of", help="Compare scores only, as of this time.")
    ] = None,
    cutoff: Annotated[str | None, typer.Option("--cutoff", help="Compare scores and outcomes.")] = None,
    window_days: Annotated[
        int | None, typer.Option("--window-days", min=1, help="With --cutoff: days that count (default 90).")
    ] = None,
    contact: Annotated[str | None, typer.Option("--contact", help="Show this contact's reasons.")] = None,
    json_out: JsonOpt = None,
) -> None:
    """Show two models side by side over the same rows. Names no winner."""
    if (as_of is None) == (cutoff is None):
        _fail(["give exactly one of --as-of and --cutoff: --as-of gives scores, --cutoff adds outcomes"])
    if cutoff is None and window_days is not None:
        _fail(["--window-days needs --cutoff"])
    days = 90 if window_days is None else window_days
    when = str(as_of if cutoff is None else cutoff)
    if cutoff is None:
        _as_of(when)
    else:
        _window(cutoff, days)
    dataset, loaded = _load(data, model, cutoff)
    try:
        loaded_b = load_model(model_b)
    except InputErrors as exc:
        _fail([f"error: {e}" for e in exc.errors])
    _usable(loaded_b, dataset, cutoff)
    try:
        env = compare.run(
            dataset, loaded, loaded_b, as_of=as_of, cutoff=cutoff, window_days=days, contact=contact
        )
    except LookupError:
        _fail([f"no result for {contact} at {when}"])
    _emit(env, compare.text(env), json_out, "comparison")


@app.command()
def train(
    data: DataOpt,
    spec: Annotated[Path, typer.Option("--spec", help="A logistic spec file.")],
    cutoff: CutoffOpt,
    out: Annotated[Path, typer.Option("--out", help="Write the trained model file here.")],
    window_days: WindowOpt = 90,
) -> None:
    """Train a logistic spec into a points model, on outcomes up to --cutoff."""
    _window(cutoff, window_days)
    errors = []
    dataset = loaded = None
    try:
        dataset = load_dataset(data)
    except InputErrors as exc:
        errors += exc.errors
    try:
        loaded = logistic.load_spec(spec)
    except InputErrors as exc:
        errors += exc.errors
    if errors or dataset is None or loaded is None:
        _fail([f"error: {e}" for e in errors])
    try:
        trained = logistic.train(dataset, loaded, cutoff, window_days)
    except logistic.TrainError as exc:
        _fail([f"error: {exc}"])
    except InputErrors as exc:
        _fail([f"error: {e}" for e in exc.errors])
    out.write_text(trained.text, encoding="utf-8")
    label = label_line(dataset.meta.synthetic, loaded.illustrative)
    notice = backtest.NOTICE if dataset.meta.synthetic else ""
    typer.echo("\n".join([*logistic.text(trained, label, notice), f"wrote {out}"]))


@app.command(name="report")
def report_cmd(
    data: DataOpt,
    model: ModelOpt,
    cutoff: CutoffOpt,
    out: Annotated[Path, typer.Option("--out", help="A folder that does not exist or is empty.")],
    model_b: Annotated[Path | None, typer.Option("--model-b", help="A second model to compare.")] = None,
    window_days: WindowOpt = 90,
) -> None:
    """Write the static HTML report."""
    _window(cutoff, window_days)
    dataset, loaded = _load(data, model, cutoff)
    files, models = [model], [loaded]
    if model_b is not None:
        try:
            loaded_b = load_model(model_b)
        except InputErrors as exc:
            _fail([f"error: {e}" for e in exc.errors])
        _usable(loaded_b, dataset, cutoff)
        files.append(model_b)
        models.append(loaded_b)
    try:
        pages, _ = report.build(data, files, dataset, models, cutoff, window_days)
        report.write(pages, out)
    except (report.ReportError, OSError) as exc:
        _fail([f"error: {exc}"])
    opening = backtest.opening(backtest.header(dataset, *models))
    typer.echo("\n".join([*opening, f"wrote {len(pages)} pages to {out}; open {out / 'index.html'}"]))


@app.command()
def check(
    case_file: Annotated[Path, typer.Argument(help="A golden case YAML file.")],
) -> None:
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
