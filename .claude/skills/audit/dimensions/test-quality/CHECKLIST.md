---
name: test-quality
description: Audit that every test in `tests/` can fail for a reason — the failure class where no production change would break a test, a test leans on the wall clock, repeats another test's proof or proves its subject at the wrong tier, or runs on a fake that behaves unlike the adapter it stands in for.
principle: Every test names the production change that would make it fail, proves it once at the cheapest tier that can, never waits on or measures time, and runs on stand-ins that answer as the real thing does.
standards: [docs/project/testing.md, docs/project/architecture.md, docs/project/engine-test-map/README.md]
checks:
  - {id: TQ1, name: no-failure-story, detection: judgment, scopes: [diff, unit], applies-to: 'tests/**'}
  - {id: TQ2, name: wall-clock-budget, detection: judgment, scopes: [diff, unit], applies-to: 'tests/**', guard: 'card AUD.1.3 (e3a5abae): no wall-clock assertion in tests/, tests/architecture/'}
  - {id: TQ3, name: duplicate-or-wrong-tier, detection: judgment, scopes: [diff, unit], applies-to: 'tests/**'}
  - {id: TQ4, name: fake-unlike-adapter, detection: judgment, scopes: [diff, unit], applies-to: 'tests/**'}
---

# test-quality

**Principle:** every test names the production change that would make it fail, proves it once at the cheapest tier
that can, never waits on or measures time, and runs on stand-ins that answer as the real thing does.

Why it matters: the engine is ported from `am` with its tests first and changed afterwards, and the roadmap names the
risk: "Porting and redesigning at once hides which of the two broke a test". A test that cannot fail gives that port no
protection, and a test that fails on a slow machine teaches people to rerun it until it passes. This axis is not the
others: `xarch` holds where a test lives and what it imports; domain-correctness (card AUD.2.1) asks whether the
engine's state stays true; parity asks whether `unlit` does what `am` did. This axis asks whether each test proves
something, once, at the right tier, on stand-ins that tell the truth.

`tests/scenario/` is frozen: it is never edited, so a finding there is reported, not fixed.

How to read a finding here: a suspected finding is confirmed by a stated procedure (a test read or run, a production
change made and undone, a fake compared with its adapter), never by impression. A suspicion that a test or a map row
already disproves is rejected, and that proof is cited. A fixed finding becomes a test, or a corrected map or doc line,
so it stays closed.

### TQ1 no-failure-story

A test whose assertions no plausible change to production code would break. It passes today, and it would still pass
if the bug it was written for came back.

**Detection:** judgment

**Guarded:** no guard. `scenario-coverage` (in `uv run xarch check --strict`) holds only that each `Result` variant has
a table row, not that the row can fail. Left to you: all of it.

**Look for:** an assertion that holds whatever the code does: a value the test set itself in `given`, `is not None` on
a value that is never `None`, a length checked with no content; an assertion on what a fake holds when the `Result`
already says it (`docs/project/testing.md`, section 6, the litmus); a call count or call argument asserted on a mock as
the only proof; a spy on a private attribute. `am`'s spy on `Store._conn.close` is the model of what not to copy
(`docs/project/engine-test-map/test_store.md`, Finding 2).

**Confirm by:** naming, in one sentence, the production change that should fail the test. Then make that change in your
own isolated worktree (the workflow gives every agent one; check it out at the audited head), never in the audit tree
`root`, run the test there (`uv run pytest <file>::<test> -q`), and undo the change. Where you have no isolated
worktree, copy the files into a temporary directory or a `git worktree add --detach` of your own, mutate there, and
remove it afterwards; no edit is ever made in `root`. A test that still passes with the change in place is the finding.

**Severity:** high when it is the only test a map row names for an `am` behaviour; medium otherwise.

**Not a finding:** a test whose failure story is a refusal (it fails if the code stops raising); a table row whose
story is the row's `then`.

**Example:** `examples.md`, section TQ1 no-failure-story.

### TQ2 wall-clock-budget

A test that asserts on elapsed time, or whose result depends on how fast the machine is. It passes on the author's
machine and fails under load.

**Detection:** judgment

**Guarded:** card AUD.1.3 (`e3a5abae`) adds a meta-test in `tests/architecture/` that reports an `assert` on a
`time.monotonic()`, `time.time()`, `time.perf_counter()` or `datetime.now()` difference, or on an `elapsed`,
`duration` or `*_seconds` value against a literal, and allows a polling deadline only through one named helper. That
meta-test lands with card AUD.1.3; until it does, its absence is not a finding of this axis. Left to you: a
`time.sleep` used to "let a thread run" before an assertion; a deadline loop written inline instead of through the
helper; a timeout so short the test fails under load; a test that reads the real clock where `FakeClock`
(`tests/fakes/fake_clock.py`) or an injected clock and sleep would do.

