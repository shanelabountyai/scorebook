# scorebook

A lead score decides who sales calls first, and three questions about it are hard to answer: why is this lead
hot, did high scores close more often than low ones, and which leads move if someone changes the points?
scorebook answers them from files, and every score comes with the reasons that add up to it, like this one from
invented records:

```text
Synthetic data. Illustrative model.
K04  Lucian Aberforth  score 40  grade C  (fit 40 + engagement 0)  model-a as of 2026-09-01T00:00:00Z
  +25  Executive or director title      jobtitle "Chief Revenue Officer"             [contacts.csv#K04.jobtitle]
   +5  2000 or more employees           numberofemployees 3200                       [companies.csv#C02.numberofemployees]
  +10  Target industry                  industry FINANCIAL_SERVICES                  [companies.csv#C02.industry]
   +3  Email clicks                     1 event: E023 3 days old at 100%             [events.csv#E023]
  -15  Unsubscribed                     1 event: E022 200 days old, does not decay   [events.csv#E022]
  +12  Engagement cannot go below 0     raw -12, held at 0                           [model-a#engagement]
  ---
   40
  Not scored: country (no band matched)
```

## Scope and honesty

> **Status: Phases 0 to 5 built.** `validate`, `score`, `explain`, `backtest`, `compare`, `train`, `report` and
> `check` work. `train` turns a logistic spec into trained weights, scored like a points model (not an exact
> logistic regression, D-050), on a 300-contact data set written by a seeded generator. `report` writes static
> HTML; [an example from invented records](examples/report-illustrative-12/) is checked in. Not deployed.
>
> **Synthetic data only.** Every person, company, deal and event is invented. Addresses are under
> `example.com`. The column names are shaped like a HubSpot export's and were not copied from, or checked
> against, a real portal. scorebook never reads a real CRM.
>
> **Illustrative models.** Every weight, cap, threshold and decay percentage was chosen by hand so the examples
> are easy to follow, or, in the trained model, computed from invented records. None is a recommendation.
>
> **Backtest figures describe the invented data and nothing else.** They show that the arithmetic works. They
> say nothing about any real funnel, and scorebook never says a model predicts anything or is better than
> another.
>
> **No network, no API key, no model call.** The package opens no connection and reads no environment
> variable. **Not deployed.** It is a file-in, file-out tool that runs on a laptop; nobody is using it.

The Explainable Lead Scoring Lab: a deterministic Python command-line tool, built in six phases (0 to 5), that scores
leads from HubSpot-shaped CSV files with a points model held as data, gives every score the list of reasons
that add up to it, backtests a model against closed-won and closed-lost deals with a time cut-off, compares two
models side by side, and writes a static HTML report in which every number names its source.

