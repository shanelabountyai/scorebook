# Release notes

## After 0.1.0: Phase 5, report polish and accessibility (2026-12-07)

The version number did not change. Decisions D-063 to D-066.

- Report tables scroll inside their own frame, so a page needs no sideways scroll at phone width (checked at
  390px in headless Chrome; a screen reader was not tried).
- Every page has `header`, `nav` and `main`, a skip link and a visible focus outline.
- The score comes first on a lead page, and numbers are right-aligned.
- Each model page has its own title (D-064). The index lists the pages first, with names and scores. The index and
  leads pages name K08 as created after the cut-off.
- The line `report` prints is lower-case, like every other command's.

## 0.1.0 (2026-12-07)

scorebook is a command-line lab for explainable lead scoring on synthetic data. Every record is invented, every
weight is illustrative, and it is not deployed.

### What is in it

- `validate`, `score`, `explain`, `check`: a points model held as a data file, integer decay, and reasons that
  add up to every score.
- `backtest` and `compare`: a time cut-off, six leakage rules plus one for training, and a side-by-side of two
  models.
- `train`: trained weights, scored like a points model, on a 300-contact data set from a seeded generator.
- `report`: static HTML with a source reference on every number.
- A [demo script](DEMO.md) and checked-in transcripts of its commands.

### Known gaps

- Column names are shaped like HubSpot's and were not checked against a real export.
- Properties have no history, so an edit after a cut-off leaks into a backtest. The output says so.
- The logistic model is not an exact logistic regression (D-050).
- Backtest figures describe the invented data and nothing else.
- Report pages were not read with a screen reader. Windows was not tried.
- WE-38 to WE-41 have no independent hand derivation in the PRD's own review (PRD section 13), though the Phase 2
  reviewer re-derived them (D-056).

### Cost review (2026-12-07)

| Thing that could bill | State | Decision |
|---|---|---|
| GitHub Actions | `ci.yml` runs on push and pull request, no `schedule`; the repository is public | keep |
| Crons, uptime pings, databases, storage | none in the repository | nothing to turn off |
| Hosting and auto-deploys | not deployed; no hosting config in the repository | nothing to turn off |
| Model calls and API keys | none (no network, no `.env`) | nothing to turn off |

Baseline: no billable resource. Nothing was slowed or turned off, so there is no restore note.

### Closure documents

The exec brief and the LinkedIn drafts are not linked from here: they are private until Shane shares them. Their
links are in [`NEXT.md`](../NEXT.md) (D-070).
