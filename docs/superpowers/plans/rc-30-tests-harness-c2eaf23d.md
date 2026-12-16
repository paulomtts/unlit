# RC.30 tests(harness): the last six harness files run the real code — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** `test_reexec_neutral.py`, `test_hold_project_lock.py`, `test_launch.py`, `test_resolve_isolation.py` and
`services/test_launch_service.py` drive the code `build_app` wires over the edge fakes only; `helpers.py`,
`FakeLogTail`, `FakeRunFolders`, `FakeProjectLocks` and the last `Mock(spec=DetachFiles)` are deleted.

**Architecture:** Every test gets the real harness controller from `tests/modules/harness/application/wired.py` (`wired(...)` /
`controller(...)`, landed by RC.29, unchanged here). The project-lock tests run the real `ProcessLocks` over real lock
files in the sandbox; contention is a second real hold on another thread, asked with timeout 0 and synchronised with
`threading.Event`s and bounded joins. The launch service test builds its `LimitService` over `App.ports.harness.log_tail`
and the wired fake clock.

**Tech Stack:** Python 3, pytest, `uv`, `ruff`, `xarch`.

**Spec:** `docs/superpowers/specs/rc-30-tests-harness-c2eaf23d.md` (prepended in full below, then the plan).

Every code block in this plan was run against the checkout at `3f1d7097` before the plan was written: the five
rewritten files pass (61 + 17 ids in the harness application folder, each under 0.02 s), and so does the
`--keep-duplicates` run of the lock file.

---

# The spec

# RC.30 tests(harness): the last six harness files run the real code over `wired(...)`

Card `c2eaf23d`, subtask of story SE "Harness onto real code" (`38bccf1f`), milestone M09 "Real-code tests"
(`7d388aed`). Parent design: `docs/superpowers/specs/2026-12-09-real-code-tests-design.md` on branch
`docs/real-code-tests-spec` (commit `f649c345`), called **D** below with its line numbers. Parent plan:
`docs/superpowers/plans/2026-12-09-real-code-tests.md`, Story E, Task 30, and "The migration recipe". Sibling card
RC.29 (`a90ff635`, landed at `3f1d7097`) made `tests/modules/harness/application/wired.py` and migrated the first
eight files; its spec is `docs/superpowers/specs/rc-29-tests-harness-a90ff635.md`.

## 1. Goal

The six remaining test files of `tests/modules/harness/application/` stop building `HarnessController` or its services
over fakes of `unlit`'s own code (`FakeLogTail`, `FakeRunFolders`, `FakeProjectLocks`, `Mock(spec=DetachFiles)`, all
reached through `helpers.py` or built by hand) and instead run the code `build_app` wires, over the edge fakes only.
Every test keeps its path, its function name and its row ids, except the one id named in section 6; each proves at
least what it proved before (D 7, lines 457-474).

When the six files are done nothing names `helpers.py`, `FakeLogTail`, `FakeRunFolders`, `FakeProjectLocks` or
`Mock(spec=DetachFiles)` any more, so they go:

- delete `tests/modules/harness/application/helpers.py`;
- delete `tests/fakes/fake_log_tail.py`, `tests/fakes/fake_run_folders.py`, `tests/fakes/fake_project_locks.py`
  (no port test exists for them: there is no `tests/modules/harness/application/ports/` folder);
- in `tests/architecture/test_fakes_are_edges.py`, `LEGACY_HARNESS` becomes `()` (the name and its place in
  `_LEGACY_TUPLES` stay; only the milestone's last task deletes the legacy tuples), and `"DetachFiles"` leaves
  `LEGACY_MOCKS`. The removal is required, not optional: the guard
  `test_every_mock_listed_as_still_to_move_is_still_mocked` fails once no application test mocks `DetachFiles`.

## 2. Inherited constraints

- Only the edges are faked: the ten fakes of D 4.1 (lines 215-228) plus `Mock(spec=Reexec)`. Disk is real, in the
  sandbox (D 4.4, lines 280-298). `FakeLogTail`, `FakeRunFolders`, `FakeProjectLocks` are own-code/disk fakes
  (D 4.2-4.4); `Mock(spec=DetachFiles)` is an own fire-only port mock that goes the same way (D 4.5, lines 300-307).
- A test gets real code through the module's `wired.py`, which calls `wired_app` over `fake_edges` (D 5.3, lines
  364-401). A service-tier test builds its service over the adapters `App.ports` hands out (D 5.2, lines 341-362).
- Not loosening: an assertion on an own-code fake's record becomes an assertion on the `Result`, on a real read (a
  file, a second hold of the same lock), or on an edge fake's record; every id that goes is named in the commit body
  under `Dropped:` as `<id>: fake-only` or `<id>: moved to <test id>` (D 7, lines 461-467).
- Speed: every migrated test well under 1 s; `--durations=10` reported (D 8, lines 476-493). A contended lock is asked
  with timeout 0 (plan, Story E: "A lock another holder holds is a second hold of the same real lock, asked with
  timeout 0").
- The plan's interface, landed by RC.29 and consumed unchanged here: `wired(logs, now=NOON_ISH, probes, launcher,
  detacher) -> Wired`, `controller(**given) -> HarnessController`, `Wired(harness, app, fakes)`, plus `NOON_ISH`,
  `STEM`, `on_disk` (`tests/modules/harness/application/wired.py`). This card adds no keyword to `wired(...)`.
- Repository rules: no `#` comments in `tests/`; docstrings state the contract only; `uv run xarch where` was run for
  `test_hold_project_lock.py` and `services/test_launch_service.py` (integration tier: may import the harness
  controller, services, logic, domain, ports, contract, `kernel/`, `kernel/logic/`, `bootstrap/` and `tests/fakes/`;
  test code only from `tests/modules/harness/`). No `tests/scenario/` or `tests/soak/` file is touched.

## 3. What exists (the code wins over the card)

- Baseline: the six files collect 94 ids and run in about 0.1 s; they add up to 624 lines, as the card says.
- `tests/modules/harness/application/conftest.py` empties the sandbox before every test (autouse `fresh_sandbox()`).
  It is not changed.
- Real wiring (`unlit/bootstrap/app.py` `_harness`, about lines 567-593): `LocalLogTail`, `RunstoreRunFolders`,
  `LocalDetachFiles`, `ProcessProjectLocks(ProcessLocks(data_dir))`, `ReexecNeutralService(edges.reexec)`,
  `IsolationService(edges.probes)`, `LaunchService(edges.launcher, isolation, limits)`. `App.ports.harness` is
  `HarnessPorts(log_tail, run_folders, detach_files, project_locks)` (`unlit/bootstrap/ports.py:114-121`).
  `fake_edges` puts a `Mock(spec=Reexec)` at `w.fakes.reexec`.
- `ProcessLocks(data_dir)` uses the real monotonic clock and the real sleep, and keeps one process-wide registry of
  locks plus a per-thread set of held locks. A positive wait on a held lock is a real wall-clock wait; a hold that a
  test does not release makes every later test in the process see `LockOrderError` (D 9, Review Focus 3).
- The lock file of project `REPO` and name `n` is `DATA / "unlit" / "locks" / f"{project_digest(REPO.resolve())}.{n}.lock"`
  (import it as `from unlit.kernel.logic.project_digest import project_digest`: `unlit.kernel.logic.project_digest` is a
  module; the adapter digests `LocalFiles.real_path(REPO)`, which equals `REPO.resolve()` here, checked by running it).
  `REPO` (from `tests/fakes/edges.py`) need not exist.
- `HarnessController` maps `LockOrderError`, `UnsafeNameError` and `OSError` to `LockRefused(kind, message)` and
  `LockTimeoutError(path, timeout)` to `LockTimedOut(path, timeout)`; anything else propagates
  (`unlit/modules/harness/application/controller.py`, `_LOCK_REFUSED` about line 64). The name is checked by
  `single_component` before the port is asked (`lock_service.py:12-17`).
- The hold handle (`process_project_locks.py` `_Held`) binds `None`; a second enter raises `RuntimeError` before
  anything is taken. Releasing a `ProcessLock` that is not held raises `RuntimeError`.
- `LimitService.read_limit` asks the log once and reads the clock once, only when the log could be read
  (`limit_service.py:14-19`). `LocalLogTail` answers `None` for a missing file, as the empty `FakeLogTail` did.

## 4. Behaviour per migrated file

All files import from `tests.modules.harness.application.wired` (and `tests.fakes.edges` for `SANDBOX`, `DATA`,
`REPO`) and no longer import `helpers` or any of the three fakes. Path literals that the code could touch become
sandbox paths. Messages of real `OSError`s hold sandbox paths: expected values are built with f-strings from those
paths, and each expected text is the exact one a flipped run shows (recipe step 4).

### 4.1 `test_reexec_neutral.py` (87 lines, 9 ids, all kept)
- `_controller` goes, with its imports of the three fakes, `Mock(spec=DetachFiles)`, `helpers.limits` and the
  services. Each test does `w = wired()`, scripts `w.fakes.reexec.exec.side_effect`, calls
  `w.harness.reexec_neutral(...)` and asserts `w.fakes.reexec.exec.call_args_list` (an edge mock: allowed).
- Rows, `then` values and the call lists are unchanged. No test file holds `Mock(spec=Reexec)` itself afterwards;
  `EDGE_MOCKS` does not demand one, and is not changed.

### 4.2 `test_hold_project_lock.py` (110 lines, 22 ids; 21 kept, 1 moved)
The `holds` column (what `FakeProjectLocks` recorded) goes. The table keeps `given, when, then`, where `given` now
names real state set up before the call. Let `lock(n)` be the lock-file path of `REPO` and `n` (section 3).

