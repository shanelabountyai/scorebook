# scorebook: Phase 5 plan (report polish and accessibility)

Scope: the HTML report (PRD section 10, AC-R1 to AC-R4) and the command-line text (PRD sections 4 and 6). Branch
`phase-5` from `main`, one draft pull request, merge if green (D-018). Nothing is deployed. **This pull request is
the plan only: Phase 5 starts no code.** The build is the next session's work. (**Built 2026-12-07**, pull request #9, merge commit `5a5d347`; note
added 2026-12-07, D-067.) Reopens a closed project by
Shane's decision (D-063); every number, banner and Source cell the PRD requires stays.

## 1. Problem and evidence

A five-lens review (design, accessibility, UX; code and security skipped on purpose) read the report and ran every
`docs/DEMO.md` command. The commands all exit 0 and match the doc. The report is the weak part. Line numbers
below are the reviewers' and are checked again at the start of the build.

| Finding | Where | Checked |
|---|---|---|
| Tables clip or push the page sideways at 390px; no wrapper; 64-character hashes do not wrap | `STYLE`, `html.py` (lines 14 to 22) | rendered |
| No `header`, `nav` or `main`, no skip link, no `:focus-visible` | `page()`, `html.py` (76 to 90); `report.py` (105 to 119) | page source |
| No way to move between pages except "Back to the index" | every page | rendered |
| Numbers left-aligned, no `tabular-nums`; the CLI right-aligns points (D-033) | `html.py` (19) | rendered |
| On a lead page the score is plain text under the H1, below three banner lines in bold | lead pages | rendered |
| The two model pages share `<title>Model</title>` (WCAG 2.4.2) | `report.py` (445) | page source |
| The index opens with run settings and hashes; the Pages list is last; contact links carry no name or score | `index.html` | rendered |
| K08 (created after the cut-off) is absent from the leads and index pages and named only on `backtest.html` | leads, index | rendered |
| `report` prints no "open it here" hint; `--help` says "(PRD 4)"; `explain`'s contact id is undocumented; a missing `--data` folder prints five file errors; the `compare` date error does not say which flag gives outcomes | CLI | ran it |

Contrast was computed and passes AA. `lang`, heading order, captions and `th scope` are clean. The CLI uses no colour.

## 2. Who it affects

A hiring manager or marketing-ops reader following `docs/DEMO.md` who opens `out/demo-report/index.html`, most
likely on a laptop, possibly on a phone. Also anyone using a keyboard or a screen reader, who today gets no
landmarks and no skip link.

## 3. Goal

The report reads on a 390px screen, can be navigated from the keyboard and from page to page, leads with the score,
and every page has its own title. Nothing the PRD requires is removed or hidden.

## 4. Scope

