# scorebook: rules for Claude Code

scorebook is the Explainable Lead Scoring Lab: a deterministic Python command-line tool that scores leads from
HubSpot-shaped synthetic CSV files with a points model held as data, gives every score its reasons, backtests a
model with a time cut-off, compares two models and writes a static HTML report. A Lab Intelligence build-log
project by Shane LaBounty, written as a portfolio piece. Read these before doing anything:

1. `NEXT.md`: where the project is and what to do next.
2. `docs/scorebook/PRD.md`: the spec, the acceptance criteria and the 41 worked examples.
3. `docs/scorebook/DECISIONS.md`: decisions in force (D-001 onward). It outranks the PRD where they differ.
4. `docs/scorebook/IMPLEMENTATION_PLAN.md` and the phase plans (`PHASE-1-PLAN.md` to `PHASE-5-PLAN.md`). All
   five are built and no phase is open; `NEXT.md` says so if that changes.
5. `fixtures/README.md`: the golden case format.

## Honesty rules (never break these)

- **Synthetic data only.** Every person, company, deal and event is invented. Addresses are under
  `example.com`. No real company name, no real person, no real export. Never read Shane's HubSpot portal or
  any other account: the data is the CSV files in this repository.
- **No network, ever.** The package opens no connection, reads no environment variable and calls no API. No
  live model call, no API key, no `.env` file, no connector: not locally, not in CI, not in a test.
- **Not deployed.** Never write that scorebook is live, launched, shipped, deployed or in production, or that
  it has customers or users. Never deploy it, host it or create an account for it.
- **No invented numbers.** No statistics, benchmarks, conversion rates, lift figures, accuracy claims or
  testimonials. A number in this repository is either computed by code in this repository, derived by hand in
  the PRD and labelled as such, or labelled illustrative.
- **Backtest results describe synthetic data only**, and say so wherever they are shown: terminal, JSON, HTML,
  README, pull request. Never write that a model "predicts", "works" or is "better".
- **Weights are illustrative.** The models in `fixtures/models/` are invented for the examples. Never present
  one as a recommendation.
- **Column names are shaped like HubSpot's, not copied from it.** Never claim scorebook reads a real HubSpot
  export unchanged.
- Never name PMI. Never use a "26 to 3" figure.
- Report what happened. If a test fails or a step was skipped, say so with the output. "Not verified" is a
  normal section of every pull request.

## Engineering rules

- Python 3.12, `src/` layout, uv, pydantic v2, typer, pytest, hypothesis, ruff, mypy `--strict`. Versions are
  pinned in `pyproject.toml` (copied from Switchyard's, which copied Yardstick's; D-002). Do not bump a pin or
  add a dependency without a `DECISIONS.md` row.
- **Points are integers.** No float in any score, reason, rate or model value. Decay is carried in hundredths
  of a point and truncated once per rule (PRD 7.3). Rates are fractions first, then integer basis points
  (PRD 3.1).
- **Time is passed in.** Every scoring command takes `--as-of` or `--cutoff`. No `time.time()`,
  `datetime.now()` or `date.today()` in `src/`. Only `clock.py` imports a time library.
- **Deterministic.** No randomness in `src/`. Iterate in a defined order. Input row order never matters. The
  same inputs give byte-identical outputs. Synthetic data is checked in as files; a generator, if one is ever
  written, lives outside `src/` and uses a fixed seed.
- **The model is data.** No weight, cap, threshold, band, word list or decay percentage in `src/`.
- **The reasons add up.** Every score equals the sum of its reasons' points (SB-02). Never ship a score
  without its reasons.
- **The future stays out.** Nothing dated after `as_of` reaches a score, a reason, a gap or a count. Deals and
  `lifecyclestage` never feed a score (PRD 8.5, SB-04, SB-07).
- The worked examples in PRD section 13 are a contract. If code and a worked example disagree, stop and work
  out which is wrong. If the PRD is wrong, fix the PRD in the same pull request, add a `DECISIONS.md` row that
  says what changed and why, and say so in the pull request body. Never edit an expected value just to make a
  test pass.
- Gates before any pull request update: `uv sync --locked`, `uv run ruff check .`,
  `uv run ruff format --check .`, `uv run mypy`, `uv run pytest`. If a gate fails, fix the cause or stop and
  report. Never loosen a gate, skip a test or delete an assertion to get green.

## Working rules

- `main` gets no direct commits. Work on a branch (`phase-N`), open one **draft** pull request, never
  force-push. Merge if green (D-018): when every condition there holds, mark it ready and merge it with a
  merge commit; otherwise leave it for Shane.
- When a decision is needed and Shane is not there: take the most reasonable option, add the next numbered row
  to `docs/scorebook/DECISIONS.md` (problem, options, decision, how to change it), repeat it in the pull
  request body, and keep going. Stop only for something that cannot be undone and could reasonably go either
  way. Rows are never edited, renumbered or deleted; a reversed decision gets a new row naming the old one.
- Stay inside the current phase. Do not start the next one. Write the next phase's plan at the gate and stop.
- **Decisions made in chat:** when Shane decides something outside this repo, the next session records it in
  `docs/scorebook/DECISIONS.md` (who, when, the options) before building on it. A question already answered
  there is not asked again.
- Small commits that name their files (never `git add -A`).
- Update `NEXT.md` at the end of every run: what was built, gate results with real output, what is open, and
  Shane's hand steps, each starting "You:".
- Plain language in docs and pull requests. Say what a thing does, then how.

## Cross-repo rules (Shane's, all build-log repos)

- Never call Notion, Stripe or Postman from unattended runs. scorebook calls no connector at all: GitHub
  through the `gh` CLI REST API is the only outside service a run touches.
- Cloud builds of LLM phases use a fake model and a template fallback, no API key. scorebook has no LLM phase.
- No invented numbers, metrics or testimonials. Briefs and pull requests carry an "At a glance" block: who it
  is for, what was decided and what was left out, the complete journey, why someone comes back in week three,
  and design.
- Build-log repos are public by default; every repo is on the Nightly PR merge loop scan list. scorebook's
  listing there is unverified: nothing in this repository records it.

## How scorebook fits with its siblings

[Yardstick](https://github.com/shanelabountyai/yardstick) measures answer quality.
[Switchyard](https://github.com/shanelabountyai/switchyard) governs model spend and reliability. scorebook is
about a different kind of model, a lead score, and makes the same promise the other two make: every number
can be traced to where it came from. It shares their toolchain and nothing else; it imports neither.

## Morning pickup (after an overnight cloud run)

1. Read the run's PR and the top section of `NEXT.md`: what was built, decided and left open, and the gate
   output.
2. **Clean, green, no open questions:** nothing to do; merge-if-green handles it (D-018). No need to pull it
   down.
3. **Needs judgment, checks failed, or it touches deploy or secrets:** pick it up locally. `git fetch`, check
   out the PR branch in VS Code, start Claude Code. It reads this file and `NEXT.md`, so it continues on the
   same branch and PR.
4. Make the decisions in that local session, not in chat, and record each one in
   `docs/scorebook/DECISIONS.md` so tonight's run builds on it.
