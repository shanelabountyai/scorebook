# NEXT: scorebook

## ▶ 2026-12-07, chat with Shane: decisions answered

Shane answered all 25 decisions (PRD Q1 to Q17, Phase 1 P1-Q1 to P1-Q8) in chat. Recorded as D-023 to D-028. **Changes from the defaults:** Q1 a stdlib logistic regression in Phase 2 (D-024); Q14 MIT license, `LICENSE` added (D-025); Q15 the seeded larger data set moves to Phase 2 (D-026); Q16 the free-email rule lists real provider domains plus `freemail.example.com` (D-027). Phase 1 is unchanged and may start.

You: nothing more to answer before Phase 1.

## 2026-12-07: PRD, kickoff kit, Phase 0 scaffold and Phase 1 plan (unattended run, branch `kickoff`)

**scorebook is specified and scaffolded. No scoring code exists.** The PRD, the kickoff kit, the Phase 0 Python
scaffold and the Phase 1 plan are on branch `kickoff`, in one draft pull request against `main`. The run stopped
at the end of step 5 of its prompt and did not start Phase 1. **Nothing is deployed. All data is synthetic, all
models are illustrative, and the package makes no network call.**

### What was built

| Path | What it is |
|---|---|
| `docs/scorebook/PRD.md` | The spec: three readers, the four-file CSV contract, the illustrative data set (12 contacts, 5 companies, 11 deals, 48 events, all invented), two points models as YAML, scoring and decay, the reasons format, the backtest with six leakage rules and two stated limits, the comparison, the report, the CLI, ten invariants (SB-01 to SB-10), **37 worked examples**, acceptance criteria, non-goals, "Not verified", and **17 decisions for Shane** |
| `CLAUDE.md` | Honesty, engineering, working and cross-repo rules; morning pickup |
| `docs/scorebook/DECISIONS.md` | D-001 to D-022 |
| `docs/scorebook/IMPLEMENTATION_PLAN.md` | Phases 0 to 4 with exit criteria and risks |
| `docs/scorebook/PHASE-1-PLAN.md` | The pure scoring engine: layout, order of work, exit criteria P1-1 to P1-11, 8 more decisions for Shane |
| `README.md` | Scope-and-honesty block, At a glance, what exists today |
| `fixtures/README.md` | The golden case format (kinds `score`, `reject`, `backtest`, `compare`). No data files yet (D-015) |
| `pyproject.toml`, `uv.lock`, `.gitignore`, `.github/workflows/ci.yml` | The toolchain, copied from Switchyard because Yardstick was not readable (D-002) |
| `src/scorebook/__init__.py`, `cli.py` | The package and `scorebook version` |
| `tests/test_cli.py`, `tests/test_scaffold.py` | 6 tests: the stub CLI; version matches `pyproject.toml`; no network, randomness, subprocess or time import; no environment read |

### Gate (Phase 0), local, as printed

Run in the cloud session on 2026-12-07 with uv 0.11.32 and CPython 3.12.3, on the tree that was pushed.

```text
$ uv sync --locked
Resolved 28 packages in 5ms
Checked 27 packages in 1ms
exit 0
$ uv run ruff check .
All checks passed!
exit 0
$ uv run ruff format --check .
12 files already formatted
exit 0
$ uv run mypy
Success: no issues found in 5 source files
exit 0
$ uv run pytest
......                                                                   [100%]
6 passed in 0.25s
exit 0
$ uv run scorebook version
scorebook 0.1.0
Synthetic data only. Illustrative models. Not deployed. No network, no model call.
exit 0
```

(uv also printed a deprecation warning about the `UV_NATIVE_TLS` environment variable, which belongs to the
cloud session, on every command. It is left out above.)

### Gate, CI

Pull request: https://github.com/shanelabountyai/scorebook/pull/1 (draft, `kickoff` into `main`).

Polled the check runs of head `cd858cd` (the commit holding everything except this CI note) on 2026-12-07:

```text
check  completed  success  https://github.com/shanelabountyai/scorebook/actions/runs/47775207005   (push)
check  completed  success  https://github.com/shanelabountyai/scorebook/actions/runs/47775275508   (pull_request)
```

Both runs of the `check` job (uv sync --locked, ruff check, ruff format --check, mypy, pytest) succeeded on the
first push; nothing had to be fixed. This note was then committed on top, which starts CI once more on a
docs-only change; that last result is in the pull request body, not here.

### Exit criteria, Phase 0

