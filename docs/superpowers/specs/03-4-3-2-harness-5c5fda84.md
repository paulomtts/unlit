# 03.4.3.2 harness: holding a project lock

Card `5c5fda84`, story S3 (the board) of phase 03 milestone 4. Blocked by `6cd37fc7` (03.4.3.1, `BoardPort` and the
rollup), which is merged into this branch.

Parent designs, read first:

- `docs/superpowers/specs/2026-12-03-phase-03-milestone-4-workflow-design.md` (the **milestone design**): sections 3 to
  7 (l. 50-136) bind this card; section 5 (l. 96-109) is its subject, and its bullet "Hold a project lock" (l. 108-109)
  is the whole requirement; section 8 (l. 148) places it in S3.
- `docs/superpowers/specs/2026-11-30-phase-03-engine-design.md` (the **phase design**), sections 5 to 7 (l. 95-205).
- `docs/project/board-contract.md` section 5 (l. 95-103): what the board's write lock must be for its callers.
- `CLAUDE.md`, `AGENTS.md`, `docs/project/testing.md`, `docs/project/engine-test-map/README.md`.

The `am` source is the pinned checkout `/home/mtts/Code/agent-manager-pin` (commit `74cc2a0`): read it
(`src/agent_manager/locks.py`, `board.py:48-68`, `steps/worktree.py:275-286`), never edit it, never import it.

## 1. What this card delivers

A use case of the `harness` module, reached through its `contract/` and its controller, that takes a project lock and
hands the caller a lock it holds with `with`:

1. Contract: the command `HoldProjectLock` and the results `LockHeld`, `LockTimedOut`, `LockRefused`, with the union
   `HoldProjectLockResult`, all exported from `unlit/modules/harness/contract/__init__.py`.
2. `HarnessController.hold_project_lock(cmd) -> HoldProjectLockResult`, with a new constructor parameter `locks`.
3. A port `ProjectLocks` (`application/ports/project_locks.py`), a service `LockService`
   (`application/services/lock_service.py`) that uses it, and an adapter `ProcessProjectLocks`
   (`adapters/process_project_locks.py`) over the existing `ProcessLocks`.
4. A fake `FakeProjectLocks` (`tests/fakes/fake_project_locks.py`).
5. Bootstrap builds one `ProcessLocks(settings.data_dir)` and wires it through the adapter and the service into the
   controller.
6. The test map's open finding about the lock (`test_locks.md` Finding 1, README Finding 6 of milestone 3) is closed for
   what this card brings; one deviation section.

**Nothing was inherited from card 03.4.1.3.** No branch adds a lock use case to `harness`, nothing in
`unlit/modules/harness/application/` names a lock, and no `workflow` code takes one. This card adds the whole use case;
its commits and its pull request say so.

## 2. Out of scope

- **Any `workflow` code** (the card says so). The `workflow` lock port and its adapter over this use case, the board
  adapter's `write_lock` and the `None` → working-directory rule of the board contract (l. 98) belong to card 03.4.3.3
  (the board adapter) and to S1's card "stale-base fast-forward and the repository lock" (the `git` lock).
- **The lock itself.** `ProcessLock` and `ProcessLocks` (`unlit/modules/harness/adapters/process_lock.py`) are already
  built and tested (`tests/modules/harness/adapters/test_process_lock.py`, map `test_locks.md`). They are not changed and
  their behaviour is not re-tested: reentrancy depth, the `flock`, back-off, cross-process exclusion, the file naming,
  real-path keying.
