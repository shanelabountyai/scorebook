"""``scorebook``: the command-line entry point.

Phase 0 is a stub: ``scorebook version`` only. The scoring, backtest, comparison and report commands are
specified in ``docs/scorebook/PRD.md`` section 11 and are not built yet.
"""

from __future__ import annotations

import typer

from scorebook import __version__

SCOPE_LINE = "Synthetic data only. Illustrative models. Not deployed. No network, no model call."

app = typer.Typer(
    help=f"scorebook: explainable lead scoring lab. {SCOPE_LINE}",
    no_args_is_help=True,
    add_completion=False,
)


@app.callback()
def main() -> None:
    """Keep ``scorebook`` a command group while it has one command."""


@app.command()
def version() -> None:
    """Print the version and the scope line."""
    typer.echo(f"scorebook {__version__}")
    typer.echo(SCOPE_LINE)