| # | Met? | Evidence |
|---|---|---|
| E0-1 | met | The local gate above |
| E0-2 | met on `cd858cd` | "Gate, CI" above |
| E0-3 | met | `uv run scorebook version` above; `tests/test_cli.py` |
| E0-4 | met | `src/scorebook/` holds `__init__.py` and `cli.py` only |

### Decisions made in this run

D-001 to D-022 in `docs/scorebook/DECISIONS.md`. The ones that are not simply a PRD default:

- **D-001** `add_repo` was not offered; the repository was already in scope. `main` held one GitHub-created
  `README.md` (11 bytes), so the preflight condition held and the run went ahead.
- **D-002** Yardstick was not readable (HTTP 403 for this session). The Python setup was copied from
  Switchyard, which says it copied Yardstick's pins. Not verified against Yardstick itself.
- **D-011** The worked examples were derived by hand and recomputed by a throwaway script that is not
  committed.
- **D-015** The data set and models are written out in the PRD; Phase 1 turns them into files.
- **D-017** An independent reviewer, given only the PRD, reproduced WE-01 to WE-34 exactly and found 31 prose
  gaps (7 must-fix), none a wrong value. They were fixed; the fixes were not re-reviewed.
- **D-018** Merge if green, from the run's prompt. This run merged nothing.
- **D-021** `compare` never names a winner.

### What could not run or was not verified

- **`shanelabountyai/yardstick` could not be read**: `gh api repos/shanelabountyai/yardstick` returned HTTP
  403, "GitHub access to this repository is not enabled for this session". Its `CLAUDE.md`, `pyproject.toml`
  and workflows were not read. Switchyard's were read in full instead.
- The HubSpot-shaped column names were not checked against a real export or documentation. No connector was
  called.
- The invented names were not searched for real namesakes (no network lookup).
- The 37 worked examples have not been run through an engine, because none exists.
- The PRD fixes made after the review were not re-reviewed.
- Whether scorebook is on the nightly merge loop's scan list.

### Decisions for Shane

The full table, with options, is PRD section 17. Each default is in force until you change it.

1. **Q1 A second, statistical model?** Default: none; the comparison is between two points models. The
   alternative is a standard-library logistic regression with integer-scaled coefficients.
2. **Q2 Decay shape.** Default: a bucket table in the model file.
3. **Q3 Rounding.** Default: truncate toward zero, once per rule.
4. **Q4 Score scale.** Default: one number, 0 to 100, with letter grades.
5. **Q5 Who is in a backtest.** Default: contacts created by the cut-off, minus those whose deal had already
   closed.
6. **Q6 How a deal's outcome reaches a contact.** Default: only contacts listed on the deal.
7. **Q7 Contacts with no closed deal in the window.** Default: counted, left out of rates.
8. **Q8 Outcome window.** Default: 90 days.
9. **Q9 What "hot" means.** Default: score at or above a threshold in the model file (50).
10. **Q10 Properties edited after the cut-off.** Default: accept, and say so on every backtest.
11. **Q11 Timestamp format.** Default: `YYYY-MM-DDTHH:MM:SSZ` only.
12. **Q12 A bad row.** Default: the run fails and lists every bad row.
13. **Q13 Seniority from a job title.** Default: a whole-word list in the model file.
14. **Q14 License and build-log number.** Default: none stated.
15. **Q15 A larger synthetic data set for the demo.** Default: yes, in Phase 4, from a seeded generator outside
    `src/`.
16. **Q16 Stand-in for a free webmail domain.** Default: `freemail.example.com`.
17. **Q17 Merge policy.** Default: merge if green (D-018).

`PHASE-1-PLAN.md` section 5 has eight more (P1-Q1 to P1-Q8), none of which blocks the start of Phase 1.

### You:

- You: read PRD section 13 (the worked examples) first. They become the golden tests, so a value you
  disagree with is cheapest to change now.
- You: answer Q1 (a statistical second model or not). It is the one decision that changes the shape of
  Phase 2.
- You: skim Q5 to Q7. They decide what the backtest counts.
- You: compare `pyproject.toml` with Yardstick's, since this run could not (D-002). To let the next run read
  Yardstick, add it to the scheduled task's repositories.
- You: say whether you want a `LICENSE` (Q14).
- You: check that scorebook is on the nightly merge loop's scan list, if you want merge-if-green to apply.
- You: record any decision you make in chat as a row in `docs/scorebook/DECISIONS.md` in your next local
  session, before the Phase 1 run.

### Next run

Phase 1, from `docs/scorebook/PHASE-1-PLAN.md`: branch `phase-1` from `main` if the kickoff pull request has
merged, otherwise from `kickoff` (D-022).
