# PRD D: bad input and bad paths end cleanly with exit 2

Status: **built 2026-12-14 on branch `prds-abde-2026-12-14` (D-069), awaiting merge.** Was: awaiting Shane's go. Written 2026-12-07 from `docs/reviews/FIVE-LENS-2026-12-07.md`,
items 6, 7, 10, 12 and 14. Nothing is deployed; all data is synthetic.

## Problem

The command line's contract is exit 1 for a failed golden case and exit 2 for bad input. Several inputs still
end in a Python traceback with exit 1, one small file can flood the terminal, and some messages do not tell the
reader what they did wrong.

## Evidence

Re-run in this run on `main` at `a0836f6`:

| Command | Result |
|---|---|
| `scorebook score ... --json <missing folder>/x.json` | `FileNotFoundError` traceback, exit 1 |
| `scorebook train ... --cutoff 0001-01-05T00:00:00Z` | `ValueError: year 0 is out of range` traceback, exit 1 |
| `scorebook explain K99`, `explain k04`, `explain K08` (unknown id, wrong case, created after `--as-of`) | All three print `no result for <id> at 2026-09-01T00:00:00Z`, exit 2, with no `error:` prefix (`src/scorebook/cli.py:200`, `:253`) |
| `scorebook check nope.yaml` | `case error: nope.yaml: [Errno 2] No such file or directory: 'nope.yaml'`, exit 2 (`cli.py:329`) |
| `scorebook compare --help` | Does not say exactly one of `--as-of` and `--cutoff` is required |

From the review, **not re-run here** (line numbers are the review's, at `164b810`; `cli.py` changed in Phase 5,
so re-check them at the start of the build):

- A 5,000-digit `numberofemployees` passes `validate` and then crashes `score`; a model nested 5,000 lists deep
  gives `RecursionError` (`logistic.py:198`, `matching.py:40`, `yamlio.py:62-66`, `clock.py:43`).
- A 3,602-byte model file with seven YAML alias levels produced 25,111,212 bytes of stderr; twelve levels did
  not finish in 60 seconds. `src/scorebook/yamlio.py:73` and `:79` echo `{e['input']!r}` unbounded (lines read
  again in this run: still so). The loader is a safe loader: nothing runs and nothing is written.
- A `dataset.yaml` id holding a newline prints a forged line under the scope label; ESC and BEL pass through
  (`result.py:126`, `:154`; `cli.py:158`). The HTML report is not affected.
- `score --json <existing file>` overwrites without comment; a second `jobtitle` column is accepted and the
  first wins (`dataset.py:134`); "1 won-lost pairs" (`backtest.py:137`).

Same class as D-037, which fixed tracebacks for data files.

## Change

1. Catch `OSError` around every output write; bound digit counts at load; catch `ValueError` and
   `RecursionError` around the YAML parse; guard an early cut-off. All through the existing exit-2 path.
2. Bound the echoed value in validation messages (the type name for lists and mappings, or a truncated repr).
3. `explain`: separate "no such contact" from "created after the given time"; prefix every failure `error:`;
   a missing case file gets the `missing_file` wording; `compare --help` states the one-of rule.
4. Refuse control characters in ids and names at load.
5. Refuse an output path that is one of the input files; error on a duplicated required column; fix the plural.

## Acceptance criteria

- Each row above has a test that fails on `main` today and passes after: exit 2, no traceback, one line that
  names the file or the argument.
- The alias file from the review finishes in bounded time with bounded output; the test states both bounds as
  values it measures, not as a performance claim.
- No golden case's expected value changes. Transcripts change only where a message changes, and are regenerated
  by their test.
- New message text and any new error code get a `DECISIONS.md` row. The five gates exit 0.

## Open questions

- Is silent overwrite of an output file a bug or expected behaviour for a command-line tool? Default: refuse
  only when the path is an input file.

Size M (estimate; five small parts, one test file per command).
