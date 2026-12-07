# NEXT: scorebook

## ▶ 2026-12-07: Phase 3 built: the static HTML report (local session, branch `phase-3`)

`scorebook report` writes the pages of PRD 10.3, with a source reference on every number. Nothing is deployed.
All data is synthetic and every model is illustrative.

**Built:** `src/scorebook/report.py`, `html.py`, `sources.py`, the `report` command, `tests/test_report.py`,
`examples/report-illustrative-12/` (regenerated and compared by a test), D-057 to D-060, `PHASE-4-PLAN.md`.

**Gate, local, on head `1f2739b`:**

```text
$ uv sync --locked              Checked 27 packages, exit 0
$ uv run ruff check .           All checks passed!, exit 0
$ uv run ruff format --check .  65 files already formatted, exit 0
$ uv run mypy                   Success: no issues found in 53 source files, exit 0
$ uv run pytest                 342 passed in 58.91s, exit 0
```

**Independent review (D-060):** two must-fix and six should-fix items, all fixed with tests.

**Exit criteria:** P3-1 met locally, CI on the pull request. P3-2 to P3-6 met (`tests/test_report.py`,
`PHASE-4-PLAN.md`, this file).

**Not verified:** the pages were not opened in a browser or read with a screen reader. Windows paths and a
read-only `--out` were not tried. The 300-contact report is checked by tests, not committed.

**You:**

- You: open `examples/report-illustrative-12/index.html` in a browser once and say if anything reads badly.
- You: still open from the kickoff: compare `pyproject.toml` with Yardstick's (D-002).

**Next run:** Phase 4, from `docs/scorebook/PHASE-4-PLAN.md`: demo and closeout. Branch `phase-4` from `main`.

Earlier entries are in git history: `git show 9403312:NEXT.md` (Phase 2).