| id | real state before the call | `when` | `then` | real read after |
|---|---|---|---|---|
| a free lock is held | none | `(REPO, "board")` | `LockHeld(ANY)` | `lock("board")` exists; while held, another thread asking `board` with timeout 0 gets `LockTimedOut` |
| the wait is passed as given | none | `(REPO, "git", 2.5)` | `LockHeld(ANY)` | as above, for `git` |
| a zero wait is passed as given | none | `(REPO, "git", 0)` | `LockHeld(ANY)` | as above, for `git` |
| a lock held past the wait times out | another thread holds `board` through a wired controller | `(REPO, "board", 0)` | `LockTimedOut(lock("board"), 0)` | the other thread's hold is untouched (it releases it cleanly after) |
| a different lock already held is refused | this thread holds `board` | `(REPO, "git")` | `LockRefused("LockOrderError", f"{lock('git')}: this thread already holds ['{lock('board')}']")` | — |
| a lock file that cannot be opened is refused | `lock("board")` written (e.g. `wired(logs={lock("board"): ""})`) then `chmod(0)` | `(REPO, "board")` | `LockRefused("PermissionError", f"[Errno 13] Permission denied: '{lock('board')}'")` | — |
| a locks folder that cannot be made is refused | a regular file at `DATA / "unlit"` (`wired(logs={DATA / "unlit": ""})`) | `(REPO, "board")` | `LockRefused("NotADirectoryError", f"[Errno 20] Not a directory: '{DATA / 'unlit' / 'locks'}'")` | — |

- The row `a lock held past the wait times out` changes its `when` from timeout 2.5 to 0 (a real 2.5 s wait would
  break the speed budget). The id is kept; the commit body says so. The reported wait `0` is what pins "the wait is
  passed as given" over real code; on a free lock the wait is not observable, which the commit body also states.
- `hold_project_lock` takes the lock before it returns `LockHeld`; the handle only releases it on leaving. So every
  `LockHeld` a test gets (the three `LockHeld` rows included) is released by entering and leaving its handle.
- Every lock a test takes is released by the test in `finally` (or by leaving its `with`); every thread a test starts
  is joined with a bounded `join(timeout=...)` and asserted not alive. The other holder waits on a
  `threading.Event` the main thread sets; it does not sleep.
- The permission row relies on the tests not running as root (uid 1000 here). If the suite ever runs as root, this row
  is the one to revisit; it is not skipped.
- `test_a_name_that_is_not_one_path_component_is_refused_before_the_port_is_asked` (6 ids kept): the `Result` as before,
  and `on_disk(DATA / "unlit" / "locks") is None` replaces `locks.holds == []` (nothing was opened or made).
- `test_leaving_the_held_lock_releases_it_once`: `bound is None` inside the `with`; inside, asking `git` in the same
  thread gives `LockRefused("LockOrderError", ...)` (the `board` hold is live); after the `with`, asking `git` gives
  `LockHeld` (the hold is gone; that `git` hold is released too); a second exit is not possible through the handle,
  and the next test of section 4.2 shows the handle cannot be re-entered, so "once" holds.
- `test_an_exception_in_the_body_propagates_and_releases_the_hold`: `ValueError("body")` propagates; afterwards another
  thread asking `board` with timeout 0 gets `LockHeld` (and releases it), where before the release it would have timed
  out.
- `test_a_handle_entered_twice_raises_and_takes_nothing`: the second enter raises `RuntimeError` and the body does not
  run; afterwards another thread asking `board` with timeout 0 gets `LockHeld` (nothing was taken).
- `test_an_error_the_controller_does_not_handle_propagates` (was a scripted `KeyError("boom")`): the real unhandled
  error is a repo path with an embedded NUL: `controller().hold_project_lock(HoldProjectLock(REPO / "a\0b", "board"))`
  raises `ValueError` matching `"embedded null"` (the real text is `lstat: embedded null character in path`, raised by
  the real-path lookup `LocalFiles.real_path` inside `ProcessLocks.lock`), and `ValueError` is not one of the refused
  kinds. The id is kept; the error type changes, the commit body says so. `ProcessLocks.lock` makes the `locks` folder
  before it reads the real path, so the real read after is `on_disk(DATA / "unlit" / "locks") == {}` (the folder made,
  no lock file in it), not `None` (checked by running it).

### 4.3 `test_launch.py` (115 lines, all ids kept)
- `LOG` moves under the sandbox, as `test_read_limit.py` does:
  `SANDBOX / "d" / "unlit" / "runs" / "r1" / "card" / "plan.1" / "stdout.log"`. `WORKTREE` becomes `SANDBOX / "w"`
  and `NOT_A_DIRECTORY` is built from it with an f-string (the text is scripted on the launcher edge; nothing reads
  the folder).
- `test_launch`: `given` keeps its keys; the test calls
  `controller(logs=given.get("logs"), probes=FakeProbeRunner(given.get("probes")), launcher=FakeProcessLauncher(given.get("launches")))`.
  Rows with no `logs` read a missing file (`LocalLogTail` gives `None`, the same as the empty fake). Every refusal is
  scripted on the launcher edge (allowed). `then` values unchanged.
- The other three tests swap `controller(runner=...)` to `controller(probes=...)`; `runner.calls` is an edge record and
  stays asserted.

### 4.4 `test_resolve_isolation.py` (171 lines, all ids kept)
Import swap to `wired.controller`; the keyword `runner=` becomes `probes=`. `FakeProbeRunner` is an edge fake; all
assertions stay. `test_a_cached_failure...` still builds a second controller: a new wired app has a new
`IsolationService`, so a fresh cache.

### 4.5 `services/test_probe_replay.py` (29 lines, ids kept, no change)
It already runs the real `IsolationService` over the edge fake `FakeProbeRunner`, imports no own-code fake and not
`helpers`, and needs nothing from `App.ports` (the service takes only the edge). It is left as it is. Its ids are
named in `docs/project/engine-test-map/test_launcher.md:15`.

### 4.6 `services/test_launch_service.py` (112 lines, all ids kept)
- `NOON_ISH`, `LOG`, `FakeClock` and `FakeLogTail` stop being local. `LOG` is a sandbox path (as in 4.3); `WORKTREE`
  a sandbox path.
- `_service(...)` takes a `Wired` (or builds one) and returns
  `LaunchService(launcher, IsolationService(runner), LimitService(w.app.ports.harness.log_tail, w.fakes.clock))`,
  the launcher and runner being the edge fakes the test made.
- `test_the_log_is_read_only_after_a_non_zero_exit` (3 ids kept): the log is written as a real file with
  `wired(logs={LOG: "working\n" + SESSION + "\n"})`. The `reads` column (`FakeLogTail.calls`, own code) becomes a
  clock-read delta: `before = w.fakes.clock.reads` before the launch, `w.fakes.clock.reads - before` after; `0` for
  `clean-exit-reads-no-log` and `timeout-reads-no-log`, `1` for `non-zero-exit-reads-the-log`. Because the file is
  readable in every row, a log read on exit 0 or a timeout would read the clock, so the delta pins "not read". The
  `hit` column is unchanged.
- Every other test keeps its assertions on `launcher.calls` and `runner.calls` (edge records).

## 5. Error paths (what the migrated lock tests pin over real code)

| Use case | Real condition in the sandbox | Result |
|---|---|---|
| `hold_project_lock` | the same lock held by another thread, asked with timeout 0 | `LockTimedOut(lock path, 0)` |
| `hold_project_lock` | another lock held by this thread | `LockRefused("LockOrderError", <real paths>)` |
| `hold_project_lock` | lock file with mode 0 | `LockRefused("PermissionError", ...)` |
| `hold_project_lock` | a file where `DATA/unlit` must be a folder | `LockRefused("NotADirectoryError", ...)` |
| `hold_project_lock` | a name that is not one path component | `LockRefused("UnsafeNameError", ...)`, nothing on disk |
| `hold_project_lock` | a repo path with a NUL | `ValueError` propagates, the empty `locks` folder and no lock file |
| `launch` / `resolve_isolation` | refusals scripted on `FakeProcessLauncher` / `FakeProbeRunner` (edges) | unchanged |

## 6. Ids that go

Exactly one, expected:

- `Dropped: tests/modules/harness/application/test_hold_project_lock.py::test_hold_project_lock[a default wait that runs out reports the wait the lock used]: moved to tests/modules/harness/adapters/test_process_lock.py::test_the_default_timeout_is_ten_minutes`
  (timeout `None` means a real 600 s wait over the real lock; the adapter test pins that the default is 600.0 and that
  the waited pauses add up to it; the controller's mapping of `LockTimeoutError(path, timeout)` to
  `LockTimedOut(path, timeout)` stays pinned by `a lock held past the wait times out`).

`diff /tmp/before.txt /tmp/after.txt` after the card shows only that line gone. Any other id that cannot be carried is
a stop-and-report, not a silent drop.

## 7. Test-map and docs

- No row of `docs/project/engine-test-map/` names a test of `test_hold_project_lock.py`, `test_launch.py` or
  `services/test_launch_service.py` by id; rows naming ids of `test_reexec_neutral.py` (`test_argv_guard.md:45-47`),
  `test_resolve_isolation.py` (`test_launcher.md:95-113`) and `test_probe_replay.py` (`test_launcher.md:15`) keep
  working because those ids are kept. No map edit is required.
- `docs/project/engine-test-map/test_locks.md:9` names `FakeProjectLocks` in a closed Finding's history; it may be
  reworded to say the fake was removed by this milestone. Not required by the meta-tests.
- No bug in `unlit/` is expected; if a real-code run shows one, it is fixed with a test in this card and, if it
  deviates from `am`, written up in `docs/project/engine-deviations.md`.

## 8. Tests that prove the card

All in the integration tier (`tests/modules/harness/application/`, the tier `xarch where` gives: they drive the wired
controller or a service over `App.ports` with only edge fakes), except the guard, which is the architecture tier.

1. The six files' 93 kept ids pass over real wiring (`uv run pytest -q --durations=10 <files>`), none over 1 s.
2. Recipe step 4, per file: one row per `Result` variant is flipped and seen to fail with the real outcome the id
   names, then put back. In particular, for `test_hold_project_lock.py`: `LockHeld`, `LockTimedOut`, each
   `LockRefused` kind, and the propagating `ValueError`; for `test_launch_service.py`: the `0`/`1` clock delta.
3. `tests/architecture/test_fakes_are_edges.py` passes with `LEGACY_HARNESS == ()` and without `"DetachFiles"` in
   `LEGACY_MOCKS` (architecture tier: it reads the test tree, not the code).