- **Launching an agent** (the other half of milestone design §5, S4's harness card). Both cards add a constructor
  parameter to `HarnessController`; each adds only its own.
- Any `cli/` command, `runs` code, the outbox flush (milestone 5).
- Milestone 4's section of `docs/project/engine-test-map/README.md` (story S7). This card edits only the existing
  milestone 3 Finding 6 there, which mirrors `test_locks.md` Finding 1.
- No `am` test file is named by this card: no new test-map file. `steps.json` has no lock step: no seam replay.

## 3. Inherited constraints

- Placement follows the profile; every path below was checked with `uv run xarch where` (milestone design §3,
  l. 52-53). Ports may import only ports, domain and kernel; services may not resolve paths (`Path.resolve`, `cwd`);
  adapters may.
- A port lands in the card whose code first uses it (milestone design §3, l. 74-75): `ProjectLocks` is used by
  `LockService` in this card, and `LockService` by the controller.
- Every failure the use case expects is a result variant, never an exception across the module (milestone design §3,
  l. 76-79; the card: "the lock timeout is a result variant, never an exception across the module").
- Other modules reach this one only through `contract/` and the controller (milestone design §5, l. 98-101; phase design
  §6). So the handle the caller holds must be typed in the contract without naming an adapter class.
- The lock is "the `ProcessLock` of milestone 3, keyed by the resolved repository directory, reentrant, cross-thread and
  cross-process" (the card; milestone design §5, l. 108-109; board contract §5, l. 97-101).
- No `#` comments; contract-only docstrings; frozen dataclasses for commands and results (`CLAUDE.md`).
- Tests in the tier their folder gives them (`docs/project/testing.md` l. 35-48); no test reaches a private name; no
  wall clock (`tests/architecture/test_no_wall_clock.py`): wait on a `threading.Event` with `HANG_GUARD` only as a
  hang guard, never compared with a duration; a blocked wait is proved with `timeout=0` (one try).
- `bootstrap/` has no test of its own (`docs/project/testing.md` l. 48).
- Every Findings entry ends with its closing (`tests/architecture/test_findings_name_their_closing.py`); this card's
  closing is ``Closed by card `5c5fda84`.``
- Never loosen the profile, a guard, a gate or an existing test. If a guard blocks the work, stop and say so.

## 4. The design decision: the lock is taken by the use case, not at `with`

`ProcessLock.__enter__` calls `acquire()`, which raises `LockTimeoutError`. Handing the caller a `ProcessLock` (as `am`'s
`board.write_lock` does) would throw the timeout at the caller's `with`, across the module boundary. So:

- The use case **takes the lock before it returns** (`acquire(timeout)`), and every failure to take it becomes a
  result variant.
- `LockHeld.lock` is a **handle to a lock already held**: entering it with `with` does not wait and cannot time out;
  leaving the `with` block (normally or by an exception) releases this hold, exactly once.
- The hold belongs to the thread that called the use case: the caller enters and leaves the handle on that thread,
  straight away. That is `ProcessLock`'s own rule (a release from another thread raises `RuntimeError`).

This differs from `am`, where `write_lock(...)` returns the unheld lock and `with` raises `LockTimeoutError`; it gets a
section in `docs/project/engine-deviations.md` (section 7).

## 5. Observable behaviour

### 5.1 Contract

```python
@dataclass(frozen=True)
class HoldProjectLock:
    """Take the project lock `name` of the repository at `repo_dir`, waiting at most `timeout` seconds (the default
    wait, ten minutes, when `None`; a zero or negative wait tries once). Every spelling of one repository (relative,
    through a symlink, with `..`) is the same lock; `repo_dir` need not exist and nothing is created in it. `name` is
    one path component, such as `board` or `git`."""

    repo_dir: Path
    name: str
    timeout: float | None = None


@dataclass(frozen=True)
class LockHeld:
    """The lock is held by the calling thread. Enter `lock` with `with` on that thread, at once: entering does not wait,
    and leaving the block, normally or by an exception, releases this hold. The handle is entered once."""

    lock: AbstractContextManager[None]


@dataclass(frozen=True)
class LockTimedOut:
    """The lock was not had within the wait: `path` is the lock file, `timeout` the wait asked for, in seconds. Nothing
    is held."""

    path: Path
    timeout: float


@dataclass(frozen=True)
class LockRefused:
    """The lock could not be asked for, and nothing is held: `kind` is the refusing error's class name, `message` its
    text."""

    kind: str
    message: str


HoldProjectLockResult = LockHeld | LockTimedOut | LockRefused
```

`AbstractContextManager` is `contextlib.AbstractContextManager`. Docstrings above are the contract; wording may be
tightened, meaning may not.

### 5.2 `HarnessController.hold_project_lock(cmd: HoldProjectLock) -> HoldProjectLockResult`

| Given | Result | Afterwards |
|---|---|---|
| the lock is free, or held by this thread already (same `repo_dir` spelling or another, same `name`) | `LockHeld(handle)` | held; a reentrant hold is one more level: leaving its `with` leaves the outer hold in place |
| another thread or process holds it past the wait | `LockTimedOut(path=<lock file>, timeout=<the wait asked for, or 600.0 when None>)` | nothing held by this thread, the lock file's descriptor closed |
| this thread holds a *different* project lock | `LockRefused("LockOrderError", <message naming the asked path and the held paths>)` | nothing new held; the lock already held stays held |
| `name` is empty, `.`, `..`, or holds `/` or a NUL | `LockRefused("UnsafeNameError", "<name!r> is not a single path component")` | the port is never asked: no folder, no file |
| the `locks` folder of the data folder cannot be made, or the lock file cannot be opened (`OSError`) | `LockRefused(<the OSError subclass name>, str(error))` | nothing held |
| any other exception from below | propagates unchanged | |

The handle (`LockHeld.lock`):

- `with handle:` binds `None`, takes nothing, and never raises on entry the first time.
- Leaving the block releases one level of the hold, on normal exit and on an exception; the exception from the body
  propagates unchanged (the handle does not swallow it).
- Entering the handle a second time (after it was entered once) raises `RuntimeError` and changes nothing: a released
  hold is not taken back silently.
- Leaving it on a thread that does not hold the lock raises `RuntimeError` (the lock's rule), and the holder keeps it.

### 5.3 Where each piece lives (checked with `xarch where`)

| Path | Part | Holds |
|---|---|---|
| `unlit/modules/harness/contract/commands.py` | contract | `HoldProjectLock` |
| `unlit/modules/harness/contract/results.py` | contract | `LockHeld`, `LockTimedOut`, `LockRefused`, `HoldProjectLockResult` |
| `unlit/modules/harness/contract/__init__.py` | contract | the five names in the imports and in `__all__` |
| `unlit/modules/harness/application/ports/project_locks.py` | port | `ProjectLocks` Protocol |
| `unlit/modules/harness/application/services/lock_service.py` | service | `LockService` |
| `unlit/modules/harness/application/controller.py` | controller | `locks: LockService` parameter, `hold_project_lock` |
| `unlit/modules/harness/adapters/process_project_locks.py` | adapter | `ProcessProjectLocks`, its private handle class |
| `unlit/bootstrap/app.py` | bootstrap | `_harness(..., data_dir)` builds the chain |
| `tests/fakes/fake_project_locks.py` | fake | `FakeProjectLocks` |

Signatures:

```python
class ProjectLocks(Protocol):
    def hold(self, root: Path, name: str, timeout: float | None) -> AbstractContextManager[None]:
        """Take the project lock `name` of the repository at `root` and return a handle to the held lock (contract of
        `LockHeld.lock`). Raises `LockTimeoutError`, `LockOrderError` or `OSError` as the lock does, holding nothing."""
        ...


class LockService:
    def __init__(self, locks: ProjectLocks) -> None: ...

    def hold(self, repo_dir: Path, name: str, timeout: float | None) -> AbstractContextManager[None]:
        """`UnsafeNameError` before asking the port when `name` is not one path component; otherwise the port's
        answer or error, unchanged."""


class ProcessProjectLocks:
    def __init__(self, locks: ProcessLocks) -> None: ...

    def hold(self, root: Path, name: str, timeout: float | None) -> AbstractContextManager[None]: ...
```

- The name check reuses `single_component` of `unlit/modules/harness/application/logic/detach_files.py` (raises
  `UnsafeNameError`); no second copy of the rule.
- The adapter calls `ProcessLocks.lock(root, name)` (no `local`), then `acquire(timeout)`, then returns its handle.
  Keying by the real path is `ProcessLocks`'s job; the adapter does not resolve.
- The controller catches `LockTimeoutError` → `LockTimedOut(error.path, error.timeout)` and
  `(LockOrderError, UnsafeNameError, OSError)` → `LockRefused(type(error).__name__, str(error))`, as `_REFUSED` does
  for the detach use cases.
- `LockTimeoutError.timeout` when `timeout is None` is the registry's default; `ProcessLock.acquire` already reports
  the wait it used, so `LockTimedOut.timeout == 600.0` for `None` with the default registry.

### 5.4 Bootstrap

`build_app` passes `settings.data_dir` to `_harness`, which builds `ProcessLocks(data_dir)` → `ProcessProjectLocks` →
`LockService` and hands it to `HarnessController(locks=...)`. The lock files land in `<data dir>/locks/`, as
`test_locks.md` Finding 2 says. No other wiring changes.

## 6. Tests

Every test below names its tier and why. None waits on the wall clock; none reaches a private name.

### 6.1 `tests/modules/harness/application/test_hold_project_lock.py`, integration tier

Why integration: it drives the use case through the real `HarnessController` and `LockService`, the port being
`FakeProjectLocks`, and asserts the `Result` (`xarch where` names this tier for the controller's tests; the module's
existing use-case tests, e.g. `test_read_limit.py`, have this shape).

`FakeProjectLocks` (fake, `tests/fakes/fake_project_locks.py`):
- `FakeProjectLocks(error: BaseException | None = None)`; `holds: list[tuple[Path, str, float | None]]` records every
  `hold` call; when `error` is set, `hold` records the call and raises it, holding nothing.
- Its handle counts: `entered`, `released` (attributes on the fake, e.g. `released: int`, incremented on each exit), and
  follows the handle rules of 5.2 (second entry raises `RuntimeError`).

Cases (parametrized `given, when, then` where they share a shape):
1. Free lock: `HoldProjectLock(Path("/r"), "board")` → `LockHeld`, the port asked `(Path("/r"), "board", None)`; a
   `with result.lock:` body runs, and after the block `released == 1`.
2. The wait is passed as given: `timeout=2.5` → port asked with `2.5`; `timeout=0` → `0`.
3. The body raises `ValueError` → the `ValueError` propagates out of `with`, `released == 1`.
4. `LockTimeoutError(Path("/d/locks/x.board.lock"), 2.5)` from the port → `LockTimedOut(Path("/d/locks/x.board.lock"),
   2.5)`.
5. `LockOrderError("...")` → `LockRefused("LockOrderError", "...")`.
6. `PermissionError(13, "denied")` and `NotADirectoryError(...)` → `LockRefused("PermissionError", ...)`,
   `LockRefused("NotADirectoryError", ...)`.
7. Unsafe names `""`, `"."`, `".."`, `"a/b"`, `"a\0b"` → `LockRefused("UnsafeNameError", "<name!r> is not a single
   path component")` and `holds == []`.
8. Any other exception (`KeyError`) from the port propagates out of `hold_project_lock`.
9. Entering the handle a second time raises `RuntimeError` and `released` stays `1`.

### 6.2 `tests/modules/harness/adapters/test_process_project_locks.py`, unit tier

Why unit: it is an adapter's translation (`xarch where` names the tier). It builds `ProcessLocks` over `tmp_path` and,
for the timeout, uses `FakeTime` and `HANG_GUARD` from `tests/modules/harness/adapters/lock_children.py`. `BusyFlocks`
is defined inside `test_process_lock.py`, a test module, so it is not imported: the new test file defines its own small
`flock` stand-ins (one that never grants, one that grants every try; both record `tries`, `opened` and the closes), with
the `FlockFiles` shape (`open`, `try_lock`, `unlock`, `close`) that `ProcessLocks(flocks=...)` takes. It proves what the
adapter adds over the lock, not the lock.

Cases:
1. `hold` returns a held lock: while inside `with`, another thread's `hold(root, name, 0)` raises `LockTimeoutError`;
   after the block, another thread's `hold(root, name, 0)` succeeds (and is released by that thread). Threads are joined
   with `HANG_GUARD`; their answers come back through a list or a queue.
2. Entering the handle does not take the lock again: with a recording `flock` stand-in that grants every try and
   `FakeTime`, the stand-in's `tries` and the sleeper's calls are the same right after `hold` and right after entering
   the handle.
3. Reentrancy through handles: two `hold`s of the same root and name on one thread give two handles; leaving the inner
   block leaves the lock held (another thread's `timeout=0` still times out); leaving the outer frees it.
4. An exception in the body releases: after `with` exits by `ValueError`, another thread gets the lock with
   `timeout=0`.
5. Timeout passes through: with the always-busy stand-in, `hold(root, "git", 2.0)` raises `LockTimeoutError` whose
   `timeout == 2.0` and whose `path` is under `<data>/locks/`; `hold(root, "git", None)` reports the registry's timeout
   (build `ProcessLocks(..., timeout=3.0)` and expect `3.0`). Afterwards this thread holds nothing: a `hold` of a
   different name on a free registry succeeds (no `LockOrderError`).
6. A different lock while holding one raises `LockOrderError` and the first stays held.
7. A second entry of a used handle raises `RuntimeError`, and the lock is not taken again (another thread gets it with
   `timeout=0`).

Lock-file paths must be unique per test (`tmp_path`), because `ProcessLocks` keeps one object per file for the whole
process.

### 6.3 Not tested, and why

- The lock's own behaviour (cross-process, back-off, file naming): already proved by `test_process_lock.py`.
- `LockService` alone: it is covered through the controller (6.1); a `tests/modules/harness/application/services/`
  file would repeat 6.1.
- Bootstrap wiring: `bootstrap/` has no tier (`docs/project/testing.md` l. 48), and no `cli/` command calls the use case
  yet. The wiring is type-checked by construction and exercised when the first caller lands; that is recorded in the
  test map (section 7).

## 7. Documentation

- `docs/project/engine-test-map/test_locks.md`, Findings: rewrite entry 1 so it says the port (`ProjectLocks`), its
  fake, the bootstrap wiring of one `ProcessLocks(settings.data_dir)` and the mapping of `LockTimeoutError` to
  `LockTimedOut` (and `LockOrderError`/`OSError` to `LockRefused`) landed with the `harness` use case
  `HoldProjectLock`, ending ``Closed by card `5c5fda84`.`` Add a new entry for what stays open: no caller takes the
  lock yet (the `workflow` board adapter and the git lock of milestone 4, the outbox flush of milestone 5), so the
  bootstrap wiring is not exercised by a test; ending `Milestones 4 and 5.`
- `docs/project/engine-test-map/README.md`, milestone 3 Finding 6: the same two statements, mirroring, each ending with
  its closing and the link to `test_locks.md#findings`.
- `docs/project/engine-deviations.md`: a section "A project lock is taken by the use case; its timeout is a result", in
  the file's style:
  - **`am`.** `board.write_lock(repo_dir)` and `worktree.git_lock(root)` return the unheld `ProcessLock`; `with` takes
    it and raises `LockTimeoutError` (and `LockOrderError`) at entry.
  - **`unlit`.** `HoldProjectLock` takes the lock before it answers: `LockHeld(handle)` whose `with` neither waits nor
    raises on entry, `LockTimedOut(path, timeout)`, or `LockRefused(kind, message)`; an unsafe name is refused.
  - **Differs from.** No recording (the steps seam has no lock step). The `unlit` pins are the tests of 6.1 and 6.2,
    by their full node ids.
  - **Commit.** the commit that adds the use case.
  - **Milestone 5.** The replay must expect a lock timeout as a result variant of the caller's use case where `am`
    printed the `LockTimeoutError` text; how each caller words it is that caller's card.

## 8. Plan hand-off

The planner splits this into two tasks, each green on the three gates at its end. The code is one task because its
parts cannot be green apart: the controller's new required parameter breaks `build_app` until bootstrap passes it, and
the dead-code guard refuses a port with no application user or an adapter with no wiring.

1. **The use case, end to end.** Files: `contract/commands.py`, `contract/results.py`, `contract/__init__.py`,
   `application/ports/project_locks.py`, `application/services/lock_service.py`, `application/controller.py`,
   `adapters/process_project_locks.py`, `unlit/bootstrap/app.py` (`_harness` gains `data_dir: Path`; `build_app`
   passes `settings.data_dir`), `tests/fakes/fake_project_locks.py`, `tests/modules/harness/application/helpers.py`
   (both `controller()` and `detach_controller()` gain `locks=LockService(FakeProjectLocks())`),
   `tests/modules/harness/application/test_reexec_neutral.py` (`_controller` gains the same argument),
   `tests/modules/harness/application/test_hold_project_lock.py`,
   `tests/modules/harness/adapters/test_process_project_locks.py`. Its steps go test-first: the use-case tests (6.1)
   with the fake, then the adapter tests (6.2), then the wiring; the gates run at the end.
2. **Docs.** `test_locks.md`, `README.md` (milestone 3 Finding 6 only), `engine-deviations.md` naming task 1's commit.

Review focus for the planner (inputs the tests above must not miss):

1. A `with` body that raises: the hold is released and the exception is not swallowed.
2. A timeout leaves the thread holding nothing: a later hold of a different name on the same thread is not refused
   with `LockOrderError`.
3. Reentrant holds by handle: the inner `with` must not free the outer hold.
4. Reusing a handle: a second `with` must fail loudly, not run the body unlocked.
5. A name that would leave the `locks` folder (`../x`, `a/b`): refused before any file or folder is made.

## 9. Gates

`uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict`: all green at the end of every task.
