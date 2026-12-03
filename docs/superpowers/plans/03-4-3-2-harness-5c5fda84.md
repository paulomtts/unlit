# 03.4.3.2 harness: holding a project lock — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** A `harness` use case, `HoldProjectLock`, that takes a project lock before it answers and hands the caller a
`LockHeld(handle)` to leave with `with`, or a `LockTimedOut` / `LockRefused` result, never an exception across the
module.

**Architecture:** Contract (`HoldProjectLock`, `LockHeld`, `LockTimedOut`, `LockRefused`, `HoldProjectLockResult`) →
`HarnessController.hold_project_lock` (maps errors to result variants) → `LockService` (refuses an unsafe name, then asks
the port) → port `ProjectLocks` → adapter `ProcessProjectLocks` over the existing `ProcessLocks` (takes the lock with
`acquire(timeout)`, returns a private handle whose `__exit__` releases one level). Bootstrap builds one
`ProcessLocks(settings.data_dir)` and wires the chain. `FakeProjectLocks` stands in for the port in the use-case tests.

**Tech Stack:** Python 3.13, pytest, ruff, xarch (`uv run ...`).

**Spec:** `docs/superpowers/specs/03-4-3-2-harness-5c5fda84.md` (card `5c5fda84`). Read it first; this plan argues
from it. Parent designs it names: `docs/superpowers/specs/2026-12-03-phase-03-milestone-4-workflow-design.md` §3-§7,
`docs/superpowers/specs/2026-11-30-phase-03-engine-design.md` §5-§7, `docs/project/board-contract.md` §5.

## Global Constraints

- Gates, all green at the end of every task: `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict`.
- No `#` comments in `unlit/` or `tests/` (tool directives `# noqa`, `# type: ignore`, `# pragma:` stay).
- Docstrings state the contract only: what a caller can rely on; no history, no implementation, no comparison with `am`.
- Frozen dataclasses for commands and results.
- Every failure the use case expects is a result variant, never an exception across the module.
- Other modules reach `harness` only through `contract/` and the controller; `LockHeld.lock` is typed
  `contextlib.AbstractContextManager[None]`, naming no adapter class.
- The lock is "the `ProcessLock` of milestone 3, keyed by the resolved repository directory, reentrant, cross-thread and
  cross-process"; `ProcessLock` / `ProcessLocks` (`unlit/modules/harness/adapters/process_lock.py`) are not changed.
- Services may not resolve paths (`Path.resolve`, `cwd`); ports import only ports, domain and kernel.
- No test asserts on or waits on the wall clock; `HANG_GUARD` is only a hang guard on `join`, never compared with a
  duration; a blocked wait is proved with `timeout=0` (one try). No test reaches a private name.
- `bootstrap/` has no test of its own.
- Every Findings entry of the test map ends with its closing; this card's closing is ``Closed by card `5c5fda84`.``
- The pinned `am` checkout (`/home/mtts/Code/agent-manager-pin`) is read, never edited, never imported. `tests/scenario/`
  is frozen.
- Never loosen the profile, a guard, a gate or an existing test. If `xarch` blocks the work in a way its `fix:` line
  cannot solve without loosening, stop and say so.
- No `workflow` code, no `cli/` command, no `runs` code in this card.
- Commits and the pull request say: nothing was inherited from card 03.4.1.3; this card adds the whole lock use case.

## Review Focus

1. **A `with` body that raises.** The hold is released and the body's exception propagates unchanged (the handle's
   `__exit__` returns a falsy value). Pinned: Task 1 `test_an_exception_in_the_body_propagates_and_releases_the_hold`
   (use case) and `test_an_exception_in_the_body_frees_the_lock` (adapter).
2. **A timeout leaves this thread holding nothing.** A later hold of a different name on the same thread is not refused
   with `LockOrderError`, and the descriptor the try opened is closed. Pinned: Task 1
   `test_a_timeout_reports_the_wait_and_leaves_nothing_held`.
3. **Reentrant holds by handle.** Leaving the inner `with` leaves the outer hold in place. Pinned: Task 1
   `test_a_second_hold_on_one_thread_is_one_more_level`.
4. **Reusing a handle.** A second `with` on a used handle raises `RuntimeError` and does not run the body unlocked or
   take the lock again. Pinned: Task 1 `test_a_handle_entered_twice_raises_and_takes_nothing` (use case) and
   `test_a_used_handle_entered_again_raises_and_does_not_take_the_lock` (adapter).
5. **A name that would leave the `locks` folder** (`../x`, `a/b`, `..`, a NUL). Refused with `UnsafeNameError` before the
   port is asked, so no folder or file is made. Pinned: Task 1
   `test_a_name_that_is_not_one_path_component_is_refused_before_the_port_is_asked`, whose rows include `../x`.

## File structure

| Path | Action | Responsibility |
|---|---|---|
| `unlit/modules/harness/contract/commands.py` | modify | add `HoldProjectLock` |
| `unlit/modules/harness/contract/results.py` | modify | add `LockHeld`, `LockTimedOut`, `LockRefused`, `HoldProjectLockResult` |
| `unlit/modules/harness/contract/__init__.py` | modify | import and export the five names |
| `unlit/modules/harness/application/ports/project_locks.py` | create | `ProjectLocks` Protocol |
| `unlit/modules/harness/application/services/lock_service.py` | create | `LockService`: the name check, then the port |
| `unlit/modules/harness/application/controller.py` | modify | `locks: LockService` parameter; `hold_project_lock` |
| `unlit/modules/harness/adapters/process_project_locks.py` | create | `ProcessProjectLocks` and its private handle `_Held` |
| `unlit/bootstrap/app.py` | modify | `_harness(..., data_dir)` builds `ProcessLocks` → `ProcessProjectLocks` → `LockService` |
| `tests/fakes/fake_project_locks.py` | create | `FakeProjectLocks` |
| `tests/modules/harness/application/helpers.py` | modify | `controller(..., locks=None)` and `detach_controller` pass `locks=` |
| `tests/modules/harness/application/test_reexec_neutral.py` | modify | `_controller` passes `locks=` |
| `tests/modules/harness/application/test_hold_project_lock.py` | create | integration tier: the use case through the controller |
| `tests/modules/harness/adapters/test_process_project_locks.py` | create | unit tier: what the adapter adds over the lock |
| `docs/project/engine-test-map/test_locks.md` | modify | Finding 1 closed; new Finding 4 for what stays open |
| `docs/project/engine-test-map/README.md` | modify | milestone 3 Finding 6 only, mirroring |
| `docs/project/engine-deviations.md` | modify | new section "A project lock is taken by the use case; its timeout is a result" |

