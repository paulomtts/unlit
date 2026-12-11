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
