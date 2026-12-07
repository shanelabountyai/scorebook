# scorebook: implementation plan

Five phases, 0 to 4. Each is one branch, one draft pull request and one stop. Nothing is deployed in any phase.
All data is synthetic and every model is illustrative in every phase. The spec is `PRD.md`. Decisions are
`DECISIONS.md`.

## Rules for every phase

- Branch `phase-N` (Phase 0 is on `kickoff`). Draft pull request. Never force-push. Merge if green (D-018).
- Gates: `uv sync --locked`, `uv run ruff check .`, `uv run ruff format --check .`, `uv run mypy` (strict),
  `uv run pytest`. All green before the pull request is updated. A failing gate is fixed or reported, never
  loosened.
- Once a phase has made an invariant (SB-01 to SB-10, PRD section 12) or a worked example (PRD section 13)
  green, it stays green in every later phase.
- Each phase starts from its `docs/scorebook/PHASE-N-PLAN.md`, written at the previous phase's gate, and ends
  by updating `NEXT.md` and writing the next phase's plan. Then it stops.
- New judgment calls are new rows in `DECISIONS.md` and in the pull request body.
- No dependency is added and no pin is changed without a `DECISIONS.md` row.

## Phase 0: scaffold (done in the kickoff run)

**Goal.** A repository where the gate runs.

**Deliverables.** `pyproject.toml`, `uv.lock`, `.gitignore`, `.github/workflows/ci.yml`, `src/scorebook/`
with a typer `version` command, `tests/test_cli.py`, `tests/test_scaffold.py` (a first version of SB-08: the
package imports no network, randomness or time module and reads no environment variable), `fixtures/README.md`.

**Exit criteria.**

- E0-1. The five gate commands exit 0 locally, with their output recorded in `NEXT.md`.
- E0-2. The CI workflow is green on the pull request head.
- E0-3. `uv run scorebook version` prints the version and the scope line.
- E0-4. No scoring code exists.

## Phase 1: pure scoring engine and fixtures

**Goal.** Score every contact in a data set with a model file and explain every score, as pure deterministic
code, with the PRD's scoring examples as golden tests.

**Deliverables.** Strict loaders for the four CSV files and the model file; the clock; fit, decay and
engagement; reasons and gaps; canonical JSON; `scorebook validate`, `score`, `explain` and `check`;
`fixtures/datasets/illustrative-12/`, `fixtures/models/` (A and B), `fixtures/invalid/`, `fixtures/cases/`
(scoring and refusal cases); `tests/invariants/` SB-01 to SB-08; one example explanation under `examples/`,
checked in CI for drift. Detail: `PHASE-1-PLAN.md`.

**Exit criteria.**

- E1-1. CI green on the branch.
- E1-2. WE-01 to WE-18 and WE-35 to WE-37 reproduced by golden tests with no expected value edited (or each
  edit explained in a `DECISIONS.md` row and a PRD fix in the same pull request).
- E1-3. SB-01 to SB-08 green, with SB-04 and SB-07 in their scoring form.
- E1-4. AC-I1 to AC-I3, AC-M1, AC-M2 and AC-S1 to AC-S3 each named by a test.
- E1-5. The fixture CSV files equal the PRD section 5 tables value for value, checked by a test that parses
  the PRD tables.
- E1-6. `PHASE-2-PLAN.md` written. Stop.

**Order of work.** Clock → canonical JSON → errors → fixture files from the PRD tables → golden case files from
PRD 13.1, 13.2 and 13.5 → data set loader → model loader → text matching → fit → decay and engagement → result
and reasons → case runner → CLI → invariants. The case files are written before the engine, so the engine is
built against them.

## Phase 2: backtest and comparison

> **Changed 2026-12-07 (D-024, D-026):** Phase 2 also builds the standard-library logistic regression and the seeded larger data set. Specify both at the Phase 2 gate before building.


**Goal.** Label outcomes after a cut-off, report how each grade ended up, and put two models side by side.

**Deliverables.** Outcome labelling and the population rule (PRD 8.2, 8.3); the figures of PRD 8.4 with
fraction-then-basis-points rates; `scorebook backtest` and `compare` with text and canonical JSON output;
golden cases for WE-19 to WE-34; a named test for each leakage rule L-1 to L-6; the two limits of PRD 8.5
printed on every backtest output.

