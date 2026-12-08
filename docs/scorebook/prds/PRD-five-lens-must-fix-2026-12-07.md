# PRD: five-lens must-fix, 2026-12-07 (stale status in the spec, CLAUDE.md and the phase plans)

Status: **approved and built in this pull request.** Shane approved "all must-fixes become PRDs + fixes" in chat
on 2026-12-07 at about 7:35 PM CT (as relayed by the scheduled task's prompt; recorded in D-067). Docs only: no
file under `src/`, `tests/`, `fixtures/` or `examples/` changes. Nothing is deployed. All data is synthetic and
every model is illustrative.

Source: `docs/reviews/FIVE-LENS-2026-12-07.md`, item 1, on branch `review/five-lens-2026-12-07` (pull request
#8, commit `7900ada`). The review read `main` at `164b810`. This PRD was checked against `main` at `a0836f6`,
which also holds Phase 5 (pull request #9) and P5-9 (pull request #10).

## 1. Problem

The README sends a reader to `docs/scorebook/PRD.md` first, and its ninth line said nothing was built. CLAUDE.md,
which every session reads first, gave the wrong count of worked examples and named Phase 1's plan as the current
one. Two phase plans said they were not started. All of it understates what exists; none of it over-claims. It
is still false, and the repository's own rule is that a wrong PRD gets fixed.

## 2. Evidence (lines as they were on `main` at `a0836f6`, before this change)

| Where | It said | What is true | How it was checked |
|---|---|---|---|
| `docs/scorebook/PRD.md:9-10` | "specified. The scoring engine, backtest, comparison and report are not built ... Phase 0 ... is the only code" | Phases 0 to 5 are merged (pull requests #1 to #6 and #9); eight commands besides `version` exist | `git log --merges`; `uv run scorebook --help` lists `validate`, `score`, `explain`, `backtest`, `compare`, `train`, `report`, `check` |
| `CLAUDE.md:9` | "the 37 worked examples" | 41 | `grep -c '^\| WE-[0-9]' docs/scorebook/PRD.md` prints `41`; PRD section 13 says "Forty-one worked examples" |
| `CLAUDE.md:11` | "the plan for the current phase (`PHASE-1-PLAN.md`)" | Five phase plans exist and all are built; `NEXT.md` says the project is closed | `ls docs/scorebook`; `NEXT.md` top section |
| `docs/scorebook/PHASE-1-PLAN.md:10` | "**This plan is not started.**" | Built; pull request #2 merged as `bb76df2` | `git log --merges` |
| `docs/scorebook/PHASE-2-PLAN.md:12` | "**This plan is not started.**" | Built; pull requests #3 and #4 merged as `8892531` and `9403312` | `git log --merges` |
| `README.md:10` (found in this run, not in the review) | "Status: Phase 4 built" | Phase 5 merged after the review read the repository | `git log --merges`: `5a5d347` |
| `README.md:86-89` (found in this run) | The "Where to read" table stops at Phase 4's plan | `docs/scorebook/PHASE-5-PLAN.md` exists | `ls docs/scorebook` |
| `docs/scorebook/PHASE-5-PLAN.md:5` (found in this run) | "The build is the next session's work" | Built; pull request #9 merged as `5a5d347` | `git log --merges` |

The review also cites `PRD.md:996`, `:1055`, `:1077`, `:1082` and `:1104` (the paragraph that closes section 13,
and sections 16 and 17) and `fixtures/README.md:7`. See section 4 for why those lines are not rewritten.

## 3. Who it affects

A visitor who follows the README's first link, and every Claude Code session, which reads CLAUDE.md before
anything else.

## 4. The change

Shane's default for the review's decision 4 is "a dated banner plus the corrected status line, one decisions
row". So:

1. `docs/scorebook/PRD.md`: a dated note above the status line. It says the document is the kickoff spec as
   amended by each phase, names the three parts that are kept as written and are out of date (section 17's
   questions, answered in D-023 to D-027; the section 13 sentence about WE-38 to WE-41, overtaken by D-056;
   sections 16 and 17 on "no engine", "no page" and "no `LICENSE` file"), and points to `README.md`, `NEXT.md`
   and `DECISIONS.md`. The status line itself is corrected.
2. `CLAUDE.md`: 37 becomes 41; item 4 names all five phase plans and says none is open.
3. `PHASE-1-PLAN.md`, `PHASE-2-PLAN.md`: the "not started" line becomes a "Built" line with the pull request and
   merge commit, in the form `PHASE-3-PLAN.md` already uses, and says what it used to say. `PHASE-5-PLAN.md`
   gets one bracketed sentence saying it was built.
4. `README.md`: the status line says Phases 0 to 5; the table gains a row for Phase 5's plan.
5. `docs/scorebook/DECISIONS.md`: row D-067.

**Out of scope.** Rewriting sections 13, 16 and 17 of the PRD line by line (the banner covers them; this is the
option Shane picked). `fixtures/README.md:7`, read again in this run: it says which phase added which files, and
that is still true. The README lede's "built in five phases" (Phases 0 to 4 are five; Phase 5 was a reopening)
and the rest of the README's first screen, which belong to PRD B. `docs/RELEASE_NOTES.md`, which belongs to
PRD A. Any worked example, expected value, test, or line of code.

## 5. Acceptance criteria

- AC-1. `grep -n "not built\|not started\|37 worked" CLAUDE.md README.md docs/scorebook/PRD.md docs/scorebook/PHASE-*-PLAN.md`
  finds only the dated notes that quote the old wording.
- AC-2. `grep -c '^| WE-[0-9]' docs/scorebook/PRD.md` prints `41`, the number CLAUDE.md and the README now both give.
- AC-3. `git diff --stat origin/main` lists no file under `src/`, `tests/`, `fixtures/` or `examples/`.
- AC-4. The five gate commands exit 0 with the output pasted in `NEXT.md` and the pull request. In particular
  `tests/golden/test_fixtures_match_prd.py` and `tests/golden/test_transcripts.py`, which read the PRD and the
  README, still pass with no test edited.
- AC-5. No banned word is used as a claim: the new text says "built" and "Nothing is deployed", never that
  scorebook is live, launched, shipped or in production.

## 6. Dependencies, size, open questions

None. Size S (estimate). Open: whether Shane wants sections 16 and 17 rewritten in place later; the banner makes
that optional.