4. `tests/architecture` meta-tests pass (map rows name real tests, findings closed, no wall clock). No test asserts on
   the wall clock: the lock tests wait on `Event`s and bounded joins, never on time.
5. Leaks: `uv run pytest -q --keep-duplicates tests/modules/harness/application/test_hold_project_lock.py
   tests/modules/harness/application/test_hold_project_lock.py` (the file collected twice in one process) passes, and
   so does the full `uv run pytest -q`, which runs other users of `ProcessLocks` before and after it: no hold or thread
   outlives its test.
6. Gates: `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict`, all green.

## 9. Out of scope

- The eight files RC.29 migrated, and `wired.py` itself (no new keyword is needed).
- Every other module's tests; `tests/fakes/edges.py` and `tests/fakes/scripted_agent.py`; `tests/fakes/fake_board_port.py`
  (RC.77); `tests/scenario/`, `tests/soak/`, `tests/acceptance/`, `tests/cli/` (D 10, lines 508-516).
- Deleting `LEGACY_HARNESS` itself or any other legacy tuple (the milestone's last task).
- Any change of behaviour of `unlit/`.

## 10. Commit

One commit, `tests(harness): reexec_neutral, hold_project_lock, launch, resolve_isolation, launch_service run the real
code`, with in its body: the `Dropped:` line of section 6; the changed `when` of `a lock held past the wait times out`
(2.5 to 0); the changed error of `test_an_error_the_controller_does_not_handle_propagates` (`KeyError` to `ValueError`);
that `services/test_probe_replay.py` needed no change; the deleted helper and fakes and the guard edits.


---

# The plan

## Global Constraints

- Only edge fakes (`FakeClock`, `FakeIdSource`, `FakeSleeper`, `FakePolls`, `FakeGitPort`, `FakeCommandRunner`,
  `FakeProcessLauncher`, `FakeProbeRunner`, `FakeDetacher`, `FakeProcesses`) and `Mock(spec=Reexec)` may stand in for
  code; disk is real, in `SANDBOX`.
- Every test keeps its path, function name and ids, except exactly one id that goes (spec section 6).
- No `#` comments in `tests/` (tool directives like `# noqa` excepted); docstrings state the contract only.
- Every migrated test well under 1 s; a contended lock is asked with timeout 0; no test asserts on the wall clock or
  sleeps; every thread is joined with `join(timeout=...)` and asserted not alive; every lock taken is released.
- `wired.py`, `conftest.py`, `services/test_probe_replay.py`, `tests/scenario/`, `tests/soak/` and everything in
  `unlit/` stay unchanged.
- In `tests/architecture/test_fakes_are_edges.py` the name `LEGACY_HARNESS` and its place in `_LEGACY_TUPLES` stay;
  only its contents go (`LEGACY_HARNESS = ()`), and `"DetachFiles"` leaves `LEGACY_MOCKS`. Nothing else in the guard
  changes.
- Gates at the end of every task: `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict`.
- Never run `pkill`/`killall`; bound long runs with `timeout` (for example `timeout 900 uv run pytest -q`).

## Review Focus

1. **A lock hold leaking out of a test.** `ProcessLock`s are process-wide per path and `SANDBOX`'s path is the same in
   every test, so a hold a test forgets makes every later lock test see `LockOrderError` or `LockTimedOut`. Expected:
   every `LockHeld` is entered and left on the thread that got it. Pinned by Task 2 Step 5 (the file collected twice in
   one process, plus the adapter tests after it) and Task 5 Step 6 (full suite).
2. **A helper thread that never ends** (an assertion failing while another thread holds the lock). Expected: the
   `held_elsewhere` context sets `leave` and joins in `finally`; `held.wait` and `leave.wait` are bounded by `JOIN`.
   Pinned by Task 2 Step 4's flip of `a lock held past the wait times out`, which must fail fast (not hang) and leave
   the next run green.
3. **Running as root.** The `chmod(0)` row would not refuse for uid 0. Expected: the row fails loudly rather than being
   skipped (spec 4.2). Nothing to add: the row as written fails under root with a `LockHeld` instead of the refusal.
4. **The NUL repo path making a folder.** `ProcessLocks.lock` makes `locks/` before it reads the real path. Expected: the
   empty folder, no lock file. Pinned by `test_an_error_the_controller_does_not_handle_propagates` asserting
   `on_disk(LOCKS) == {}`.
5. **A log read hiding behind an unreadable file.** If the launch-service log file were missing, a forbidden read on
   exit 0 would not read the clock and the `0` delta would pass vacuously. Expected: the log is a real readable file in
   every row of `test_the_log_is_read_only_after_a_non_zero_exit`. Pinned by Task 4 Step 3's flip (exit 0 with delta
   `1` must fail showing delta `0`, and the `1` row must show `1`).

## File structure

| File | Change | Task |
|---|---|---|
| `tests/modules/harness/application/test_reexec_neutral.py` | rewrite: `wired()` + `w.fakes.reexec` | 1 |
| `tests/modules/harness/application/test_hold_project_lock.py` | rewrite: real locks, threads, real reads | 2 |
| `tests/modules/harness/application/test_launch.py` | sandbox paths, `wired.controller` keywords | 3 |
| `tests/modules/harness/application/test_resolve_isolation.py` | import swap, `runner=` to `probes=` | 3 |
| `tests/modules/harness/application/services/test_launch_service.py` | `LimitService` over `App.ports`, clock delta | 4 |
| `tests/modules/harness/application/helpers.py` | delete | 5 |
| `tests/fakes/fake_log_tail.py`, `tests/fakes/fake_run_folders.py`, `tests/fakes/fake_project_locks.py` | delete | 5 |
| `tests/architecture/test_fakes_are_edges.py` | `LEGACY_HARNESS = ()`, `"DetachFiles"` out of `LEGACY_MOCKS` | 5 |
| `docs/project/engine-test-map/test_locks.md:9` | say the fake was removed | 5 |

The tasks run in this order: Tasks 1-4 stop importing `helpers.py` one file at a time, and only Task 5 deletes it, so
every task leaves the gates green (the guard still sees `Mock(spec=DetachFiles)` in `helpers.py` until Task 5 deletes
both).

**About RED in this card.** The code under test exists and is not changed, so a rewritten test passes on its first run.
The red half of each cycle is the flip (recipe step 4): change one expected value per `Result` variant, run, see the
test fail with the real outcome the id names, put it back. Each task has that step; do not skip it.

---

### Task 1: `test_reexec_neutral.py` over the wired controller

**Files:**
- Modify: `tests/modules/harness/application/test_reexec_neutral.py` (whole file)

**Interfaces:**
- Consumes: `wired() -> Wired` from `tests/modules/harness/application/wired.py`; `Wired.harness: HarnessController`;
  `Wired.fakes.reexec: Mock` (a `Mock(spec=Reexec)` made by `fake_edges`).
- Produces: nothing used by later tasks.

- [ ] **Step 1: Record the id list before any change**

Run:
```bash
uv run pytest --collect-only -q tests/modules/harness/application/test_reexec_neutral.py tests/modules/harness/application/test_hold_project_lock.py tests/modules/harness/application/test_launch.py tests/modules/harness/application/test_resolve_isolation.py tests/modules/harness/application/services/test_probe_replay.py tests/modules/harness/application/services/test_launch_service.py | grep '::' | sort > /tmp/before.txt
wc -l /tmp/before.txt
```
Expected: a count (about 94); keep the file for Task 5.

- [ ] **Step 2: Rewrite the file**

Replace the whole of `tests/modules/harness/application/test_reexec_neutral.py` with:

```python
"""Use case: re-exec this process with no verification text in its argv."""
from unittest.mock import call

import pytest

from tests.modules.harness.application.wired import wired
from unlit.modules.harness.application.logic.argv_guard import FROM_ENV_FLAG, VERIFY_ENV
from unlit.modules.harness.contract import ArgvLeftAlone, ArgvVisible, ReexecNeutral

WARNING = "argv: verification commands visible in the process command line"
VISIBLE = ReexecNeutral(("/usr/bin/unlit", "run", "--verify", "x"), {})
NEUTRAL = call(["/usr/bin/unlit", "run", FROM_ENV_FLAG], {VERIFY_ENV: '["x"]'})


class Execed(Exception):
    """Stands in for an exec that succeeded and so never returned."""


@pytest.mark.parametrize("given, when, then, calls", [
    pytest.param(None, ReexecNeutral(("unlit", "run", "--card", "c"), {}), ArgvLeftAlone(), [], id="left-alone-no-verify"),
    pytest.param(
        None, ReexecNeutral(("unlit", "run", FROM_ENV_FLAG, "--verify", "x"), {VERIFY_ENV: '["operator"]'}), ArgvLeftAlone(), [],
        id="left-alone-already-neutral",
    ),
    pytest.param(None, ReexecNeutral(("unlit", "status", "--verify", "x"), {}), ArgvLeftAlone(), [], id="left-alone-other-command"),
    pytest.param(OSError("exec format error"), VISIBLE, ArgvVisible(WARNING), [NEUTRAL], id="visible-exec-failed"),
    pytest.param(FileNotFoundError("no interpreter"), VISIBLE, ArgvVisible(WARNING), [NEUTRAL], id="visible-interpreter-missing"),
    pytest.param(PermissionError("not executable"), VISIBLE, ArgvVisible(WARNING), [NEUTRAL], id="visible-permission-denied"),
])
def test_reexec_neutral_result(given, when, then, calls):
    w = wired()
    w.fakes.reexec.exec.side_effect = given
    result = w.harness.reexec_neutral(when)
    assert (result, w.fakes.reexec.exec.call_args_list) == (then, calls)


def test_a_neutralizable_argv_reaches_the_port_neutral():
    w = wired()
    w.fakes.reexec.exec.side_effect = Execed
    command = ReexecNeutral(("/usr/bin/unlit", "run", "--card", "c", "--verify", "uv run pytest"), {"UNLIT_TEST_KEPT": "yes"})
    with pytest.raises(Execed):
        w.harness.reexec_neutral(command)
    assert w.fakes.reexec.exec.call_args_list == [
        call(["/usr/bin/unlit", "run", FROM_ENV_FLAG, "--card", "c"], {"UNLIT_TEST_KEPT": "yes", VERIFY_ENV: '["uv run pytest"]'}),
    ]


def test_an_error_the_controller_does_not_handle_propagates():
    w = wired()
    w.fakes.reexec.exec.side_effect = RuntimeError("boom")
    with pytest.raises(RuntimeError, match="boom"):
        w.harness.reexec_neutral(VISIBLE)


def test_the_callers_environment_is_not_mutated_when_the_exec_fails():
    w = wired()
    w.fakes.reexec.exec.side_effect = OSError("exec format error")
    environ = {"PATH": "/bin", VERIFY_ENV: '["stale"]'}
    before = dict(environ)
    result = w.harness.reexec_neutral(ReexecNeutral(("/usr/bin/unlit", "run", "--verify", "x"), environ))
    assert (result, environ) == (ArgvVisible(WARNING), before)
```

