# NEXT: scorebook

## ▶ 2026-12-07: Phase 1 built: the pure scoring engine (local session, branch `phase-1`)

**The scoring engine works and reproduces every Phase 1 worked example.** `validate`, `score`, `explain` and
`check` run on the illustrative data set. **All 21 worked examples (WE-01 to WE-18, WE-35 to WE-37) passed
the first time the engine ran, and no expected value was edited.** Nothing is deployed. All data is
synthetic, both models are illustrative, and the package makes no network call.

Pull request: https://github.com/shanelabountyai/scorebook/pull/2 (draft, `phase-1` into `kickoff`, because
the kickoff pull request #1 has not merged; D-022).

### What was built

| Path | What it is |
|---|---|
| `src/scorebook/clock.py`, `canonical.py`, `errors.py`, `yamlio.py` | Timestamps (the only module with a time library); canonical JSON that refuses floats; the closed list of error codes; one strict YAML loader |
| `src/scorebook/dataset.py`, `model.py` | Strict loaders that collect every error in file then line order. The model passes pydantic first and then the PRD 6.4 rules |
| `src/scorebook/matching.py`, `scoring.py`, `result.py` | Bands, decay in hundredths truncated once per rule, rule caps, category caps and floors as adjustment reasons, gaps, grades; the JSON and text forms. `score_all` is never given the deals |
| `src/scorebook/cases.py`, `cli.py` | Golden case runner (`score`, `reject`); `validate`, `score`, `explain`, `check`, with exit codes 0, 1 and 2 |
| `fixtures/` | The data set and models A and B from PRD 4.5, 5 and 6 (a test compares them value for value); `invalid/`; cases `s01` to `s03` and `r01` to `r03`, copied by hand from PRD 13 |
| `examples/` | `explain` for K04, K01, K02 and K03 under model A and K10 under model B, plus the `score --json` envelope. `explain-K04-model-a.txt` equals the PRD 7.5 text block byte for byte. A test regenerates them all |
| `tests/` | 194 tests: unit tests, one per rule of PRD 4 and 6.4, golden tests, and SB-01 to SB-08 as Hypothesis properties, each with a reach check |
| `docs/scorebook/PHASE-2-PLAN.md` | The next phase. It specifies the logistic model (D-024) and the seeded data set (D-026) before either is built |

### Gate, local, as printed

Run on 2026-12-07 on head `2dac05f`, with uv 0.13.0 and CPython 3.12.15 on macOS.

```text
$ uv sync --locked
Resolved 28 packages in 7ms
Checked 27 packages in 0.95ms
exit 0
$ uv run ruff check .
All checks passed!
exit 0
$ uv run ruff format --check .
48 files already formatted
exit 0
$ uv run mypy
Success: no issues found in 39 source files
exit 0
$ uv run pytest -o addopts= -q
194 passed in 103.37s (0:01:43)
exit 0
```

### Gate, CI

Polled the check runs on 2026-12-07:

```text
9d42361  check  completed  success  https://github.com/shanelabountyai/scorebook/actions/runs/47838379891   (push)
9d42361  check  completed  success  https://github.com/shanelabountyai/scorebook/actions/runs/47838391613   (pull_request)
2dac05f  check  completed  success  https://github.com/shanelabountyai/scorebook/actions/runs/47839657900   (push)
2dac05f  check  completed  success  https://github.com/shanelabountyai/scorebook/actions/runs/47839673960   (pull_request)
```

This note is committed on top as a docs-only change, which starts CI once more.

### Independent review

A fresh reviewer got the diff and the PRD, not this session's conclusions. It re-derived every golden value
against PRD 13 and found none wrong. It found one must-fix: a non-UTF-8 file crashed with exit 1. That is now
an `encoding` error with exit 2 (D-037). Also fixed: an empty CSV line is skipped (D-038); a duplicate YAML
key is refused (D-039); a test now checks the full result order, including model B's K04 and K12 tie. Two
nits are kept as they are, with reasons in D-040.

### Decisions made in this run

D-029 to D-040 in `docs/scorebook/DECISIONS.md`. The ones worth a look:

- **D-029** PRD 6.1's free-email list now holds real webmail domains plus `freemail.example.com`, which
  implements your D-027.
- **D-033** The `explain` columns widen to fit. K04 matches the PRD exactly.
- **D-035** Where the code differs from the plan's layout (`yamlio.py`, dataclass results, a pytest drift
  check instead of a CI step).
- **D-040** Whitespace around a timestamp or number is accepted.

Also: `license = "MIT"` in `pyproject.toml` (D-025).

### Exit criteria, Phase 1

| # | Met? | Evidence |
|---|---|---|
| P1-1 | met | local gate and CI on `2dac05f` above |
| P1-2 | met | `tests/golden/test_worked_examples.py`, cases `s01` to `s03` |
| P1-3 | met | cases `r01` to `r03`; `tests/test_cli.py` |
| P1-4 | met: no case value differs from PRD 13 | the independent review re-checked them |
| P1-5 | met | `tests/golden/test_fixtures_match_prd.py` |
| P1-6 | met | `tests/invariants/`, each with a `find` reach check |
| P1-7 | met | `tests/test_acceptance_ids.py` |
| P1-8 | met | `tests/golden/test_examples_drift.py` |
| P1-9 | met | `tests/test_cli.py::test_label_line_comes_first` |
| P1-10 | met | no backtest, compare or HTML code in the diff |
| P1-11 | met | `PHASE-2-PLAN.md`, this file |

### Not verified

- The HubSpot-shaped column names were still not checked against a real export.
- The invented names were still not searched for real namesakes.
- Whether scorebook is on the nightly merge loop's scan list.
- Merged: nothing. Pull request #2 is based on `kickoff`, and #1 is still a draft, so merge-if-green (D-018)
  was not applied in this session.

### You:

- You: merge #1 (`kickoff` into `main`), then retarget #2 to `main` (`gh pr edit 2 --base main`), then merge
  #2 if it is green. Or let the nightly loop do it, if scorebook is on its list.
- You: answer P2-Q1 to P2-Q6 in `PHASE-2-PLAN.md` section 7 if any default is wrong. The one that shapes the
  build is P2-Q1, the arithmetic for training. None blocks steps 1 to 6.
- You: still open from the kickoff: compare `pyproject.toml` with Yardstick's (D-002).

### Next run

Phase 2, from `docs/scorebook/PHASE-2-PLAN.md`: branch `phase-2` from `main` once #2 has merged, otherwise
from `phase-1`.

Earlier entries (the kickoff run and the chat decisions) are in git history: `git show 4d32238:NEXT.md`.