**Look for:** `time.sleep`, `time.monotonic`, `datetime.now` or an `Event.wait` in a test body; a `timeout=` given to a
join, a wait or a subprocess; an adapter tested with the real clock or sleep when it can be given its own (`RunsDatabase`
and `BusyRetry` take theirs, so their tests count pauses instead of timing them).

**Confirm by:** naming the step that waits on real time, and showing that the assertion after it depends on that wait
being long enough or short enough.

**Severity:** medium: the test is flaky, not wrong.

**Not a finding:** a wait for a thread or process to reach a state, through the named helper, with no assertion on how
long it took (today `_wait_enqueued` in `tests/modules/runstore/adapters/test_db_run_store.py`); the soak tier
(`tests/soak/`, kept out of `uv run pytest -q` by `norecursedirs` in `pyproject.toml`) holding a run long, as long as it
asserts outcomes, not durations.

**Example:** `examples.md`, section TQ2 wall-clock-budget.

### TQ3 duplicate-or-wrong-tier

Two tests that prove the same behaviour, or a test that proves its subject at a tier whose litmus it fails. A duplicate
doubles the cost of every change to that behaviour; a test at the wrong tier is slower than it needs to be, or proves
less than its tier promises.

**Detection:** judgment

**Guarded:** `xarch`'s `tiers` and `test tree` guards hold where a test lives and what it imports; `no-duplicates` does
not compare tests (`docs/project/testing.md`, section 9). Left to you: whether what a test proves matches its tier, and
whether another test already proves it.

**Look for:** a test whose subject does not match the "tier proves" and "tier litmus" lines that
`uv run xarch where <test path>` prints for it (a unit test that asserts how a port was called is, by the unit litmus,
"testing nothing"); an acceptance or integration test re-proving a rule a unit test already proves; the same assertion
in two files of one tier; a table row and a standalone test with the same `given` and `then`.

**Confirm by:** naming both tests and the one behaviour they share, or quoting the litmus line the test fails.

**Severity:** low for a duplicate; medium for a wrong tier.

**Not a finding:** a duplication the tier's import rule forces and the map records
(`docs/project/engine-test-map/test_contention.md`, Finding 4); an acceptance test that proves the wiring of a
behaviour a unit test proves in full (`docs/project/engine-test-map/test_db.md`, Finding 5).

**Example:** `examples.md`, section TQ3 duplicate-or-wrong-tier.

### TQ4 fake-unlike-adapter

A fake in `tests/fakes/` answers differently from the real adapter of its port, so an integration test passes on a
path production cannot take, or never reaches one it can. The standard is that a fake and its real adapter share one
contract test that both must pass.

**Detection:** judgment

**Guarded:** `stand-ins` (in `uv run xarch check --strict`) holds that each read port has a `Fake<Port>` in
`tests/fakes/`, and the type checker holds the fake's shape (`docs/project/testing.md`, section 8.4). Left to you:
behaviour, which that section accepts as a risk "caught in review".

Today no fake and adapter share a contract test, and the profile allows none to be written: such a test imports a fake
and an adapter in one file, but an adapter's test (unit tier) may not import fakes, and a test of the port tier
(integration) may not import `adapters/`. Allowing it is a profile change, which is the maintainer's to approve. Until
the maintainer decides, report two classes:

- a **divergence**: on an input an integration test feeds it, the fake returns, raises or refuses differently from the
  adapter or from the port's docstring (a fake that accepts a row the adapter's foreign key refuses; a fake that never
  gives the "stop" answer the port documents). Fix the fake, and add the adapter-side test if the adapter's behaviour
  was unproved.
- a **missing contract**: a fake and its adapter exist with no shared contract test. Report one finding per module,
  listing the pairs, addressed to the maintainer. Never "fix" it with a test that breaks a tier rule.

**Look for:** the port's docstring (`unlit/modules/<module>/application/ports/`), the fake (`tests/fakes/fake_<port>.py`)
and the adapter (`unlit/modules/<module>/adapters/`), side by side, on error paths and edge values first.

**Confirm by:** naming the input, the fake's answer and the adapter's answer, the latter from the adapter's test or by
running the adapter.

**Severity:** high for a divergence; low for a missing contract.

**Not a finding:** a fake that is simpler on a path no integration test reaches; a fake that records calls for
assertions where the adapter writes rows, as long as its answers agree.

**Example:** `examples.md`, section TQ4 fake-unlike-adapter.

## What this axis leaves to others

Do not report these here; something else already holds them:

- placement, imports, which tiers may import fakes, the stand-ins rule, `#` comments, skipped or expected-to-fail tests,
  and the pure parts' `uses.never` list: `uv run xarch check --strict`;
- a `Result` variant with no table row: `scenario-coverage`, in the same check;
- a map row naming a test that does not exist: card AUD.1.1's meta-test;
- an `assert` on elapsed time: card AUD.1.3's meta-test.

TQ2 has a guard (card AUD.1.3); TQ1, TQ3 and TQ4 have none.
