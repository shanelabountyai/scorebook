# Fixtures

Everything in this folder is **synthetic and illustrative**. The people, companies, deals and events are
invented. The weights, caps, thresholds and decay percentages in the model files are made up so the examples
are easy to follow. None of it describes a real funnel, a real team's scoring model or a real HubSpot portal.

**Status: the Phase 1 files exist** (the data set, both models, `invalid/`, and cases `s01` to `s03` and `r01`
to `r03`). Phase 2 added the `backtest` and `compare` cases (`b01`, `b02`, `c01`), the `train` case `t01`, the
worked logistic data set and spec, and the seeded 300-contact data set with its spec and trained model.

## Files (from Phase 1)

| Path | What it is |
|---|---|
| `datasets/illustrative-12/contacts.csv`, `companies.csv`, `deals.csv`, `events.csv` | The four tables of PRD section 5, value for value. A test parses the PRD tables and compares |
| `datasets/illustrative-12/dataset.yaml` | `id`, `synthetic: true`, `description` (PRD 4.5) |
| `models/illustrative-model-a.yaml` | Model A, PRD 6.1. First line: `# ILLUSTRATIVE. Invented weights for the worked examples. Not a recommendation.` |
| `models/illustrative-model-b.yaml` | Model B, PRD 6.5. Same first line |
| `invalid/` | Deliberately broken copies for the refusal cases: one file per case, differing from the valid file in exactly the way the case names |
| `invalid/bad-rows/` | A full copy of the data set with two bad cells (WE-37) |
| `datasets/logistic-worked/`, `models/worked-logistic-spec.yaml` | The data and spec of PRD 13.6 (WE-38 to WE-41) |
| `datasets/synthetic-300/` | Written by `tools/generate_dataset.py`, seed 20261207 (D-051). Do not edit by hand; a test regenerates and compares |
| `models/illustrative-logistic-spec.yaml` | A logistic spec over model A's features (D-054). No weights |
| `models/trained-logistic-a.yaml` | What `scorebook train` writes from that spec on `synthetic-300` at 2026-09-01, window 90. A test retrains and compares |
| `cases/NNN-name.yaml` | One golden case each |

## Golden cases

A case is: which files, which command, which clock, and the exact result expected. The golden test runs the
case and compares every expected value. `scorebook check <case>` does the same from the command line and exits
1 on any difference.

The loader has **no defaults**. A case writes out everything it expects: a result lists all of its reasons and
all of its gaps, in order. A reason or gap that is produced and not listed is a mismatch, and so is one that
is listed and not produced.
Within one reason or gap, each key the case names is compared and keys it does not name are not; engagement
keys such as `hundredths` are read from the reason's `detail` (D-034).

| Case | Kind | Worked examples | Phase | What it shows |
|---|---|---|---|---|
| `s01-model-a-at-s` | `score` | WE-01 to WE-07, WE-09 to WE-13 | 1 | Both category caps, a rule cap, expiry, the floor, bucket edges to the second, a blank title, no company, an event after `as_of` left out, a contact created after `as_of` left out |
| `s02-model-a-later` | `score` | WE-08 | 1 | The same contact nine and a half days later |
| `s03-model-b-at-s` | `score` | WE-14 to WE-18 | 1 | A second model over the same rows; events with no rule become a gap |
| `r01-lifecyclestage-field` | `reject` | WE-35 | 1 | A model that tries to score an outcome field |
| `r02-float-points` | `reject` | WE-36 | 1 | A model with `points: 2.5` |
| `r03-bad-rows` | `reject` | WE-37 | 1 | Two bad cells in two files, both reported in one run |
| `b01-model-a-backtest` | `backtest` | WE-19 to WE-25, WE-30 | 2 | Population, labels, window edges, by-grade, hot threshold, pair ordering |
| `b02-model-b-backtest` | `backtest` | WE-26 to WE-29 | 2 | A tie in the ranking, an empty grade shown as `n/a` |
| `c01-a-versus-b` | `compare` | WE-31 to WE-34 | 2 | Deltas, grade movement, hot under one model only, reason difference |
| `t01-logistic-worked` | `train` | WE-38 to WE-41 | 2 | Rows and features at `F`, three iterations, points, one contact's reasons under the trained model |

### Kind `score`