**Exit criteria.**

- E2-1. CI green. WE-19 to WE-34 reproduced by golden tests.
- E2-2. L-1 to L-6 each have a named test. SB-04 holds for the backtest: its scores are byte-identical to
  `score --as-of <cutoff>`.
- E2-3. AC-B1 to AC-B3, AC-C1 and AC-C2 each named by a test.
- E2-4. If Shane has chosen a statistical second model (PRD Q1), it is **specified** here, in
  `PHASE-2-PLAN.md`, before any of it is built; if he has not, the phase compares the two points models and
  says so.
- E2-5. `PHASE-3-PLAN.md` written. Stop.

## Phase 3: static HTML report

**Goal.** Let each of the three readers in PRD section 2 see their answer in a browser, offline, with every
number traceable.

**Deliverables.** `scorebook report`; the pages of PRD 10.3 from a small view model (no template library
unless a `DECISIONS.md` row adds one); the source-reference grammar of PRD 10.2 with a resolver; SB-09; an
example report under `examples/`, checked in CI for drift.

**Exit criteria.**

- E3-1. CI green. The report renders from the illustrative data set with the network unavailable.
- E3-2. No page holds a `<script`, an `on*=` attribute or a URL with a scheme (AC-R1).
- E3-3. No digit sits outside a sourced element, and every reference resolves (AC-R2, SB-09).
- E3-4. Every number on the backtest and comparison pages equals the JSON of the matching command (AC-R3).
- E3-5. Two runs give byte-identical folders; the accessibility basics of AC-R4 are tested.
- E3-6. `PHASE-4-PLAN.md` written. Stop.

## Phase 4: demo and closeout

> **Changed 2026-12-07 (D-026):** the larger seeded data set moves to Phase 2; Phase 4 uses it, it does not create it.


**Goal.** A hiring manager can follow one lead from CSV rows to score to report in ten minutes from a clean
clone, offline.

**Deliverables.** README quick start; `docs/DEMO.md` (score the set, explain one lead, move `as_of` forward and
watch a score change, run the backtest, compare the two models, open the report); if PRD Q15 is (b), a larger
synthetic data set written by a seeded generator under `tools/` and checked in as files; release notes with
known gaps; an independent review; `NEXT.md` closed out.

**Exit criteria.**

- E4-1. The demo runs from a fresh clone with only uv installed, offline after `uv sync`.
- E4-2. Every command and output in the README and demo was produced by a run and is a committed transcript
  that a test regenerates and compares.
- E4-3. Every figure shown is labelled as describing synthetic data. The words in the honesty rules of
  `CLAUDE.md` do not appear as claims anywhere, checked by a test over the docs.
- E4-4. The independent review has no open must-fix.

## Risks

| Risk | Where | Mitigation |
|---|---|---|
| A worked example in the PRD is wrong | Phase 1, 2 | The run stops on a mismatch, works out which side is wrong, and records a PRD fix as a decision. Expected values are never edited silently |
| Hidden nondeterminism (dict or set order, file order) | Phase 1 | Canonical JSON with sorted keys, sorted iteration, SB-01 shuffles every input and compares bytes |
| A float arrives through YAML (`2.5`) or CSV (`450.0`) | Phase 1 | Strict integer types at the boundary; WE-36 and WE-37 |
| The future leaks into a score through a path nobody thought of | Phase 1, 2 | SB-04 is a property test over arbitrary later rows, not a list of known leaks. The scoring function is never handed the deals |
| Property snapshots leak and cannot be detected | Phase 2 | Stated on every backtest output (PRD 8.5). Not claimed away |
| A pinned version copied from Switchyard has drifted from Yardstick | Phase 0 | D-002. `uv lock` resolved; Shane can compare with Yardstick's `pyproject.toml` |
| Twelve contacts make the backtest look like a toy | Phase 2 to 4 | It is a toy by design, and labelled. PRD Q15 offers a larger seeded set for the demo |
| "No digit outside a sourced element" is too strict for some page | Phase 3 | Switchyard met the same rule. If a page cannot, the rule is narrowed by a `DECISIONS.md` row, not ignored |
| The project reads as a product claim | All | `CLAUDE.md` honesty rules; the label line on every output (SB-10) |
