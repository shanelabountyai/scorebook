# NEXT: scorebook

## ▶ 2026-12-07: five-lens must-fix, and four PRDs awaiting Shane (unattended cloud run, branch `fix/five-lens-must-fix-2026-12-07`)

Nothing is deployed. All data is synthetic and every model is illustrative. Docs only: no file under `src/`,
`tests/`, `fixtures/` or `examples/` changed.

**Built (the review's one must-fix, D-067):** the PRD has a dated note and a corrected status line; CLAUDE.md says
41 worked examples and names all five phase plans; the Phase 1 and 2 plans say "Built"; the README's status line
and plan table include Phase 5, which merged after the review. The PRD for it is
`docs/scorebook/prds/PRD-five-lens-must-fix-2026-12-07.md`.

**Numbers, each printed by its command in this run:** `grep -c '^| WE-[0-9]' docs/scorebook/PRD.md` prints `41`.

**Gate, cloud session, on this branch:**

| Command | Output as printed |
|---|---|
| `uv sync --locked` | `Resolved 28 packages in 1ms`, `Checked 27 packages in 0.24ms` |
| `uv run ruff check .` | `All checks passed!` |
| `uv run ruff format --check .` | `74 files already formatted` |
| `uv run mypy` | `Success: no issues found in 54 source files` |
| `uv run pytest` | `366 passed in 68.27s (0:01:08)` |

**Decided:** D-067 (Shane's go and his banner choice, relayed by the scheduled task's prompt, plus this run's five
judgment calls). D-068: the independent review found no must-fix; three should-fix items fixed (the README lede
now says six phases).

**PRDs awaiting Shane's go (written, not built), in `docs/scorebook/prds/`:**

- `PRD-A-docs-truth-pass-remainder.md`: closure links and housekeeping in the release notes, loose wording.
- `PRD-B-readme-first-screen.md`: the README's first screen, and a caution beside `train`.
- `PRD-D-clean-failures.md`: tracebacks, the YAML alias flood, `explain` and `check` messages.
- `PRD-E-test-hardening.md`: three boundary tests, a wider SB-03 scan, temporary cases out of `fixtures/`.
- No PRD C: Phase 5 already built the review's report items (D-063 to D-066).

**Not verified:** how the changed pages render on github.com. The review's findings that this run did not re-run
are marked so in each PRD (the mutation probe, the hostile YAML files, control characters, the 5,000-digit
number). Whether the two closure links open for a visitor. CI is reported on the pull request, not here.

**Open:** pull request #8 (the review itself) was merged to `main` while this run worked (`4e80fa6`); this branch merges that `main` in. The review file is now on `main`.

**You:**

- You: read the draft pull request "Five-lens must-fixes 2026-12-07"; the nightly loop merges it if green (D-018).
- You: say go or no for each of PRD A, B, D and E. A and B each start with a decision only you can make (the
  exec brief link; who writes "How this was built").

**Next:** nothing until you answer. The project stays closed.

## ▶ 2026-12-08: pull request #8 merged (local session)

Nothing is deployed. All data is synthetic and every model is illustrative.

**Done:** Shane chose to merge the five-lens review. It adds `docs/reviews/FIVE-LENS-2026-12-07.md`, findings only.
The review read `main` at `164b810`, before Phase 5, so some findings are already fixed; they were not re-checked.

**You:**

- You: look at the two pictures in the brief.
- You: open `out/demo-report/index.html` (after the demo) in a browser once.

**Next:** nothing planned. The project is closed.

## ▶ 2026-12-07: P5-9 done, closed again (local session, branch `p5-9`)

Nothing is deployed. All data is synthetic and every model is illustrative.

**Done:** both report screenshots in [scorebook in Brief](https://claude.ai/artifact/Wj4zWVjZrzVKUhjEmCSEAD) retaken
from the Phase 5 report (identical to `examples/report-illustrative-12`) with headless Chrome; the brief's commit,
test count, decision count and pull request list updated.

**Gate, local, `5a5d347`:** `uv sync --locked`, `ruff check`, `ruff format --check`, `mypy` and `pytest` all exit 0;
pytest: `366 passed in 25.92s`. This change touches `NEXT.md` only.

**Not verified:** the updated brief as it renders in a browser.

**Open:** draft pull request #8 (five-lens review, findings only) was never merged or closed.

**You:**

- You: look at the two pictures in the brief.
- You: close or merge pull request #8.
- You: still open: open `out/demo-report/index.html` in a browser once.

**Next:** nothing planned. The project is closed.

## ▶ 2026-12-07: Phase 5 built: report polish and accessibility (local session, branch `phase-5`)

Nothing is deployed. All data is synthetic and every model is illustrative.

**Built:** tables scroll inside focusable wrappers; `header`, `nav`, `main`, skip link and focus outline; the score
first on a lead page and numbers right-aligned; one title per model page; the index lists pages first, with names and
scores; K08 named on the index and leads pages; command-line text. AC-R5 and AC-R6 added to the PRD; D-065, D-066.

**Gate, local, code head `9f53247`:** `uv sync --locked`, `ruff check`, `ruff format --check`, `mypy` and `pytest`
all exit 0; pytest: `366 passed in 34.46s`. CI is on pull request #9.

**390px (P5-2):** headless Chrome, each page in a 390px iframe: all 17 pages of the 12-contact report and the 6
top-level and model pages of the 300-contact report have no sideways scroll. Its 266 lead pages were not rendered.

**Offline (P5-7):** from a fresh clone with the network denied, README (11 commands) and demo (14) exit 0 and match
their transcripts. The uv cache was warm.

**Independent review (D-066):** no must-fix.

**Not verified:** a real screen reader; zoom to 200% and 400%; 320px; dark mode, forced colours, print; any browser
but Chrome. Ranked-list rows are tall on a phone, because every reference stays visible.

**Open:** P5-9 only.

**You:**

- You: open `out/demo-report/index.html` (after the demo) in a browser once.

**Next:** P5-9: retake the exec brief's two report screenshots from the Phase 5 report and update
[scorebook in Brief](https://claude.ai/artifact/Wj4zWVjZrzVKUhjEmCSEAD) (D-063). Then scorebook is closed again.

## ▶ 2026-12-07: Reopened for Phase 5, plan only (local session, branch `phase-5`)

scorebook was closed; Shane reopened it for one bounded phase (D-063). **This session wrote the plan and no code.**
Nothing is deployed. All data is synthetic and every model is illustrative.

**Reviewed:** the HTML report and the command line, by design, accessibility and UX lenses, then a product owner
ranking. Every `docs/DEMO.md` command exited 0 and matched. **Not reviewed:** a real screen reader, zoom to 200%
and 400%, a 320px render, dark mode and forced colours, print, security, code, and the brief's screenshots.

**Decided (D-063, D-064):** Phase 5 covers reflow, landmarks and nav, hierarchy, distinct model-page titles (D-064
reverses that clause of D-060), a tidier index with the K08 note, and command-line text. Regenerating the golden
transcripts and `DEMO.md` output is approved. Hiding or demoting the Source column is refused (PRD 10.1, SB-09,
D-057). Items 7, 9 and 10 stay Later. The plan is `docs/scorebook/PHASE-5-PLAN.md`.

**D-002 pin check, done this session:** every pin scorebook shares with Yardstick (read through `gh`) and
Switchyard (local checkout) matches, and scorebook has no pin of its own that they lack. Python range, build
backend and the dev tools are the same.

**Gate, local, docs only:** `uv sync --locked`, `ruff check`, `ruff format --check`, `mypy` and `pytest -q` all exit 0 (the quiet run prints dots and no count line, so no test count is claimed).

**You:**

- You: review the draft pull request (the plan) and mark it ready; it is not merged.
- You: read `PHASE-5-PLAN.md` section 9; the four open questions have defaults, say if any is wrong.
- You: after Phase 5 merges, the last task is retaking the brief's two report screenshots (D-063).
- You: still open: open `out/demo-report/index.html` in a browser once.

**Next:** build Phase 5 from `docs/scorebook/PHASE-5-PLAN.md`, in its order of work.

## ▶ 2026-12-07: Closed (local session, branch `closure`)

All five closure deliverables exist. Nothing is deployed; all data is synthetic and every model is illustrative.

**Built:** the exec brief, [scorebook in Brief](https://claude.ai/artifact/Wj4zWVjZrzVKUhjEmCSEAD), a Claude Doc
matching the uptake, Countersign and Truckroll briefs; two LinkedIn drafts, posts 193 and 194 in the
[Lab Intelligence Ledger](https://claude.ai/artifact/Ai5xKScgT2sWtqXRQ1ZA8i), picked by Shane from four candidates.
Both links are in `docs/RELEASE_NOTES.md`. The demo script, release notes and cost review were added in Phase 4.

**Gate, local, `99aa499`:** `uv sync --locked`, `ruff check`, `ruff format --check`, `mypy` and `pytest` all exit 0;
pytest: 351 passed. This change touches docs only.

**Not verified:** the brief's two report screenshots were taken with headless Chrome from the checked-in report,
not from a capture spec (the project has none).

**You:**

- You: read the brief and the two posts. The brief says no practitioner reviewed the model; add one line if that changed.
- You: the Ledger's project filter has no `scorebook` chip (uptake has none either); the cards still show the project tag.
- You: still open: open `out/demo-report/index.html` in a browser once. (The `pyproject.toml` comparison with Yardstick's, D-002, was done in the Phase 5 plan session: see the top section.)

**Next:** nothing planned. The project is closed.

## ▶ 2026-12-07: Phase 4 built: demo and release notes (local session, branch `phase-4`)

The last planned phase. Nothing is deployed. All data is synthetic and every model is illustrative.

**Built:** `docs/DEMO.md`, `docs/RELEASE_NOTES.md` (with the cost review), the README quick start,
`tests/golden/test_transcripts.py` with `examples/demo-transcript.txt` and `examples/readme-transcript.txt`,
D-061 and D-062.

**Gate, local, code head `140f63a`:** `uv sync --locked`, `ruff check`, `ruff format --check`, `mypy` and `pytest`
all exit 0; pytest: `351 passed in 91.86s (0:01:31)`.

**Independent review (D-062):** no must-fix. Should-fixes fixed, except the two recorded as kept.

**Exit criteria:** P4-1 met locally, CI on the pull request. P4-2: on a fresh clone, every README and demo
command ran with `UV_OFFLINE=1` under a macOS sandbox denying the network, exit 0, output equal to the
transcripts (run on `e96972e`; later commits changed docs and tests only). The first try failed on a shared
`--out` folder, which was fixed. P4-3 to P4-5 met (the tests, D-062, the three pages).

**Not verified:** a machine with nothing but uv (this one had a warm uv cache); Linux or Windows for the demo
by hand; the report pages in a browser or screen reader.

**Open:** the exec brief and the LinkedIn drafts. The project is not closed until both exist.

**You:**

- You: open `out/demo-report/index.html` (after the demo) in a browser once and say if anything reads badly.
- You: still open from the kickoff: compare `pyproject.toml` with Yardstick's (D-002).

**Next session, on Opus:** closure only. Run the `exec-brief` skill ("Scorebook in Brief"), draft the LinkedIn
posts into the Lab Intelligence Ledger, and record both links in `docs/RELEASE_NOTES.md`.

Earlier entries are in git history: `git show b51833c:NEXT.md` (Phase 3).