- [ ] **Step 3: Run it**

Run: `uv run pytest -q tests/modules/harness/application/test_reexec_neutral.py --durations=5`
Expected: 9 passed, every duration under 0.05 s.

- [ ] **Step 4: Flip to see the real path, then put back**

Change the `then` of `visible-exec-failed` from `ArgvVisible(WARNING)` to `ArgvLeftAlone()`; run the file; expected:
FAIL showing `ArgvVisible(warning='argv: verification commands visible in the process command line')` on the left.
Change the `calls` of `left-alone-no-verify` from `[]` to `[NEUTRAL]`; run; expected: FAIL showing `[]` (the real
service never reached the edge). Put both back; run; expected: 9 passed.

- [ ] **Step 5: Lint**

Run: `uv run ruff check tests/modules/harness/application/test_reexec_neutral.py && uv run xarch check --strict`
Expected: no error.

- [ ] **Step 6: Commit**

```bash
git add tests/modules/harness/application/test_reexec_neutral.py
git commit -m "tests(harness): reexec_neutral runs the wired controller" -m "Each test takes the wired app and scripts the Reexec edge mock the app was built over (w.fakes.reexec); the call lists asserted are that edge's. The file no longer builds the controller over FakeRunFolders, FakeProjectLocks, Mock(spec=DetachFiles) or helpers.limits.

Dropped: none"
```

---

### Task 2: `test_hold_project_lock.py` over real lock files

**Files:**
- Modify: `tests/modules/harness/application/test_hold_project_lock.py` (whole file)

**Interfaces:**
- Consumes: `wired(logs: Mapping[Path, str] | None = None, ...) -> Wired` (writes each file, making its folders; a
  path outside `SANDBOX` raises `ValueError`), `controller(**given) -> HarnessController`, `on_disk(path: Path) ->
  object` (`None` when nothing is there; a folder is a dict of its entries) from `tests/modules/harness/application/wired.py`; `DATA`, `REPO` from
  `tests/fakes/edges.py`; `project_digest(path: Path) -> str` from `unlit.kernel.logic.project_digest`.
- Produces: nothing used by later tasks.

What the real code does (read before writing; all in `unlit/modules/harness/adapters/process_lock.py` and
`process_project_locks.py`):
- The wired app's `ProcessLocks(DATA / "unlit")` keeps lock files in `DATA / "unlit" / "locks"`, named
  `f"{project_digest(REPO.resolve())}.{name}.lock"`. `lock()` makes the folder on every call, before reading the real
  path of the repo.
- One `ProcessLock` per file path for the whole process; it is an `RLock` plus an `flock`. A thread may hold only one
  project lock: asking another raises `LockOrderError("<asked path>: this thread already holds ['<held path>']")`.
- `hold` acquires before it returns the handle; the handle's `__enter__` takes nothing and binds `None`, its `__exit__`
  releases (on the same thread only: an `RLock`), a second `__enter__` raises `RuntimeError`.
- Timeout `0` tries once: another thread's hold answers `LockTimeoutError(path, 0)`, mapped to
  `LockTimedOut(path, 0)` by the controller.

- [ ] **Step 1: Rewrite the file**

Replace the whole of `tests/modules/harness/application/test_hold_project_lock.py` with:

```python
"""Use case: take a project lock and hand the caller a hold to leave with `with`."""
import threading
from collections.abc import Callable, Iterator
from contextlib import AbstractContextManager, contextmanager, nullcontext
from pathlib import Path
from unittest.mock import ANY

import pytest

from tests.fakes.edges import DATA, REPO
from tests.modules.harness.application.wired import controller, on_disk, wired
from unlit.kernel.logic.project_digest import project_digest
from unlit.modules.harness.contract import HoldProjectLock, HoldProjectLockResult, LockHeld, LockRefused, LockTimedOut

LOCKS = DATA / "unlit" / "locks"
JOIN = 5.0


def lock(name: str) -> Path:
    """The lock file of project `REPO` and `name`."""
    return LOCKS / f"{project_digest(REPO.resolve())}.{name}.lock"


def raise_in_the_body(handle: AbstractContextManager[None]) -> None:
    """Enter `handle` and raise `ValueError("body")` inside it."""
    with handle:
        raise ValueError("body")


def run_the_body(handle: AbstractContextManager[None]) -> None:
    """Enter `handle`; the body fails the test if it ever runs."""
    with handle:
        pytest.fail("the body ran on a used handle")


def released(result: HoldProjectLockResult) -> HoldProjectLockResult:
    """`result`, after its hold was entered and left when it is a `LockHeld`."""
    if isinstance(result, LockHeld):
        with result.lock:
            pass
    return result


def ask(name: str, repo: Path = REPO) -> HoldProjectLockResult:
    """What a new wired controller answers for lock `name` of `repo`, waiting 0 s."""
    return controller().hold_project_lock(HoldProjectLock(repo, name, 0))


def elsewhere(name: str) -> HoldProjectLockResult:
    """What `ask(name)` answers on another thread; a hold it gets is released on that thread before it ends."""
    answers: list[HoldProjectLockResult] = []
    thread = threading.Thread(target=lambda: answers.append(released(ask(name))))
    thread.start()
    thread.join(timeout=JOIN)
    assert not thread.is_alive()
    return answers[0]


@contextmanager
def held_elsewhere(name: str) -> Iterator[None]:
    """Another thread holds lock `name` of `REPO`, through its own wired controller, for the body; it releases the
    lock there and ends before this returns."""
    answers: list[HoldProjectLockResult] = []
    held, leave = threading.Event(), threading.Event()

    def hold() -> None:
        result = ask(name)
        answers.append(result)
        if isinstance(result, LockHeld):
            with result.lock:
                held.set()
                leave.wait(timeout=JOIN)
        held.set()

    thread = threading.Thread(target=hold)
    thread.start()
    try:
        assert held.wait(timeout=JOIN)
        assert answers == [LockHeld(ANY)]
        yield
    finally:
        leave.set()
        thread.join(timeout=JOIN)
        assert not thread.is_alive()


@contextmanager
def held_here(name: str) -> Iterator[None]:
    """This thread holds lock `name` of `REPO`, through a wired controller, for the body."""
    result = ask(name)
    assert result == LockHeld(ANY)
    with result.lock:
        yield


@contextmanager
def unopenable(name: str) -> Iterator[None]:
    """The lock file of `REPO` and `name` exists with mode 0."""
    wired(logs={lock(name): ""})
    lock(name).chmod(0)
    yield


@contextmanager
def a_file_where_the_data_folder_goes() -> Iterator[None]:
    """A regular file stands at `DATA / "unlit"`, where the locks folder's parent must be made."""
    wired(logs={DATA / "unlit": ""})
    yield


def order(asked: str, holding: str) -> str:
    """The message of a `LockOrderError` for lock `asked` of `REPO` while this thread holds lock `holding` of `REPO`."""
    return f"{lock(asked)}: this thread already holds ['{lock(holding)}']"


def answered(
    given: Callable[[], AbstractContextManager[None]], when: HoldProjectLock
) -> tuple[HoldProjectLockResult, tuple[bool, HoldProjectLockResult]]:
    """Inside `given()`: what a new wired controller answers for `when`, then, while that answer stands, whether the lock
    file of `when.name` exists and what `elsewhere(when.name)` answers. A hold `when` got is left before this returns."""
    with given():
        result = controller().hold_project_lock(when)
        try:
            return result, (lock(when.name).exists(), elsewhere(when.name))
        finally:
            released(result)


@pytest.mark.parametrize("given, when, then, after", [
    pytest.param(
        nullcontext, HoldProjectLock(REPO, "board"), LockHeld(ANY), (True, LockTimedOut(lock("board"), 0)),
        id="a free lock is held",
    ),
    pytest.param(
        nullcontext, HoldProjectLock(REPO, "git", 2.5), LockHeld(ANY), (True, LockTimedOut(lock("git"), 0)),
        id="the wait is passed as given",
    ),
    pytest.param(
        nullcontext, HoldProjectLock(REPO, "git", 0), LockHeld(ANY), (True, LockTimedOut(lock("git"), 0)),
        id="a zero wait is passed as given",
    ),
    pytest.param(
        lambda: held_elsewhere("board"), HoldProjectLock(REPO, "board", 0), LockTimedOut(lock("board"), 0),
        (True, LockTimedOut(lock("board"), 0)), id="a lock held past the wait times out",
    ),
    pytest.param(
        lambda: held_here("board"), HoldProjectLock(REPO, "git"), LockRefused("LockOrderError", order("git", "board")),
        (False, LockHeld(ANY)), id="a different lock already held is refused",
    ),
    pytest.param(
        lambda: unopenable("board"), HoldProjectLock(REPO, "board"),
        LockRefused("PermissionError", f"[Errno 13] Permission denied: '{lock('board')}'"),
        (True, LockRefused("PermissionError", f"[Errno 13] Permission denied: '{lock('board')}'")),
        id="a lock file that cannot be opened is refused",
    ),
    pytest.param(
        a_file_where_the_data_folder_goes, HoldProjectLock(REPO, "board"),
        LockRefused("NotADirectoryError", f"[Errno 20] Not a directory: '{LOCKS}'"),
        (False, LockRefused("NotADirectoryError", f"[Errno 20] Not a directory: '{LOCKS}'")),
        id="a locks folder that cannot be made is refused",
    ),
])
def test_hold_project_lock(given, when, then, after):
    assert answered(given, when) == (then, after)


@pytest.mark.parametrize("name", [
    pytest.param("", id="empty"),
    pytest.param(".", id="dot"),
    pytest.param("..", id="dot-dot"),
    pytest.param("a/b", id="a slash"),
    pytest.param("../x", id="a climb out of the locks folder"),
    pytest.param("a\0b", id="a NUL"),
])
def test_a_name_that_is_not_one_path_component_is_refused_before_the_port_is_asked(name):
    result = controller().hold_project_lock(HoldProjectLock(REPO, name))
    assert (result, on_disk(LOCKS)) == (LockRefused("UnsafeNameError", f"{name!r} is not a single path component"), None)


def test_leaving_the_held_lock_releases_it_once():
    harness = controller()
    result = harness.hold_project_lock(HoldProjectLock(REPO, "board"))
    assert isinstance(result, LockHeld)
    with result.lock as bound:
        inside = harness.hold_project_lock(HoldProjectLock(REPO, "git"))
    after = released(harness.hold_project_lock(HoldProjectLock(REPO, "git")))
    assert (bound, inside, after) == (None, LockRefused("LockOrderError", order("git", "board")), LockHeld(ANY))


def test_an_exception_in_the_body_propagates_and_releases_the_hold():
    result = controller().hold_project_lock(HoldProjectLock(REPO, "board"))
    assert isinstance(result, LockHeld)
    with pytest.raises(ValueError, match="body"):
        raise_in_the_body(result.lock)
    assert elsewhere("board") == LockHeld(ANY)


def test_a_handle_entered_twice_raises_and_takes_nothing():
    result = controller().hold_project_lock(HoldProjectLock(REPO, "board"))
    assert isinstance(result, LockHeld)
    with result.lock:
        pass
    with pytest.raises(RuntimeError):
        run_the_body(result.lock)
    assert elsewhere("board") == LockHeld(ANY)


def test_an_error_the_controller_does_not_handle_propagates():
    with pytest.raises(ValueError, match="embedded null"):
        controller().hold_project_lock(HoldProjectLock(REPO / "a\0b", "board"))
    assert on_disk(LOCKS) == {}
```

