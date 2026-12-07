# NEXT: scorebook

## ▶ 2026-12-07: Closed (local session, branch `closure`)

All five closure deliverables exist. Nothing is deployed; all data is synthetic and every model is illustrative.

**Built:** the exec brief, [scorebook in Brief](https://claude.ai/artifact/Wj4zWVjZrzVKUhjEmCSEAD), a Claude Doc
matching the uptake, Countersign and Truckroll briefs; two LinkedIn drafts, posts 193 and 194 in the
[Lab Intelligence Ledger](https://claude.ai/artifact/Ai5xKScgT2sWtqXRQ1ZA8i), picked by Shane from four candidates.
Both links are in `docs/RELEASE_NOTES.md`. The demo script, release notes and cost review shipped in Phase 4.

**Gate, local, `99aa499`:** `uv sync --locked`, `ruff check`, `ruff format --check`, `mypy` and `pytest` all exit 0;
pytest: 351 passed. This change touches docs only.

**Not verified:** the brief's two report screenshots were taken with headless Chrome from the checked-in report,
not from a capture spec (the project has none).

**You:**

- You: read the brief and the two posts. The brief says no practitioner reviewed the model; add one line if that changed.
- You: the Ledger's project filter has no `scorebook` chip (uptake has none either); the cards still show the project tag.
- You: still open: open `out/demo-report/index.html` in a browser once; compare `pyproject.toml` with Yardstick's (D-002).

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
