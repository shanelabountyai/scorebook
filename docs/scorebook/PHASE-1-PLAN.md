# scorebook: Phase 1 plan (pure scoring engine and fixtures)

Scope: PRD sections 3 to 7, the scoring part of section 11, SB-01 to SB-08, and worked examples WE-01 to WE-18
and WE-35 to WE-37. **No backtest, no comparison, no HTML, no network, no model call.** Deals are loaded and
validated and then used by nothing. Branch `phase-1` (D-022), one draft pull request, merge if green (D-018).

Done means: CI green, SB-01 to SB-08 green, those 21 worked examples reproduced by golden tests with no
expected value edited.

**Built 2026-12-07** (pull request #2, merge commit `bb76df2`). Before the five-lens fix (D-067) this line said the plan was
not started.

## 1. Repository layout after Phase 1

```text
src/scorebook/
  __init__.py     cli.py          (exist; cli.py gains validate, score, explain, check)
  clock.py        timestamps: parse, format, whole-day age. The only module that imports a time library
  canonical.py    canonical JSON bytes
  errors.py       InputError: file, line or where, column, code, message; the closed list of codes
  dataset.py      the four CSV loaders and dataset.yaml; strict; collects every error
  model.py        pydantic models for the model file (strict, extra forbidden); load and validate
  matching.py     words(), has_words, in, int_between, domain_in
  scoring.py      fit, decay, engagement, score, grade; returns Result objects
  result.py       Result, Reason, Gap as frozen pydantic models; to JSON; to text
  cases.py        golden case loader and runner (kinds score and reject)
tests/
  invariants/test_sb01_determinism.py ... test_sb08_offline.py
  golden/test_worked_examples.py        runs every case under fixtures/cases/
  golden/test_fixtures_match_prd.py     parses PRD section 5 tables and both model listings; compares with files
  test_clock.py  test_canonical.py  test_dataset.py  test_model.py  test_matching.py
  test_scoring.py  test_result.py  test_cases.py  test_cli.py  test_scaffold.py
  strategies.py                          Hypothesis strategies for contacts, companies, events and models
fixtures/
  datasets/illustrative-12/{contacts,companies,deals,events}.csv  dataset.yaml
  models/illustrative-model-a.yaml  illustrative-model-b.yaml
  invalid/model-a-lifecyclestage.yaml  model-a-float-points.yaml  bad-rows/ (a full data set with two bad cells)
  cases/s01-model-a-at-s.yaml  s02-model-a-later.yaml  s03-model-b-at-s.yaml
        r01-lifecyclestage-field.yaml  r02-float-points.yaml  r03-bad-rows.yaml
examples/
  explain-K04-model-a.txt     written by the CLI, checked in CI for drift
  score-model-a.json          the full envelope at S, checked in CI for drift
```

No new dependency. `pyproject.toml` and `uv.lock` do not change.

## 2. Order of work

Each step is a small commit naming its files. Tests are written first, against the fixture or the PRD.

1. **`clock.py`.** `parse(ts) -> int` seconds, strict on the one format (PRD 3.2): rejects a missing `Z`, an
   offset, fractional seconds, a space separator, month 13. `age_days(as_of, occurred)`. Tests include the
   two boundary events: 691,199 seconds is age 7 and 691,200 is age 8.
2. **`canonical.py`.** Sorted keys, no extra whitespace, UTF-8, one trailing newline, and a refusal to
   serialise a float.
3. **`errors.py`.** The error record and the code list (question P1-Q4).
4. **Fixture files** from PRD sections 5 and 6, and `test_fixtures_match_prd.py`, which fails until they match
   the PRD value for value.
5. **Golden case files** `s01` to `s03` and `r01` to `r03` from PRD 13.1, 13.2 and 13.5, in the format of
   `fixtures/README.md`. Every reason, every engagement detail, every gap. They fail until step 10.
6. **`dataset.py`.** One test per rule of PRD section 4, each with a broken file built in the test from the
   valid one. All errors in one run, in the defined order (AC-I1 to AC-I3).
7. **`model.py`.** One test per rule of PRD 6.4 (AC-M1). Models A and B load. A bool is not an integer.
8. **`matching.py`.** Table tests for `words` and the four ops, including the PRD's own examples
   (`"VP, Marketing & Ops"`, `Leadership Coach`).
9. **`scoring.py` and `result.py`.** Fit with first-match bands and gaps; events known at `as_of`; decay
   buckets; hundredths, truncation, rule caps; category caps and floors as adjustment reasons; grade. The
   scoring function takes contacts, companies, events, a model and `as_of`. **It is never given the deals.**
10. **`cases.py` and the golden test.** Kinds `score` and `reject`. The 21 worked examples go green here. If
    one does not: stop, derive both sides, record the outcome (`CLAUDE.md`).
11. **CLI.** `validate`, `score` (text table, `--json`), `explain`, `check`. Exit codes 0, 1, 2. The label
    line first on every output. The two files under `examples/` and a CI step that regenerates and diffs them.
12. **Invariants** SB-01 to SB-08 under `tests/invariants/`, with `strategies.py`. `test_scaffold.py`'s import
    scan moves into SB-08 and gains the one exception: `clock.py` may import a time library.
13. **`PHASE-2-PLAN.md`**, `NEXT.md`, the pull request. Stop.

## 3. Invariants in Phase 1

| ID | Phase 1 form |
|---|---|
| SB-01 | Shuffle the rows of each of the four files with a Hypothesis permutation; the envelope bytes do not change. Run twice; same bytes |
| SB-02 | For generated contacts, events and models: reasons sum to the score; fit reasons plus fit adjustment sum to `fit`; the same for engagement |
| SB-03 | Every `points`, `hundredths`, `uncapped`, `cap`, `score`, `fit`, `engagement`, `age_days` and `percent` in a result is an `int` and not a `bool`. A source scan finds no `float(` and no `/` true division in `scoring.py`, `matching.py` or `result.py` |
| SB-04 | Add generated events, contacts, companies and deals dated after `as_of`; the envelope bytes do not change |
| SB-05 | Bounds on `fit`, `engagement`, `score` and each rule's points |
| SB-06 | Add one event of a positive rule's type at or before `as_of`: the score does not fall. Of a negative rule's type: it does not rise |
| SB-07 | Replace `deals.csv` with generated deals, and every `lifecyclestage` with generated text: the envelope bytes do not change. A generated model naming a field outside the allowlist is rejected |
| SB-08 | Source scan: no network, randomness or subprocess import; no environment read; a time library only in `clock.py` |

Each property test also has a "the generator reaches the interesting case" check (a cap that binds, a floor
that binds, an expired event, a truncation with a non-zero remainder), so a property cannot pass by never
meeting the case it is about.

## 4. Exit criteria

| # | Criterion | Evidence |
|---|---|---|
| P1-1 | The five gate commands exit 0 locally and CI is green on the pull request head | Output in `NEXT.md` |
| P1-2 | WE-01 to WE-18 reproduced: every score, grade, subtotal, reason, engagement detail and gap | `tests/golden/test_worked_examples.py` over `s01` to `s03` |
| P1-3 | WE-35 to WE-37 exit 2 with the listed errors and write no result | Cases `r01` to `r03` |
| P1-4 | No expected value in a case file differs from the PRD; or each difference is a PRD fix with a `DECISIONS.md` row in the same pull request | `git diff` of `fixtures/cases/` against the PRD; the pull request body |
| P1-5 | The fixture CSV and model files equal PRD sections 5 and 6 | `test_fixtures_match_prd.py` |
| P1-6 | SB-01 to SB-08 green, each with its reach check | `tests/invariants/` |
| P1-7 | AC-I1 to AC-I3, AC-M1, AC-M2, AC-S1 to AC-S3 each named in a test's docstring | A test that greps for the ids |
| P1-8 | `examples/` is up to date | The CI drift step |
| P1-9 | Every output carries the label line | CLI tests (SB-10's Phase 1 part) |
| P1-10 | No backtest, comparison or HTML code exists | Review of the diff |
| P1-11 | `PHASE-2-PLAN.md` written; `NEXT.md` updated | The files |

## 5. Decisions for Shane (Phase 1)

Each has a default the phase builds. None blocks the start.

| # | Question | Options | Recommended default |
|---|---|---|---|
| P1-Q1 | Validate the model file with pydantic, or by hand? | (a) pydantic strict models with unknown keys forbidden, errors mapped to scorebook's own records, (b) hand-written checks | **(a)**. Less code to get wrong. The mapping keeps pydantic's wording out of user-facing errors |
| P1-Q2 | A byte-order mark at the start of a CSV file | (a) accept and drop it, (b) input error | **(a)**. Spreadsheet programs add one on export, and it changes no value |
| P1-Q3 | A quoted field containing a line break | (a) allowed, as the `csv` module reads it, (b) input error | **(b)**. No column in the contract needs one, and it makes "line number" ambiguous in an error message |
| P1-Q4 | The closed list of error codes | | Proposed: `missing_file`, `missing_column`, `fields`, `blank`, `duplicate_id`, `unknown_id`, `timestamp`, `integer`, `email`, `event_type`, `closedate_required`, `duplicate_in_list`, `multiline_field` for data; `integer_required`, `unknown_key`, `missing_key`, `duplicate_id`, `reserved_id`, `field_not_allowed`, `op_not_allowed`, `grades`, `decay`, `cap`, `points`, `range`, `duplicate_event_type`, `event_type`, `empty_list` for a model |
| P1-Q5 | The text layout of `explain` for line types the PRD does not show | | Frozen by `examples/explain-K04-model-a.txt` plus golden text for `K01` (several events, both caps), `K02` (a rule cap), `K03` (expired events) and `K10` under model B (a `no_rule_for_event_type` gap). Proposed event wording: `3 events: E005 40 days old at 25%, E004 10 days old at 50%, E003 2 days old at 100%`; capped: `... = 12, capped at 9`; expired: `E021 91 days old, expired` |
| P1-Q6 | Do JSON results carry names and email addresses? | (a) ids only, (b) ids plus name and email | **(a)**. A score file then holds no personal field, even an invented one. `explain` and the report read names from the CSV when they print |
| P1-Q7 | Should Phase 1 also commit a tiny standard-library oracle under `tools/` (D-011)? | (a) no, golden cases are enough, (b) yes | **(a)**. The hand-derived examples plus property tests are two independent checks already |
| P1-Q8 | `scorebook validate` with warnings | (a) errors only, (b) also non-fatal notes: contacts with no company, events of a type the model has no rule for, titles that matched no band | **(b)**, printed after `ok`, never changing the exit code. They are what an analyst wants to know before trusting a score |

## 6. Risks in this phase

| Risk | Mitigation |
|---|---|
| A worked example and the engine disagree | Stop, derive both by hand, fix the wrong side in the open. The independent review reproduced WE-01 to WE-34 from the PRD alone, so a mismatch is more likely an engine bug or a PRD ambiguity than a wrong value |
| pydantic quietly coerces `10.0` or `"10"` to an integer | `strict=True` on every model, and WE-36 as the standing test |
| PyYAML reads `yes`, `on` or `1e3` as something unexpected | The loader checks types after `safe_load`; a test feeds each |
| `str.lower()` on non-ASCII titles | Words are runs of ASCII letters and digits after lower-casing, so other characters only ever separate words. A test with an accented title |
| A property test that never reaches the case it is about | The reach checks in section 3 |
| The PRD fixes made after the independent review introduced a new contradiction (they were not re-reviewed, D-017) | Phase 1 reads the PRD end to end before step 4 and records anything it finds as a row before building |