```yaml
id: s01-model-a-at-s
kind: score
synthetic: true
description: Model A over the illustrative data set at S.
dataset: ../datasets/illustrative-12
model: ../models/illustrative-model-a.yaml
as_of: "2026-09-01T00:00:00Z"
covers: [WE-01, WE-02, WE-03, WE-04, WE-05, WE-06, WE-07, WE-09, WE-10, WE-11, WE-12, WE-13]
expect:
  result_count: 11
  absent: [K08]                # ids that must not appear anywhere in the output (WE-09)
  absent_events: [E029, E030]  # event ids that must not appear anywhere in the output (WE-07)
  results:
    - we: WE-04
      contact_id: K04
      score: 40
      grade: C
      fit: 40
      engagement: 0
      reasons:
        - {id: seniority-exec, kind: fit, points: 25, sources: ["contacts.csv#K04.jobtitle", "model-a#seniority-exec"]}
        - {id: size-2000-plus, kind: fit, points: 5, sources: ["companies.csv#C02.numberofemployees", "model-a#size-2000-plus"]}
        - {id: industry-target, kind: fit, points: 10, sources: ["companies.csv#C02.industry", "model-a#industry-target"]}
        - id: eng-click
          kind: engagement
          points: 3
          hundredths: 300
          uncapped: 3
          cap: 9
          expired: 0
          events: [{id: E023, age_days: 3, percent: 100}]
          sources: ["events.csv#E023", "model-a#eng-click"]
        - id: eng-unsubscribe
          kind: engagement
          points: -15
          hundredths: -1500
          uncapped: -15
          cap: -15
          expired: 0
          events: [{id: E022, age_days: 200, percent: 100}]
          sources: ["events.csv#E022", "model-a#eng-unsubscribe"]
        - {id: engagement-floor, kind: adjustment, points: 12, raw: -12, held_at: 0, sources: ["model-a#engagement"]}
      gaps:
        - {attribute: country, why: no_band_matched}
    # ... one entry per result, eleven in all, in any order; the test matches them by contact_id
```

Every integer in a case file is a YAML integer. The case loader rejects a float anywhere, the same way the
model loader does.

### Kind `reject`

```yaml
id: r02-float-points
kind: reject
synthetic: true
description: Model A with points 2.5 on eng-click.
dataset: ../datasets/illustrative-12
model: ../invalid/model-a-float-points.yaml
as_of: "2026-09-01T00:00:00Z"
covers: [WE-36]
expect:
  exit_code: 2
  errors:                       # every error, in the order they are reported
    - {file: model-a-float-points.yaml, where: "engagement.rules[4].points", code: integer_required}
  no_results: true
```

For a bad CSV cell, `where` is replaced by `line` (the header is line 1) and `column`. The closed list of error
codes is settled in Phase 1 (`PHASE-1-PLAN.md`, question P1-Q4).

### Kind `backtest` (Phase 2)

The keys are fixed by D-044. A case gives `model`, `cutoff` and `window_days`, and no `as_of`. Under `expect`
every key below is required; lists compare one to one, in order, and within an entry each named key is compared.

```yaml
id: b01-model-a-backtest
kind: backtest
synthetic: true
description: Model A backtested at S with a 90-day window. Invented records; says nothing about any real funnel.
dataset: ../datasets/illustrative-12
model: ../models/illustrative-model-a.yaml
cutoff: "2026-09-01T00:00:00Z"
window_days: 90
covers: [WE-19, WE-20, WE-21, WE-22, WE-23, WE-24, WE-25, WE-30]
expect:
  window_end: "2026-11-30T00:00:00Z"
  contacts_in_file: 12
  population: 10
  excluded:
    - {contact_id: K06, why: decided_before_cutoff, deals: [D06]}
    - {contact_id: K08, why: created_after_cutoff, deals: []}
  ranked:
    - {rank: 1, contact_id: K01, score: 100, grade: A, label: won, deals: [D01]}
    # ... every population contact, in ranked order
  by_grade:
    - {grade: A, contacts: 2, won: 2, lost: 0, no_outcome: 0, win_rate: "100.00%"}
    # ... every grade of the model, highest first, empty ones included
  overall: {won: 5, lost: 3, win_rate: "62.50%"}
  hot: {threshold: 50, hot_won: 4, hot_lost: 1, not_hot_won: 1, not_hot_lost: 2,
        hot_that_won: "80.00%", won_that_were_hot: "80.00%"}
  pairs: {total: 15, in_order: 14, out_of_order: 1, tied: 0, percent: "93.33%"}
```

### Kind `compare` (Phase 2)

A case gives `model_a`, `model_b`, `cutoff` and `window_days`. Under `expect`: `deltas` (contact id to
`[score_a, score_b, delta]`, in output order, compared as an ordered list), `grade_movement` (entries
`{from, to, count, contacts}`), `hot_only_a` and `hot_only_b` (entries `{contact_id, label}`), and, optionally,
`reason_difference`: contact id to rows `[id, points under A, points under B, difference]`, `null` for a reason
one model does not produce. The runner also checks that each listed contact's differences add up to its delta.

## Rules for changing a fixture

- Expected values come from the PRD's worked examples, derived by hand. If the engine disagrees with a case,
  stop and work out which is wrong (`CLAUDE.md`). Never edit an expected value to make a test pass.
- A change to a data file or a model file is a change to PRD section 5 or 6 first, with a `DECISIONS.md` row,
  and every worked example that reads the changed value is re-derived in the same pull request.
- New cases are welcome. They need an entry in the table above and, if they assert a number, a worked
  derivation in the PRD or in the case file's `description`.

### Kind `train` (D-055)

Keys `model` (the spec), `cutoff`, `window_days` and `as_of`, all required. `expect` holds every one of: `won`
and `lost` (contact ids, in id order), `excluded` (as in `backtest`), `features` (by contact id: intercept,
then each band and rule in spec order, in hundredths), `intercept`, `coefficients` and `points` (by feature id,
in spec order), and `results` (scored under the trained model at `as_of`, in the form of kind `score`).
