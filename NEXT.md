# NEXT: scorebook

## ▶ 2026-12-07: Phase 2, pull request two built: seeded data set and logistic model (local session, branch `phase-2b`)

**`scorebook train` works and reproduces WE-38 to WE-41 on the first run.** The worked examples were written
into the PRD (section 13.6) before any training code. No expected value was edited. Nothing is deployed. All
data is synthetic, every model is illustrative, and figures on the 300-contact set describe the generator's
invented rule and nothing else.

**Read this first (D-050):** the logistic model is **trained weights, scored like a points model**, not an
exact logistic regression. Training writes an ordinary points-model file. The intercept is recorded and not
scored, and fit and engagement are still held between 0 and their caps.

### What was built

| Path | What it is |
|---|---|
| `src/scorebook/logistic.py` | Spec loading and checks, integer training (truncating division, piecewise-linear sigmoid), the trained model file, the refusals |
| `src/scorebook/cli.py`, `cases.py`, `model.py` | `scorebook train`; case kind `train`; the `trained` block. A trained model is refused on another data set, and in a backtest or compare earlier than its training cut-off (L-7) |
| `tools/generate_dataset.py` | Seed 20261207 → `fixtures/datasets/synthetic-300/` (300 contacts, 60 companies, 136 deals, 1,687 events) |
| `fixtures/` | `logistic-worked` data and spec (PRD 13.6), case `t01`, `illustrative-logistic-spec.yaml`, `trained-logistic-a.yaml` |
| `examples/` | `train-logistic-a.txt`, `backtest-logistic-a.txt`, `backtest-model-a-synthetic-300.txt`, `compare-a-logistic.txt`; a test regenerates them |
| `docs/scorebook/` | PRD 6.6, L-7, `train` in section 11, WE-38 to WE-41, AC-T1 and AC-T2; D-050 to D-056; `PHASE-3-PLAN.md` |

### Gate, local, as printed

Run on 2026-12-07 on head `9965140` (uv 0.13.0, CPython 3.12.15, macOS).

```text
$ uv sync --locked
Checked 27 packages in 3ms
exit 0
$ uv run ruff check .
All checks passed!
exit 0
$ uv run ruff format --check .
60 files already formatted
exit 0
$ uv run mypy
Success: no issues found in 49 source files
exit 0
$ uv run pytest
287 passed in 41.10s
exit 0
```

### Independent review (D-056)

A fresh reviewer got the diff and the PRD, not this session's conclusions. It re-derived WE-38 to WE-41 with
its own calculator and matched every value. It found no must-fix. Both should-fix items are fixed:

- `check` now applies the trained-model refusals.
- A malformed trained timestamp now exits 2 instead of crashing.

The nits are fixed or kept, with reasons, in D-056.

### Exit criteria, Phase 2 (this pull request's part)

| # | Met? | Evidence |
|---|---|---|
| P2-1 | met locally; CI on the pull request | the gate above |
| P2-3 | met: L-7 named | `tests/test_logistic.py::test_l7_nothing_after_the_cutoff_reaches_a_coefficient` |
| P2-5 | met | case `t01`, PRD 13.6 |
| P2-6 | met | `test_p2_6_the_larger_data_set_is_what_the_generator_writes` |
| P2-7 | met | no HTML code in the diff |
| P2-8 | met | `docs/scorebook/PHASE-3-PLAN.md`, this file |

### Not verified

- The 300-set training has 39 rows, far too few to read anything into. Its coefficients are noisy, and some
  have signs the generator's rule does not explain (for example `eng-click` is negative, though clicks come with higher invented intent). That is expected and not
  investigated.
- The HubSpot-shaped column names were still not checked against a real export.
- The invented names, including the generator's syllable names, were not searched for real namesakes.
- Whether scorebook is on the nightly merge loop's scan list.

### You:

- You: nothing blocks. The pull request merges under D-018 if CI is green; check its merge comment.
- You: still open from the kickoff: compare `pyproject.toml` with Yardstick's (D-002).

### Next run

Phase 3, from `docs/scorebook/PHASE-3-PLAN.md`: the static HTML report. Branch `phase-3` from `main`. Its four
questions (P3-Q1 to P3-Q4) have defaults; none blocks the start.

Earlier entries are in git history: `git show 3d27b9c:NEXT.md` (Phase 2 pull request one).
