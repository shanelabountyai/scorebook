# PRD E: test hardening (tests only, no behaviour change)

Status: **built 2026-12-14 on branch `prds-abde-2026-12-14` (D-069), awaiting merge.** Was: awaiting Shane's go. Written 2026-12-07 from `docs/reviews/FIVE-LENS-2026-12-07.md`,
item 8. Nothing is deployed; all data is synthetic.

## Problem

Three boundary behaviours are right today and pinned by no test; one invariant test checks fewer files than its
description says; one test writes temporary files into the folder the golden tests collect from.

## Evidence

| Where | Observed | Checked in this run? |
|---|---|---|
| `src/scorebook/scoring.py:155`, `:158`; `src/scorebook/outcomes.py:41` | The review's correctness lens changed `>` to `>=` twice and `<= end` to `< end` in scratch copies; every test still passed (3 of 14 mutants survived) | No: the review's result, not re-run |
| `tests/invariants/test_sb03_integers.py:41` | The float and true-division scan loops over `scoring.py`, `matching.py`, `result.py`, `model.py`; `src/scorebook/` holds 20 `.py` files. A comment says `dataset.py` is left out because it joins paths with `/` | Yes: read; `ls src/scorebook` |
| `tests/test_cases.py:16-19` | `_case` writes `_tmp_<name>.yaml` into `fixtures/cases/` | Yes: read |

## Change

1. Three boundary tests: one per surviving mutant, each failing if the comparison flips.
2. Widen the SB-03 scan to every module under `src/scorebook/`; where `/` is a path join, tell the two apart by
   operand rather than by skipping the file. If a module cannot be scanned, name it and say why in the test.
3. Write temporary cases under `tmp_path`, with paths made absolute, so nothing lands in `fixtures/cases/`.

## Acceptance criteria

- Re-applying each of the three mutations makes at least one test fail (shown in the pull request with the
  output), and `src/` is unchanged by the pull request.
- After a full `uv run pytest`, `git status --porcelain fixtures/` is empty, including after an interrupted run.
- No existing test is deleted, skipped or weakened. The test count goes up; the new count is whatever pytest
  prints. The five gates exit 0.

## Open questions

- If the wider scan finds a float or a true division in a module outside the engine (for example in report
  layout), is that a bug or an allowed exception? Default: stop and record it as a `DECISIONS.md` row.

Size S (estimate).
