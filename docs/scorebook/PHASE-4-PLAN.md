# scorebook: Phase 4 plan (demo and closeout)

Scope: IMPLEMENTATION_PLAN Phase 4, PRD section 18, AC-D1 and AC-D2. Branch `phase-4` from `main`, one draft
pull request, merge if green (D-018). Nothing is deployed. The larger data set already exists (D-026, D-051).

**This plan is not started.** Phase 3 stopped after writing it.

## 1. Order of work

1. **README quick start** from a fresh clone with only uv installed: validate, score, explain one lead,
   backtest, compare, report.
2. **`docs/DEMO.md`**: follow one lead (`K04`) from its CSV rows to its reasons to its report page; change one
   weight in a copy of model A and watch the score change; backtest; compare; open the report. What to concede
   before being asked, and a troubleshooting table.
3. **Transcripts** under `examples/` for every command and output the README and demo quote, regenerated and
   compared by a test (AC-D2).
4. **Run every command of the demo once** from a fresh clone, network off after `uv sync` (AC-D1).
5. **Release notes** (`docs/RELEASE_NOTES.md`), an independent review, `NEXT.md`, the pull request.
6. **Closure deliverables** from Shane's global rules: exec brief, LinkedIn drafts, cost review (expected: no
   cron, no database, no deploy, no model key). Record the artifact URLs in the release notes.

## 2. Exit criteria

| # | Criterion | Evidence |
|---|---|---|
| P4-1 | Five gate commands exit 0; CI green | `NEXT.md` |
| P4-2 | AC-D1: a fresh clone runs the demo offline | the transcript of that run |
| P4-3 | AC-D2: every quoted output is a committed transcript a test regenerates | the test |
| P4-4 | Independent review with no unfixed must-fix | the pull request |
| P4-5 | README, demo and release notes say synthetic, illustrative, not deployed | reading them |