A Lab Intelligence build-log project by Shane LaBounty, written as a portfolio piece. Its siblings are
[Yardstick](https://github.com/shanelabountyai/yardstick) (answer quality) and
[Switchyard](https://github.com/shanelabountyai/switchyard) (model spend and reliability).

## At a glance

| | |
|---|---|
| **Who it is for** | A marketing-ops analyst who wants the scoring model as a file they can read, diff and test before it ships. A sales leader who asks "why is this lead hot?" and wants the reasons, with points, that add up to the score. A RevOps owner who wants to see how each grade actually ended up, with the future kept out of the score |
| **What was decided** | Points are integers and the model is a data file. Decay is a bucket table; a rule's decayed total is truncated once. Every score equals the sum of its reasons, caps and floors included. A backtest scores at a cut-off and labels by what closed in the next 90 days. Deals and `lifecyclestage` can never be scored. Rates are shown as a fraction first. The seventeen questions for Shane in PRD section 17 were decided (D-023 to D-027); every call is a row in [`docs/scorebook/DECISIONS.md`](docs/scorebook/DECISIONS.md) |
| **What was left out** | A real portal or any API. A machine-learning library: the logistic model is trained in integers with the standard library and scored as a points model (D-024, D-050). Property history, so edited properties can still leak into a backtest, and the output says so. Deal value, account-level scoring, writing scores back, deployment, any performance or accuracy claim (PRD section 15) |
| **The complete journey** | Four CSV files and a model file go in. Each contact gets fit points from bands and engagement points from decayed events, held within caps, with a reason per contribution. `explain` prints one lead's reasons. `backtest` re-scores at a cut-off and counts won and lost by grade. `compare` puts a second model beside the first and lists who moved and why. `report` writes it all as static HTML with a source on every number |
| **Why someone comes back in week three** | Design intent, not usage: scores decay, so the same lead scored three weeks later has different reasons, and the analyst re-runs with a new `--as-of` to see who cooled off. And once a weight change is proposed, `compare` shows which leads move before anyone edits the real model |
| **Design** | Pure Python 3.12 with the clock passed in, no randomness and canonical JSON, so the same inputs give byte-identical output. Forty-one worked examples in the PRD, derived by hand, become golden tests. Ten invariants (SB-01 to SB-10), most as Hypothesis property tests. A static report with no JavaScript |

## Quick start

With only [uv](https://docs.astral.sh/uv/) installed. [`docs/DEMO.md`](docs/DEMO.md) is the walk-through.

```sh
git clone https://github.com/shanelabountyai/scorebook
cd scorebook
uv sync --locked
uv run scorebook explain K04 --data fixtures/datasets/illustrative-12 --model fixtures/models/illustrative-model-a.yaml --as-of 2026-09-01T00:00:00Z
mkdir -p out
uv run scorebook report   --data fixtures/datasets/illustrative-12 --model fixtures/models/illustrative-model-a.yaml --model-b fixtures/models/illustrative-model-b.yaml --cutoff 2026-09-01T00:00:00Z --out out/report
```

Then open `out/report/index.html` in a browser. `explain` prints the block at the top of this page; the report
puts every score, reason and backtest figure on static pages, each number with its source.

`uv sync --locked` needs the network once, to install the pinned packages (and Python 3.12 if uv does not find
it). After that nothing touches the network.

### More commands

```sh
uv run scorebook version
uv run scorebook validate --data fixtures/datasets/illustrative-12 --model fixtures/models/illustrative-model-a.yaml
uv run scorebook score    --data fixtures/datasets/illustrative-12 --model fixtures/models/illustrative-model-a.yaml --as-of 2026-09-01T00:00:00Z
uv run scorebook backtest --data fixtures/datasets/illustrative-12 --model fixtures/models/illustrative-model-a.yaml --cutoff 2026-09-01T00:00:00Z
uv run scorebook compare  --data fixtures/datasets/illustrative-12 --model fixtures/models/illustrative-model-a.yaml --model-b fixtures/models/illustrative-model-b.yaml --cutoff 2026-09-01T00:00:00Z --contact K10
uv run scorebook check fixtures/cases/s01-model-a-at-s.yaml
uv run scorebook train    --data fixtures/datasets/synthetic-300 --spec fixtures/models/illustrative-logistic-spec.yaml --cutoff 2026-09-01T00:00:00Z --out out/trained-logistic-a.yaml
uv run scorebook compare  --data fixtures/datasets/synthetic-300 --model fixtures/models/illustrative-model-a.yaml --model-b fixtures/models/trained-logistic-a.yaml --cutoff 2026-09-01T00:00:00Z
```

**A caution on `train`.** It learns from `Rows 39: won 16, lost 23` of invented data, which is far too few for
the signs of its weights to mean anything (D-054): read the negative points it gives `seniority-manager` (-21)
as noise, not a finding.

What these commands print is checked in at [`examples/readme-transcript.txt`](examples/readme-transcript.txt),
and a test runs them from this page and fails if the output drifts. The last `compare` reads the checked-in
trained model, byte-identical to the one `train` writes. `scorebook version` prints:

```text
scorebook 0.1.0
Synthetic data only. Illustrative models. Not deployed. No network, no model call.
```

Figures on the 300-contact data set describe the generator's invented
rule (printed in its `dataset.yaml`) and nothing else.

## Where to read

| File | What it is |
|---|---|
| [`docs/scorebook/PRD.md`](docs/scorebook/PRD.md) | The spec: the CSV contract, the model file, scoring and decay, the reasons format, the backtest and its leakage rules, the comparison, the report, 41 worked examples, acceptance criteria, non-goals, what was not verified, and 17 decisions for Shane |
| [`docs/scorebook/DECISIONS.md`](docs/scorebook/DECISIONS.md) | Every judgment call, numbered. Outranks the PRD |
| [`docs/scorebook/IMPLEMENTATION_PLAN.md`](docs/scorebook/IMPLEMENTATION_PLAN.md) | Phases 0 to 4 with exit criteria (Phase 5 was added later and has its own plan, below) |
| [`docs/scorebook/PHASE-1-PLAN.md`](docs/scorebook/PHASE-1-PLAN.md) | Phase 1, built: the pure scoring engine |
| [`docs/scorebook/PHASE-2-PLAN.md`](docs/scorebook/PHASE-2-PLAN.md) | Phase 2, built: backtest, comparison, the logistic model and the larger data set |
| [`docs/scorebook/PHASE-3-PLAN.md`](docs/scorebook/PHASE-3-PLAN.md) | Phase 3, built: the static HTML report |
| [`docs/scorebook/PHASE-4-PLAN.md`](docs/scorebook/PHASE-4-PLAN.md) | Phase 4, built: demo and closeout |
| [`docs/scorebook/PHASE-5-PLAN.md`](docs/scorebook/PHASE-5-PLAN.md) | Phase 5, built: report polish and accessibility |
| [`docs/DEMO.md`](docs/DEMO.md) | The demo script |
| [`docs/RELEASE_NOTES.md`](docs/RELEASE_NOTES.md) | What is in 0.1.0 and the known gaps |
| [`examples/`](examples/) | Output written by the CLI, checked for drift |
| [`fixtures/README.md`](fixtures/README.md) | The golden case format |
| [`NEXT.md`](NEXT.md) | Where the project is, the gate output, and Shane's next steps |
| [`CLAUDE.md`](CLAUDE.md) | Rules for Claude Code sessions in this repository |

## Development

```sh
uv sync --locked
uv run ruff check .
uv run ruff format --check .
uv run mypy
uv run pytest
```

All five must pass before a pull request is updated. CI runs the same five.
