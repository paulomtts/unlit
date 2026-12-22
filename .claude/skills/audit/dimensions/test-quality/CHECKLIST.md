---
name: test-quality
description: Audit that every test in `tests/` can fail for a reason — the failure class where no production change would break a test, a test leans on the wall clock, repeats another test's proof or proves its subject at the wrong tier, or fakes anything but an edge.
principle: Every test names the production change that would make it fail, proves it once at the cheapest tier that can, never waits on or measures time, and runs real code, faking only the edges.
standards: [docs/project/testing.md, docs/project/architecture.md, docs/project/engine-test-map/README.md]
checks:
  - {id: TQ1, name: no-failure-story, detection: judgment, scopes: [diff, unit], applies-to: 'tests/**'}
  - {id: TQ2, name: wall-clock-budget, detection: judgment, scopes: [diff, unit], applies-to: 'tests/**', guard: 'card AUD.1.3 (e3a5abae): no wall-clock assertion in tests/, tests/architecture/'}
  - {id: TQ3, name: duplicate-or-wrong-tier, detection: judgment, scopes: [diff, unit], applies-to: 'tests/**'}
  - {id: TQ4, name: fake-not-an-edge, detection: judgment, scopes: [diff, unit], applies-to: 'tests/**', guard: 'tests/architecture/test_fakes_are_edges.py: every Fake class in tests/fakes/ is an edge, and an integration test mocks by spec only Reexec'}
---

# test-quality

**Principle:** every test names the production change that would make it fail, proves it once at the cheapest tier
that can, never waits on or measures time, and runs real code, faking only the edges.

Why it matters: the engine is ported from `am` with its tests first and changed afterwards, and the roadmap names the
risk: "Porting and redesigning at once hides which of the two broke a test". A test that cannot fail gives that port no
protection, and a test that fails on a slow machine teaches people to rerun it until it passes. This axis is not the
others: `xarch` holds where a test lives and what it imports; domain-correctness (card AUD.2.1) asks whether the
engine's state stays true; parity asks whether `unlit` does what `am` did. This axis asks whether each test proves
something, once, at the right tier, over real code.

The recordings in `tests/recordings/` are `am`'s and are never edited, so a finding against a recording is reported,
not fixed; a finding against a test that reads one is fixed in the test. The scenario tier (`tests/scenario/`) was
deleted by milestone M11.

How to read a finding here: a suspected finding is confirmed by a stated procedure (a test read or run, a production
change made and undone, a stand-in traced to the port it fills), never by impression. A suspicion that a test or a map row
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

### TQ4 fake-not-an-edge

A test that fakes anything but an edge. Tests run real code: the real controller, its services and the real adapter
behind every port, other modules included, as `bootstrap/` wires them. Only an edge is faked: the `claude` CLI and every
other child process, `git`, the clock and sleeping, random ids (`docs/project/testing.md`, section 6). Disk and SQLite
are real, in the test's sandbox folder. A stand-in for `unlit`'s own code, for disk or for SQLite proves the stand-in,
not the code, and drifts from the real adapter unnoticed.

**Detection:** judgment

**Guarded:** `tests/architecture/test_fakes_are_edges.py` (in `uv run pytest -q`) holds that every `Fake` class in
`tests/fakes/` is one of the ten edge fakes or the bundle `FakeEdges`, and that an integration test in
`tests/modules/*/application/` mocks by `spec=` only `Reexec` (`docs/project/artifacts/guards/fakes-are-edges.md`).
`stand-ins` (in `uv run xarch check --strict`) holds that each edge port that is read has its fake, and that no read
port is mocked. Left to you: every stand-in those two do not see.

**Look for:** a class written in a test file or a helper outside `tests/fakes/` that fills a port of `unlit`'s own code,
of disk or of SQLite, or subclasses a service or a controller to change what it answers; a `monkeypatch.setattr` on
`unlit`'s own code; a `Mock()` or `MagicMock()` without a spec, or a `Mock(spec=...)` outside
`tests/modules/*/application/`, standing for own code; a service built by hand over stand-ins where the module's
`wired(...)` builds the real one; an edge fake that grew a rule of `unlit`'s own (a rule copied from the code, not an
answer the test scripts).

**Confirm by:** naming the stand-in, the port or the code it replaces, and that port's production adapter; then
showing, by reading the adapter, that it does more than reach the outside world (it runs `unlit`'s own code, or reads
or writes disk or SQLite). The litmus is `docs/project/testing.md`, section 6.

**Fix:** run the real code: build the test's state with the module's `wired(...)` helper over the edge fakes
(`tests/fakes/edges.py`), and assert the `Result` or what a real read gives back. A failure of the outside world is
injected at the edge: a fake edge scripted to fail; else a real condition in the sandbox; else, in the adapter's unit
test, a stub of its `infra/` client. A case that only the stand-in could produce is dropped by name (`Dropped:` in the
commit body, `fake-only`), never kept alive by a new fake.

**Severity:** high when the stand-in answers differently from the real code on a path a test takes; medium otherwise.

**Not a finding:** the edge fakes and `Mock(spec=Reexec)`; the `claude` stand-ins of `tests/acceptance/`; the
controller a `tests/cli/` test injects (the rendering tier's stand-in); a unit test of an adapter that stubs another
module's controller or its own `infra/` client; `tests/soak/`.

**Example:** `examples.md`, section TQ4 fake-not-an-edge.

## What this axis leaves to others

Do not report these here; something else already holds them:

- placement, imports, which tiers may import fakes, the stand-ins rule, `#` comments, skipped or expected-to-fail tests,
  and the pure parts' `uses.never` list: `uv run xarch check --strict`;
- a `Fake` class in `tests/fakes/` that is not an edge, and a `Mock(spec=...)` in `tests/modules/*/application/` of any
  port but `Reexec`: `tests/architecture/test_fakes_are_edges.py`;
- a `Result` variant with no table row: `scenario-coverage`, in the same check;
- a map row naming a test that does not exist: card AUD.1.1's meta-test;
- an `assert` on elapsed time: card AUD.1.3's meta-test.

TQ2 (card AUD.1.3) and TQ4 (`tests/architecture/test_fakes_are_edges.py`) each have a guard for part of the check; TQ1
and TQ3 have none.