`xarch where` was run on every new path: the port's part may import only its module's `application/ports/`, `domain/`
and `kernel/`; the service's may import ports, logic, domain, contract, kernel; the adapter's may import its module's
`adapters/`, ports, domain, `kernel/`, `infra/`; the integration test may import the controller, services, logic,
domain, ports, contract and `tests/fakes/`; the adapter's unit test may import adapters, ports, domain, `infra/`, and
may **not** import `tests/fakes/`.

---

### Task 1: The use case, end to end

One task because its parts cannot be green apart: `HarnessController`'s new required parameter breaks `build_app` until
bootstrap passes it, and the dead-code guard refuses a port with no application user or an adapter with no wiring.

**Files:**
- Create: `tests/fakes/fake_project_locks.py`
- Create: `tests/modules/harness/application/test_hold_project_lock.py`
- Modify: `tests/modules/harness/application/helpers.py` (whole file shown below)
- Modify: `tests/modules/harness/application/test_reexec_neutral.py:1-38` (imports and `_controller`)
- Modify: `unlit/modules/harness/contract/commands.py` (append)
- Modify: `unlit/modules/harness/contract/results.py` (imports; append)
- Modify: `unlit/modules/harness/contract/__init__.py` (whole file shown below)
- Create: `unlit/modules/harness/application/ports/project_locks.py`
- Create: `unlit/modules/harness/application/services/lock_service.py`
- Modify: `unlit/modules/harness/application/controller.py` (imports, `__init__`, new method)
- Create: `tests/modules/harness/adapters/test_process_project_locks.py`
- Create: `unlit/modules/harness/adapters/process_project_locks.py`
- Modify: `unlit/bootstrap/app.py:53-63` (imports), `:124` (`build_app`'s `_harness` call), `:365-382` (`_harness`)

**Interfaces:**
- Consumes (already built, do not change):
  - `unlit.modules.harness.adapters.process_lock.ProcessLocks(data_dir: Path, *, timeout: float = 600.0, monotonic=..., sleep=..., flocks: FlockFiles = FlockFiles(), real_path=...)`;
    `ProcessLocks.lock(root: Path, name: str, *, local=None) -> ProcessLock` (makes `<data_dir>/locks/`, keys by real
    path; one `ProcessLock` per file for the whole process, built with the first registry's timeout/clock/sleeper/flocks).
  - `ProcessLock.acquire(timeout: float | None = None) -> None` (raises `LockTimeoutError(path, wait)`,
    `LockOrderError`, `OSError`; on failure nothing stays taken), `ProcessLock.release() -> None` (raises `RuntimeError`
    on a thread that does not hold it), `ProcessLock.path: Path`.
  - `unlit.modules.harness.domain.errors`: `LockTimeoutError(path: Path, timeout: float)` with `.path`, `.timeout`;
    `LockOrderError(RuntimeError)`; `UnsafeNameError(name)` with `str` = `f"{name!r} is not a single path component"`.
  - `unlit.modules.harness.application.logic.detach_files.single_component(name: str) -> str` (raises `UnsafeNameError`).
  - `tests/modules/harness/adapters/lock_children.py`: `HANG_GUARD: float`, `FakeTime` (`monotonic()`, `sleep(s)`,
    `pauses: list[float]`).
- Produces (later cards rely on these exact names):
  - `unlit.modules.harness.contract.HoldProjectLock(repo_dir: Path, name: str, timeout: float | None = None)`
  - `unlit.modules.harness.contract.LockHeld(lock: AbstractContextManager[None])`
  - `unlit.modules.harness.contract.LockTimedOut(path: Path, timeout: float)`
  - `unlit.modules.harness.contract.LockRefused(kind: str, message: str)`
  - `unlit.modules.harness.contract.HoldProjectLockResult = LockHeld | LockTimedOut | LockRefused`
  - `HarnessController(limits, reexec_neutral, detach, isolation, locks: LockService)`;
    `HarnessController.hold_project_lock(cmd: HoldProjectLock) -> HoldProjectLockResult`
  - `ProjectLocks.hold(root: Path, name: str, timeout: float | None) -> AbstractContextManager[None]`
  - `LockService(locks: ProjectLocks)`; `LockService.hold(repo_dir: Path, name: str, timeout: float | None) -> AbstractContextManager[None]`
  - `ProcessProjectLocks(locks: ProcessLocks)`; `ProcessProjectLocks.hold(root, name, timeout) -> AbstractContextManager[None]`
  - `tests.fakes.fake_project_locks.FakeProjectLocks(error: BaseException | None = None)` with `holds`, `entered`,
    `released`
  - `tests.modules.harness.application.helpers.controller(log=None, clock=None, runner=None, locks=None)`

- [ ] **Step 1: Write the fake**

Create `tests/fakes/fake_project_locks.py`:

```python
from contextlib import AbstractContextManager
from pathlib import Path


class FakeProjectLocks:
    """`ProjectLocks`: every `hold` call's `(root, name, timeout)` is kept in `holds`; then it raises `error` when one is
    set, holding nothing, else answers a handle to a held lock. Entering a handle adds one to `entered` and binds `None`;
    entering a handle a second time raises `RuntimeError` and changes nothing. Leaving a handle adds one to `released`
    and lets the body's exception through."""

    def __init__(self, error: BaseException | None = None) -> None:
        self.error = error
        self.holds: list[tuple[Path, str, float | None]] = []
        self.entered = 0
        self.released = 0

    def hold(self, root: Path, name: str, timeout: float | None) -> AbstractContextManager[None]:
        self.holds.append((root, name, timeout))
        if self.error is not None:
            raise self.error
        return _FakeHeld(self)


class _FakeHeld:
    """A handle of `FakeProjectLocks`: entered once, its exit counted on the fake."""

    def __init__(self, locks: FakeProjectLocks) -> None:
        self._locks = locks
        self._used = False

    def __enter__(self) -> None:
        if self._used:
            raise RuntimeError("this hold was already entered")
        self._used = True
        self._locks.entered += 1

    def __exit__(self, *exc: object) -> None:
        self._locks.released += 1
```

- [ ] **Step 2: Write the failing use-case test**

Create `tests/modules/harness/application/test_hold_project_lock.py`:

```python
"""Use case: take a project lock and hand the caller a hold to leave with `with`."""
from contextlib import AbstractContextManager
from pathlib import Path
from unittest.mock import ANY

import pytest

from tests.fakes.fake_project_locks import FakeProjectLocks
from tests.modules.harness.application.helpers import controller
from unlit.modules.harness.contract import HoldProjectLock, LockHeld, LockRefused, LockTimedOut
from unlit.modules.harness.domain.errors import LockOrderError, LockTimeoutError

REPO = Path("/r")
LOCK_FILE = Path("/d/locks/x.board.lock")
ORDER = "/d/locks/x.git.lock: this thread already holds ['/d/locks/x.board.lock']"


def raise_in_the_body(handle: AbstractContextManager[None]) -> None:
    """Enter `handle` and raise `ValueError("body")` inside it."""
    with handle:
        raise ValueError("body")


def run_the_body(handle: AbstractContextManager[None]) -> None:
    """Enter `handle`; the body fails the test if it ever runs."""
    with handle:
        pytest.fail("the body ran on a used handle")


@pytest.mark.parametrize("given, when, then, holds", [
    pytest.param(None, HoldProjectLock(REPO, "board"), LockHeld(ANY), [(REPO, "board", None)], id="a free lock is held"),
    pytest.param(
        None, HoldProjectLock(REPO, "git", 2.5), LockHeld(ANY), [(REPO, "git", 2.5)], id="the wait is passed as given",
    ),
    pytest.param(None, HoldProjectLock(REPO, "git", 0), LockHeld(ANY), [(REPO, "git", 0)], id="a zero wait is passed as given"),
    pytest.param(
        LockTimeoutError(LOCK_FILE, 2.5), HoldProjectLock(REPO, "board", 2.5), LockTimedOut(LOCK_FILE, 2.5),
        [(REPO, "board", 2.5)], id="a lock held past the wait times out",
    ),
    pytest.param(
        LockTimeoutError(LOCK_FILE, 600.0), HoldProjectLock(REPO, "board"), LockTimedOut(LOCK_FILE, 600.0),
        [(REPO, "board", None)], id="a default wait that runs out reports the wait the lock used",
    ),
    pytest.param(
        LockOrderError(ORDER), HoldProjectLock(REPO, "git"), LockRefused("LockOrderError", ORDER), [(REPO, "git", None)],
        id="a different lock already held is refused",
    ),
    pytest.param(
        PermissionError(13, "denied"), HoldProjectLock(REPO, "board"), LockRefused("PermissionError", "[Errno 13] denied"),
        [(REPO, "board", None)], id="a lock file that cannot be opened is refused",
    ),
    pytest.param(
        NotADirectoryError(20, "Not a directory"), HoldProjectLock(REPO, "board"),
        LockRefused("NotADirectoryError", "[Errno 20] Not a directory"), [(REPO, "board", None)],
        id="a locks folder that cannot be made is refused",
    ),
])
def test_hold_project_lock(given, when, then, holds):
    locks = FakeProjectLocks(given)
    result = controller(locks=locks).hold_project_lock(when)
    assert (result, locks.holds) == (then, holds)


@pytest.mark.parametrize("name", [
    pytest.param("", id="empty"),
    pytest.param(".", id="dot"),
    pytest.param("..", id="dot-dot"),
    pytest.param("a/b", id="a slash"),
    pytest.param("../x", id="a climb out of the locks folder"),
    pytest.param("a\0b", id="a NUL"),
])
def test_a_name_that_is_not_one_path_component_is_refused_before_the_port_is_asked(name):
    locks = FakeProjectLocks()
    result = controller(locks=locks).hold_project_lock(HoldProjectLock(REPO, name))
    assert (result, locks.holds) == (LockRefused("UnsafeNameError", f"{name!r} is not a single path component"), [])


def test_leaving_the_held_lock_releases_it_once():
    locks = FakeProjectLocks()
    result = controller(locks=locks).hold_project_lock(HoldProjectLock(REPO, "board"))
    assert isinstance(result, LockHeld)
    with result.lock as bound:
        inside = (locks.entered, locks.released)
    assert (bound, inside, locks.entered, locks.released) == (None, (1, 0), 1, 1)


def test_an_exception_in_the_body_propagates_and_releases_the_hold():
    locks = FakeProjectLocks()
    result = controller(locks=locks).hold_project_lock(HoldProjectLock(REPO, "board"))
    assert isinstance(result, LockHeld)
    with pytest.raises(ValueError, match="body"):
        raise_in_the_body(result.lock)
    assert locks.released == 1


def test_a_handle_entered_twice_raises_and_takes_nothing():
    locks = FakeProjectLocks()
    result = controller(locks=locks).hold_project_lock(HoldProjectLock(REPO, "board"))
    assert isinstance(result, LockHeld)
    with result.lock:
        pass
    with pytest.raises(RuntimeError):
        run_the_body(result.lock)
    assert (locks.entered, locks.released) == (1, 1)


def test_an_error_the_controller_does_not_handle_propagates():
    locks = FakeProjectLocks(KeyError("boom"))
    with pytest.raises(KeyError, match="boom"):
        controller(locks=locks).hold_project_lock(HoldProjectLock(REPO, "board"))
```

- [ ] **Step 3: Run it to verify it fails**

Run: `uv run pytest tests/modules/harness/application/test_hold_project_lock.py -q`
Expected: collection ERROR, `ImportError: cannot import name 'HoldProjectLock' from 'unlit.modules.harness.contract'`.

- [ ] **Step 4: Add the command**

Append to `unlit/modules/harness/contract/commands.py`:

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
```

- [ ] **Step 5: Add the results**

In `unlit/modules/harness/contract/results.py`, change the imports at the top to:

```python
from contextlib import AbstractContextManager
from dataclasses import dataclass
from pathlib import Path

from unlit.kernel.limits import LimitHit
from unlit.modules.harness.domain.published import Isolation, Spawned
```

and append at the end of the file:

```python


@dataclass(frozen=True)
class LockHeld:
    """The lock is held by the calling thread. Enter `lock` with `with` on that thread, at once: entering does not wait,
    and leaving the block, normally or by an exception, releases this hold and lets the exception through. The handle
    is entered once: entering it again raises `RuntimeError` and takes nothing."""

    lock: AbstractContextManager[None]


@dataclass(frozen=True)
class LockTimedOut:
    """The lock was not had within the wait: `path` is the lock file, `timeout` the wait used, in seconds. Nothing is
    held."""

    path: Path
    timeout: float


@dataclass(frozen=True)
class LockRefused:
    """The lock could not be asked for, and nothing new is held: `kind` is the refusing error's class name, `message`
    its text."""

    kind: str
    message: str


HoldProjectLockResult = LockHeld | LockTimedOut | LockRefused
```

- [ ] **Step 6: Export the five names**

Replace `unlit/modules/harness/contract/__init__.py` with:

```python
from unlit.modules.harness.contract.commands import (
    Detach,
    HoldProjectLock,
    OpenBoardLog,
    OpenRunLog,
    ReadLimit,
    ReexecNeutral,
    ResolveIsolation,
    WriteReport,
)
from unlit.modules.harness.contract.results import (
    ArgvLeftAlone,
    ArgvVisible,
    BoardLogTaken,
    Detached,
    DetachRefused,
    DetachResult,
    HoldProjectLockResult,
    IsolationResolved,
    IsolationUnavailable,
    LimitReached,
    LockHeld,
    LockRefused,
    LockTimedOut,
    LogOpened,
    NoLimitReached,
    OpenBoardLogResult,
    OpenRunLogResult,
    ReadLimitResult,
    ReexecNeutralResult,
    ReportWritten,
    ResolveIsolationResult,
    WriteReportResult,
)
from unlit.modules.harness.domain.published import ISOLATION_NONE_WARNING, Isolation, IsolationRequest, LauncherMode, Spawned

__all__ = [
    "ReadLimit",
    "LimitReached",
    "NoLimitReached",
    "ReadLimitResult",
    "ReexecNeutral",
    "ArgvLeftAlone",
    "ArgvVisible",
    "ReexecNeutralResult",
    "OpenRunLog",
    "OpenBoardLog",
    "WriteReport",
    "Detach",
    "LogOpened",
    "BoardLogTaken",
    "ReportWritten",
    "Detached",
    "DetachRefused",
    "OpenRunLogResult",
    "OpenBoardLogResult",
    "WriteReportResult",
    "DetachResult",
    "Spawned",
    "ResolveIsolation",
    "IsolationResolved",
    "IsolationUnavailable",
    "ResolveIsolationResult",
    "ISOLATION_NONE_WARNING",
    "Isolation",
    "IsolationRequest",
    "LauncherMode",
    "HoldProjectLock",
    "LockHeld",
    "LockTimedOut",
    "LockRefused",
    "HoldProjectLockResult",
]
```

- [ ] **Step 7: Write the port**

Create `unlit/modules/harness/application/ports/project_locks.py`:

```python
from contextlib import AbstractContextManager
from pathlib import Path
from typing import Protocol


class ProjectLocks(Protocol):
    def hold(self, root: Path, name: str, timeout: float | None) -> AbstractContextManager[None]:
        """Take the project lock `name` of the repository at `root`, waiting at most `timeout` seconds (the default
        wait when `None`; a zero or negative wait tries once), and return a handle to the held lock: entering it with
        `with` binds `None` and does not wait; leaving it releases this hold and lets the body's exception through;
        entering it a second time raises `RuntimeError` and takes nothing. Raises `LockTimeoutError`, `LockOrderError`
        or `OSError` as the lock does, holding nothing."""
        ...
```

- [ ] **Step 8: Write the service**

Create `unlit/modules/harness/application/services/lock_service.py`:

```python
from contextlib import AbstractContextManager
from pathlib import Path

from unlit.modules.harness.application.logic.detach_files import single_component
from unlit.modules.harness.application.ports.project_locks import ProjectLocks


class LockService:
    def __init__(self, locks: ProjectLocks) -> None:
        self._locks = locks

    def hold(self, repo_dir: Path, name: str, timeout: float | None) -> AbstractContextManager[None]:
        """A handle to the held project lock `name` of the repository at `repo_dir`, as `ProjectLocks.hold` gives it.
        `UnsafeNameError` before the port is asked when `name` is not one path component; otherwise the port's answer
        or error, unchanged."""
        single_component(name)
        return self._locks.hold(repo_dir, name, timeout)
```

- [ ] **Step 9: Add the controller parameter and method**

In `unlit/modules/harness/application/controller.py`:

1. Add the service import after the `limit_service` import line:

```python
from unlit.modules.harness.application.services.lock_service import LockService
```

2. In the `from unlit.modules.harness.contract import (...)` block add, in sorted position, `HoldProjectLock`,
   `HoldProjectLockResult`, `LockHeld`, `LockRefused`, `LockTimedOut` (ruff's isort orders them; run
   `uv run ruff check --fix` on the file if it reports `I001`).

3. Replace the domain errors import line with:

```python
from unlit.modules.harness.domain.errors import (
    IsolationUnavailableError,
    LockOrderError,
    LockTimeoutError,
    RunFolderUnavailableError,
    UnsafeNameError,
)
```

4. Add a module constant under `_REFUSED`:

```python
_LOCK_REFUSED = (LockOrderError, UnsafeNameError, OSError)
```

5. Replace `__init__` with:

```python
    def __init__(
        self,
        limits: LimitService,
        reexec_neutral: ReexecNeutralService,
        detach: DetachService,
        isolation: IsolationService,
        locks: LockService,
    ) -> None:
        self._limits = limits
        self._reexec_neutral = reexec_neutral
        self._detach = detach
        self._isolation = isolation
        self._locks = locks
```

6. Append the method at the end of the class:

```python

    def hold_project_lock(self, cmd: HoldProjectLock) -> HoldProjectLockResult:
        """`LockHeld(lock)` once the calling thread holds the lock: enter `lock` with `with` on this thread, at once.
        `LockTimedOut(path, timeout)` when the wait ran out, nothing held. `LockRefused` when this thread holds a
        different project lock, when `name` is not one path component (nothing made), or when the lock's folder or
        file cannot be had; nothing new is held. Any other exception propagates."""
        try:
            lock = self._locks.hold(cmd.repo_dir, cmd.name, cmd.timeout)
        except LockTimeoutError as error:
            return LockTimedOut(path=error.path, timeout=error.timeout)
        except _LOCK_REFUSED as error:
            return LockRefused(kind=type(error).__name__, message=str(error))
        return LockHeld(lock=lock)
```

Note: `LockTimeoutError` must be caught before `_LOCK_REFUSED`; it is a `RuntimeError`, not an `OSError`, so the order
only documents intent.

- [ ] **Step 10: Pass `locks` in the test helpers**

Replace `tests/modules/harness/application/helpers.py` with:

```python
from datetime import datetime
from pathlib import Path
from unittest.mock import Mock
from zoneinfo import ZoneInfo

from tests.fakes.fake_clock import FakeClock
from tests.fakes.fake_detacher import FakeDetacher
from tests.fakes.fake_log_tail import FakeLogTail
from tests.fakes.fake_probe_runner import FakeProbeRunner
from tests.fakes.fake_project_locks import FakeProjectLocks
from tests.fakes.fake_run_folders import FakeRunFolders
from unlit.modules.harness.application.controller import HarnessController
from unlit.modules.harness.application.ports.detach_files import DetachFiles
from unlit.modules.harness.application.ports.reexec import Reexec
from unlit.modules.harness.application.services.detach_service import DetachService
from unlit.modules.harness.application.services.isolation_service import IsolationService
from unlit.modules.harness.application.services.limit_service import LimitService
from unlit.modules.harness.application.services.lock_service import LockService
from unlit.modules.harness.application.services.reexec_neutral_service import ReexecNeutralService

NOON_ISH = datetime(2026, 10, 7, 13, 0, tzinfo=ZoneInfo("America/Sao_Paulo"))

LOG = Path("/d/unlit/runs/r1/card/plan.1/stdout.log")

ROOT = Path("/d")

STEM = "20261004T090000Z-" + "ab" * 32


def limits() -> LimitService:
    return LimitService(FakeLogTail(), FakeClock(NOON_ISH))


def controller(
    log: FakeLogTail | None = None,
    clock: FakeClock | None = None,
    runner: FakeProbeRunner | None = None,
    locks: FakeProjectLocks | None = None,
) -> HarnessController:
    return HarnessController(
        limits=LimitService(log or FakeLogTail(), clock or FakeClock(NOON_ISH)),
        reexec_neutral=ReexecNeutralService(Mock(spec=Reexec)),
        detach=DetachService(folders=FakeRunFolders(ROOT), files=Mock(spec=DetachFiles), detacher=FakeDetacher()),
        isolation=IsolationService(FakeProbeRunner() if runner is None else runner),
        locks=LockService(FakeProjectLocks() if locks is None else locks),
    )


def detach_controller(
    folders: FakeRunFolders | None = None,
    open_log: BaseException | None = None,
    replace_whole: BaseException | None = None,
    detacher: FakeDetacher | None = None,
) -> tuple[HarnessController, Mock, FakeDetacher]:
    files = Mock(spec=DetachFiles)
    files.open_log.side_effect = open_log
    files.replace_whole.side_effect = replace_whole
    detacher = FakeDetacher() if detacher is None else detacher
    controller = HarnessController(
        limits=limits(),
        reexec_neutral=ReexecNeutralService(Mock(spec=Reexec)),
        detach=DetachService(folders=FakeRunFolders(ROOT) if folders is None else folders, files=files, detacher=detacher),
        isolation=IsolationService(FakeProbeRunner()),
        locks=LockService(FakeProjectLocks()),
    )
    return controller, files, detacher
```

(Do not use `locks or FakeProjectLocks()`: a fake is truthy, but the `is None` form says what is meant.)

In `tests/modules/harness/application/test_reexec_neutral.py`, add these two imports in sorted position:

```python
from tests.fakes.fake_project_locks import FakeProjectLocks
from unlit.modules.harness.application.services.lock_service import LockService
```

and replace `_controller` with:

```python
def _controller(reexec: Reexec) -> HarnessController:
    return HarnessController(
        limits=limits(),
        reexec_neutral=ReexecNeutralService(reexec),
        detach=DetachService(folders=FakeRunFolders(Path("/d")), files=Mock(spec=DetachFiles), detacher=FakeDetacher()),
        isolation=IsolationService(FakeProbeRunner()),
        locks=LockService(FakeProjectLocks()),
    )
```

- [ ] **Step 11: Run the use-case tests to verify they pass**

Run: `uv run pytest tests/modules/harness/application -q`
Expected: all PASS, including the 18 tests of `test_hold_project_lock.py` (8 table rows, 6 name rows, 4 standalone).

- [ ] **Step 12: Write the failing adapter test**

Create `tests/modules/harness/adapters/test_process_project_locks.py`:

```python
"""Unit: `ProcessProjectLocks` hands out a lock already held, as a handle whose `with` neither waits nor takes the lock
again, and whose exit releases one level."""
import threading
from contextlib import AbstractContextManager
from pathlib import Path

import pytest

from tests.modules.harness.adapters.lock_children import HANG_GUARD, FakeTime
from unlit.modules.harness.adapters.process_lock import ProcessLocks
from unlit.modules.harness.adapters.process_project_locks import ProcessProjectLocks
from unlit.modules.harness.domain.errors import LockOrderError, LockTimeoutError

STUB_FD = 7


class GrantingFlocks:
    """A `flock` client that grants every try; it records what it was asked."""

    def __init__(self) -> None:
        self.opened: list[Path] = []
        self.tries = 0
        self.closed: list[int] = []

    def open(self, path: Path) -> int:
        self.opened.append(path)
        return STUB_FD

    def try_lock(self, fd: int) -> bool:
        self.tries += 1
        return True

    def unlock(self, fd: int) -> None:
        self.closed.append(fd)

    def close(self, fd: int) -> None:
        self.closed.append(fd)


class RefusingFlocks:
    """A `flock` client whose file is always held by someone else; it records what it was asked."""

    def __init__(self) -> None:
        self.opened: list[Path] = []
        self.tries = 0
        self.closed: list[int] = []

    def open(self, path: Path) -> int:
        self.opened.append(path)
        return STUB_FD

    def try_lock(self, fd: int) -> bool:
        self.tries += 1
        return False

    def unlock(self, fd: int) -> None:
        self.closed.append(fd)

    def close(self, fd: int) -> None:
        self.closed.append(fd)


def raise_in_the_body(handle: AbstractContextManager[None]) -> None:
    """Enter `handle` and raise `ValueError("body")` inside it."""
    with handle:
        raise ValueError("body")


def run_the_body(handle: AbstractContextManager[None]) -> None:
    """Enter `handle`; the body fails the test if it ever runs."""
    with handle:
        pytest.fail("the body ran on a used handle")


def from_another_thread(locks: ProcessProjectLocks, root: Path, name: str) -> str:
    """`"held"` when another thread gets the lock with one try (and leaves it at once), `"timed out"` when it does not."""
    outcome: list[str] = []

    def take() -> None:
        try:
            handle = locks.hold(root, name, 0)
        except LockTimeoutError:
            outcome.append("timed out")
        else:
            with handle:
                outcome.append("held")

    worker = threading.Thread(target=take)
    worker.start()
    worker.join(HANG_GUARD)
    assert not worker.is_alive()
    return outcome[0]


def test_a_hold_is_held_until_its_with_block_is_left(tmp_path: Path):
    locks = ProcessProjectLocks(ProcessLocks(tmp_path / "data"))
    root = tmp_path / "repo"
    handle = locks.hold(root, "board", 0)
    with handle as bound:
        inside = from_another_thread(locks, root, "board")
    assert (bound, inside, from_another_thread(locks, root, "board")) == (None, "timed out", "held")


def test_entering_the_handle_does_not_take_the_lock_again(tmp_path: Path):
    clock = FakeTime()
    flocks = GrantingFlocks()
    locks = ProcessProjectLocks(ProcessLocks(tmp_path, monotonic=clock.monotonic, sleep=clock.sleep, flocks=flocks))
    handle = locks.hold(tmp_path / "repo", "board", None)
    after_hold = (flocks.tries, list(flocks.opened), list(clock.pauses))
    with handle:
        after_entry = (flocks.tries, list(flocks.opened), list(clock.pauses))
    assert (after_hold[0], after_entry) == (1, after_hold)
    assert flocks.closed == [STUB_FD]


def test_a_second_hold_on_one_thread_is_one_more_level(tmp_path: Path):
    locks = ProcessProjectLocks(ProcessLocks(tmp_path / "data"))
    root = tmp_path / "repo"
    with locks.hold(root, "git", 0):
        with locks.hold(root, "git", 0):
            pass
        after_inner = from_another_thread(locks, root, "git")
    assert (after_inner, from_another_thread(locks, root, "git")) == ("timed out", "held")


def test_an_exception_in_the_body_frees_the_lock(tmp_path: Path):
    locks = ProcessProjectLocks(ProcessLocks(tmp_path / "data"))
    root = tmp_path / "repo"
    handle = locks.hold(root, "board", 0)
    with pytest.raises(ValueError, match="body"):
        raise_in_the_body(handle)
    assert from_another_thread(locks, root, "board") == "held"


def test_a_timeout_reports_the_wait_and_leaves_nothing_held(tmp_path: Path):
    clock = FakeTime()
    flocks = RefusingFlocks()
    busy = ProcessProjectLocks(
        ProcessLocks(tmp_path / "busy", timeout=3.0, monotonic=clock.monotonic, sleep=clock.sleep, flocks=flocks)
    )
    root = tmp_path / "repo"
    with pytest.raises(LockTimeoutError) as given:
        busy.hold(root, "git", 2.0)
    with pytest.raises(LockTimeoutError) as default:
        busy.hold(root, "git", None)
    assert (given.value.timeout, given.value.path.parent) == (2.0, tmp_path / "busy" / "locks")
    assert default.value.timeout == 3.0
    assert flocks.closed == [STUB_FD, STUB_FD]
    free = ProcessProjectLocks(ProcessLocks(tmp_path / "free"))
    with free.hold(root, "board", 0) as bound:
        pass
    assert bound is None


def test_a_different_lock_while_holding_one_is_refused_and_the_first_stays_held(tmp_path: Path):
    locks = ProcessProjectLocks(ProcessLocks(tmp_path / "data"))
    root = tmp_path / "repo"
    with locks.hold(root, "board", 0):
        with pytest.raises(LockOrderError):
            locks.hold(root, "git", 0)
        still = from_another_thread(locks, root, "board")
    assert (still, from_another_thread(locks, root, "board")) == ("timed out", "held")


def test_a_used_handle_entered_again_raises_and_does_not_take_the_lock(tmp_path: Path):
    locks = ProcessProjectLocks(ProcessLocks(tmp_path / "data"))
    root = tmp_path / "repo"
    handle = locks.hold(root, "board", 0)
    with handle:
        pass
    with pytest.raises(RuntimeError):
        run_the_body(handle)
    assert from_another_thread(locks, root, "board") == "held"
```

The bodies that must raise live in `raise_in_the_body` and `run_the_body` because ruff's `PT012` allows only one
simple statement inside `pytest.raises`. Why each `tmp_path` subfolder differs: `ProcessLocks` keeps one `ProcessLock` per lock file for the whole process, built
with the first registry's `flocks` and `timeout`, so a test that injects a stand-in must own a data folder no other test
uses. Every test leaves the lock released on the pytest thread; one left held would turn every later test's hold into
`LockOrderError`.

- [ ] **Step 13: Run it to verify it fails**

Run: `uv run pytest tests/modules/harness/adapters/test_process_project_locks.py -q`
Expected: collection ERROR, `ModuleNotFoundError: No module named 'unlit.modules.harness.adapters.process_project_locks'`.

- [ ] **Step 14: Write the adapter**

Create `unlit/modules/harness/adapters/process_project_locks.py`:

```python
from contextlib import AbstractContextManager
from pathlib import Path

from unlit.modules.harness.adapters.process_lock import ProcessLock, ProcessLocks


class _Held:
    """A hold the calling thread already has on `lock`: entering it once binds `None` and takes nothing; leaving it
    releases one level and lets the body's exception through; entering it again raises `RuntimeError`."""

    def __init__(self, lock: ProcessLock) -> None:
        self._lock = lock
        self._used = False

    def __enter__(self) -> None:
        if self._used:
            raise RuntimeError(f"{self._lock.path}: this hold was already entered")
        self._used = True

    def __exit__(self, *exc: object) -> None:
        self._lock.release()


class ProcessProjectLocks:
    """`ProjectLocks` over the process's lock files: the lock of `ProcessLocks.lock(root, name)`, taken before the
    handle is handed out."""

    def __init__(self, locks: ProcessLocks) -> None:
        self._locks = locks

    def hold(self, root: Path, name: str, timeout: float | None) -> AbstractContextManager[None]:
        lock = self._locks.lock(root, name)
        lock.acquire(timeout)
        return _Held(lock)
```

- [ ] **Step 15: Run the adapter tests to verify they pass**

Run: `timeout 300 uv run pytest tests/modules/harness/adapters/test_process_project_locks.py -q`
Expected: 7 passed.

- [ ] **Step 16: Wire the chain in bootstrap**

In `unlit/bootstrap/app.py`:

1. Add, in sorted position among the `unlit.modules.harness` imports:

```python
from unlit.modules.harness.adapters.process_lock import ProcessLocks
from unlit.modules.harness.adapters.process_project_locks import ProcessProjectLocks
from unlit.modules.harness.application.services.lock_service import LockService
```

and add `from pathlib import Path` in the standard-library import group (between `import sys` and
`from dataclasses import dataclass` per ruff's isort: `import importlib.metadata`, `import sys`,
`from dataclasses import dataclass`, `from pathlib import Path`).

2. In `build_app`, replace `harness = _harness(files=files, clock=clock, runstore=runstore)` with:

```python
    harness = _harness(files=files, clock=clock, runstore=runstore, data_dir=settings.data_dir)
```

3. Replace `_harness` with:

```python
def _harness(*, files: LocalFiles, clock: SystemClock, runstore: RunstoreController, data_dir: Path) -> HarnessController:
    log_tail = LocalLogTail(files)
    reexec = InterpreterReexec(sys.executable)
    run_folders = RunstoreRunFolders(runstore)
    detach_files = LocalDetachFiles()
    detacher = ForkDetacher()
    project_locks = ProcessProjectLocks(ProcessLocks(data_dir))

    limit_service = LimitService(log_tail, clock)
    reexec_neutral_service = ReexecNeutralService(reexec)
    detach_service = DetachService(folders=run_folders, files=detach_files, detacher=detacher)
    isolation_service = IsolationService(SubprocessProbeRunner(ChildProcesses()))
    lock_service = LockService(project_locks)

    return HarnessController(
        limits=limit_service,
        reexec_neutral=reexec_neutral_service,
        detach=detach_service,
        isolation=isolation_service,
        locks=lock_service,
    )
```

- [ ] **Step 17: Run the three gates**

Run: `timeout 900 uv run pytest -q`
Expected: all pass (the acceptance tests build the app through `build_app`, so a missing `locks=` shows up here as a
`TypeError`).

Run: `uv run ruff check`
Expected: `All checks passed!` (if it reports `I001`, run `uv run ruff check --fix` and re-run).

Run: `uv run xarch check --strict`
Expected: no violation and no `strict:` finding. If a `strict:` finding names a new file (for example a method that
only forwards, or a file no test reaches), apply its `fix:` and `hint:` lines without touching the profile or a guard;
if the only fix would loosen one, stop and report it.

- [ ] **Step 18: Commit**

```bash
git add unlit/modules/harness/contract/commands.py unlit/modules/harness/contract/results.py \
  unlit/modules/harness/contract/__init__.py unlit/modules/harness/application/ports/project_locks.py \
  unlit/modules/harness/application/services/lock_service.py unlit/modules/harness/application/controller.py \
  unlit/modules/harness/adapters/process_project_locks.py unlit/bootstrap/app.py tests/fakes/fake_project_locks.py \
  tests/modules/harness/application/helpers.py tests/modules/harness/application/test_reexec_neutral.py \
  tests/modules/harness/application/test_hold_project_lock.py tests/modules/harness/adapters/test_process_project_locks.py
git commit -m "feat(harness): hold a project lock as a use case, its timeout a result

HoldProjectLock takes the lock before it answers: LockHeld(handle), whose
with neither waits nor raises on entry, LockTimedOut(path, timeout) or
LockRefused(kind, message). ProjectLocks port, LockService, the
ProcessProjectLocks adapter over ProcessLocks, FakeProjectLocks, and the
bootstrap wiring of one ProcessLocks(settings.data_dir).

Nothing was inherited from card 03.4.1.3: no branch added a lock use case
to harness, so this card adds the whole use case.

Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>"
```

---

### Task 2: The test map and the deviation

**Files:**
- Modify: `docs/project/engine-test-map/test_locks.md` (`## Findings`, entry 1; append entry 4)
- Modify: `docs/project/engine-test-map/README.md` (`## Milestone 3: findings`, `**test_locks.md**`, entry 6 only)
- Modify: `docs/project/engine-deviations.md` (append a section at the end)

**Interfaces:**
- Consumes: Task 1's commit (its short hash) and its test node ids:
  `tests/modules/harness/application/test_hold_project_lock.py::test_hold_project_lock`,
  `tests/modules/harness/application/test_hold_project_lock.py::test_a_name_that_is_not_one_path_component_is_refused_before_the_port_is_asked`,
  `tests/modules/harness/application/test_hold_project_lock.py::test_an_exception_in_the_body_propagates_and_releases_the_hold`,
  `tests/modules/harness/adapters/test_process_project_locks.py::test_a_hold_is_held_until_its_with_block_is_left`,
  `tests/modules/harness/adapters/test_process_project_locks.py::test_a_timeout_reports_the_wait_and_leaves_nothing_held`.
- Produces: nothing code depends on. The meta-tests `tests/architecture/test_findings_name_their_closing.py` and
  `tests/architecture/test_map_rows_name_real_tests.py` read these files.

- [ ] **Step 1: Find Task 1's commit**

Run: `git log -1 --format=%h --grep='hold a project lock as a use case'`
Expected: one short hash (seven characters). Call it `<HASH>` below and write the real value, not the placeholder.

- [ ] **Step 2: Rewrite `test_locks.md` Finding 1 and add Finding 4**

In `docs/project/engine-test-map/test_locks.md`, replace entry 1 of `## Findings` (the four lines starting
`1. Nothing calls the lock yet`) with:

```markdown
1. The lock had no port: `am`'s callers are `board.write_lock` (name `board`) and `steps/worktree.git_lock` (name
   `git`), and `LockTimeoutError` is caught in `comments.py` and `cli.py`. The `harness` use case `HoldProjectLock`
   brings the port `ProjectLocks`, its fake `FakeProjectLocks`, the bootstrap wiring of one
   `ProcessLocks(settings.data_dir)` and the mapping of `LockTimeoutError` to `LockTimedOut` and of `LockOrderError`,
   an unsafe name and `OSError` to `LockRefused`; see [engine-deviations.md](../engine-deviations.md). Closed by card
   `5c5fda84`.
```

and append after entry 3, as the last entry of `## Findings`:

```markdown
4. No caller takes the lock yet: the `workflow` board adapter's write lock and the git lock of milestone 4, and the
   outbox flush of milestone 5, are its callers. Until one lands, the bootstrap wiring of `HoldProjectLock` is exercised
   by no test. Milestones 4 and 5.
```

- [ ] **Step 3: Mirror it in the README's milestone 3 Finding 6**

In `docs/project/engine-test-map/README.md`, under `## Milestone 3: findings` → `**test_locks.md**`, replace entry 6
(the three lines starting `6. Nothing calls the lock yet`) with:

```markdown
6. The lock had no port, fake, bootstrap wiring or mapping of `LockTimeoutError` to a result; the `harness` use case
   `HoldProjectLock` brings them, its timeout `LockTimedOut` and its refusals `LockRefused`. Closed by card `5c5fda84`.
   [test_locks.md, Finding 1](test_locks.md#findings) No caller takes the lock yet (the `workflow` board adapter and
   the git lock of milestone 4, the outbox flush of milestone 5), so the bootstrap wiring is exercised by no test.
   Milestones 4 and 5. [test_locks.md, Finding 4](test_locks.md#findings)
```

Leave entries 7 and 8 and every other entry and milestone section as they are (milestone 4's section belongs to story
S7).

- [ ] **Step 4: Add the deviation section**

Append to the end of `docs/project/engine-deviations.md` (one blank line before the heading), with `<HASH>` replaced by
the hash of Step 1:

```markdown

## A project lock is taken by the use case; its timeout is a result

- **`am`.** `board.write_lock(repo_dir)` and `worktree.git_lock(root)` return the unheld `ProcessLock`; `with` takes it
  and raises `LockTimeoutError` (and `LockOrderError`) at entry.
- **`unlit`.** `HoldProjectLock` takes the lock before it answers: `LockHeld(handle)`, whose `with` neither waits nor
  raises on entry and whose exit releases the hold, `LockTimedOut(path, timeout)`, or `LockRefused(kind, message)`; a
  name that is not one path component is refused before any folder or file is made.
- **Differs from.** No recording (the steps seam has no lock step). The `unlit` pins are
  `tests/modules/harness/application/test_hold_project_lock.py::test_hold_project_lock`,
  `tests/modules/harness/application/test_hold_project_lock.py::test_a_name_that_is_not_one_path_component_is_refused_before_the_port_is_asked`,
  `tests/modules/harness/application/test_hold_project_lock.py::test_an_exception_in_the_body_propagates_and_releases_the_hold`,
  `tests/modules/harness/adapters/test_process_project_locks.py::test_a_hold_is_held_until_its_with_block_is_left`
  and `tests/modules/harness/adapters/test_process_project_locks.py::test_a_timeout_reports_the_wait_and_leaves_nothing_held`.
- **Commit.** `<HASH>`.
- **Milestone 5.** The replay must expect a lock timeout as a result variant of the caller's use case where `am` printed
  the `LockTimeoutError` text; how each caller words it is that caller's card.
```

- [ ] **Step 5: Run the meta-tests**

Run: `uv run pytest tests/architecture/test_findings_name_their_closing.py tests/architecture/test_map_rows_name_real_tests.py -q`
Expected: all PASS. If `test_findings_name_their_closing` reports `test_locks.md` or `README.md`, the last sentence of
the reported entry is not exactly a closing (``Closed by card `5c5fda84`.``, `Milestones 4 and 5.`) followed only by
links: fix the wording, not the test.

- [ ] **Step 6: Run the three gates**

Run: `timeout 900 uv run pytest -q`, then `uv run ruff check`, then `uv run xarch check --strict`
Expected: all green.

- [ ] **Step 7: Commit**

```bash
git add docs/project/engine-test-map/test_locks.md docs/project/engine-test-map/README.md docs/project/engine-deviations.md
git commit -m "docs(harness): close the lock finding and record the lock deviation

test_locks.md Finding 1 and README milestone 3 Finding 6 are closed by
the HoldProjectLock use case; what stays open (no caller yet) is a new
finding for milestones 4 and 5. engine-deviations.md: a project lock is
taken by the use case, and its timeout is a result.

Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>"
```

---

## Self-review against the spec

- §1.1 contract, five names exported → Task 1 Steps 4-6. §1.2 controller parameter and method → Step 9. §1.3 port,
  service, adapter → Steps 7, 8, 14. §1.4 fake → Step 1. §1.5 bootstrap → Step 16. §1.6 findings and deviation → Task 2.
- §4 design (taken before return; handle entered once; release on exit; thread rule left to `ProcessLock`) → adapter
  `_Held` (Step 14), proved by adapter tests 1, 2, 4, 7.
- §5.2 table rows: free/reentrant → `test_hold_project_lock` row 1 and adapter `test_a_second_hold_on_one_thread_is_one_more_level`;
  timeout with given and default wait → rows 4, 5 and adapter `test_a_timeout_reports_the_wait_and_leaves_nothing_held`
  (`3.0` from the registry; `600.0` is `ProcessLock`'s own, already pinned by `test_the_default_timeout_is_ten_minutes`);
  different lock → row 6 and adapter `test_a_different_lock_while_holding_one_is_refused_and_the_first_stays_held`;
  unsafe names → `test_a_name_that_is_not_one_path_component_is_refused_before_the_port_is_asked`; `OSError` → rows 7, 8;
  other exceptions → `test_an_error_the_controller_does_not_handle_propagates`.
- §5.2 handle rules: binds `None` → `test_leaving_the_held_lock_releases_it_once`, adapter test 1; body exception
  propagates and releases → use-case and adapter tests; second entry raises → use-case and adapter tests; release from
  another thread raises → `ProcessLock`'s rule, already pinned by `test_release_by_a_thread_that_does_not_hold_it_is_refused`
  (not re-tested, spec §2).
- §6.1 cases 1-9 and §6.2 cases 1-7 each have a test above; §6.3 nothing added for `LockService` alone or bootstrap.
- §7 docs → Task 2 Steps 2-4; README edits only milestone 3 Finding 6.
- §8 two tasks, gates at the end of each → Task 1 Step 17, Task 2 Step 6.
- Placeholder scan: the only placeholder is `<HASH>`, which Task 2 Step 1 computes and Step 4 says to substitute.
- Type consistency: `hold(root/repo_dir: Path, name: str, timeout: float | None) -> AbstractContextManager[None]` in
  port, service, adapter and fake; `locks=` keyword in controller, helpers, `test_reexec_neutral.py` and bootstrap.
<!-- task-pipeline: validated -->
