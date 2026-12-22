---
name: parity
description: Audit that `unlit` and `am` part ways only where the record says so — the failure class where an `am` behaviour that no recording or `unlit` test proves has no map row to account for it, a deviation from `am` is not listed with the recording it differs from, or a doc or the roadmap says something the code does not do.
principle: Every `am` behaviour is proved in `unlit`, left with a reason and the milestone that brings it, or listed as a deviation, and every doc says what the code does today.
standards: [docs/project/engine-test-map/README.md, docs/project/engine-deviations.md]
checks:
  - {id: PA1, name: unaccounted-behaviour, detection: judgment, scopes: [diff, unit], applies-to: 'docs/project/engine-test-map/**, docs/project/engine-deviations.md, docs/roadmap.html, docs/project/*.md', guard: 'card AUD.1.1 (42bb1425): every test-map row names a test that exists, tests/architecture/'}
  - {id: PA2, name: unlisted-deviation, detection: judgment, scopes: [diff, unit], applies-to: 'docs/project/engine-test-map/**, docs/project/engine-deviations.md, docs/roadmap.html, docs/project/*.md'}
  - {id: PA3, name: docs-unlike-code, detection: judgment, scopes: [diff, unit], applies-to: 'docs/project/engine-test-map/**, docs/project/engine-deviations.md, docs/roadmap.html, docs/project/*.md', guard: 'card AUD.1.2 (2fde2a40): every Findings entry names what closes it, tests/architecture/'}
---

# parity

**Principle:** every `am` behaviour is proved in `unlit`, left with a reason and the milestone that brings it, or
listed as a deviation, and every doc says what the code does today.

Why it matters: the port's promise is `am`'s behaviour, unchanged unless the maintainer chose a fix. The engine test
maps and the deviations list are how the maintainer lands each milestone (`docs/project/engine-test-map/README.md`,
lines 1-4), so a silent gap or a stale line misleads the person deciding. This axis is not the others: `xarch` holds
where code lives and what it imports; test-quality asks whether a named test can fail; domain-correctness (card
AUD.2.1) asks whether the engine's state stays true. This axis asks whether the record (the maps, the deviations list,
the docs and the roadmap) matches what `unlit` does and what `am` did.

The recordings live in `tests/recordings/` and are never edited: a finding against one is fixed in the map, the
deviations list or the code, never in the recording.

What stays of this axis: the engine test map, the deviations list, the docs and the roadmap. What is gone: the replay
of the recordings, the scenario tier (`tests/scenario/`), deleted by milestone M11. Its `TEST_MAP.md` and
`NOT_RECORDED.md` are read from git history:

```
git show "$(git log --diff-filter=D -1 --format=%h -- tests/scenario/TEST_MAP.md)~1:tests/scenario/TEST_MAP.md"
git show "$(git log --diff-filter=D -1 --format=%h -- tests/scenario/NOT_RECORDED.md)~1:tests/scenario/NOT_RECORDED.md"
```

How to read a finding here: a suspected finding is confirmed by a stated procedure (a row or line quoted, and the test,
recording, `am` source at commit `74cc2a0` or `git log` entry that contradicts it), never by impression. A suspicion
that a map row, a deviation section or a test already answers is rejected, and that proof is cited. A fixed finding
becomes a corrected map row, deviation section or doc line, and a test where the code changed, so it stays closed.

### PA1 unaccounted-behaviour

An `am` behaviour of the code a milestone brought over that no `unlit` test and no recording proves, and that no
`left` row accounts for with a reason and the milestone that brings it.

**Detection:** judgment

**Guarded:** card AUD.1.1 (`42bb1425`) adds a meta-test in `tests/architecture/` that reports a map row whose verdict is
not `left` and whose `unlit test` cell names a test that does not exist. That meta-test lands with card AUD.1.1; until
it does, its absence is not a finding of this axis. Left to you, everything but existence:

- (a) a `left` row whose note has no reason, or neither a milestone nor a "never" reason (not brought over, by design,
  or held by `xarch check --strict`);
- (b) a `left` row whose milestone is already done, per `docs/roadmap.html`;
- (c) a `moved`, `reshaped` or `carried` row whose named test exists but proves something else, since the guard checks
  existence only;
- (d) an `am` test file of brought-over code with no map file, or an `am` behaviour that neither a recording (the
  deleted `tests/scenario/TEST_MAP.md`, read from git history as above) nor a map row names.

