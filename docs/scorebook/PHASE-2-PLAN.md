# scorebook: Phase 2 plan (backtest, comparison, logistic model, larger data set)

Scope: PRD sections 8 and 9, the backtest and compare parts of section 11, SB-04 in its backtest form, worked
examples WE-19 to WE-34, and, by Shane's decisions of 2026-12-07, **a standard-library logistic regression
(D-024)** and **a seeded larger synthetic data set (D-026)**. No HTML. Branch `phase-2` from `main` once the
Phase 1 pull request has merged, otherwise from `phase-1`. One draft pull request; merge if green (D-018).

Done means: CI green; WE-19 to WE-34 reproduced by golden tests with no expected value edited; L-1 to L-6 and
the new L-7 each named by a test; the logistic model built to the specification in section 4 below, with its
own hand-derived worked examples; the larger data set generated and committed; `PHASE-3-PLAN.md` written.

**Built 2026-12-07** (pull requests #3 and #4, merge commits `8892531` and `9403312`). Before the five-lens fix (D-067) this line said the plan was
not started.

## 1. What Phase 1 leaves in place

`score_all(contacts, companies, events, model, as_of)` is the only scoring path, and it is never given the
deals. Phase 2 adds outcome labelling beside it, never inside it: a backtest calls `score_all` at the cut-off,
which is what SB-04's backtest form checks. Results, reasons and gaps are frozen dataclasses with `to_json()`;
the backtest and compare envelopes embed them unchanged.

## 2. Layout after Phase 2

```text
src/scorebook/
  outcomes.py     labels (PRD 8.2), population and exclusions (8.3), window_end
  rates.py        fraction then basis points, one round-half-up; "n/a" for a zero denominator (PRD 3.1)
  backtest.py     the PRD 8.4 figures; the two limits of 8.5 as fixed text
  compare.py      deltas, grade movement, hot under one model only, reason difference (PRD 9)
  logistic.py     the model file, integer training, integer scoring into reasons (section 4)
  cases.py        gains kinds backtest and compare
tools/
  generate_dataset.py   seeded generator, outside src/ (section 5)
fixtures/
  datasets/synthetic-300/    the generator's output, committed
  models/illustrative-logistic.yaml
  cases/b01-model-a-backtest  b02-model-b-backtest  c01-a-versus-b  l01..  (logistic cases)
```

## 3. Order of work

1. **`rates.py`** with table tests: 2 of 3 is `66.67%`, 0 of 0 is `n/a`, 5 of 8 is `62.50%`.
2. **`outcomes.py`.** Labels, population, exclusions with the deals behind each. Named tests for L-5 (decided
   before the cut-off) and L-6 (a deal one second after `window_end` does not count; one at `window_end` does).
3. **`backtest.py` and `scorebook backtest`** (text and `--json`). The envelope's keys are fixed here, in the
   form `fixtures/README.md` sketches. Every output starts with the label line and the sentence `These figures
   describe invented records and say nothing about any real funnel.`, and prints both limits of PRD 8.5.
4. **Cases `b01` and `b02`**, values copied by hand from WE-19 to WE-30.
5. **`compare.py` and `scorebook compare`** with `--as-of`, `--cutoff` and `--contact`. Case `c01` from WE-31 to
   WE-34. A test greps every compare output for `better`, `worse`, `winner`, `best` (AC-C2).
6. **Leakage tests** L-1 to L-6 by name, and SB-04's backtest form: each population contact's result object in
   a backtest equals the one from `score --as-of <cutoff>`, byte for byte.
7. **The larger data set** (section 5): specify, add the `DECISIONS.md` row, write the generator, commit its
   output, and a test that re-runs the generator and diffs.
8. **The logistic model** (section 4): add its worked examples to the PRD first, derived by hand on a tiny
   training set, then build to them.
9. **`PHASE-3-PLAN.md`**, `NEXT.md`, the pull request. Stop.

## 4. The logistic model, specified before it is built (E2-4, D-024)

What D-024 fixes: standard library only; trained only on rows known at the cut-off; coefficients scaled to
integers so every score still breaks down into reasons; byte-identical output; trained and shown on the larger
set, never on the 12-contact golden set; `compare` names no winner.

**Model file.** `kind: logistic`, the same `illustrative`, `hot_threshold` and `grades` keys as a points
model, a `features` list and a `training` block. A feature is either a **band** (same fields, ops and
allowlist as PRD 6.2: 1 when it matches, else 0) or an **event count** (the number of events of one type known
at `as_of`, decayed by the file's bucket table, in hundredths). No weights in the file; training writes them.

**Training window and the new leakage rule L-7.** For a backtest at cut-off `T` with window `W`, training
uses cut-off `T - W`: features are computed at `T - W`, and labels come from deals closing in
`(T - W, T]`. **L-7: no deal closing after `T`, and no event after `T - W`, reaches training.** A named test
adds such rows and shows the trained coefficients do not change.

**Arithmetic.** Integers throughout, so SB-03 holds unchanged. Gradient descent in fixed point (values scaled
by 1,000,000), a fixed number of iterations and a fixed L2 penalty from the `training` block, rows in id
order, and a piecewise-linear integer approximation of the sigmoid whose breakpoints are in the file. The
same file and rows give the same coefficients on any machine.

**Scoring into reasons.** Each coefficient becomes integer points (`coefficient × scale // 1,000,000`, scale
in the file). A contact's score is the intercept reason plus one reason per non-zero feature, held between 0
and a `cap` with an adjustment reason, so SB-02 and `explain` work as they do for points models.

**Worked examples.** Before any code: a training set of about six rows, two features, three iterations, worked
by hand in the PRD to the coefficients, the points and one contact's reasons. They become the logistic golden
case. Values on the larger set are computed by code and labelled as such; they are not worked examples.

## 5. The larger data set (D-026)

`tools/generate_dataset.py`, outside `src/`, `random.Random(<fixed seed>)` (randomness is allowed in `tools/`,
never in `src/`). About 300 contacts, 60 companies, the deals and events that follow from them, every name
invented and every address under `example.com`, `synthetic: true`. The generator's hidden rule for who wins
is written in the generator, labelled invented, and printed in the data set's `description`, so no one can
read the backtest on it as evidence. Its output is committed under `fixtures/datasets/synthetic-300/`; a test
re-runs the generator and diffs. The 12-contact set stays the golden set.

## 6. Exit criteria

| # | Criterion | Evidence |
|---|---|---|
| P2-1 | The five gate commands exit 0 locally and CI is green on the pull request head | `NEXT.md` |
| P2-2 | WE-19 to WE-34 reproduced: every count, label, deal id and percentage string | cases `b01`, `b02`, `c01` |
| P2-3 | L-1 to L-7 each have a named test; SB-04 holds for the backtest | `tests/invariants/`, `tests/test_outcomes.py` |
| P2-4 | AC-B1 to AC-B3, AC-C1, AC-C2 named in test docstrings | the acceptance-id test, extended |
| P2-5 | The logistic model matches section 4 and its PRD worked examples | the logistic golden case |
| P2-6 | The larger data set is reproducible from the generator | the regenerate-and-diff test |
| P2-7 | No HTML code exists | review of the diff |
| P2-8 | `PHASE-3-PLAN.md` written; `NEXT.md` updated | the files |

## 7. Decisions for Shane (Phase 2)

Each has a default the phase builds. None blocks the start of steps 1 to 6.

| # | Question | Options | Recommended default |
|---|---|---|---|
| P2-Q1 | Arithmetic for training | (a) fixed-point integers with a piecewise-linear sigmoid, (b) exact `fractions.Fraction`, (c) floats inside training only, with an exception row | **(a)**. Keeps SB-03 whole and stays fast; (b) is exact but its numbers grow with every iteration |
| P2-Q2 | Features of the logistic model | (a) the same bands and event types as model A, as 0/1 and decayed counts, (b) a free list | **(a)**. A side-by-side with model A then compares weighting, not inputs |
| P2-Q3 | Training window | (a) `T - W` to `T`, as section 4, (b) everything closed by `T` | **(a)**. (b) trains on deals whose features were measured at the wrong time |
| P2-Q4 | Size and seed of the larger set | about 300 contacts, a fixed seed | **300 contacts, seed 20261207**. Large enough that every grade has decided contacts |
| P2-Q5 | `compare` with a logistic model on the 12-contact set | (a) refuse, (b) allow with a warning | **(a)**. D-024 says it is never shown on the golden set |
| P2-Q6 | Backtest and compare JSON key names | as `fixtures/README.md` sketches, or changed | **As sketched**, frozen by `b01`, `b02` and `c01` |

## 8. Risks

| Risk | Mitigation |
|---|---|
| A backtest worked example and the engine disagree | Stop, derive both by hand, fix the wrong side in the open (`CLAUDE.md`) |
| Integer training does not converge in a fixed number of steps, or converges to values that depend on row order | Rows in id order; iterations and step in the file; a test shuffles rows and checks identical coefficients |
| The larger set makes a model look good and someone reads it as evidence | The generator's rule is printed in the data set; every backtest output carries the synthetic sentence |
| Phase 2 is twice the size of Phase 1 | Steps 1 to 6 are the PRD's own Phase 2 and can ship as one pull request; 7 and 8 can be a second if the first runs long |
