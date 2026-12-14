# scorebook demo: one lead from CSV rows to score to report

Every record is invented, every weight is illustrative, and scorebook is not deployed: it reads files and
writes files on this laptop.

Run every command from the repository root. The output of all of them is checked in at
[`examples/demo-transcript.txt`](../examples/demo-transcript.txt), and a test runs the commands on this page and
compares.

## 0. Setup

```sh
git clone https://github.com/shanelabountyai/scorebook
cd scorebook
uv sync --locked
```

`uv sync` needs the network once. Nothing after it does.

## 1. The rows

```sh
grep K04 fixtures/datasets/illustrative-12/contacts.csv
grep C02 fixtures/datasets/illustrative-12/companies.csv
grep K04 fixtures/datasets/illustrative-12/events.csv
grep K04 fixtures/datasets/illustrative-12/deals.csv
```

**Say:** four CSV files, shaped like a CRM export and made up by hand. K04 is a Chief Revenue Officer who
unsubscribed in February and clicked an email in August. The deal row closes after the date we will score at.

```sh
uv run scorebook validate --data fixtures/datasets/illustrative-12 --model fixtures/models/illustrative-model-a.yaml
```

**Say:** a bad row stops the run and names the file, line and column. The notes list what matched nothing.

## 2. The score, and why

```sh
uv run scorebook explain K04 --data fixtures/datasets/illustrative-12 --model fixtures/models/illustrative-model-a.yaml --as-of 2026-09-01T00:00:00Z
```

```text
K04  Lucian Aberforth  score 40  grade C  (fit 40 + engagement 0)  model-a as of 2026-09-01T00:00:00Z
```

**Say:** the reasons add up to the score, floor included: the unsubscribe takes engagement below zero and a
`+12` line holds it at zero, in the open. Each line names the cell or row it came from. The deal is not a
reason and cannot be: deals never reach the scoring function.

## 3. Change one weight

The model is a file. Edit a copy: an executive title is worth 15 instead of 25.

```sh
mkdir -p out
sed 's/op: has_words, points: 25,/op: has_words, points: 15,/' fixtures/models/illustrative-model-a.yaml > out/model-a-edited.yaml
uv run scorebook explain K04 --data fixtures/datasets/illustrative-12 --model out/model-a-edited.yaml --as-of 2026-09-01T00:00:00Z
```

```text
K04  Lucian Aberforth  score 30  grade C  (fit 30 + engagement 0)  model-a as of 2026-09-01T00:00:00Z
```

**Say:** no code changed. Ten points off the weight, ten off the score.

## 4. Move the date

```sh
uv run scorebook score --data fixtures/datasets/illustrative-12 --model fixtures/models/illustrative-model-a.yaml --as-of 2026-09-01T00:00:00Z
uv run scorebook score --data fixtures/datasets/illustrative-12 --model fixtures/models/illustrative-model-a.yaml --as-of 2026-09-22T00:00:00Z
```

**Say:** the time is an argument, never the clock. Three weeks later K10 has gone from 55 (B) to 49 (C) because
its events aged into a smaller bucket, and one more contact exists to be scored.

## 5. Backtest

```sh
uv run scorebook backtest --data fixtures/datasets/illustrative-12 --model fixtures/models/illustrative-model-a.yaml --cutoff 2026-09-01T00:00:00Z
```

**Say:** score as of the cut-off, then read what closed in the next 90 days. Every rate shows its fraction
first, and the two limits print every time. These figures come from ten invented contacts: they show the
arithmetic, not anything about a funnel.

## 6. Compare two models

```sh
uv run scorebook compare --data fixtures/datasets/illustrative-12 --model fixtures/models/illustrative-model-a.yaml --model-b fixtures/models/illustrative-model-b.yaml --cutoff 2026-09-01T00:00:00Z --contact K04
```

**Say:** who moves, from which grade to which, and for K04 the reason-by-reason difference that adds up to the
change. scorebook does not name a preferred model.

## 7. The report

```sh
uv run scorebook report --data fixtures/datasets/illustrative-12 --model fixtures/models/illustrative-model-a.yaml --model-b fixtures/models/illustrative-model-b.yaml --cutoff 2026-09-01T00:00:00Z --out out/demo-report
```

Open `out/demo-report/index.html` in a browser (macOS: `open out/demo-report/index.html`), then the lead list, then K04.

**Say:** static HTML, no JavaScript, and every number names its source. K04 is the same lead as step 2.

## What to concede before you are asked

- All data is invented and all weights are illustrative. No figure here says anything about a real funnel.
- Column names are shaped like HubSpot's; scorebook has not been run against a real export.
- A backtest reads properties as they were exported, so a title edited after the cut-off leaks in. The output
  says so; the files cannot show it.
- The logistic model is trained weights scored like a points model, not an exact logistic regression (D-050).
- `train` learns from 39 won-or-lost rows of invented data (`Rows 39: won 16, lost 23`), far too few for the
  signs of its weights to mean anything (D-054). A negative weight on a manager title is noise, not a finding.
- Not deployed, no users, no write-back, no deal value, no account-level scoring.
- The report pages are checked by tests; no screen reader pass has been done.

## Troubleshooting

| What you see | Why | Do |
|---|---|---|
| `command not found: uv` (zsh) or `uv: command not found` (bash) | uv is not installed | install uv, then `uv sync --locked` |
| `uv sync` fails to download | the first sync needs the network | connect once, sync, then disconnect |
| `missing_file` or `data folder not found` from scorebook, or `No such file or directory` from `grep` or `sed` | not at the repository root | `cd scorebook` |
| `Missing option '--as-of'` | scoring never reads the clock | pass `--as-of` (or `--cutoff`) |
| `error: no result for K08 at 2026-09-01T00:00:00Z: K08 was created at 2026-09-05T09:00:00Z; use a later time` | K08 was created after that date | use a later `--as-of` |
| `logistic-a was trained on synthetic-300 and is shown only on it, not on illustrative-12` | a trained model is tied to its data set | use `--data fixtures/datasets/synthetic-300` |
| `error: --out out/demo-report must not exist or be an empty folder` | step 7 already ran once | `rm -r out/demo-report`, or pass another `--out` |