Notes for the reader of this code:
- `given` is a zero-argument callable that returns a context manager: the parametrize values are built once at
  collection, and a context manager can be entered only once.
- `after` is `(the lock file of when.name exists, what another thread asking when.name with timeout 0 gets)`, read
  while the call's answer still stands (the hold not yet left, the other holder still holding).
- The `try`/`finally` lives in the helper `answered`, not in the test: the `xarch` rule `scenario-coverage` refuses a
  `try` in a test body (`test_hold_project_lock has a \`try\` in its body`).
- The `a different lock already held is refused` row's `after` is `LockHeld(ANY)`: nothing of `git` was taken, so
  another thread can take it (and releases it on that thread).

- [ ] **Step 2: Run it**

Run: `uv run pytest -q tests/modules/harness/application/test_hold_project_lock.py --durations=5`
Expected: 17 passed, every duration under 0.05 s.

- [ ] **Step 3: Check the id list of the file**

Run: `uv run pytest --collect-only -q tests/modules/harness/application/test_hold_project_lock.py | grep '::' | sort | diff <(grep test_hold_project_lock.py /tmp/before.txt) -`
Expected: exactly one line, `< ...::test_hold_project_lock[a default wait that runs out reports the wait the lock used]`.

- [ ] **Step 4: Flip one row per `Result` variant, then put back**

One at a time, change the expected value, run the file, check the failure shows the real outcome, put it back:
1. `a free lock is held`: `then` to `LockTimedOut(lock("board"), 0)`; expected FAIL with `LockHeld(lock=<...>)` on the left.
2. `a lock held past the wait times out`: `then` to `LockHeld(ANY)`; expected FAIL with
   `LockTimedOut(path=PosixPath('.../locks/<digest>.board.lock'), timeout=0)`, the run finishing within seconds (no hang).
3. `a different lock already held is refused`: change `order("git", "board")` to `order("board", "git")`; expected FAIL
   showing the real message `.../<digest>.git.lock: this thread already holds ['.../<digest>.board.lock']`.
4. `a lock file that cannot be opened is refused`: kind to `"OSError"`; expected FAIL showing `'PermissionError'`.
5. `a locks folder that cannot be made is refused`: kind to `"FileExistsError"`; expected FAIL showing `'NotADirectoryError'`.
6. `test_an_error_the_controller_does_not_handle_propagates`: `match="embedded null"` to `match="boom"`; expected FAIL
   whose message is `lstat: embedded null character in path`.
Then run the file again: 17 passed.

- [ ] **Step 5: No hold or thread outlives a test**

Run:
```bash
F=tests/modules/harness/application/test_hold_project_lock.py
uv run pytest -q --keep-duplicates $F $F tests/modules/harness/adapters
```
Expected: all pass (the lock file run twice in one process, then the adapter tests that use `ProcessLocks`).

- [ ] **Step 6: Lint**

Run: `uv run ruff check tests/modules/harness/application/test_hold_project_lock.py && uv run xarch check --strict`
Expected: no error.

- [ ] **Step 7: Commit**

```bash
git add tests/modules/harness/application/test_hold_project_lock.py
git commit -m "tests(harness): hold_project_lock holds real lock files through the wired controller" -m "The holds column (what FakeProjectLocks recorded) goes: given now sets up real state (another thread holding the lock through its own wired controller, this thread holding another lock, a lock file with mode 0, a file where the data folder goes), and every row reads after the call whether the lock file exists and what another thread asking the same lock with timeout 0 gets. Every hold is left on its own thread; every helper thread waits on an Event and is joined with a bounded join.

a lock held past the wait times out: its when changes from timeout 2.5 to 0 (a real 2.5 s wait would break the speed budget); the id is kept. The reported wait 0 pins that the wait is passed as given; on a free lock the wait is not observable, so the three LockHeld rows pin the hold, not the wait.

test_an_error_the_controller_does_not_handle_propagates: the scripted KeyError becomes the real unhandled error, a repo path with a NUL (ValueError: lstat: embedded null character in path); the locks folder is made, no lock file.

The unsafe-name rows read that nothing is under the locks folder; the release tests read a second real hold instead of the fake's counters.

Dropped: tests/modules/harness/application/test_hold_project_lock.py::test_hold_project_lock[a default wait that runs out reports the wait the lock used]: moved to tests/modules/harness/adapters/test_process_lock.py::test_the_default_timeout_is_ten_minutes"
```

---

### Task 3: `test_launch.py` and `test_resolve_isolation.py` over the wired controller