**In (items 1 to 6 of the product owner's list):**

- **A. Appearance and structure (`html.py`, `report.py` markup).**
  - **A1 Reflow.** Each table in a scroll wrapper that can be focused; `overflow-wrap:anywhere` for hashes and
    references; a `max-width` on text. No change to what a cell says.
  - **A2 Landmarks.** `header`, `nav`, `main`, a skip link, `:focus-visible`, and a nav row on every page linking
    the index, Leads, Backtest and Compare. The synthetic-data banner becomes a labelled region and stays the
    first thing on every page, lighter in weight and smaller.
  - **A3 Hierarchy.** `:root` tokens, `tabular-nums`, numeric columns right-aligned, score and grade set as the
    first thing under the lead's H1, quieter table borders and captions. The `.ref` colour may be muted only if
    the computed contrast still passes AA; the AC-R4 contrast test is kept and extended to it.
- **B. Page content.**
  - **B1 Titles.** One distinct `<title>` per model page (reverses D-060 on this point, D-064).
  - **B2 Index.** Pages list first; contact links with name and score; the file hashes below the run settings.
  - **B3 K08.** Leads page and index say, from existing data, that a contact created after the cut-off is not
    listed, as `backtest.html` already does. No new computation.
- **C. Command-line text.** "Wrote N pages to X; open X/index.html" after `report`; `--help` without "(PRD n)"
  and with `explain`'s contact id described; one "data folder not found" line for a missing `--data`; the
  `compare` error says `--as-of` gives scores and `--cutoff` gives outcomes. The golden transcripts,
  `examples/*-transcript.txt` and the `DEMO.md` output are regenerated (Shane approved this in D-063).

**Out of scope:**

- **Item 7**, `explain` wording for an unknown id, wrong case and created-after-as-of: Later. The current error is
  true, and telling the three apart risks showing something dated after `as_of` (SB-04).
- **Item 9**, link text for bare ids, a labelled banner beyond A2, touch-target size, the repeated ref in
  Cells read, the K04 running-total wording: Later; suspected, to be checked with a real screen reader first.
- **Item 10**, dark mode, print and forced colours: Later; nobody asked.
- **Item 8, demoting or hiding the Source column: refused.** PRD 10.1 says each table row has a visible Source
  cell, SB-09 and AC-R2 test it, and D-057 says no digit is exempt. A reader who cannot see where a number came
  from has lost the project's promise. A1 fixes the phone symptom without touching the cells.
- No JavaScript, no external request, no font or image (PRD 10.1 stays). No change to any score, reason, rate or
  model value. No new dependency.

## 5. Order of work

1. A1, because it is a verified failure of WCAG 1.4.10 and the smallest piece.
2. A2 and A3 in `html.py`; the page shell is shared, so one change reaches every page.
3. B1 to B3 in `report.py`.
4. C, then regenerate the transcripts, the golden output and the `DEMO.md` text; the transcript test stays the
   check (D-061).
5. New tests for the exit criteria below; an independent review; `NEXT.md`; the pull request.
6. **Last task, after Phase 5 merges: retake the exec brief's two report screenshots** from the new report and
   update the brief (Shane, D-063). The brief and the two LinkedIn drafts are otherwise left as they are.

## 6. Exit criteria

| # | Criterion | Evidence |
|---|---|---|
| P5-1 | The five gate commands exit 0, CI green | `NEXT.md` |
| P5-2 | AC-R5: at a 390px viewport no page scrolls sideways; a wide table scrolls inside its own wrapper | a headless-browser check recorded in the pull request, plus a test that every table sits in a wrapper |
| P5-3 | AC-R6: every page has one `header`, one `nav`, one `main`, a skip link that is the first focusable element, and a title that no other page shares | a test that walks every generated page |
| P5-4 | AC-R1 to AC-R4 still hold: no script, no digit outside a sourced element, every reference resolves, two runs byte-identical | the existing tests |
| P5-5 | Every table row still has its visible Source cell, and the banner is still the first content on every page | the existing SB-09 walk and a banner-position check |
| P5-6 | Contrast of every colour pair, including the muted `.ref`, computed and passing AA | the extended contrast test |
| P5-7 | Transcripts regenerated and equal to what the commands print; `DEMO.md` commands run once from a fresh clone, offline | AC-D1 and AC-D2 evidence |
| P5-8 | Independent review with no unfixed must-fix | the pull request |
| P5-9 | The brief's two screenshots retaken from the Phase 5 report and the brief updated | the artifact |

## 7. Dependencies

`docs/scorebook/PRD.md` section 10 and AC-R1 to AC-R4; D-033, D-057, D-060 (reversed on titles), D-061 (transcript
test). A headless Chrome for P5-2 and P5-9 (used for the brief's screenshots already; not part of the test suite
or the dependencies). The exec brief artifact, Shane's.

## 8. Size (estimates, not measured)

A1 small. A2 small to medium. A3 small to medium. B1 small. B2 small. B3 small. C small, plus regenerating
transcripts. Tests and review the same order as Phase 3's. One session for A and B, a second for C and the review
is the guess; nothing here is measured.

## 9. Open questions (defaults taken, per CLAUDE.md)

- **P5-Q1** Is previous/next on a lead page wanted? Default: no; the nav row is enough, and the ranked list is the
  way between leads.
- **P5-Q2** Does the nav row hold more than four links? Default: no (index, Leads, Backtest, Compare); model and
  contact pages stay reached from the index.
- **P5-Q3** How should the K08 note read? Default: one sentence under the page's table, sourced like every other
  number (`count:` reference), wording settled at build and recorded.
- **P5-Q4** Does the muted `.ref` colour ship? Default: only if it passes AA; otherwise keep the current colour.
