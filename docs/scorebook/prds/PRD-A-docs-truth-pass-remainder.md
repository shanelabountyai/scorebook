# PRD A (remainder): closure links, housekeeping and loose wording in public docs

Status: **built 2026-12-14 on branch `prds-abde-2026-12-14` (D-069), awaiting merge.** Was: awaiting Shane's go. Written 2026-12-07 from `docs/reviews/FIVE-LENS-2026-12-07.md`
(branch `review/five-lens-2026-12-07`), items 2 and 11. Item 1 of the review's group A was the must-fix and is
done in `PRD-five-lens-must-fix-2026-12-07.md`. Nothing is deployed; all data is synthetic.

## Problem

The release notes of a public repository link to documents a visitor may not be able to open, and carry notes
about unposted drafts. A few sentences are looser than the repository's own rules.

## Evidence (re-read on `main` at `a0836f6`; `NEXT.md` line numbers are from before this pull request, which adds a section at the top)

| Where | Observed |
|---|---|
| `docs/RELEASE_NOTES.md:41` | Links an exec brief described there as "private until shared" |
| `docs/RELEASE_NOTES.md:43-45` | Names two LinkedIn drafts by number and title in a linked ledger, "Not posted" |
| `docs/RELEASE_NOTES.md:28-37` | A "Cost review" section inside release notes |
| `NEXT.md:7`, `:55`, `:90`, `:92` | The same two links (`NEXT.md` is the right home for them) |
| `README.md:38` | "Seventeen questions for Shane each have a default (PRD section 17)", which reads as open questions |
| `README.md:19` against `fixtures/models/trained-logistic-a.yaml:2` | "Every weight ... was made up" while the trained file says its weights "were computed, not chosen" |
| `README.md:46`, `docs/DEMO.md:3` | "ten-minute" and "About ten minutes": nothing in the repository timed it |
| `NEXT.md:93` | "shipped in Phase 4", said of documents; CLAUDE.md bars "shipped" about scorebook |
| `docs/RELEASE_NOTES.md` (found in this run) | Written at Phase 4; it does not mention Phase 5 |

Whether the two links open for a visitor is **not verified** (this run did not open them).

## Change

1. Move the closure links out of `docs/RELEASE_NOTES.md`; keep them in `NEXT.md` only. Drop the ledger link and
   the draft titles from the release notes.
2. Reword `README.md:38` to say the questions were decided (D-023 to D-027).
3. README: "made up" becomes wording that covers the trained model too (chosen by hand, or computed from invented
   records). Note: the scope block is quoted by tests and transcripts; change it only with the tests that pin it.
4. "ten minutes": drop the figure or label it an estimate.
5. `NEXT.md`, the sentence "The demo script, release notes and cost review shipped in Phase 4": "shipped" becomes "were added".
6. Add a short Phase 5 entry to the release notes.

## Acceptance criteria

- No `claude.ai/artifact` link in `docs/RELEASE_NOTES.md` or `README.md`.
- `tests/golden/test_transcripts.py` (the E4-3 word check) passes with no test loosened.
- The five gates exit 0.

## Decisions Shane must make first

- The exec brief link (review decision 2): share the brief and keep the link, move it to `NEXT.md` only
  (recommended by the review), or remove it.
- Whether the cost review stays in the release notes.

Size S (estimate). Out of scope: commit metadata (review item 15, Shane's choice) and history.