**Look for:** the `## Tests` table of each map in `docs/project/engine-test-map/` (columns
`am test | verdict | unlit test | note`), its `## Findings`, and the README's count table; the roadmap's `phases` for
the milestones that are done; the deleted `tests/scenario/TEST_MAP.md` (and `NOT_RECORDED.md`), read from git history
as above, for what the recordings cover.

**Confirm by:** quoting the row, or naming the `am` test and showing that no map, recording or `unlit` test covers it.
For (c), read the named test and say what it proves instead.

**Severity:** medium for (a) and (b); high for (c) and (d).

**Not a finding:** a whole file left with its reason and milestone given once, in the map's `Findings` or the README
(`test_task.md`, `test_declared.md` and `test_integrate.md`, left for milestone 4 in
`docs/project/engine-test-map/README.md`, lines 52-53); a "never" reason with no milestone (`test_cli.md`, Finding 6:
the `MigrationRequiredError` rows, "None, by design"); a note "as above" or "the same" under a row that has both.

**Example:** `examples.md`, section PA1 unaccounted-behaviour.

### PA2 unlisted-deviation

`unlit` prints or does something other than `am` on purpose, and `docs/project/engine-deviations.md` has no section for
it, or its section does not name what it differs from. A reader then cannot tell a deliberate difference from a
regression.

**Detection:** judgment

**Guarded:** no guard. Left to you: all of it.

**Look for:** a map finding that says `am` did otherwise and was changed ("`am` never did", "differs from the
recording", "Flagged for the maintainer" on a behaviour change); a section of `docs/project/engine-deviations.md`
written after M11 that is missing one of its four bullets (**`am`.**, **`unlit`.**, **Differs from.**, **Commit.**;
the **Milestone 5.** bullet of older sections is history and its absence in a new section is not a finding); a
**Differs from.** that names no recording and no `am` test and does not say that none pins it.

**Confirm by:** naming the `am` behaviour (an `am` test, a recording in `tests/recordings/`, or `am` source at commit
`74cc2a0`) and the `unlit` code or test that differs.

**Severity:** high when the difference shows in an output a recording holds, since the recording is the only record of
what `am` printed; medium otherwise.

**Not a finding:** a difference in internal shape that no output shows and that the map marks "None, by design"
(`test_db.md`, Finding 2: `open_db` has no `root`); a deviation listed with "No `am` test and no recording pins it"
(section "A naive `now` given to `backup_path` is UTC" of `docs/project/engine-deviations.md`).

**Example:** `examples.md`, section PA2 unlisted-deviation.

### PA3 docs-unlike-code

A line of `docs/project/*.md`, of a map, or of `docs/roadmap.html` states what the code does, and the code does
something else.

**Detection:** judgment

**Guarded:** card AUD.1.2 (`2fde2a40`) adds a meta-test in `tests/architecture/` that reports a map `Findings` entry
with no closing statement (`Closed by …`, `Milestone N`, `None, by design`, or the maintainer's call). That meta-test
lands with card AUD.1.2; until it does, its absence is not a finding of this axis. Left to you: whether the closing is
still true, and whether the prose and the roadmap match `main`.

**Look for:** a closing that later work overtook: "No production code uses `DbOutbox` yet" after a caller lands; a
`Milestone 5` finding whose milestone is done; the README's count table after a map changes. In `docs/roadmap.html`,
the `stopped`, `stand`, `phases` and `decisions` entries of the `roadmap-data` JSON.

**Confirm by:** quoting the line and showing the code, test or `git log` entry that contradicts it.

**Severity:** medium; high when the line is one the maintainer acts on to land a milestone (a map's `Findings`, the
roadmap's `stopped`).

**Not a finding:** a line about a milestone not yet started that describes the plan and is worded as a plan.

**Example:** `examples.md`, section PA3 docs-unlike-code.

## What this axis leaves to others

Do not report these here; something else already holds them:

- code placement and imports: `uv run xarch check --strict`;
- a map row naming a test that does not exist: card AUD.1.1's meta-test;
- a `Findings` entry with no closing statement: card AUD.1.2's meta-test;
- whether a named test can fail: test-quality, TQ1 no-failure-story;
- the replay of the recordings itself: gone with the scenario tier, deleted by milestone M11.

PA1 and PA3 have a guard for one half each (cards AUD.1.1 and AUD.1.2); PA2 has none.
