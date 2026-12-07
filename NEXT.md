# NEXT: scorebook

## ▶ 2026-12-07: Phase 2, pull request one built: backtest and compare (local session, branch `phase-2`)

**`backtest` and `compare` work and reproduce every Phase 2 worked example.** WE-19 to WE-34 passed the first
time the cases ran, and no expected value was edited. Nothing is deployed. All data is synthetic, both models
are illustrative, and the backtest figures describe invented records only; every backtest output says so.

Earlier in this session, under D-018: #1 (`kickoff`) merged into `main` as `e72ad01`, then #2 (Phase 1), retargeted
to `main`, merged as `bb76df2`.

### Decided with Shane in this session

- **D-041**: training arithmetic is fixed-point integers with a piecewise-linear sigmoid (P2-Q1).
- **D-042**: Phase 2 ships as two pull requests. This one is steps 1 to 6. The seeded data set and the logistic
  model are the second, in a fresh session.
- **D-043**: P2-Q2 to P2-Q6 take their defaults (Claude's call; not put to Shane).

### What was built

| Path | What it is |
|---|---|
| `src/scorebook/rates.py` | Fraction first, then integer basis points, one round-half-up; `n/a` for 0 of 0 |
| `src/scorebook/outcomes.py` | Labels, population and exclusions (PRD 8.2, 8.3). The only module that reads deals |
| `src/scorebook/backtest.py`, `compare.py` | One JSON envelope each, with the text rendered from it. The label line, then the synthetic sentence, and both limits of PRD 8.5 on every backtest output. Compare names no winner |
| `src/scorebook/cli.py`, `cases.py` | `scorebook backtest`, `scorebook compare`; case kinds `backtest` and `compare` |
| `fixtures/cases/b01`, `b02`, `c01` | WE-19 to WE-34, copied by hand from PRD 13.3 and 13.4 |
| `examples/` | `backtest-model-a.txt`, `backtest-model-b.txt`, `backtest-model-a.json`, `compare-a-b-K10.txt`; a test regenerates them |
| `tests/` | 259 tests. L-1 to L-6 by name, SB-04 in its backtest form, AC-B1 to AC-B3, AC-C1, AC-C2 |

### Gate, local, as printed

Run on 2026-12-07 on head `9dff97b` (uv 0.13.0, CPython 3.12.15, macOS).

```text
$ uv sync --locked
Resolved 28 packages in 4ms
Checked 27 packages in 4ms
exit 0
$ uv run ruff check .
All checks passed!
exit 0
$ uv run ruff format --check .
56 files already formatted
exit 0
$ uv run mypy
Success: no issues found in 47 source files
exit 0
$ uv run pytest
...........................................                              [100%]
259 passed in 48.64s
exit 0
```

### Gate, CI

Pull request: https://github.com/shanelabountyai/scorebook/pull/3. Polled the check runs on 2026-12-07:

```text
3d27b9c  check  completed  success  https://github.com/shanelabountyai/scorebook/actions/runs/47846020940   (push)
3d27b9c  check  completed  success  https://github.com/shanelabountyai/scorebook/actions/runs/47846033932   (pull_request)
```

This note is committed on top as a docs-only change, which starts CI once more; the pull request merges only
if that run is green too (D-018).

### Independent review

A fresh reviewer got the diff and the PRD, not this session's conclusions. It re-derived WE-19 to WE-34 by hand
and found every case value right. It found no must-fix. One should-fix is now fixed: a window ending after year
9999 crashed with exit 1 and now exits 2. The nits are fixed or kept, with reasons in D-049.

### Decisions made in this run

D-041 to D-049 in `docs/scorebook/DECISIONS.md`. The one worth a look is **D-044**: the case shape for
`backtest`. `ranked` carries score, grade, label and deals per row, and the sketch's `labels` map is gone.

### Exit criteria, Phase 2 (this pull request's part, D-042)

| # | Met? | Evidence |
|---|---|---|
| P2-1 | met locally; CI below | the gate above |
| P2-2 | met | cases `b01`, `b02`, `c01` |
| P2-3 | met for L-1 to L-6 and SB-04. L-7 belongs to the logistic model (pull request two) | `tests/invariants/test_leakage.py`, `tests/test_outcomes.py` |
| P2-4 | met | `tests/test_acceptance_ids.py` |
| P2-5, P2-6 | pull request two | |
| P2-7 | met | no HTML code in the diff |
| P2-8 | pull request two (`PHASE-3-PLAN.md` is written at the end of Phase 2) | |

### Not verified

- **#1 (`kickoff`) was merged without an independent review.** The merge comment on #1 says so (corrected
  after a first version implied otherwise).
- The HubSpot-shaped column names were still not checked against a real export.
- The invented names were still not searched for real namesakes.
- Whether scorebook is on the nightly merge loop's scan list.

### You:

- You: nothing blocks. #3 merges under D-018 in this session if its last CI run is green; check its merge comment.
- You: still open from the kickoff: compare `pyproject.toml` with Yardstick's (D-002).

### Next run

Phase 2, pull request two, from `docs/scorebook/PHASE-2-PLAN.md` steps 7 to 9: the seeded 300-contact data set
(seed 20261207, generator under `tools/`), then the logistic model. Write its hand-derived worked example into
the PRD first (section 4 of the plan; fixed-point arithmetic, D-041), then build to it. Add L-7. Then write
`PHASE-3-PLAN.md`. Branch `phase-2b` from `main`.

Earlier entries are in git history: `git show fe541e1:NEXT.md` (Phase 1), `git show 4d32238:NEXT.md` (kickoff).
