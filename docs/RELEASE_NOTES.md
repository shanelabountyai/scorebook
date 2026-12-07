# Release notes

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

### Closure artifacts

- Exec brief: [scorebook in Brief](https://claude.ai/artifact/Wj4zWVjZrzVKUhjEmCSEAD) (a Claude Doc, private until
  shared), written 2026-12-07 from commit `99aa499` and a fresh gate run (351 passed).
- LinkedIn drafts: posts 193 (MarTech, "The easiest way to check a lead score is also the one that lies to you")
  and 194 (Impact, "A lead with no closed deal hasn't lost") in the
  [Lab Intelligence Ledger](https://claude.ai/artifact/Ai5xKScgT2sWtqXRQ1ZA8i), queued last. Not posted.