**Files:**
- Modify: `tests/modules/harness/application/test_launch.py` (imports, constants, `test_launch`'s `controller(...)` call, one keyword)
- Modify: `tests/modules/harness/application/test_resolve_isolation.py` (one import, every `runner=` keyword)

**Interfaces:**
- Consumes: `controller(logs=..., probes=..., launcher=...) -> HarnessController` from `tests/modules/harness/application/wired.py`
  (`logs: Mapping[Path, str] | None`; `probes: FakeProbeRunner | None`; `launcher: FakeProcessLauncher | None`);
  `SANDBOX` from `tests/fakes/edges.py`.
- Produces: nothing used by later tasks.

- [ ] **Step 1: Rewrite `test_launch.py`**

Replace the whole of `tests/modules/harness/application/test_launch.py` with:

```python
"""Use case: launch one agent process under a launcher mode and answer what happened."""
from datetime import UTC, datetime

import pytest

from tests.fakes.edges import SANDBOX
from tests.fakes.fake_probe_runner import FakeProbeRunner
from tests.fakes.fake_process_launcher import FakeProcessLauncher
from tests.modules.harness.application.wired import controller
from unlit.kernel.limits import LimitHit
from unlit.modules.harness.contract import (
    IsolationUnavailable,
    Launch,
    Launched,
    LauncherUnsupported,
    LaunchHandle,
    LaunchRefused,
    Outcome,
    ResolveIsolation,
)
from unlit.modules.harness.domain.errors import IsolationUnavailableError
from unlit.modules.harness.domain.launcher_form import BWRAP_PREFIX, SEAM_REASON, UNKNOWN_REASON, UNSHARE_PREFIX

LOG = SANDBOX / "d" / "unlit" / "runs" / "r1" / "card" / "plan.1" / "stdout.log"
WORKTREE = SANDBOX / "w"
HANDLE = LaunchHandle()
ARGV = ("claude", "-p", "hi")
SESSION = "You've hit your session limit · resets 10pm (America/Sao_Paulo)"
SESSION_HIT = LimitHit("session", datetime(2026, 10, 8, 1, 0, tzinfo=UTC), SESSION)
SHOWN_BWRAP = " ".join([*BWRAP_PREFIX, "true"])
SHOWN_UNSHARE = " ".join([*UNSHARE_PREFIX, "true"])
EMPTY_ARGV = "launcher argv is empty: there is no program to run"
NOT_A_DIRECTORY = (
    f"launcher cwd is not a directory: {WORKTREE} -- the worktree step runs before any dispatch, so this is a bug above"
    " the launcher, not a harness failure"
)
BAD_TIMEOUT = "launcher timeout must be positive, got nan"


def _launch(mode: str = "direct", argv: tuple[str, ...] = ARGV, timeout: float = 30.0) -> Launch:
    return Launch(mode=mode, argv=argv, cwd=WORKTREE, timeout=timeout, stdout_path=LOG, handle=HANDLE)


def _ended(exit_code: int | None) -> Outcome:
    return Outcome(argv=list(ARGV), exit_code=exit_code, timed_out=exit_code is None, duration=2.5, stdout_path=LOG)


@pytest.mark.parametrize("given, when, then", [
    pytest.param({"launches": [_ended(0)], "logs": {LOG: SESSION + "\n"}}, _launch(), Launched(_ended(0), None),
                 id="direct-exits-zero"),
    pytest.param({"launches": [_ended(1)], "logs": {LOG: "working\n" + SESSION + "\n"}}, _launch(),
                 Launched(_ended(1), SESSION_HIT), id="non-zero-exit-with-a-limit-line"),
    pytest.param({"launches": [_ended(1)], "logs": {LOG: "all fine\n"}}, _launch(), Launched(_ended(1), None),
                 id="non-zero-exit-no-limit"),
    pytest.param({"launches": [_ended(None)], "logs": {LOG: SESSION + "\n"}}, _launch(), Launched(_ended(None), None),
                 id="timed-out"),
    pytest.param({"launches": [_ended(-9)], "logs": {LOG: "all fine\n"}}, _launch(), Launched(_ended(-9), None),
                 id="killed-by-the-handle"),
    pytest.param({"probes": {"bwrap": 0}, "launches": [_ended(0)]}, _launch("bwrap"), Launched(_ended(0), None),
                 id="bwrap-launches"),
    pytest.param({"launches": [_ended(0)]}, _launch("container"), LauncherUnsupported("container", SEAM_REASON),
                 id="container-unsupported"),
    pytest.param({"launches": [_ended(0)]}, _launch("docker"), LauncherUnsupported("docker", UNKNOWN_REASON),
                 id="unknown-mode-unsupported"),
    pytest.param({"probes": {"bwrap": 1}, "launches": [_ended(0)]}, _launch("bwrap"),
                 IsolationUnavailable("bwrap", f"{SHOWN_BWRAP} exited 1"), id="bwrap-unavailable"),
    pytest.param(
        {"probes": {"unshare": FileNotFoundError(2, "No such file or directory", "unshare")}, "launches": [_ended(0)]},
        _launch("unshare"),
        IsolationUnavailable(
            "unshare", f"{SHOWN_UNSHARE} could not start: [Errno 2] No such file or directory: 'unshare'"
        ),
        id="unshare-unavailable",
    ),
    pytest.param({"launches": [ValueError(EMPTY_ARGV)]}, _launch(argv=()), LaunchRefused("ValueError", EMPTY_ARGV),
                 id="empty-argv-refused"),
    pytest.param({"launches": [NotADirectoryError(NOT_A_DIRECTORY)]}, _launch(),
                 LaunchRefused("NotADirectoryError", NOT_A_DIRECTORY), id="cwd-not-a-directory-refused"),
    pytest.param({"launches": [FileNotFoundError(2, "No such file or directory", "claude")]}, _launch(),
                 LaunchRefused("FileNotFoundError", "[Errno 2] No such file or directory: 'claude'"),
                 id="missing-executable-refused"),
    pytest.param({"launches": [ValueError(BAD_TIMEOUT)]}, _launch(timeout=float("nan")),
                 LaunchRefused("ValueError", BAD_TIMEOUT), id="bad-timeout-refused"),
])
def test_launch(given, when, then):
    harness = controller(
        logs=given.get("logs"),
        probes=FakeProbeRunner(given.get("probes")),
        launcher=FakeProcessLauncher(given.get("launches")),
    )

    assert harness.launch(when) == then


def test_an_isolation_error_out_of_the_launcher_is_never_a_refusal():
    harness = controller(launcher=FakeProcessLauncher([IsolationUnavailableError("bwrap", "gone")]))

    assert harness.launch(_launch()) == IsolationUnavailable("bwrap", "gone")


def test_an_interruption_propagates():
    harness = controller(launcher=FakeProcessLauncher([KeyboardInterrupt("stopped")]))

    with pytest.raises(KeyboardInterrupt, match="stopped"):
        harness.launch(_launch())


def test_a_launch_after_resolve_isolation_probes_the_mode_no_more():
    runner = FakeProbeRunner({"bwrap": 0})
    harness = controller(probes=runner, launcher=FakeProcessLauncher([_ended(0)]))

    harness.resolve_isolation(ResolveIsolation("bwrap"))
    result = harness.launch(_launch("bwrap"))

    assert (result, runner.calls) == (Launched(_ended(0), None), [[*BWRAP_PREFIX, "true"]])
```

Rows with no `logs` key pass `logs=None`: nothing is written and the real `LocalLogTail` reads a missing file as
`None`, as the empty fake did.

- [ ] **Step 2: Rewrite `test_resolve_isolation.py`**

Replace the whole of `tests/modules/harness/application/test_resolve_isolation.py` with:

```python
"""Use case: resolve an isolation request into the launcher mode this host can run."""
import re

import pytest

from tests.fakes.fake_probe_runner import FakeProbeRunner
from tests.modules.harness.application.wired import controller
from unlit.modules.harness.contract import (
    ISOLATION_NONE_WARNING,
    Isolation,
    IsolationResolved,
    IsolationUnavailable,
    ResolveIsolation,
)
from unlit.modules.harness.domain.errors import ProbeTimedOutError

BWRAP_FORM = [
    "bwrap", "--bind", "/", "/", "--dev-bind", "/dev", "/dev", "--proc", "/proc", "--unshare-pid", "--die-with-parent",
    "--new-session",
]
UNSHARE_FORM = ["unshare", "--user", "--map-root-user", "--pid", "--fork", "--mount-proc"]
BWRAP_PROBE = [*BWRAP_FORM, "true"]
UNSHARE_PROBE = [*UNSHARE_FORM, "true"]
SHOWN_BWRAP = " ".join(BWRAP_PROBE)
SHOWN_UNSHARE = " ".join(UNSHARE_PROBE)

UNKNOWN_REQUEST = "isolation must be auto, bwrap, unshare or none, got {requested!r}"


@pytest.mark.parametrize("given, when, then", [
    pytest.param({"bwrap": 0}, ResolveIsolation("auto"), IsolationResolved(Isolation("bwrap", None)),
                 id="auto-takes-bwrap"),
    pytest.param({"bwrap": 1, "unshare": 0}, ResolveIsolation("auto"), IsolationResolved(Isolation("unshare", None)),
                 id="auto-falls-back-to-unshare"),
    pytest.param(
        {"bwrap": 1, "unshare": FileNotFoundError(2, "No such file or directory", "unshare")}, ResolveIsolation("auto"),
        IsolationResolved(Isolation("direct", ISOLATION_NONE_WARNING)), id="auto-lands-on-direct-with-the-warning",
    ),
    pytest.param({}, ResolveIsolation("none"), IsolationResolved(Isolation("direct", None)), id="none-is-direct"),
    pytest.param({"bwrap": 0}, ResolveIsolation("bwrap"), IsolationResolved(Isolation("bwrap", None)),
                 id="bwrap-works"),
    pytest.param({"bwrap": 0, "unshare": 0}, ResolveIsolation("unshare"), IsolationResolved(Isolation("unshare", None)),
                 id="unshare-works"),
    pytest.param({"bwrap": 1}, ResolveIsolation("bwrap"), IsolationUnavailable("bwrap", f"{SHOWN_BWRAP} exited 1"),
                 id="bwrap-exits-non-zero"),
    pytest.param({"unshare": 1}, ResolveIsolation("unshare"),
                 IsolationUnavailable("unshare", f"{SHOWN_UNSHARE} exited 1"), id="unshare-exits-non-zero"),
    pytest.param(
        {"bwrap": FileNotFoundError(2, "No such file or directory", "bwrap")}, ResolveIsolation("bwrap"),
        IsolationUnavailable("bwrap", f"{SHOWN_BWRAP} could not start: [Errno 2] No such file or directory: 'bwrap'"),
        id="bwrap-cannot-start",
    ),
    pytest.param(
        {"bwrap": PermissionError(13, "Permission denied", "bwrap")}, ResolveIsolation("bwrap"),
        IsolationUnavailable("bwrap", f"{SHOWN_BWRAP} could not start: [Errno 13] Permission denied: 'bwrap'"),
        id="bwrap-permission-denied",
    ),
    pytest.param({"bwrap": ProbeTimedOutError(10.0)}, ResolveIsolation("bwrap"),
                 IsolationUnavailable("bwrap", f"{SHOWN_BWRAP} timed out after 10s"), id="bwrap-times-out"),
    pytest.param({"unshare": -9}, ResolveIsolation("unshare"),
                 IsolationUnavailable("unshare", f"{SHOWN_UNSHARE} exited -9"), id="unshare-killed-by-a-signal"),
])
def test_resolve_isolation(given, when, then):
    assert controller(probes=FakeProbeRunner(given)).resolve_isolation(when) == then


def test_auto_takes_bwrap_without_probing_unshare():
    runner = FakeProbeRunner({"bwrap": 0, "unshare": 0})

    controller(probes=runner).resolve_isolation(ResolveIsolation("auto"))

    assert runner.calls == [BWRAP_PROBE]


def test_auto_falls_back_through_both_probes():
    runner = FakeProbeRunner({"bwrap": 1, "unshare": 0})

    controller(probes=runner).resolve_isolation(ResolveIsolation("auto"))

    assert runner.calls == [BWRAP_PROBE, UNSHARE_PROBE]


def test_none_probes_nothing():
    runner = FakeProbeRunner({"bwrap": 0, "unshare": 0})

    controller(probes=runner).resolve_isolation(ResolveIsolation("none"))

    assert runner.calls == []


@pytest.mark.parametrize("mode, probe", [
    pytest.param("bwrap", BWRAP_PROBE, id="bwrap"),
    pytest.param("unshare", UNSHARE_PROBE, id="unshare"),
])
def test_an_explicit_mode_that_cannot_start_probes_only_itself(mode, probe):
    runner = FakeProbeRunner({"bwrap": 1, "unshare": 1})

    result = controller(probes=runner).resolve_isolation(ResolveIsolation(mode))

    assert (type(result), runner.calls) == (IsolationUnavailable, [probe])


@pytest.mark.parametrize("mode, probe", [
    pytest.param("bwrap", BWRAP_PROBE, id="bwrap"),
    pytest.param("unshare", UNSHARE_PROBE, id="unshare"),
])
def test_an_explicit_mode_that_starts_probes_only_itself(mode, probe):
    runner = FakeProbeRunner({"bwrap": 0, "unshare": 0})

    controller(probes=runner).resolve_isolation(ResolveIsolation(mode))

    assert runner.calls == [probe]


def test_resolving_twice_probes_each_mode_once_in_total():
    runner = FakeProbeRunner({"bwrap": 1, "unshare": 1})
    harness = controller(probes=runner)

    first = harness.resolve_isolation(ResolveIsolation("auto"))
    second = harness.resolve_isolation(ResolveIsolation("auto"))

    assert (runner.calls, first == second) == ([BWRAP_PROBE, UNSHARE_PROBE], True)


def test_a_cached_failure_is_answered_again_without_a_probe():
    runner = FakeProbeRunner({"bwrap": 1})
    harness = controller(probes=runner)
    unavailable = IsolationUnavailable("bwrap", f"{SHOWN_BWRAP} exited 1")

    first = harness.resolve_isolation(ResolveIsolation("bwrap"))
    runner.answers["bwrap"] = 0
    second = harness.resolve_isolation(ResolveIsolation("bwrap"))

    assert (first, second, len(runner.calls)) == (unavailable, unavailable, 1)
    fresh = controller(probes=FakeProbeRunner({"bwrap": 0}))
    assert fresh.resolve_isolation(ResolveIsolation("bwrap")) == IsolationResolved(Isolation("bwrap", None))


def test_a_runner_bug_propagates_and_is_not_remembered():
    runner = FakeProbeRunner({"bwrap": RuntimeError("runner bug")})
    harness = controller(probes=runner)

    with pytest.raises(RuntimeError, match="runner bug"):
        harness.resolve_isolation(ResolveIsolation("bwrap"))

    runner.answers["bwrap"] = 0
    assert harness.resolve_isolation(ResolveIsolation("bwrap")) == IsolationResolved(Isolation("bwrap", None))


def test_a_runner_that_changes_its_argv_does_not_change_the_detail():
    runner = FakeProbeRunner({"bwrap": 1}, mutates=True)

    result = controller(probes=runner).resolve_isolation(ResolveIsolation("bwrap"))

    assert result == IsolationUnavailable("bwrap", f"{SHOWN_BWRAP} exited 1")


@pytest.mark.parametrize("requested", [
    pytest.param("direct", id="direct"),
    pytest.param("container", id="container"),
    pytest.param("", id="empty"),
    pytest.param("AUTO", id="upper-case-auto"),
])
def test_an_unknown_request_is_refused_and_probes_nothing(requested):
    runner = FakeProbeRunner({"bwrap": 0, "unshare": 0})
    harness = controller(probes=runner)

    with pytest.raises(ValueError, match=f"^{re.escape(UNKNOWN_REQUEST.format(requested=requested))}$"):
        harness.resolve_isolation(ResolveIsolation(requested))

    assert runner.calls == []
```

(The only changes from the current file: `helpers import controller` becomes `wired import controller`, and every
`controller(runner=` becomes `controller(probes=`.)

- [ ] **Step 3: Run both**

Run: `uv run pytest -q tests/modules/harness/application/test_launch.py tests/modules/harness/application/test_resolve_isolation.py --durations=5`
Expected: 44 passed, every duration under 0.05 s.

- [ ] **Step 4: Flip one row per variant, then put back**

In `test_launch.py`: change the `then` of `non-zero-exit-with-a-limit-line` to `Launched(_ended(1), None)`; expected
FAIL showing the real `LimitHit('session', ...)` read from the sandbox file. Change `direct-exits-zero`'s `then` to
`Launched(_ended(0), SESSION_HIT)`; expected FAIL showing `None` (exit 0 reads no log). Change `bwrap-unavailable`'s
detail to `"x"`; expected FAIL showing `... exited 1`. In `test_resolve_isolation.py` change `auto-takes-bwrap`'s
`then` to `IsolationResolved(Isolation("unshare", None))`; expected FAIL showing `'bwrap'`. Put all back; run; 44 passed.

- [ ] **Step 5: Lint**

Run: `uv run ruff check tests/modules/harness/application/test_launch.py tests/modules/harness/application/test_resolve_isolation.py && uv run xarch check --strict`
Expected: no error.

- [ ] **Step 6: Commit**

```bash
git add tests/modules/harness/application/test_launch.py tests/modules/harness/application/test_resolve_isolation.py
git commit -m "tests(harness): launch and resolve_isolation run the wired controller" -m "test_launch writes its logs as real files in the sandbox and reads them through the real LocalLogTail; LOG and WORKTREE are sandbox paths, and the cwd refusal text is built from WORKTREE. Refusals stay scripted on the launcher edge; probe calls stay asserted on the probe-runner edge. test_resolve_isolation swaps helpers.controller for wired.controller; a second controller is a new wired app with a fresh isolation cache.

Dropped: none"
```

---

### Task 4: `services/test_launch_service.py` over `App.ports`

**Files:**
- Modify: `tests/modules/harness/application/services/test_launch_service.py` (whole file)
- Unchanged, checked: `tests/modules/harness/application/services/test_probe_replay.py` (it already runs the real `IsolationService` over the edge
  `FakeProbeRunner` and imports no own-code fake)

**Interfaces:**
- Consumes: `wired(logs=...) -> Wired`, `Wired` from `tests/modules/harness/application/wired.py`; `Wired.app.ports.harness.log_tail` (the real
  `LocalLogTail`); `Wired.fakes.clock` (a `FakeClock`, `reads: int` counts `now()` calls); `SANDBOX`.
- Produces: nothing used by later tasks.

`LimitService.read_limit` (`unlit/modules/harness/application/services/limit_service.py`) reads the clock once, and
only when the log could be read. The log is a real readable file in every row of
`test_the_log_is_read_only_after_a_non_zero_exit`, so a clock read is exactly a log read.

- [ ] **Step 1: Rewrite the file**

Replace the whole of `tests/modules/harness/application/services/test_launch_service.py` with:

```python
from datetime import UTC, datetime

import pytest

from tests.fakes.edges import SANDBOX
from tests.fakes.fake_probe_runner import FakeProbeRunner
from tests.fakes.fake_process_launcher import FakeProcessLauncher
from tests.modules.harness.application.wired import Wired, wired
from unlit.kernel.limits import LimitHit
from unlit.modules.harness.application.services.isolation_service import IsolationService
from unlit.modules.harness.application.services.launch_service import LaunchService
from unlit.modules.harness.application.services.limit_service import LimitService
from unlit.modules.harness.domain.errors import IsolationUnavailableError, UnsupportedLauncherError
from unlit.modules.harness.domain.launcher_form import BWRAP_PREFIX, SEAM_REASON, UNKNOWN_REASON, UNSHARE_PREFIX
from unlit.modules.harness.domain.outcome import Outcome
from unlit.modules.harness.domain.published import LaunchHandle

WORKTREE = SANDBOX / "w"
LOG = SANDBOX / "d" / "unlit" / "runs" / "r1" / "card" / "plan.1" / "stdout.log"
ARGV = ("claude", "-p", "hi")
SESSION = "You've hit your session limit · resets 10pm (America/Sao_Paulo)"
BWRAP_PROBE = [*BWRAP_PREFIX, "true"]
UNSHARE_PROBE = [*UNSHARE_PREFIX, "true"]


def _service(launcher: FakeProcessLauncher, runner: FakeProbeRunner | None = None, w: Wired | None = None) -> LaunchService:
    """A `LaunchService` over `launcher`, `runner` (a new `FakeProbeRunner()` when `None`) and the log tail and clock
    of `w` (a new `wired()` when `None`)."""
    w = wired() if w is None else w
    return LaunchService(
        launcher,
        IsolationService(FakeProbeRunner() if runner is None else runner),
        LimitService(w.app.ports.harness.log_tail, w.fakes.clock),
    )


def _ended(exit_code: int | None) -> Outcome:
    return Outcome(argv=list(ARGV), exit_code=exit_code, timed_out=exit_code is None, duration=1.0, stdout_path=LOG)


def _launch(service: LaunchService, mode: str, handle: LaunchHandle | None = None) -> tuple[Outcome, LimitHit | None]:
    return service.launch(
        mode, ARGV, cwd=WORKTREE, timeout=30.0, stdout_path=LOG, handle=LaunchHandle() if handle is None else handle
    )


@pytest.mark.parametrize("mode, probe", [
    pytest.param("bwrap", BWRAP_PROBE, id="bwrap"),
    pytest.param("unshare", UNSHARE_PROBE, id="unshare"),
])
def test_an_unavailable_isolation_is_raised_before_anything_is_launched(mode, probe):
    launcher = FakeProcessLauncher([_ended(0)])

    with pytest.raises(IsolationUnavailableError) as raised:
        _launch(_service(launcher, FakeProbeRunner({mode: 1})), mode)

    assert (raised.value.mode, raised.value.detail, launcher.calls) == (mode, f"{' '.join(probe)} exited 1", [])


@pytest.mark.parametrize("mode, reason", [
    pytest.param("container", SEAM_REASON, id="container"),
    pytest.param("docker", UNKNOWN_REASON, id="unknown"),
])
def test_a_mode_that_cannot_run_reaches_no_probe(mode, reason):
    runner = FakeProbeRunner({"bwrap": 0, "unshare": 0})

    with pytest.raises(UnsupportedLauncherError) as raised:
        _launch(_service(FakeProcessLauncher([_ended(0)]), runner), mode)

    assert (raised.value.reason, runner.calls) == (reason, [])


def test_direct_probes_nothing():
    runner = FakeProbeRunner({"bwrap": 0, "unshare": 0})

    _launch(_service(FakeProcessLauncher([_ended(0)]), runner), "direct")

    assert runner.calls == []


def test_two_launches_under_one_mode_probe_it_once():
    runner = FakeProbeRunner({"bwrap": 0})
    service = _service(FakeProcessLauncher([_ended(0), _ended(0)]), runner)

    _launch(service, "bwrap")
    _launch(service, "bwrap")

    assert runner.calls == [BWRAP_PROBE]


@pytest.mark.parametrize("exit_code, reads, limit", [
    pytest.param(0, 0, None, id="clean-exit-reads-no-log"),
    pytest.param(None, 0, None, id="timeout-reads-no-log"),
    pytest.param(1, 1, LimitHit("session", datetime(2026, 10, 8, 1, 0, tzinfo=UTC), SESSION),
                 id="non-zero-exit-reads-the-log"),
])
def test_the_log_is_read_only_after_a_non_zero_exit(exit_code, reads, limit):
    ended, w = _ended(exit_code), wired(logs={LOG: "working\n" + SESSION + "\n"})
    service = _service(FakeProcessLauncher([ended]), w=w)
    before = w.fakes.clock.reads

    outcome, hit = _launch(service, "direct")

    assert (outcome is ended, hit, w.fakes.clock.reads - before) == (True, limit, reads)


def test_the_handle_and_the_argv_as_a_list_reach_the_launcher_unchanged():
    handle, launcher = LaunchHandle(), FakeProcessLauncher([_ended(0)])

    _launch(_service(launcher), "direct", handle)

    assert launcher.calls == [("direct", ["claude", "-p", "hi"], WORKTREE, 30.0, LOG, handle)]
```

- [ ] **Step 2: Run it, and the probe replay beside it**

Run: `uv run pytest -q tests/modules/harness/application/services --durations=5`
Expected: 23 passed, every duration under 0.05 s.

- [ ] **Step 3: Flip the clock delta, then put back**

Change the `reads` of `clean-exit-reads-no-log` from `0` to `1`; expected FAIL showing `0`. Change the `reads` of
`non-zero-exit-reads-the-log` from `1` to `0`; expected FAIL showing `1`. Change `test_direct_probes_nothing`'s
expected `[]` to `[BWRAP_PROBE]`; expected FAIL showing `[]`. Put all back; 23 passed.

- [ ] **Step 4: Lint**

Run: `uv run ruff check tests/modules/harness/application/services && uv run xarch check --strict`
Expected: no error.

- [ ] **Step 5: Commit**

```bash
git add tests/modules/harness/application/services/test_launch_service.py
git commit -m "tests(harness): launch_service reads a real log through the wired ports" -m "The service is built over the launcher and probe-runner edges the test makes and a LimitService over App.ports.harness.log_tail and the wired fake clock; NOON_ISH, FakeClock and FakeLogTail are no longer local. LOG and WORKTREE are sandbox paths. The reads column (FakeLogTail.calls) becomes the clock-read delta of the launch: the log is a real readable file in every row, so a read on exit 0 or a timeout would read the clock; 0, 0 and 1 pin it.

services/test_probe_replay.py needed no change: it already runs the real IsolationService over the edge FakeProbeRunner.

Dropped: none"
```

---

### Task 5: delete `helpers.py` and the three own-code fakes; tighten the guard

**Files:**
- Delete: `tests/modules/harness/application/helpers.py`
- Delete: `tests/fakes/fake_log_tail.py`, `tests/fakes/fake_run_folders.py`, `tests/fakes/fake_project_locks.py`
- Modify: `tests/architecture/test_fakes_are_edges.py:57-61` (`LEGACY_HARNESS`) and `:100-108` (`LEGACY_MOCKS`)
- Modify: `docs/project/engine-test-map/test_locks.md:9`

**Interfaces:**
- Consumes: Tasks 1-4 done (no file imports `helpers.py` or the three fakes any more).
- Produces: `LEGACY_HARNESS == ()`; `"DetachFiles"` not in `LEGACY_MOCKS`.

- [ ] **Step 1: Confirm nothing uses them**

Run:
```bash
grep -rn "harness.application.helpers\|fake_log_tail\|fake_run_folders\|fake_project_locks\|FakeLogTail\|FakeRunFolders\|FakeProjectLocks\|spec=DetachFiles" tests unlit | grep -v '^tests/fakes/fake_\(log_tail\|run_folders\|project_locks\)\.py' | grep -v '^tests/modules/harness/application/helpers\.py'
```
Expected: only the three lines of `LEGACY_HARNESS` in `tests/architecture/test_fakes_are_edges.py`. Anything else:
stop and migrate that user first.

- [ ] **Step 2: Write the guard change (the failing test)**

In `tests/architecture/test_fakes_are_edges.py` replace

```python
LEGACY_HARNESS = (
    "FakeRunFolders",
    "FakeLogTail",
    "FakeProjectLocks",
)
```

with

```python
LEGACY_HARNESS = ()
```

and in `LEGACY_MOCKS` delete the line `    "DetachFiles",` (between `"CheckpointJournal",` and `"DocumentBackups",`). Leave
`_LEGACY_TUPLES` as it is.

- [ ] **Step 3: Run the guard to see it fail**

Run: `uv run pytest -q tests/architecture/test_fakes_are_edges.py`
Expected: FAIL in `test_every_fake_is_an_edge_or_is_listed_as_still_to_remove` (the three fakes still exist but are no
longer listed) and in `test_an_integration_test_mocks_only_an_edge_or_a_port_listed_as_still_to_move` (`{'DetachFiles'}`
still mocked in `helpers.py`).

- [ ] **Step 4: Delete the files**

```bash
git rm tests/modules/harness/application/helpers.py tests/fakes/fake_log_tail.py tests/fakes/fake_run_folders.py tests/fakes/fake_project_locks.py
```

- [ ] **Step 5: Run the guard to see it pass**

Run: `uv run pytest -q tests/architecture`
Expected: all pass (the guard and the three audit meta-tests: map rows, findings, no wall clock).

- [ ] **Step 6: Reword the test-map history line**

In `docs/project/engine-test-map/test_locks.md`, line 9, replace
`brings the port \`ProjectLocks\`, its fake \`FakeProjectLocks\`, the bootstrap wiring of one`
with
`brings the port \`ProjectLocks\` (its fake \`FakeProjectLocks\` was removed by milestone M09), the bootstrap wiring of one`
and re-wrap the paragraph so no line passes 120 characters. Then run
`uv run pytest -q tests/architecture/test_findings_name_their_closing.py`; expected: pass.

- [ ] **Step 7: The id list changed by exactly one line, and every test is fast**

Run:
```bash
uv run pytest --collect-only -q tests/modules/harness/application/test_reexec_neutral.py tests/modules/harness/application/test_hold_project_lock.py tests/modules/harness/application/test_launch.py tests/modules/harness/application/test_resolve_isolation.py tests/modules/harness/application/services/test_probe_replay.py tests/modules/harness/application/services/test_launch_service.py | grep '::' | sort > /tmp/after.txt
diff /tmp/before.txt /tmp/after.txt
uv run pytest -q --durations=10 tests/modules/harness/application
```
Expected: the diff is exactly
`< tests/modules/harness/application/test_hold_project_lock.py::test_hold_project_lock[a default wait that runs out reports the wait the lock used]`;
the durations all well under 1 s (about 0.01 s each). Report the `--durations=10` output in the task report.

- [ ] **Step 8: Leaks and the gates**

Run:
```bash
F=tests/modules/harness/application/test_hold_project_lock.py
uv run pytest -q --keep-duplicates $F $F
timeout 900 uv run pytest -q
uv run ruff check
uv run xarch check --strict
```
Expected: all green. The full suite runs other users of `ProcessLocks` before and after the lock tests.

- [ ] **Step 9: Commit**

```bash
git add -A tests/modules/harness/application/helpers.py tests/fakes/fake_log_tail.py tests/fakes/fake_run_folders.py tests/fakes/fake_project_locks.py tests/architecture/test_fakes_are_edges.py docs/project/engine-test-map/test_locks.md
git commit -m "tests(harness): reexec_neutral, hold_project_lock, launch, resolve_isolation, launch_service run the real code" -m "With the six files of the harness application tests on wired(...), nothing names helpers.py, FakeLogTail, FakeRunFolders, FakeProjectLocks or Mock(spec=DetachFiles): helpers.py and the three fakes are deleted. The guard tightens: LEGACY_HARNESS is () (it keeps its name and place in _LEGACY_TUPLES) and DetachFiles leaves LEGACY_MOCKS, which test_every_mock_listed_as_still_to_move_is_still_mocked requires once no application test mocks it. test_locks.md says the fake was removed.

a lock held past the wait times out: when changed from timeout 2.5 to 0. test_an_error_the_controller_does_not_handle_propagates (hold_project_lock): KeyError to the real ValueError of a repo path with a NUL. services/test_probe_replay.py needed no change.

Dropped: tests/modules/harness/application/test_hold_project_lock.py::test_hold_project_lock[a default wait that runs out reports the wait the lock used]: moved to tests/modules/harness/adapters/test_process_lock.py::test_the_default_timeout_is_ten_minutes"
```

---

## Self-review against the spec

- Spec 1 (goal, deletions, guard): Tasks 1-4 migrate, Task 5 deletes `helpers.py`, the three fakes, empties
  `LEGACY_HARNESS` and drops `"DetachFiles"` from `LEGACY_MOCKS`.
- Spec 4.1: Task 1. 4.2 table rows, the 2.5-to-0 change, the `finally` releases, the bounded joins, the `Event`s,
  the permission row not skipped, the unsafe-name `on_disk(...) is None`, the release/exception/twice tests, the NUL
  `ValueError` with `on_disk(LOCKS) == {}`: Task 2. 4.3, 4.4: Task 3. 4.5: Task 4 (checked, unchanged). 4.6: Task 4.
- Spec 5 error paths: every row is a row or test of Task 2 or keeps its edge scripting in Tasks 3-4.
- Spec 6: the one `Dropped:` line in the Task 2 and Task 5 commit bodies; Task 5 Step 7's diff.
- Spec 7: no map row edit required; the optional `test_locks.md:9` rewording is Task 5 Step 6.
- Spec 8: 1 (Task 5 Step 7 durations), 2 (the flip step of every task), 3 and 4 (Task 5 Step 5), 5 (Task 2 Step 5,
  Task 5 Step 8), 6 (Task 5 Step 8).
- Spec 10 asks for one commit; this plan commits per task, as the methodology requires, and the last commit carries the
  spec's title and every note of spec 10 (the `Dropped:` line, the changed `when`, the changed error, the unchanged
  probe replay, the deletions and the guard edits).
- Deviation from the spec's counts: the code collects 18 ids in `test_hold_project_lock.py` today (8 + 6 + 4), not 22;
  after the card 17. The code wins; the one dropped id is the one the spec names.
- The spec suggested a `holds`-less table of `given, when, then`; the plan keeps those three columns and adds a fourth,
  `after`, holding the real read the spec's table lists per row.
<!-- task-pipeline: validated -->
