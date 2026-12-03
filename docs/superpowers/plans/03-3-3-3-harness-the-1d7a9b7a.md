# 03.3.3.3 harness: the process locks — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Bring `am`'s `locks.py` (and `paths.project_lock_path`) into `harness` as the adapter `ProcessLock` /
`ProcessLocks` over a new `infra/` client `FlockFiles`, with the errors in `harness`'s domain, every `am` test reshaped,
and the test maps updated.

**Architecture:** `unlit/infra/file_lock.py` is the only code that names `fcntl` for locking (`FlockFiles`).
`unlit/modules/harness/adapters/process_lock.py` layers that `flock` over an in-process reentrant lock (`ProcessLock`)
and keeps one process-wide registry (`ProcessLocks.lock`) that names the lock file
`<data dir>/locks/<project_digest(real root)>.<name>.lock`. The clock, the sleeper and the `flock` client are injected so
no test waits in real time. Nothing calls the lock yet: no port, use case, controller method, contract type or wiring.

**Tech Stack:** Python 3.13, `fcntl.flock`, `threading`, pytest, `uv`, ruff, `xarch`.

**Spec:** `docs/superpowers/specs/03-3-3-3-harness-the-1d7a9b7a.md` (copied in full under `## The spec` below).

## Global Constraints

- Gates, all green after every task: `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict`.
- No `#` comments in `unlit/` or `tests/` (tool directives `# noqa`, `# type: ignore`, `# pragma:` stay); the `xarch`
  guard `no-comments` enforces it. Code inside a string literal (the child programs) carries no `#` comments either.
- Docstrings state the contract only (what a caller can rely on), never history, implementation or a comparison with `am`.
- The engine speaks as `unlit`: no `am` / `brd` in text a person, an agent or a repository sees (error messages, docstrings).
- `tests/scenario/` is frozen; the pinned `am` checkout `/home/mtts/Code/agent-manager-pin` (commit `74cc2a0`) is read,
  never edited.
- Never loosen the profile, a guard, a gate or an existing test.
- No test asserts on the wall clock or compares a duration with a literal budget; no deadline loop in a test; no test
  imports `time` or `datetime`. Hang guards are `HANG_GUARD = 30.0`, used as `Event.wait(HANG_GUARD)` /
  `join(HANG_GUARD)`, and the result is asserted true, never compared with a number. Do not name a variable `elapsed`,
  `duration` or `*_seconds` in a test.
- `adapters/` never uses `Path.resolve`, `Path.absolute`, `cwd`, `chdir`, `expanduser`, `os.environ`; neither does a unit
  test (`chdir` included): a relative spelling is proved in a child started with `cwd=`.
- Test code imports from `tests/modules/harness/` only (plus `unlit.*`); no test imports a `_`-prefixed name; nothing is
  skipped or marked.
- `LOCK_TIMEOUT_SECONDS = 600.0`, `LOCKS_FOLDER = "locks"`, backoff `min(0.05 * 2 ** min(n, 4), 0.5)` clamped to the
  time left, the fixed vector `5b6e8e2d129e523b4fabf8a73dcdc18cb7f253565385fd9e6e5c0888ba865785.git.lock` for
  `/nonexistent/repo` + `git`.
- `LockTimeoutError` text: `f"timed out after {timeout}s waiting for the lock {path}"`.
- Not touched: `controller.py`, `contract/*`, `application/ports/*`, `application/services/*`, `bootstrap/app.py`,
  `tests/fakes/*`, `docs/project/engine-deviations.md`.
- If `xarch check --strict` reports a finding this layout cannot clear without loosening a rule (an untested file,
  `dead-code`, `pass-through`, a public top-level function in `adapters/`), stop and report it; do not work around it.
- Never run `pkill`/`killall`/`kill` by pattern; stop a stuck test with `timeout 300 uv run pytest ...`.

## Review Focus

1. `sleep` raising mid-wait (`KeyboardInterrupt`, a `SystemExit`): the descriptor must close and the in-process lock
   must be released, or the process deadlocks itself on its next acquire. Pinned by
   `test_an_interrupted_wait_closes_the_file_and_frees_both_layers` (Task 3).
2. A nested `lock(link)` inside `lock(repo)` (two spellings of one repository): one object, so the inner acquire
   re-enters instead of taking a second `flock` that would block its own process. Pinned by
   `test_one_object_per_real_path` (Task 3).
3. Two `ProcessLocks` built in one process (a later milestone wiring two by mistake) must still hand out one object
   per file. Pinned by `test_two_registries_share_one_object_per_file` (Task 3).
4. A very long wait must not overflow `2 ** n`, and the last pause must be clamped so the pauses never sum past the
   budget. Pinned by `test_the_backoff_doubles_then_caps_and_never_overflows` (Task 2).
5. A child the holder starts (the agent) must not keep the lock after the holder releases. Pinned by
   `test_a_child_of_the_holder_does_not_keep_the_lock` (Task 2).

## File structure

| Path | Task | Responsibility |
|---|---|---|
| `unlit/modules/harness/domain/errors.py` (modify) | 1 | add `LockTimeoutError`, `LockOrderError` |
| `tests/modules/harness/domain/test_errors.py` (modify) | 1 | E1, E2 |
| `unlit/infra/file_lock.py` (create) | 2 | `FlockFiles`: `open`, `try_lock`, `unlock`, `close` |
| `unlit/modules/harness/adapters/process_lock.py` (create) | 2, 3 | `LOCK_TIMEOUT_SECONDS`, `LOCKS_FOLDER`, private backoff, thread-local held set, `_Local` protocol, `ProcessLock` (Task 2); registry and `ProcessLocks` (Task 3) |
| `tests/modules/harness/adapters/lock_children.py` (create) | 2, 3 | `HANG_GUARD`, `FakeTime`, `probe`, `reap`, `idle_child`, `free_to_another_thread` (Task 2); `hold`, `let_go`, `lock_path_from` (Task 3) |
| `tests/modules/harness/adapters/test_process_lock.py` (create) | 2, 3 | P3, P10, P12–P17, P19 (Task 2); P1, P2, P4–P9, P11, P18, P20–P28 (Task 3) |
| `docs/project/engine-test-map/test_locks.md` (create) | 4 | the map of `am`'s `tests/test_locks.py` |
| `docs/project/engine-test-map/test_paths.md` (modify) | 4 | the six `project_lock_path` rows, the name row, Finding 1 |
| `docs/project/engine-test-map/README.md` (modify) | 4 | counts, the milestone-3 row, "not yet brought over", "brought over" |

---

### Task 1: The lock errors in `harness`'s domain

**Files:**
- Modify: `unlit/modules/harness/domain/errors.py` (append after `RunFolderUnavailableError`, end of file)
- Test: `tests/modules/harness/domain/test_errors.py` (modify the import line 1, append two tests)

**Interfaces:**
- Consumes: nothing.
- Produces: `LockTimeoutError(path: Path, timeout: float)` — a `RuntimeError` with attributes `path: Path`,
  `timeout: float`; `LockOrderError(message: str)` — a `RuntimeError`. Both importable from
  `unlit.modules.harness.domain.errors`.

- [ ] **Step 1: Write the failing tests**

In `tests/modules/harness/domain/test_errors.py`, replace line 1:

```python
from unlit.modules.harness.domain.errors import IsolationUnavailableError, RunFolderUnavailableError
```

with:

```python
from pathlib import Path

from unlit.modules.harness.domain.errors import (
    IsolationUnavailableError,
    LockOrderError,
    LockTimeoutError,
    RunFolderUnavailableError,
)
```

and append at the end of the file:

```python


def test_lock_timeout_names_the_path_and_the_wait():
    error = LockTimeoutError(Path("/x.lock"), 1.5)
    assert isinstance(error, RuntimeError)
    assert (error.path, error.timeout) == (Path("/x.lock"), 1.5)
    assert str(error) == "timed out after 1.5s waiting for the lock /x.lock"


def test_lock_order_is_a_runtime_error():
    assert issubclass(LockOrderError, RuntimeError)
    assert str(LockOrderError("/b.lock: this thread already holds ['/a.lock']")) == (
        "/b.lock: this thread already holds ['/a.lock']"
    )
```

- [ ] **Step 2: Run the tests to verify they fail**

Run: `uv run pytest tests/modules/harness/domain/test_errors.py -q`
Expected: FAIL (collection error) with `ImportError: cannot import name 'LockOrderError'`.

- [ ] **Step 3: Write the errors**

In `unlit/modules/harness/domain/errors.py`, add `from pathlib import Path` as the first line of the file followed by
two blank lines, and append at the end of the file:

```python


class LockTimeoutError(RuntimeError):
    """A process lock was not obtained within the caller's wait.

    `path` is the lock file and `timeout` the wait the caller asked for, in seconds; `str` is
    `"timed out after <timeout>s waiting for the lock <path>"`.
    """

    def __init__(self, path: Path, timeout: float) -> None:
        super().__init__(f"timed out after {timeout}s waiting for the lock {path}")
        self.path = Path(path)
        self.timeout = timeout


class LockOrderError(RuntimeError):
    """A thread holding one process lock asked for a different one; the message names the requested lock's path and the
    sorted paths the thread holds."""
```

- [ ] **Step 4: Run the tests to verify they pass**

Run: `uv run pytest tests/modules/harness/domain/test_errors.py -q`
Expected: PASS (4 passed).

- [ ] **Step 5: Run the gates**

Run: `uv run pytest -q && uv run ruff check && uv run xarch check --strict`
Expected: all green; `xarch` prints `OK: no violations` with no strict finding.

- [ ] **Step 6: Commit**

```bash
git add unlit/modules/harness/domain/errors.py tests/modules/harness/domain/test_errors.py
git commit -m "harness: LockTimeoutError and LockOrderError in the domain"
```

---

### Task 2: `FlockFiles` and `ProcessLock`

**Files:**
- Create: `unlit/infra/file_lock.py`
- Create: `unlit/modules/harness/adapters/process_lock.py`
- Create: `tests/modules/harness/adapters/lock_children.py`
- Create: `tests/modules/harness/adapters/test_process_lock.py`

**Interfaces:**
- Consumes: `LockTimeoutError`, `LockOrderError` from `unlit.modules.harness.domain.errors` (Task 1);
  `sleep(seconds: float) -> None` from `unlit.infra.sleeper` (exists).
- Produces:
  - `unlit.infra.file_lock.FlockFiles` with `open(path: Path) -> int`, `try_lock(fd: int) -> bool`,
    `unlock(fd: int) -> None`, `close(fd: int) -> None`.
  - `unlit.modules.harness.adapters.process_lock`: `LOCK_TIMEOUT_SECONDS: float = 600.0`, `LOCKS_FOLDER: str = "locks"`,
    `ProcessLock(path: Path, *, local: _Local | None = None, timeout: float = LOCK_TIMEOUT_SECONDS,
    monotonic: Callable[[], float] = time.monotonic, sleep: Callable[[float], None] = <infra sleep>,
    flocks: FlockFiles = FlockFiles())` with `.path: Path`, `acquire(timeout: float | None = None) -> None`,
    `release() -> None`, `__enter__`, `__exit__`, `__repr__` = `ProcessLock('<path>')`.
  - `tests/modules/harness/adapters/lock_children.py`: `HANG_GUARD = 30.0`, `FakeTime(on_sleep=None)` with `.now`,
    `.pauses`, `monotonic()`, `sleep(seconds)`; `probe(path: Path) -> str`; `reap(child) -> None`;
    `idle_child() -> subprocess.Popen[str]`; `free_to_another_thread(local) -> bool`.

- [ ] **Step 1: Write the test support `lock_children.py`**

Create `tests/modules/harness/adapters/lock_children.py`:

```python
"""Test support: child processes that probe a lock file or idle, a test clock and sleeper, and a thread probe of an
in-process lock. Order across processes comes from the child's output, never from a wait on the clock."""
import contextlib
import subprocess
import sys
import textwrap
import threading
from collections.abc import Callable
from pathlib import Path

HANG_GUARD = 30.0
"""How long a test waits on an event or a thread before it calls the test broken; never compared with a duration."""

_PROBE = textwrap.dedent(
    """
    import fcntl, os, sys
    fd = os.open(sys.argv[1], os.O_RDWR | os.O_CREAT, 0o644)
    try:
        fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError:
        print("busy", flush=True)
    else:
        print("free", flush=True)
    finally:
        os.close(fd)
    """
)

_IDLE = "import sys\nsys.stdin.readline()\n"


class FakeTime:
    """A clock that moves only when slept on: `monotonic()` is `now`; `sleep(seconds)` records the pause, adds it to
    `now`, then runs `on_sleep` when one is given."""

    def __init__(self, on_sleep: Callable[[], None] | None = None) -> None:
        self.now = 0.0
        self.pauses: list[float] = []
        self._on_sleep = on_sleep

    def monotonic(self) -> float:
        return self.now

    def sleep(self, seconds: float) -> None:
        self.pauses.append(seconds)
        self.now += seconds
        if self._on_sleep is not None:
            self._on_sleep()


def reap(child: subprocess.Popen[str]) -> None:
    """Kill `child` if it still runs, wait for it and close its pipes."""
    if child.poll() is None:
        child.kill()
    child.wait()
    for stream in (child.stdin, child.stdout):
        if stream is not None and not stream.closed:
            with contextlib.suppress(OSError):
                stream.close()


def probe(path: Path) -> str:
    """`"busy"` when another process holds the `flock` on `path`, else `"free"`; the file is created when missing."""
    result = subprocess.run([sys.executable, "-c", _PROBE, str(path)], capture_output=True, text=True, check=True)
    return result.stdout.strip()


def idle_child() -> subprocess.Popen[str]:
    """A child started with `close_fds=False` that runs until a line arrives on its stdin."""
    return subprocess.Popen([sys.executable, "-c", _IDLE], stdin=subprocess.PIPE, text=True, close_fds=False)


def free_to_another_thread(local: object) -> bool:
    """Whether a different thread can take `local` right now, without blocking."""
    outcome: list[bool] = []

    def take() -> None:
        got = local.acquire(blocking=False)
        if got:
            local.release()
        outcome.append(got)

    worker = threading.Thread(target=take)
    worker.start()
    worker.join(HANG_GUARD)
    assert not worker.is_alive()
    return outcome[0]
```

- [ ] **Step 2: Write the failing tests**

Create `tests/modules/harness/adapters/test_process_lock.py`:

```python
"""Unit: `ProcessLock` and `ProcessLocks` serialise the threads of this process and other processes on one lock file,
with the clock and the sleeper injected."""
import threading
from pathlib import Path

import pytest

from tests.modules.harness.adapters.lock_children import (
    HANG_GUARD,
    FakeTime,
    free_to_another_thread,
    idle_child,
    probe,
    reap,
)
from unlit.modules.harness.adapters.process_lock import LOCK_TIMEOUT_SECONDS, ProcessLock
from unlit.modules.harness.domain.errors import LockTimeoutError

STUB_FD = 7


class BusyFlocks:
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


class SlowLocal:
    """An in-process lock that is always got, but whose wait uses `spent` seconds of the test clock."""

    def __init__(self, clock: FakeTime, spent: float) -> None:
        self.calls: list[tuple[bool, float]] = []
        self.releases = 0
        self._clock = clock
        self._spent = spent

    def acquire(self, blocking: bool = True, timeout: float = -1) -> bool:
        self.calls.append((blocking, timeout))
        self._clock.now += self._spent
        return True

    def release(self) -> None:
        self.releases += 1


def test_nesting_on_one_thread_takes_one_flock(tmp_path: Path):
    lock = ProcessLock(tmp_path / "board.lock")
    with lock:
        with lock:
            assert probe(lock.path) == "busy"
        assert probe(lock.path) == "busy"
    assert probe(lock.path) == "free"


def test_the_flock_gets_only_what_the_in_process_wait_left():
    clock = FakeTime()
    local = SlowLocal(clock, 0.7)
    flocks = BusyFlocks()
    lock = ProcessLock(Path("/nonexistent/x.lock"), local=local, monotonic=clock.monotonic, sleep=clock.sleep, flocks=flocks)
    with pytest.raises(LockTimeoutError) as caught:
        lock.acquire(timeout=1.0)
    assert caught.value.timeout == 1.0
    assert local.calls == [(True, 1.0)]
    assert sum(clock.pauses) == pytest.approx(0.3)
    assert local.releases == 1
    assert flocks.closed == [STUB_FD]


def test_the_default_timeout_is_ten_minutes():
    assert LOCK_TIMEOUT_SECONDS == 600.0
    clock = FakeTime()
    lock = ProcessLock(Path("/nonexistent/x.lock"), monotonic=clock.monotonic, sleep=clock.sleep, flocks=BusyFlocks())
    assert lock.path == Path("/nonexistent/x.lock")
    assert repr(lock) == "ProcessLock('/nonexistent/x.lock')"
    with pytest.raises(LockTimeoutError) as caught:
        lock.acquire()
    assert caught.value.timeout == 600.0
    assert sum(clock.pauses) == pytest.approx(600.0)


def test_the_backoff_doubles_then_caps_and_never_overflows():
    clock = FakeTime()
    lock = ProcessLock(Path("/nonexistent/x.lock"), timeout=6000.0, monotonic=clock.monotonic, sleep=clock.sleep,
                       flocks=BusyFlocks())
    with pytest.raises(LockTimeoutError):
        lock.acquire()
    pauses = clock.pauses
    assert pauses[:5] == pytest.approx([0.05, 0.1, 0.2, 0.4, 0.5])
    assert len(pauses) > 10_000
    assert all(pause == 0.5 for pause in pauses[5:-1])
    assert pauses[-1] <= 0.5
    assert sum(pauses) == pytest.approx(6000.0)


@pytest.mark.parametrize("budget", [0, -1])
def test_a_zero_or_negative_budget_tries_the_flock_once(budget: float):
    clock = FakeTime()
    flocks = BusyFlocks()
    lock = ProcessLock(Path("/nonexistent/x.lock"), monotonic=clock.monotonic, sleep=clock.sleep, flocks=flocks)
    with pytest.raises(LockTimeoutError) as caught:
        lock.acquire(timeout=budget)
    assert (caught.value.timeout, flocks.tries, clock.pauses, flocks.closed) == (budget, 1, [], [STUB_FD])


def test_release_by_a_thread_that_does_not_hold_it_is_refused(tmp_path: Path):
    lock = ProcessLock(tmp_path / "board.lock")
    with pytest.raises(RuntimeError):
        lock.release()
    failures: list[BaseException] = []

    def stray_release() -> None:
        try:
            lock.release()
        except BaseException as error:
            failures.append(error)

    with lock:
        worker = threading.Thread(target=stray_release)
        worker.start()
        worker.join(HANG_GUARD)
        assert not worker.is_alive()
        assert len(failures) == 1 and isinstance(failures[0], RuntimeError)
        assert probe(lock.path) == "busy"
    assert probe(lock.path) == "free"


def _raise_in_a_nested_body(lock: ProcessLock) -> None:
    with lock:
        with lock:
            raise KeyError("boom")


def test_an_exception_in_the_body_releases_both_layers(tmp_path: Path):
    local = threading.RLock()
    lock = ProcessLock(tmp_path / "board.lock", local=local)
    with pytest.raises(KeyError):
        _raise_in_a_nested_body(lock)
    assert probe(lock.path) == "free"
    assert free_to_another_thread(local)
    lock.acquire(timeout=0)
    lock.release()


def test_a_flock_failure_releases_the_in_process_layer(tmp_path: Path):
    local = threading.RLock()
    lock = ProcessLock(tmp_path / "missing" / "x.lock", local=local)
    with pytest.raises(FileNotFoundError):
        lock.acquire(timeout=0)
    assert free_to_another_thread(local)
    assert not (tmp_path / "missing").exists()


def test_a_child_of_the_holder_does_not_keep_the_lock(tmp_path: Path):
    lock = ProcessLock(tmp_path / "git.lock")
    child = None
    try:
        with lock:
            child = idle_child()
        assert child.poll() is None
        assert probe(lock.path) == "free"
    finally:
        if child is not None:
            reap(child)
```

- [ ] **Step 3: Run the tests to verify they fail**

Run: `timeout 300 uv run pytest tests/modules/harness/adapters/test_process_lock.py -q`
Expected: FAIL (collection error) with `ModuleNotFoundError: No module named 'unlit.modules.harness.adapters.process_lock'`.

- [ ] **Step 4: Write the `infra/` client**

Create `unlit/infra/file_lock.py`:

```python
import fcntl
import os
from pathlib import Path


class FlockFiles:
    """Exclusive `flock` locks on files, held through descriptors a child process does not inherit."""

    def open(self, path: Path) -> int:
        """A descriptor of the file at `path`, opened read-write, created at mode 0644 (before the umask) when missing,
        not inherited by a child process. The folder is not created: a missing one raises `FileNotFoundError`; any
        other failure raises its `OSError`."""
        fd = os.open(path, os.O_RDWR | os.O_CREAT, 0o644)
        os.set_inheritable(fd, False)
        return fd

    def try_lock(self, fd: int) -> bool:
        """Take an exclusive `flock` on `fd` without waiting: `True` when taken, `False` when another descriptor holds
        it; any other `OSError` is raised."""
        try:
            fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            return False
        return True

    def unlock(self, fd: int) -> None:
        """Release the `flock` on `fd` and close it; the descriptor is closed even when the unlock raises."""
        try:
            fcntl.flock(fd, fcntl.LOCK_UN)
        finally:
            os.close(fd)

    def close(self, fd: int) -> None:
        """Close `fd`, which drops any `flock` it holds."""
        os.close(fd)
```

- [ ] **Step 5: Write the adapter's `ProcessLock`**

Create `unlit/modules/harness/adapters/process_lock.py`:

```python
import threading
import time
from collections.abc import Callable
from pathlib import Path
from typing import Protocol

from unlit.infra.file_lock import FlockFiles
from unlit.infra.sleeper import sleep as system_sleep
from unlit.modules.harness.domain.errors import LockOrderError, LockTimeoutError

LOCK_TIMEOUT_SECONDS = 600.0
"""The default wait of a `ProcessLock`, in seconds."""

LOCKS_FOLDER = "locks"
"""The lock files live in this folder of the data folder."""

_BACKOFF_FIRST = 0.05
_BACKOFF_CAP = 0.5
_BACKOFF_MAX_EXPONENT = 4

_HELD = threading.local()


class _Local(Protocol):
    def acquire(self, blocking: bool = True, timeout: float = -1) -> bool: ...

    def release(self) -> None: ...


def _held() -> set["ProcessLock"]:
    held = getattr(_HELD, "locks", None)
    if held is None:
        held = set()
        _HELD.locks = held
    return held


def _backoff(attempt: int) -> float:
    return min(_BACKOFF_FIRST * 2 ** min(attempt, _BACKOFF_MAX_EXPONENT), _BACKOFF_CAP)


class ProcessLock:
    """A reentrant lock shared by the threads of this process (`local`) and by other processes (an exclusive `flock` on
    `path`).

    A thread holds at most one `ProcessLock`: asking for a different one while holding one raises `LockOrderError` and
    takes nothing. Only the outermost `acquire` of a thread opens the file and takes the `flock`; the file is created
    on that first acquire, never deleted, and its folder is never created. The descriptor is not inherited by a child
    process, and a holder that dies frees the lock with its descriptor.
    """

    def __init__(
        self,
        path: Path,
        *,
        local: _Local | None = None,
        timeout: float = LOCK_TIMEOUT_SECONDS,
        monotonic: Callable[[], float] = time.monotonic,
        sleep: Callable[[float], None] = system_sleep,
        flocks: FlockFiles = FlockFiles(),
    ) -> None:
        self.path = Path(path)
        self._local: _Local = local if local is not None else threading.RLock()
        self._timeout = timeout
        self._monotonic = monotonic
        self._sleep = sleep
        self._flocks = flocks
        self._depth = 0
        self._fd: int | None = None

    def __repr__(self) -> str:
        return f"ProcessLock({str(self.path)!r})"

    def acquire(self, timeout: float | None = None) -> None:
        """Take the lock, waiting at most `timeout` seconds (the instance's timeout when `None`) across both layers.

        A thread already holding a different `ProcessLock` gets `LockOrderError`. A wait that runs out raises
        `LockTimeoutError` with the caller's wait; a zero or negative wait tries once. On any failure neither layer stays
        taken and an open descriptor is closed; an error other than the timeout propagates as it was raised.
        """
        held = _held()
        if held and self not in held:
            raise LockOrderError(f"{self.path}: this thread already holds {sorted(str(lock.path) for lock in held)}")
        wait = self._timeout if timeout is None else timeout
        start = self._monotonic()
        got = self._local.acquire(timeout=wait) if wait > 0 else self._local.acquire(blocking=False)
        if not got:
            raise LockTimeoutError(self.path, wait)
        if self._depth == 0:
            left = max(wait - (self._monotonic() - start), 0.0)
            try:
                self._fd = self._flock(left)
            except LockTimeoutError:
                self._local.release()
                raise LockTimeoutError(self.path, wait) from None
            except BaseException:
                self._local.release()
                raise
            held.add(self)
        self._depth += 1

    def release(self) -> None:
        """Undo one `acquire` of the calling thread; the outermost release frees the `flock` and closes the file.

        A thread that does not hold the lock gets `RuntimeError`, and the holder keeps it.
        """
        held = _held()
        if self not in held:
            raise RuntimeError(f"{self.path}: released by a thread that does not hold it")
        try:
            self._depth -= 1
            if self._depth == 0:
                fd, self._fd = self._fd, None
                try:
                    self._flocks.unlock(fd)
                finally:
                    held.discard(self)
        finally:
            self._local.release()

    def __enter__(self) -> "ProcessLock":
        self.acquire()
        return self

    def __exit__(self, *exc: object) -> None:
        self.release()

    def _flock(self, budget: float) -> int:
        fd = self._flocks.open(self.path)
        try:
            start = self._monotonic()
            attempt = 0
            while not self._flocks.try_lock(fd):
                remaining = budget - (self._monotonic() - start)
                if remaining <= 0:
                    raise LockTimeoutError(self.path, budget)
                self._sleep(min(_backoff(attempt), remaining))
                attempt += 1
            return fd
        except BaseException:
            self._flocks.close(fd)
            raise
```

- [ ] **Step 6: Run the tests to verify they pass**

Run: `timeout 300 uv run pytest tests/modules/harness/adapters/test_process_lock.py -q`
Expected: PASS (10 passed: 9 functions, one parametrised twice).

- [ ] **Step 7: Run the gates**

Run: `timeout 900 uv run pytest -q && uv run ruff check && uv run xarch check --strict`
Expected: all green. `tests/architecture/test_no_wall_clock.py` passes (no test imports `time`). If `xarch check
--strict` reports `_held` or `_backoff` (private top-level functions in `adapters/`; the board adapters already have
private top-level functions such as `db_comment_repo.py`'s `_comment`, so this is not expected), stop and report the
finding; do not move or rename code to dodge it.

- [ ] **Step 8: Commit**

```bash
git add unlit/infra/file_lock.py unlit/modules/harness/adapters/process_lock.py \
  tests/modules/harness/adapters/lock_children.py tests/modules/harness/adapters/test_process_lock.py
git commit -m "harness: ProcessLock, an in-process lock over a flock through infra's FlockFiles"
```

---

### Task 3: The registry `ProcessLocks` and the cross-process tests

**Files:**
- Modify: `unlit/modules/harness/adapters/process_lock.py` (imports at the top; append the registry and `ProcessLocks`)
- Modify: `tests/modules/harness/adapters/lock_children.py` (import `pytest`; add `hold`, `let_go`, `lock_path_from`)
- Modify: `tests/modules/harness/adapters/test_process_lock.py` (imports; append the tests)

**Interfaces:**
- Consumes: `ProcessLock`, `LOCK_TIMEOUT_SECONDS`, `LOCKS_FOLDER`, `_Local` (Task 2); `FlockFiles` (Task 2);
  `LocalFiles().real_path(path: Path) -> Path` from `unlit.infra.files` (exists, `unlit/infra/files.py:78`);
  `project_digest(resolved_root: Path) -> str` from `unlit.kernel.logic.project_digest` (exists).
- Produces: `ProcessLocks(data_dir: Path, *, timeout: float = LOCK_TIMEOUT_SECONDS,
  monotonic: Callable[[], float] = time.monotonic, sleep: Callable[[float], None] = <infra sleep>,
  flocks: FlockFiles = FlockFiles(), real_path: Callable[[Path], Path] = LocalFiles().real_path)` with
  `lock(root: Path, name: str, *, local: _Local | None = None) -> ProcessLock`. Test support:
  `hold(data: Path, root: Path, name: str) -> subprocess.Popen[str]`, `let_go(child) -> None`,
  `lock_path_from(cwd: Path, data: Path, root: str, name: str) -> Path`.

- [ ] **Step 1: Add the cross-process helpers to `lock_children.py`**

In `tests/modules/harness/adapters/lock_children.py`, after `from pathlib import Path` add a blank line and
`import pytest`, so the import block reads:

```python
import contextlib
import subprocess
import sys
import textwrap
import threading
from collections.abc import Callable
from pathlib import Path

import pytest
```

After the `_IDLE = ...` line add:

```python

_HOLDER = textwrap.dedent(
    """
    import sys
    from pathlib import Path
    from unlit.modules.harness.adapters.process_lock import ProcessLocks
    lock = ProcessLocks(Path(sys.argv[1])).lock(Path(sys.argv[2]), sys.argv[3])
    lock.acquire()
    print("held", flush=True)
    sys.stdin.readline()
    lock.release()
    print("released", flush=True)
    """
)

_LOCK_PATH = textwrap.dedent(
    """
    import sys
    from pathlib import Path
    from unlit.modules.harness.adapters.process_lock import ProcessLocks
    print(ProcessLocks(Path(sys.argv[1])).lock(Path(sys.argv[2]), sys.argv[3]).path, flush=True)
    """
)
```

And append at the end of the file:

```python


def hold(data: Path, root: Path, name: str) -> subprocess.Popen[str]:
    """A child that holds `ProcessLocks(data).lock(root, name)` until `let_go`; returns once it said `held`."""
    child = subprocess.Popen(
        [sys.executable, "-c", _HOLDER, str(data), str(root), name],
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        text=True,
    )
    line = child.stdout.readline().strip()
    if line != "held":
        reap(child)
        pytest.fail(f"the holder did not say 'held' (it said {line!r})")
    return child


def let_go(child: subprocess.Popen[str]) -> None:
    """Tell a `hold` child to release, and return once it has and exited cleanly."""
    child.stdin.write("\n")
    child.stdin.flush()
    assert child.stdout.readline().strip() == "released"
    child.stdin.close()
    assert child.wait() == 0
    child.stdout.close()


def lock_path_from(cwd: Path, data: Path, root: str, name: str) -> Path:
    """The path `ProcessLocks(data).lock(Path(root), name)` names in a child started in `cwd`."""
    result = subprocess.run(
        [sys.executable, "-c", _LOCK_PATH, str(data), root, name], cwd=cwd, capture_output=True, text=True, check=True
    )
    return Path(result.stdout.strip())
```

- [ ] **Step 2: Write the failing tests**

In `tests/modules/harness/adapters/test_process_lock.py`, replace the import block (from `import threading` to the
`from unlit.modules.harness.domain.errors import LockTimeoutError` line) with:

```python
import hashlib
import threading
from pathlib import Path

import pytest

from tests.modules.harness.adapters.lock_children import (
    HANG_GUARD,
    FakeTime,
    free_to_another_thread,
    hold,
    idle_child,
    let_go,
    lock_path_from,
    probe,
    reap,
)
from unlit.infra.files import LocalFiles
from unlit.modules.harness.adapters.process_lock import LOCK_TIMEOUT_SECONDS, ProcessLock, ProcessLocks
from unlit.modules.harness.domain.errors import LockOrderError, LockTimeoutError

VECTOR = "5b6e8e2d129e523b4fabf8a73dcdc18cb7f253565385fd9e6e5c0888ba865785.git.lock"
```

Then append at the end of the file:

```python


def _dirs(tmp_path: Path) -> tuple[Path, Path]:
    repo = tmp_path / "repo"
    repo.mkdir()
    return tmp_path / "data", repo


def test_a_lock_held_by_another_process_times_out_then_is_acquired(tmp_path: Path):
    data, repo = _dirs(tmp_path)
    child = hold(data, repo, "git")
    try:
        lock = ProcessLocks(data).lock(repo, "git")
        with pytest.raises(LockTimeoutError) as caught:
            lock.acquire(timeout=0)
        assert caught.value.path == lock.path
        let_go(child)
        lock.acquire(timeout=0)
        lock.release()
    finally:
        reap(child)


def test_a_killed_holder_releases_the_lock(tmp_path: Path):
    data, repo = _dirs(tmp_path)
    child = hold(data, repo, "board")
    try:
        child.kill()
        child.wait()
        lock = ProcessLocks(data).lock(repo, "board")
        lock.acquire(timeout=0)
        lock.release()
    finally:
        reap(child)


def test_two_threads_serialise_on_the_in_process_layer(tmp_path: Path):
    data, repo = _dirs(tmp_path)
    lock = ProcessLocks(data).lock(repo, "board")
    events: list[str] = []
    failures: list[BaseException] = []
    refused = threading.Event()

    def second() -> None:
        try:
            try:
                lock.acquire(timeout=0)
            except LockTimeoutError:
                events.append("second refused")
            else:
                lock.release()
                events.append("second got it while the first held it")
            refused.set()
            lock.acquire()
            events.append("second acquired")
            assert probe(lock.path) == "busy"
            lock.release()
        except BaseException as error:
            failures.append(error)
            refused.set()

    lock.acquire()
    worker = threading.Thread(target=second)
    worker.start()
    assert refused.wait(HANG_GUARD)
    events.append("first releasing")
    lock.release()
    worker.join(HANG_GUARD)
    assert not worker.is_alive()
    assert failures == []
    assert events == ["second refused", "first releasing", "second acquired"]
    assert probe(lock.path) == "free"


def test_holding_one_project_lock_and_asking_for_another_is_refused(tmp_path: Path):
    data, repo = _dirs(tmp_path)
    board_local = threading.RLock()
    git = ProcessLocks(data).lock(repo, "git")
    board = ProcessLocks(data).lock(repo, "board", local=board_local)
    with git:
        with pytest.raises(LockOrderError) as caught:
            board.acquire()
        assert str(git.path) in str(caught.value)
        assert probe(board.path) == "free"
        assert free_to_another_thread(board_local)
    board.acquire(timeout=0)
    board.release()


def test_the_lock_file_is_under_the_data_folder_not_the_repository(tmp_path: Path):
    data, repo = _dirs(tmp_path)
    with ProcessLocks(data).lock(repo, "board") as lock:
        pass
    assert lock.path.exists()
    assert lock.path.is_relative_to(data / "locks")
    assert not lock.path.is_relative_to(repo)
    assert list(repo.iterdir()) == []


def test_a_timeout_releases_the_in_process_layer(tmp_path: Path):
    data, repo = _dirs(tmp_path)
    local = threading.RLock()
    child = hold(data, repo, "git")
    try:
        lock = ProcessLocks(data).lock(repo, "git", local=local)
        with pytest.raises(LockTimeoutError):
            lock.acquire(timeout=0)
        assert free_to_another_thread(local)
        let_go(child)
        lock.acquire(timeout=0)
        lock.release()
    finally:
        reap(child)


def test_a_positive_timeout_polls_until_it_runs_out(tmp_path: Path):
    data, repo = _dirs(tmp_path)
    clock = FakeTime()
    local = threading.RLock()
    child = hold(data, repo, "git")
    try:
        lock = ProcessLocks(data, monotonic=clock.monotonic, sleep=clock.sleep).lock(repo, "git", local=local)
        with pytest.raises(LockTimeoutError) as caught:
            lock.acquire(timeout=0.2)
        assert (caught.value.path, caught.value.timeout) == (lock.path, 0.2)
        assert clock.pauses == pytest.approx([0.05, 0.1, 0.05])
        assert free_to_another_thread(local)
    finally:
        reap(child)


def test_a_positive_timeout_retries_and_gets_the_lock_once_it_is_freed(tmp_path: Path):
    data, repo = _dirs(tmp_path)
    child = hold(data, repo, "git")
    try:
        clock = FakeTime(on_sleep=lambda: let_go(child))
        lock = ProcessLocks(data, monotonic=clock.monotonic, sleep=clock.sleep).lock(repo, "git")
        lock.acquire(timeout=30)
        lock.release()
        assert clock.pauses == [0.05]
    finally:
        reap(child)


def test_the_instance_timeout_applies_when_acquire_gets_none(tmp_path: Path):
    data, repo = _dirs(tmp_path)
    child = hold(data, repo, "git")
    try:
        lock = ProcessLock(ProcessLocks(data).lock(repo, "git").path, timeout=0)
        with pytest.raises(LockTimeoutError) as caught:
            lock.acquire()
        assert caught.value.timeout == 0
    finally:
        reap(child)


def test_an_interrupted_wait_closes_the_file_and_frees_both_layers(tmp_path: Path):
    data, repo = _dirs(tmp_path)
    local = threading.RLock()

    def interrupt() -> None:
        raise KeyboardInterrupt

    clock = FakeTime(on_sleep=interrupt)
    child = hold(data, repo, "git")
    try:
        lock = ProcessLocks(data, monotonic=clock.monotonic, sleep=clock.sleep).lock(repo, "git", local=local)
        with pytest.raises(KeyboardInterrupt):
            lock.acquire(timeout=5)
        assert free_to_another_thread(local)
        let_go(child)
        assert probe(lock.path) == "free"
    finally:
        reap(child)


def test_one_object_per_real_path(tmp_path: Path):
    data, repo = _dirs(tmp_path)
    (repo / "sub").mkdir()
    link = tmp_path / "link"
    link.symlink_to(repo)
    locks = ProcessLocks(data)
    lock = locks.lock(repo, "board")
    assert locks.lock(repo, "board") is lock
    assert locks.lock(link, "board") is lock
    assert locks.lock(repo / "sub" / "..", "board") is lock
    assert locks.lock(repo, "git") is not lock
    digest = hashlib.sha256(str(LocalFiles().real_path(repo)).encode()).hexdigest()
    assert lock.path == data / "locks" / f"{digest}.board.lock"
    with locks.lock(repo, "board"):
        with locks.lock(link, "board"):
            assert probe(lock.path) == "busy"
    assert probe(lock.path) == "free"


def test_two_registries_share_one_object_per_file(tmp_path: Path):
    data, repo = _dirs(tmp_path)
    assert ProcessLocks(data).lock(repo, "git") is ProcessLocks(data).lock(repo, "git")


def test_a_relative_spelling_names_the_same_file(tmp_path: Path):
    data, repo = _dirs(tmp_path)
    assert lock_path_from(tmp_path, data, "repo", "git") == ProcessLocks(data).lock(repo, "git").path


def test_the_file_name_matches_a_fixed_vector(tmp_path: Path):
    assert ProcessLocks(tmp_path / "data").lock(Path("/nonexistent/repo"), "git").path.name == VECTOR


def test_lock_makes_the_folder_but_not_the_file(tmp_path: Path):
    data, repo = _dirs(tmp_path)
    assert not (data / "locks").exists()
    lock = ProcessLocks(data).lock(repo, "git")
    assert (data / "locks").is_dir()
    assert not lock.path.exists()


def test_the_file_differs_per_name_and_per_root(tmp_path: Path):
    data = tmp_path / "data"
    one, two = tmp_path / "repo1", tmp_path / "repo2"
    one.mkdir()
    two.mkdir()
    locks = ProcessLocks(data)
    assert locks.lock(one, "board").path != locks.lock(one, "git").path
    assert locks.lock(one, "git").path != locks.lock(two, "git").path
    assert locks.lock(one, "git").path == ProcessLocks(data).lock(one, "git").path


def test_lock_refuses_a_different_local_for_a_registered_file(tmp_path: Path):
    data, repo = _dirs(tmp_path)
    local = threading.RLock()
    locks = ProcessLocks(data)
    lock = locks.lock(repo, "board", local=local)
    assert locks.lock(repo, "board", local=local) is lock
    assert locks.lock(repo, "board") is lock
    with pytest.raises(ValueError, match="board.lock"):
        locks.lock(repo, "board", local=threading.RLock())


def test_lock_refuses_an_explicit_local_after_a_default_one(tmp_path: Path):
    data, repo = _dirs(tmp_path)
    locks = ProcessLocks(data)
    locks.lock(repo, "git")
    with pytest.raises(ValueError, match="git.lock"):
        locks.lock(repo, "git", local=threading.RLock())


def test_a_file_where_the_locks_folder_must_be_raises(tmp_path: Path):
    data, repo = _dirs(tmp_path)
    data.mkdir()
    (data / "locks").write_text("in the way")
    with pytest.raises(FileExistsError):
        ProcessLocks(data).lock(repo, "git")
```

- [ ] **Step 3: Run the tests to verify they fail**

Run: `timeout 300 uv run pytest tests/modules/harness/adapters/test_process_lock.py -q`
Expected: FAIL (collection error) with `ImportError: cannot import name 'ProcessLocks'`.

- [ ] **Step 4: Write the registry**

In `unlit/modules/harness/adapters/process_lock.py`, replace the import block with:

```python
import threading
import time
from collections.abc import Callable
from pathlib import Path
from typing import Protocol

from unlit.infra.file_lock import FlockFiles
from unlit.infra.files import LocalFiles
from unlit.infra.sleeper import sleep as system_sleep
from unlit.kernel.logic.project_digest import project_digest
from unlit.modules.harness.domain.errors import LockOrderError, LockTimeoutError
```

and append at the end of the file:

```python


_LOCKS: dict[Path, ProcessLock] = {}
_LOCKS_GUARD = threading.Lock()


class ProcessLocks:
    """The process's lock files under `<data_dir>/locks/`, one `ProcessLock` per file for the whole process, whichever
    `ProcessLocks` hands it out."""

    def __init__(
        self,
        data_dir: Path,
        *,
        timeout: float = LOCK_TIMEOUT_SECONDS,
        monotonic: Callable[[], float] = time.monotonic,
        sleep: Callable[[float], None] = system_sleep,
        flocks: FlockFiles = FlockFiles(),
        real_path: Callable[[Path], Path] = LocalFiles().real_path,
    ) -> None:
        self._folder = data_dir / LOCKS_FOLDER
        self._timeout = timeout
        self._monotonic = monotonic
        self._sleep = sleep
        self._flocks = flocks
        self._real_path = real_path

    def lock(self, root: Path, name: str, *, local: _Local | None = None) -> ProcessLock:
        """The process's one `ProcessLock` named `name` for the repository at `root`.

        Its file is `<data_dir>/locks/<project digest of the real root>.<name>.lock`, so every spelling of one
        repository (relative, through a symlink, with `..`) gets the same object; a root that does not exist is
        accepted and nothing is created inside it. The folder `locks` (and its missing parents) is created on every
        call, the file never; a failure to create the folder raises its `OSError`. The first call for a file builds
        its lock with this registry's timeout, clock, sleeper and `flock` client and the given `local`. `local=None`
        accepts whichever in-process lock the file was registered with; an explicit `local` that is not the registered
        one raises `ValueError` naming the file.
        """
        self._folder.mkdir(parents=True, exist_ok=True)
        path = self._folder / f"{project_digest(self._real_path(root))}.{name}.lock"
        with _LOCKS_GUARD:
            lock = _LOCKS.get(path)
            if lock is None:
                lock = ProcessLock(
                    path, local=local, timeout=self._timeout, monotonic=self._monotonic, sleep=self._sleep,
                    flocks=self._flocks,
                )
                _LOCKS[path] = lock
            elif local is not None and local is not lock._local:
                raise ValueError(f"{path}: already registered with a different in-process lock")
            return lock
```

- [ ] **Step 5: Run the tests to verify they pass**

Run: `timeout 300 uv run pytest tests/modules/harness/adapters/test_process_lock.py -q`
Expected: PASS (29 passed: 28 functions, `test_a_zero_or_negative_budget_tries_the_flock_once` twice).

- [ ] **Step 6: Run the gates**

Run: `timeout 900 uv run pytest -q && uv run ruff check && uv run xarch check --strict`
Expected: all green; `xarch` `OK: no violations` with no strict finding. If a strict finding appears that the layout
cannot clear without loosening a rule, stop and report it.

- [ ] **Step 7: Commit**

```bash
git add unlit/modules/harness/adapters/process_lock.py tests/modules/harness/adapters/lock_children.py \
  tests/modules/harness/adapters/test_process_lock.py
git commit -m "harness: ProcessLocks, one ProcessLock per lock file under the data folder's locks"
```

---

### Task 4: The test maps

**Files:**
- Create: `docs/project/engine-test-map/test_locks.md`
- Modify: `docs/project/engine-test-map/test_paths.md:7-9` (Finding 1), `:42` (name row), `:62-67` (six test rows)
- Modify: `docs/project/engine-test-map/README.md:226` (`test_paths.md` row), `:244` (milestone 2 total),
  `:270-274` (Finding 1 summary), `:776` (milestone-3 table, add a row after it), `:788` (source-files row 3),
  `:822-835` ("Milestone 3 brought over", add a bullet), `:843` (test-files row 3)

**Interfaces:**
- Consumes: the test names of Tasks 1-3 (exact):
  - `tests/modules/harness/domain/test_errors.py::test_lock_timeout_names_the_path_and_the_wait`,
    `::test_lock_order_is_a_runtime_error`
  - `tests/modules/harness/adapters/test_process_lock.py::` `test_a_lock_held_by_another_process_times_out_then_is_acquired`,
    `test_a_killed_holder_releases_the_lock`, `test_nesting_on_one_thread_takes_one_flock`,
    `test_two_threads_serialise_on_the_in_process_layer`, `test_holding_one_project_lock_and_asking_for_another_is_refused`,
    `test_the_lock_file_is_under_the_data_folder_not_the_repository`, `test_a_timeout_releases_the_in_process_layer`,
    `test_a_positive_timeout_polls_until_it_runs_out`, `test_a_positive_timeout_retries_and_gets_the_lock_once_it_is_freed`,
    `test_the_flock_gets_only_what_the_in_process_wait_left`, `test_the_instance_timeout_applies_when_acquire_gets_none`,
    `test_the_default_timeout_is_ten_minutes`, `test_the_backoff_doubles_then_caps_and_never_overflows`,
    `test_a_zero_or_negative_budget_tries_the_flock_once`, `test_release_by_a_thread_that_does_not_hold_it_is_refused`,
    `test_an_exception_in_the_body_releases_both_layers`, `test_a_flock_failure_releases_the_in_process_layer`,
    `test_an_interrupted_wait_closes_the_file_and_frees_both_layers`, `test_a_child_of_the_holder_does_not_keep_the_lock`,
    `test_one_object_per_real_path`, `test_two_registries_share_one_object_per_file`,
    `test_a_relative_spelling_names_the_same_file`, `test_the_file_name_matches_a_fixed_vector`,
    `test_lock_makes_the_folder_but_not_the_file`, `test_the_file_differs_per_name_and_per_root`,
    `test_lock_refuses_a_different_local_for_a_registered_file`, `test_lock_refuses_an_explicit_local_after_a_default_one`,
    `test_a_file_where_the_locks_folder_must_be_raises`.
- Produces: nothing code uses. The meta-tests `tests/architecture/test_map_rows_name_real_tests.py` and
  `tests/architecture/test_findings_name_their_closing.py` check it.

- [ ] **Step 1: Write `test_locks.md`**

Create `docs/project/engine-test-map/test_locks.md` with exactly:

````markdown
# Test map: `am` `tests/test_locks.py`

Source: `am` at `74cc2a0`, `tests/test_locks.py`. Card `1d7a9b7a`.

## Findings

1. Nothing calls the lock yet, so it has no port: `am`'s callers are `board.write_lock` (name `board`) and
   `steps/worktree.git_lock` (name `git`), and `LockTimeoutError` is caught in `comments.py` and `cli.py`. The port, its
   fake, the wiring of one `ProcessLocks(settings.data_dir)` in bootstrap and the mapping of `LockTimeoutError` to a
   result land with the first user. Milestones 4 and 5: milestone 4 brings the git lock, milestone 5 the board's write
   lock.
2. The lock files live in `<data dir>/locks/` (`~/.local/share/unlit/locks/`), not in `am`'s
   `~/.local/share/agent-manager/projects/`, so `am` and `unlit` driving one repository at once do not exclude each
   other. None, by design (design §5; [test_paths.md](test_paths.md) Finding 3).
3. A positive in-process wait (`local.acquire(timeout=…)`) is a real `threading.RLock` wait, not injectable; it is
   proved without a clock by `test_two_threads_serialise_on_the_in_process_layer` (a blocking acquire that succeeds
   once the other thread releases) and its share of the budget by `test_the_flock_gets_only_what_the_in_process_wait_left`
   with a stand-in. None, by design.

## Where each name went

| `am` name | `unlit` place |
|---|---|
| `LOCK_TIMEOUT_SECONDS` | `unlit/modules/harness/adapters/process_lock.py` |
| `_BACKOFF_FIRST`, `_BACKOFF_CAP`, `_BACKOFF_MAX_EXPONENT`, `_backoff`, `_HELD`, `_held`, `_LOCKS`, `_LOCKS_GUARD` | private in `unlit/modules/harness/adapters/process_lock.py` |
| `_flock` | `ProcessLock.acquire` over `unlit/infra/file_lock.py`'s `FlockFiles` (`open`, `try_lock`, `close`) |
| `LockTimeoutError`, `LockOrderError` | `unlit/modules/harness/domain/errors.py` |
| `ProcessLock` | `unlit/modules/harness/adapters/process_lock.py`: `ProcessLock`, its `release` over `FlockFiles.unlock` |
| `project_lock` | `ProcessLocks.lock` |
| `paths.project_lock_path` | `ProcessLocks.lock`'s file naming: `LOCKS_FOLDER`, `unlit/kernel/logic/project_digest.py`, `unlit/infra/files.py`'s `LocalFiles.real_path` |
| `tests/lockhelpers.py`'s `_holder`, `_release`, `_probe`, `_reap` | `hold`, `let_go`, `probe`, `reap` of `tests/modules/harness/adapters/lock_children.py` |
| `tests/test_locks.py`'s `_free_to_another_thread` | `free_to_another_thread` of `tests/modules/harness/adapters/lock_children.py` |

## Tests

| `am` test | verdict | `unlit` test | note |
|---|---|---|---|
| `test_a_lock_held_by_another_process_times_out_then_is_acquired:44` | moved | `tests/modules/harness/adapters/test_process_lock.py::test_a_lock_held_by_another_process_times_out_then_is_acquired` | |
| `test_a_killed_holder_releases_the_lock:58` | moved | `tests/modules/harness/adapters/test_process_lock.py::test_a_killed_holder_releases_the_lock` | |
| `test_nesting_on_one_thread_takes_one_flock:70` | moved | `tests/modules/harness/adapters/test_process_lock.py::test_nesting_on_one_thread_takes_one_flock` | |
| `test_two_threads_serialise_on_the_in_process_layer:79` | moved | `tests/modules/harness/adapters/test_process_lock.py::test_two_threads_serialise_on_the_in_process_layer` | hang guards asserted true, never compared |
| `test_holding_one_project_lock_and_asking_for_another_is_refused:117` | moved | `tests/modules/harness/adapters/test_process_lock.py::test_holding_one_project_lock_and_asking_for_another_is_refused` | |
| `test_the_lock_file_is_under_the_data_directory_not_the_repository:132` | moved | `tests/modules/harness/adapters/test_process_lock.py::test_the_lock_file_is_under_the_data_folder_not_the_repository` | |
| `test_a_timeout_releases_the_in_process_layer:144` | moved | `tests/modules/harness/adapters/test_process_lock.py::test_a_timeout_releases_the_in_process_layer` | |
| `test_a_positive_timeout_polls_until_it_runs_out:162` | reshaped | `tests/modules/harness/adapters/test_process_lock.py::test_a_positive_timeout_polls_until_it_runs_out` | the clock and the sleeper injected; the pauses counted |
| `test_a_positive_timeout_retries_and_gets_the_lock_once_it_is_freed:176` | reshaped | `tests/modules/harness/adapters/test_process_lock.py::test_a_positive_timeout_retries_and_gets_the_lock_once_it_is_freed` | the sleeper frees the holder instead of a patch of the private `_backoff` |
| `test_the_timeout_bounds_the_wait_across_both_layers:215` | reshaped | `tests/modules/harness/adapters/test_process_lock.py::test_the_flock_gets_only_what_the_in_process_wait_left` | soak in `am`; one pass proves it, with the clock injected and no wall-clock budget |
| `test_the_instance_timeout_applies_when_acquire_gets_none:247` | moved | `tests/modules/harness/adapters/test_process_lock.py::test_the_instance_timeout_applies_when_acquire_gets_none` | |
| `test_timeout_default_is_ten_minutes:257` | reshaped | `tests/modules/harness/adapters/test_process_lock.py::test_the_default_timeout_is_ten_minutes` | the default proved by behaviour, not by `inspect.signature` |
| `test_backoff_doubles_then_caps_and_never_overflows:265` | reshaped | `tests/modules/harness/adapters/test_process_lock.py::test_the_backoff_doubles_then_caps_and_never_overflows` | through the sleeper; `_backoff` is private |
| `test_the_errors_are_runtime_errors:273` | reshaped | `tests/modules/harness/domain/test_errors.py::test_lock_timeout_names_the_path_and_the_wait`, `tests/modules/harness/domain/test_errors.py::test_lock_order_is_a_runtime_error` | |
| `test_release_by_a_thread_that_does_not_hold_it_is_refused:284` | moved | `tests/modules/harness/adapters/test_process_lock.py::test_release_by_a_thread_that_does_not_hold_it_is_refused` | |
| `test_an_exception_in_the_body_releases_both_layers:307` | moved | `tests/modules/harness/adapters/test_process_lock.py::test_an_exception_in_the_body_releases_both_layers` | |
| `test_a_flock_failure_releases_the_in_process_layer:320` | moved | `tests/modules/harness/adapters/test_process_lock.py::test_a_flock_failure_releases_the_in_process_layer` | |
| `test_the_lock_descriptor_is_not_inheritable:328` | reshaped | `tests/modules/harness/adapters/test_process_lock.py::test_a_child_of_the_holder_does_not_keep_the_lock` | what non-inheritable means, seen from outside: a child does not keep the lock; `_fd` is private |
| `test_project_lock_is_one_object_per_resolved_path:337` | reshaped | `tests/modules/harness/adapters/test_process_lock.py::test_one_object_per_real_path`, `tests/modules/harness/adapters/test_process_lock.py::test_a_relative_spelling_names_the_same_file` | the relative spelling in a child with `cwd`, since a test may not `chdir` |
| `test_project_lock_refuses_a_different_local_for_a_registered_path:357` | moved | `tests/modules/harness/adapters/test_process_lock.py::test_lock_refuses_a_different_local_for_a_registered_file` | |
| `test_project_lock_refuses_an_explicit_local_after_a_default_one:366` | moved | `tests/modules/harness/adapters/test_process_lock.py::test_lock_refuses_an_explicit_local_after_a_default_one` | |
| — | added | `tests/modules/harness/adapters/test_process_lock.py::test_a_zero_or_negative_budget_tries_the_flock_once` | a negative wait tries once, as a zero one |
| — | added | `tests/modules/harness/adapters/test_process_lock.py::test_an_interrupted_wait_closes_the_file_and_frees_both_layers` | a `sleep` that raises leaves neither layer taken |
| — | added | `tests/modules/harness/adapters/test_process_lock.py::test_two_registries_share_one_object_per_file` | the registry is the process's, not the `ProcessLocks` object's |
| — | added | `tests/modules/harness/adapters/test_process_lock.py::test_a_file_where_the_locks_folder_must_be_raises` | |
````

- [ ] **Step 2: Edit `test_paths.md`**

Replace Finding 1 (lines 7-9, the entry starting `1. \`project_digest\` no longer resolves its argument`) with:

```markdown
1. `project_digest` no longer resolves its argument: its callers must pass a resolved path (for example from
   `LocalFiles.real_path`). `harness`'s `ProcessLocks.lock` resolves the root through `LocalFiles.real_path` first,
   pinned by `test_one_object_per_real_path` and `test_a_relative_spelling_names_the_same_file` of
   `tests/modules/harness/adapters/test_process_lock.py` (card `1d7a9b7a`); no test proves it yet for the board-run
   logs. Milestone 5.
```

Replace the name row (line 42):

```markdown
| `paths.project_lock_path` | left for milestone 3, `harness` (`locks`, design l. 145) |
```

with:

```markdown
| `paths.project_lock_path` | `harness`'s `ProcessLocks.lock` (`unlit/modules/harness/adapters/process_lock.py`), the folder `<data dir>/locks/` (card `1d7a9b7a`) |
```

Replace the six rows (lines 62-67, from `test_project_lock_path_sits_beside_the_project_db:129` to
`test_project_lock_path_never_lands_inside_the_repository:199`) with:

```markdown
| `test_project_lock_path_sits_beside_the_project_db:129` | reshaped | `tests/modules/harness/adapters/test_process_lock.py::test_one_object_per_real_path`, `tests/modules/harness/adapters/test_process_lock.py::test_the_lock_file_is_under_the_data_folder_not_the_repository` | the name `<digest>.board.lock`; the folder is `<data dir>/locks/`, there is no project database beside it ([test_locks.md](test_locks.md) Finding 2) |
| `test_project_lock_path_creates_the_projects_dir_but_not_the_file:141` | reshaped | `tests/modules/harness/adapters/test_process_lock.py::test_lock_makes_the_folder_but_not_the_file` | |
| `test_project_lock_path_differs_per_name_and_per_root:155` | moved | `tests/modules/harness/adapters/test_process_lock.py::test_the_file_differs_per_name_and_per_root` | |
| `test_project_lock_path_resolves_relative_and_symlinked_spelling:173` | reshaped | `tests/modules/harness/adapters/test_process_lock.py::test_one_object_per_real_path`, `tests/modules/harness/adapters/test_process_lock.py::test_a_relative_spelling_names_the_same_file` | |
| `test_project_lock_path_digest_matches_a_fixed_vector:189` | moved | `tests/modules/harness/adapters/test_process_lock.py::test_the_file_name_matches_a_fixed_vector` | the vector carried |
| `test_project_lock_path_never_lands_inside_the_repository:199` | reshaped | `tests/modules/harness/adapters/test_process_lock.py::test_the_lock_file_is_under_the_data_folder_not_the_repository` | no `chdir` |
```

- [ ] **Step 3: Edit `README.md`**

Line 226, replace:

```markdown
| [test_paths.md](test_paths.md) | `tests/test_paths.py` | `182836c9` | 57 | 35 | 22 | 4 |
```

with:

```markdown
| [test_paths.md](test_paths.md) | `tests/test_paths.py` | `182836c9`, `1d7a9b7a` | 57 | 41 | 16 | 4 |
```

Line 244, replace:

```markdown
| **Total** | | | 1403 | 866 | 537 | 168 |
```

with:

```markdown
| **Total** | | | 1403 | 872 | 531 | 168 |
```

Lines 270-274 (the `**test_paths.md**` entry 1), replace:

```markdown
1. `project_digest` no longer resolves its argument, and no production code calls it yet, so no test proves that a
   caller resolves first; its callers are `harness`'s lock paths and the board-run logs. Milestones 3 and 5.
   [test_paths.md, Finding 1](test_paths.md#findings)
```

with:

```markdown
1. `project_digest` no longer resolves its argument; `harness`'s `ProcessLocks.lock` resolves the root first (card
   `1d7a9b7a`), and no test proves it yet for the board-run logs. Milestone 5.
   [test_paths.md, Finding 1](test_paths.md#findings)
```

After line 776 (the `test_detach.md` row of `## Milestone 3: the files mapped`), add:

```markdown
| [test_locks.md](test_locks.md) | `tests/test_locks.py` | `1d7a9b7a` | 21 | 21 | 0 | 4 |
```

Line 788, replace:

```markdown
| 3, `harness` | `harness/{base,claude,claude_limits,launcher,registry}.py`, the rest of `harness/limits.py` (`read_tail`, `TAIL_BYTES`), `locks.py`, `paths.py`'s `project_lock_path` |
```

with:

```markdown
| 3, `harness` | `harness/{base,claude,claude_limits,launcher,registry}.py`, the rest of `harness/limits.py` (`read_tail`, `TAIL_BYTES`) |
```

In "Milestone 3 brought over:", after the `paths.py`'s `boards_dir` bullet (ends `([test_paths.md](test_paths.md)).`),
add:

```markdown
- `locks.py` in full, with its tests `tests/test_locks.py` ([test_locks.md](test_locks.md)): `ProcessLock` and
  `project_lock` as `harness`'s adapter `ProcessLock` / `ProcessLocks` over `infra/`'s `FlockFiles`, the errors in
  `domain/errors.py`; and `paths.py`'s `project_lock_path` as `ProcessLocks.lock`'s file naming
  ([test_paths.md](test_paths.md)).
```

Line 843, replace:

```markdown
| 3 | `tests/harness/test_{base,claude,claude_limits,launcher,registry}.py`, `tests/test_locks.py`, `tests/lockhelpers.py` (helper) |
```

with:

```markdown
| 3 | `tests/harness/test_{base,claude,claude_limits,launcher,registry}.py` |
```

The README has no milestone-3 findings list (only `## Milestone 2: findings`), so `test_locks.md`'s findings are not
copied into it.

- [ ] **Step 4: Run the map meta-tests**

Run: `uv run pytest tests/architecture/test_map_rows_name_real_tests.py tests/architecture/test_findings_name_their_closing.py -q`
Expected: PASS. If `test_findings_name_their_closing.py` reports a `test_locks.md` or `test_paths.md` entry, its last
sentence does not match a closing form (`Milestones? [345]...`, `None, by design...`, `Closed by card ...`): fix the
wording of that last sentence only.

- [ ] **Step 5: Run the gates**

Run: `timeout 900 uv run pytest -q && uv run ruff check && uv run xarch check --strict`
Expected: all green.

- [ ] **Step 6: Commit**

```bash
git add docs/project/engine-test-map/test_locks.md docs/project/engine-test-map/test_paths.md \
  docs/project/engine-test-map/README.md
git commit -m "docs: the test map of locks, and project_lock_path's rows in test_paths"
```

---

## Self-review against the spec

- §3.1 names: `LOCK_TIMEOUT_SECONDS`, `LOCKS_FOLDER` (Task 2), `LockTimeoutError`, `LockOrderError` (Task 1); the
  backoff observable through the sleeper (P8, P13).
- §3.2 file naming: Task 3 (`ProcessLocks.lock`), P20, P22–P25, P6, P28.
- §3.3 `ProcessLock`: Task 2 code; steps 1–4 of `acquire` and `release` proved by P3, P10, P12–P17, P19 (Task 2) and P1,
  P2, P4, P5, P7–P9, P11, P18 (Task 3).
- §3.4 `ProcessLocks`: Task 3; P20, P21, P26, P27, P28.
- §3.5 `FlockFiles`: Task 2, proved through the adapter's tests with the real client.
- §3.6 error paths: each row has its test (P1/P7, P8, P10, P5, P15, P16, P17, P18, P28, P26/P27).
- §5.1 support helpers: all eight names (`hold`, `let_go`, `reap`, `probe`, `lock_path_from`, `idle_child`,
  `free_to_another_thread`, `FakeTime`) plus `HANG_GUARD`.
- §5.2 P1–P28 and §5.3 E1–E2: every test written with the spec's name. Deviation from the spec's wording, not its
  intent: P3, P15, P16 and P19 build `ProcessLock(tmp_path / "<name>.lock")` directly so they land with Task 2,
  before the registry exists; P17 also checks the missing folder was not created.
- §6 maps: Task 4. §7 out of scope respected (no port, use case, controller, contract, wiring). §8: no deviation, so
  `engine-deviations.md` is untouched.

---

## The spec

### 03.3.3.3 harness: the process locks — design spec

Card `1d7a9b7a` (story S3 `2ba40d86`, milestone 3), blocked by `780ba591` (03.3.3.2, detach, landed on this branch at
`f18da8e`). Source: `am` at `74cc2a0`, `src/agent_manager/locks.py` (198 lines), `src/agent_manager/paths.py:99-106`
(`project_lock_path`), `tests/test_locks.py` (21 test functions) and its helper `tests/lockhelpers.py`, and the six
`project_lock_path` tests of `tests/test_paths.py` (l. 129-209) that card 03.2.1.1 (`182836c9`) left for this module.

#### 1. Purpose

Two processes (or two threads) of the engine must never write the board, or run git in one repository, at the same
time. `am` serialises them with a lock per repository and per name (`board`, `git`): a file under the data folder that
an exclusive `flock` holds across processes, layered over a `threading.RLock` that serialises the threads of one
process. The lock is reentrant per thread, a thread holds at most one such lock (so `board` and `git` are never held
together), a wait has one time budget across both layers, and a crashed holder frees the file because the kernel drops
its `flock` with its descriptor.

This card brings that code into `harness` as an adapter, `ProcessLock` (one lock file) and `ProcessLocks` (the
process's registry that hands out one `ProcessLock` per lock file), over a new `infra/` client for the `flock`
syscalls. The timeout, the clock and the sleeper are injected so no test waits in real time or asserts on it.

Nothing in this card calls the lock: its callers are `am`'s `board.write_lock` (milestone 5, the board adapters, design
l. 155-157) and `steps/worktree.git_lock` (milestone 4). So no port, no use case, no controller method, no contract
type and no bootstrap wiring is added (§7, Finding 1).

#### 2. Inherited constraints

| Constraint | Source |
|---|---|
| `harness` takes `locks`. | design §6, l. 145 (table row `harness`) |
| Pure code to `domain/` or `application/logic/`; code that touches the outside to `adapters/` behind a port; failures become results in the controller. | design §6, l. 138-140 |
| A split may move code, never change what it does; an obvious defect is fixed and gets a section in `docs/project/engine-deviations.md`. | design §6, l. 161-162; `CLAUDE.md` "Rules for every card" |
| The engine speaks as `unlit`: no `am` / `brd` in text a person, an agent or a repository sees. | design §5, l. 112-116 |
| Milestone 3 lands "locks" with reshaped tests and the test map. | design §7, l. 173 |
| Tests reshaped to this repository's tiers and shapes; no test reaches a private name; nothing exempt; a map row for every `am` test; a behaviour no `unlit` test proves is a finding. | design §7, l. 177-191 |
| Soak tests are opt-in, out of the gate; a soak test repeats work to look for a race or a leak, and "if one pass proves what it asserts" it is not a soak test. | design §7, l. 203; `docs/project/testing.md` l. 100 |
| No `#` comments; contract-only docstrings; never loosen the profile, a guard, a gate or an existing test; `tests/scenario/` is frozen. | `CLAUDE.md` "Rules for every card" |
| No test asserts on the wall clock or compares a duration with a literal budget; no deadline loop outside `wait_until` of `tests/modules/runstore/wait.py` (which a harness test may not import). | `CLAUDE.md` "The audit" 1; `tests/architecture/test_no_wall_clock.py` |
| A port lands with the card whose own code first uses it; `dead-code` refuses a port no other application file names. | card rules; profile `architecture/unlit/unlit.yaml` l. 387; `docs/project/testing.md` l. 398 |
| `adapters/` must import from `infra/` or a `contract/` (`parts.adapters.imports.must`), may import its module's `ports/` and `domain/`, `kernel/`, `kernel/logic/`, `infra/`, any `contract/`, never `application/logic/`; it holds classes only (a top-level function there is a `weak` finding that fails `--strict`); it never uses `Path.resolve`, `cwd`, `chdir`, `os.environ` (`never: ambient`). | profile l. 100-117 (checked with `uv run xarch where` and a scratch `xarch check --strict`) |
| `infra/` wraps an outside technology, knows no module's types, is "tested by nothing: adapters are tested against a stub of it". | profile l. 134-148 |
| A unit test of `adapters/` may not use `chdir`, `Path.resolve`, `os.environ`; test code imports from `tests/modules/harness/` only. | `uv run xarch where tests/modules/harness/adapters/test_process_lock.py` |
| Gates: `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict`, all green. | `CLAUDE.md` "Gates" |

#### 3. Observable behaviour

##### 3.1 Names a caller may rely on

| Name | Where | Value / contract |
|---|---|---|
| `LOCK_TIMEOUT_SECONDS` | `unlit/modules/harness/adapters/process_lock.py` | `600.0`: the default wait of a `ProcessLock`, in seconds |
| `LOCKS_FOLDER` | same file | `"locks"`: the lock files live in `<data dir>/locks/` |
| `LockTimeoutError(path: Path, timeout: float)` | `unlit/modules/harness/domain/errors.py` | a `RuntimeError`; attributes `path` (a `Path`) and `timeout` (the caller's wait); `str` is `f"timed out after {timeout}s waiting for the lock {path}"` |
| `LockOrderError` | same file | a `RuntimeError`: a thread holding one `ProcessLock` asked for a different one; its message names the requested lock's path and the sorted paths the thread holds |

The backoff is private to the adapter and is observable only through the pauses handed to the sleeper (§3.3):
before flock try `n + 1` (counting from 0) the pause is `min(0.05 * 2 ** min(n, 4), 0.5)`, clamped to the time left:
`0.05, 0.1, 0.2, 0.4, 0.5, 0.5, …`, never overflowing however many tries.

##### 3.2 The lock file

`ProcessLocks(data_dir).lock(root, name)` names the file `<data_dir>/locks/<project_digest(real root)>.<name>.lock`,
where the real root is `root` made absolute with its symlinks followed and its `..` collapsed (`LocalFiles.real_path`,
`unlit/infra/files.py:78`) and `project_digest` is `unlit/kernel/logic/project_digest.py` (sha256 of the path's text,
64 lowercase hex). So:

- every spelling of one repository (relative, through a symlink, with `sub/..`) names one file;
- the root `/nonexistent/repo` and the name `git` give the file name
  `5b6e8e2d129e523b4fabf8a73dcdc18cb7f253565385fd9e6e5c0888ba865785.git.lock` (the vector carried from `am`);
- a different name or a different root names a different file; the same pair names the same file;
- `lock(...)` creates `<data_dir>/locks/` (and missing parents) on every call, never the lock file; the file is
  created by the first `acquire` (`O_RDWR|O_CREAT`, mode `0o644` before the umask), and kept after release, never
  deleted;
- nothing is ever created inside the repository; a root that does not exist is accepted;
- `name` is joined as given (as in `am`; no check is added).

##### 3.3 `ProcessLock(path, *, local=None, timeout=LOCK_TIMEOUT_SECONDS, monotonic=time.monotonic, sleep=<infra sleeper>, flocks=FlockFiles())`

A reentrant lock shared by the threads of this process (the in-process layer, `local`, a fresh `threading.RLock` when
`None`) and by other processes (an exclusive `flock` on `path`).

- **`acquire(timeout: float | None = None) -> None`.** `wait` is `timeout`, or the instance's `timeout` when `None`.
  1. If the calling thread already holds a different `ProcessLock` (any instance in the process, whichever
     registry made it), raise `LockOrderError` and take neither layer.
  2. Take `local`: with `wait > 0`, `local.acquire(timeout=wait)`; with `wait <= 0`, `local.acquire(blocking=False)`
     (try once). Not got → `LockTimeoutError(path, wait)`.
  3. If this thread's depth on this lock is 0 (the outermost acquire): open `path` (`flocks.open`, non-inheritable, the
     folder never created) and try the `flock` with the time `wait` minus what step 2 used (`monotonic` read before
     step 2 and after it), at least 0. A busy try, when time is left, pauses `sleep(min(backoff(n), left))` and tries
     again; when no time is left, the descriptor is closed, `local` is released and `LockTimeoutError(path, wait)` is
     raised (the caller's `wait`, not the left-over). A zero budget tries once. Any other exception (an `OSError` from
     the open, a `BaseException` from `sleep`) closes the descriptor if one was opened, releases `local`, and
     propagates as the same object.
  4. Depth + 1. A nested acquire on the same thread takes no second `flock` and does not touch the file.
- **`release() -> None`.** A thread that does not hold the lock (never acquired, or another thread) →
  `RuntimeError`, and the holder's state is untouched. Otherwise depth − 1; at depth 0 the `flock` is released and the
  descriptor closed (closed even when the unlock raises) and the thread no longer holds the lock; `local` is released
  once in every case.
- **`with lock:`** acquires with the instance timeout and releases on exit, also when the body raises.
- **`path`** is the lock file's path as given; `repr` is `ProcessLock('<path>')`.
- The descriptor is close-on-exec: a child the holder starts with `subprocess` (even with `close_fds=False`) does not
  keep the `flock`, so the lock is free once the holder releases it.
- A holder killed by `SIGKILL` frees the lock: the kernel drops the `flock` with the descriptor. There is no pid file,
  heartbeat or staleness rule.

##### 3.4 `ProcessLocks(data_dir, *, timeout=LOCK_TIMEOUT_SECONDS, monotonic=time.monotonic, sleep=<infra sleeper>, flocks=FlockFiles(), real_path=LocalFiles().real_path)`

- **`lock(root: Path, name: str, *, local=None) -> ProcessLock`**: the process's one `ProcessLock` for the file of
  §3.2. The registry is shared by every `ProcessLocks` of the process (as `am`'s module-level `_LOCKS`, guarded by one
  `threading.Lock`), so one lock file never gets two objects, and a nested `lock(link).acquire()` inside
  `lock(repo).acquire()` re-enters instead of taking a second `flock` (which would block its own process). The first
  `lock(...)` for a file builds its `ProcessLock` with this registry's `timeout`, `monotonic`, `sleep`, `flocks` and the
  given `local`; later calls return that object whatever registry they go through.
- `local=None` accepts whichever in-process lock the file was registered with. An explicit `local` that is not the
  registered one (also after a first call with `None`, which registered a fresh `RLock`) → `ValueError` naming the
  path. The same explicit `local` again returns the same object.
- An `OSError` creating `<data_dir>/locks/` (a file in the way, no permission) propagates from `lock(...)`.

##### 3.5 `FlockFiles` (`unlit/infra/file_lock.py`)

The only code that names `fcntl` for locking. Methods: `open(path: Path) -> int` (`os.open(path, O_RDWR|O_CREAT,
0o644)`, `os.set_inheritable(fd, False)`; raises `OSError`, e.g. `FileNotFoundError` when the folder is missing),
`try_lock(fd: int) -> bool` (`flock(LOCK_EX|LOCK_NB)`: `True` when taken, `False` on `BlockingIOError`, any other
`OSError` raised), `unlock(fd: int) -> None` (`flock(LOCK_UN)`, then `os.close` in a `finally`), `close(fd: int) ->
None`. Untested by the profile's rule (infra); proved through the adapter's tests with the real client.

##### 3.6 Error paths

| Condition | Observable result |
|---|---|
| Another process holds the file, `acquire(timeout=0)` | `LockTimeoutError(path, 0)`; `local` free to another thread; the next try after the holder lets go succeeds |
| Another process holds it for the whole positive budget | the sleeper got the backoff pauses, clamped so they sum to the budget; `LockTimeoutError(path, <wait>)`; `local` free |
| The in-process wait used part of the budget | the `flock` gets only what is left; the error reports the caller's `wait` |
| The thread holds `git`, asks for `board` | `LockOrderError` naming `git`'s path; `board`'s file not flocked, its `local` free |
| `release` by a non-holder | `RuntimeError`; the holder still holds (the file is busy to a probe) |
| The body of `with` raises (nested twice) | the exception propagates; the file is free, `local` free |
| The lock file's folder is missing | `FileNotFoundError` from `acquire`; `local` free |
| `sleep` raises (e.g. `KeyboardInterrupt`) while polling | propagates as the same object; descriptor closed (the file is free to a probe), `local` free |
| A file where `<data_dir>/locks` must be | `FileExistsError`/`NotADirectoryError` from `ProcessLocks.lock` |
| A different explicit `local` for a registered file | `ValueError` |

#### 4. File structure (each new path checked with `uv run xarch where` before creating it)

| Path | Part | Responsibility |
|---|---|---|
| `unlit/infra/file_lock.py` | infra | `FlockFiles` (§3.5) |
| `unlit/modules/harness/domain/errors.py` | domain | add `LockTimeoutError`, `LockOrderError` (§3.1) |
| `unlit/modules/harness/adapters/process_lock.py` | adapters | `LOCK_TIMEOUT_SECONDS`, `LOCKS_FOLDER`, the private backoff, the module-level thread-local "held" set and registry, `ProcessLock` (§3.3), `ProcessLocks` (§3.4); a private `Protocol` `_Local` (`acquire(blocking: bool = True, timeout: float = -1) -> bool`, `release() -> None`) types `local` so a test may hand in a stand-in |
| `tests/modules/harness/adapters/lock_children.py` | test support (unit tier) | the cross-process helpers of §5.1 |
| `tests/modules/harness/adapters/test_process_lock.py` | unit test | §5.2 |
| `tests/modules/harness/domain/test_errors.py` | unit test | §5.3 (two tests added) |

The backoff and the file naming cannot go to `application/logic/`: `adapters/` may not import it, and nothing else
in the card uses them. They stay private in the adapter, proved through the sleeper and `lock(...).path`.

Not touched: `controller.py`, `contract/*`, `application/ports/*`, `application/services/*`, `bootstrap/app.py`,
`tests/fakes/*`. If `xarch check --strict` reports a finding this layout cannot clear without loosening a rule (an
untested file, `dead-code`, `pass-through`, a top-level function in `adapters/`), stop and report it; do not work
around it. (A scratch run of this layout, an adapter importing an `infra/` client and tested only by its unit test,
gave `OK: no violations` and no strict finding; a top-level `project_lock` function in `adapters/` gave a strict
`weak` finding, hence the `ProcessLocks` class.)

#### 5. Tests

No test sleeps, reads the clock, or asserts on a duration. Time is a test-local `FakeTime` (in `lock_children.py`):
`monotonic()` returns `now`; `sleep(seconds)` appends `seconds` to `pauses` and adds it to `now`; an optional
`on_sleep` callback runs on each pause. Order across processes comes from pipes (the child prints `held` /
`released`), across threads from `threading.Event`; a hang guard (`Event.wait(HANG_GUARD)`, `join(HANG_GUARD)`,
`HANG_GUARD = 30.0` as `test_live_control.py`'s `TIMEOUT`) only stops a broken test from hanging, and its result is
asserted true, never compared with a number. Nothing is skipped or marked; no test imports a `_` name. Every test that
starts a holder reaps it in a `finally`. No `chdir`: a relative spelling is proved in a child started with
`cwd=tmp_path`. Each test uses its own `tmp_path`, so the process-wide registry never shares an entry between tests
(`data = tmp_path / "data"`, `repo = tmp_path / "repo"`).

##### 5.1 Support: `tests/modules/harness/adapters/lock_children.py`

Children run `[sys.executable, "-c", <code>, ...]` and import `unlit.modules.harness.adapters.process_lock`; they get
paths as arguments, never from the environment.

| Name | Contract |
|---|---|
| `hold(data: Path, root: Path, name: str) -> subprocess.Popen[str]` | a child that holds `ProcessLocks(data).lock(root, name)`; returns after it printed `held` (`pytest.fail` with what it printed otherwise) |
| `let_go(child)` | writes a line, reads `released`, asserts exit code 0 |
| `reap(child)` | kills a live child, waits, closes its pipes |
| `probe(path: Path) -> str` | a child that tries `flock(LOCK_EX|LOCK_NB)` on `path` and prints `busy` or `free` |
| `lock_path_from(cwd: Path, data: Path, root: str, name: str) -> Path` | a child started with `cwd=cwd` prints `ProcessLocks(data).lock(Path(root), name).path` |
| `idle_child() -> subprocess.Popen[str]` | a child started with `close_fds=False` that waits for a line on stdin |
| `free_to_another_thread(local) -> bool` | whether another thread can take `local` now (non-blocking), joined with the hang guard |
| `FakeTime` | above |

##### 5.2 Unit, adapter: `tests/modules/harness/adapters/test_process_lock.py`

Real `FlockFiles` unless the row says "stub flocks": a test-local `BusyFlocks` whose `try_lock` answers `False`
(always, or a scripted number of times) and records `open`/`close` calls, with `open` returning a fixed fd.

| # | Test | Proves |
|---|---|---|
| P1 | `test_a_lock_held_by_another_process_times_out_then_is_acquired` | holder on `(repo, "git")`; `acquire(timeout=0)` → `LockTimeoutError` with `path == lock.path`; after `let_go`, `acquire(timeout=0)` succeeds |
| P2 | `test_a_killed_holder_releases_the_lock` | holder killed and waited; `acquire(timeout=0)` succeeds |
| P3 | `test_nesting_on_one_thread_takes_one_flock` | `with lock: with lock:` probe `busy`, after the inner exit `busy`, after the outer `free` |
| P4 | `test_two_threads_serialise_on_the_in_process_layer` | as `am`: the second thread is refused at `timeout=0`, then its blocking `acquire()` gets the lock only after the first releases; events `["second refused", "first releasing", "second acquired"]`; the second sees probe `busy`; no failure in the thread; probe `free` at the end |
| P5 | `test_holding_one_project_lock_and_asking_for_another_is_refused` | holding `git`, `board.acquire()` → `LockOrderError` whose text holds `git`'s path; `board`'s file probe `free`, its `local` free to another thread; after `git` is released `board.acquire(timeout=0)` succeeds |
| P6 | `test_the_lock_file_is_under_the_data_folder_not_the_repository` | after `with lock:` the file exists, is under `data / "locks"`, not under `repo`; `repo` is empty |
| P7 | `test_a_timeout_releases_the_in_process_layer` | holder; `acquire(timeout=0)` raises; `local` free; after `let_go` the lock is taken |
| P8 | `test_a_positive_timeout_polls_until_it_runs_out` | holder; `ProcessLock(path, local=local, monotonic=t.monotonic, sleep=t.sleep)`; `acquire(timeout=0.2)` → `LockTimeoutError` with `path` and `timeout == 0.2`; `t.pauses == approx([0.05, 0.1, 0.05])`; `local` free |
| P9 | `test_a_positive_timeout_retries_and_gets_the_lock_once_it_is_freed` | holder; `FakeTime(on_sleep=<let_go the holder>)`; `acquire(timeout=30)` returns; `t.pauses == [0.05]` (the lock was got by a retry) |
| P10 | `test_the_flock_gets_only_what_the_in_process_wait_left` | stub flocks (always busy); `local` a test stand-in whose `acquire` records its arguments, advances `t.now` by `0.7` and returns `True`; `acquire(timeout=1.0)` → `LockTimeoutError` with `timeout == 1.0`; the stand-in got `timeout=1.0`; `sum(t.pauses) == approx(0.3)`; the stand-in was released once; the stub's fd was closed |
| P11 | `test_the_instance_timeout_applies_when_acquire_gets_none` | holder; `ProcessLock(lock_path, timeout=0).acquire()` → `LockTimeoutError` with `timeout == 0` |
| P12 | `test_the_default_timeout_is_ten_minutes` | `LOCK_TIMEOUT_SECONDS == 600.0`; stub flocks (always busy) and `FakeTime`; `ProcessLock(Path("/nonexistent/x.lock"), …)` keeps `path`; `acquire()` → `timeout == 600.0` and `sum(t.pauses) == approx(600.0)` |
| P13 | `test_the_backoff_doubles_then_caps_and_never_overflows` | stub flocks (always busy), `timeout=6000.0`; first five pauses `approx([0.05, 0.1, 0.2, 0.4, 0.5])`; more than 10 000 pauses; every pause after the fifth but the last `== 0.5`; the last `<= 0.5` and the sum `approx(6000.0)` |
| P14 | `test_a_zero_or_negative_budget_tries_the_flock_once` (params `0`, `-1`) | stub flocks (always busy); `LockTimeoutError`; one `try_lock`, no pause |
| P15 | `test_release_by_a_thread_that_does_not_hold_it_is_refused` | `release()` before any acquire → `RuntimeError`; while held, another thread's `release()` → `RuntimeError` and probe still `busy`; after exit `free` |
| P16 | `test_an_exception_in_the_body_releases_both_layers` | nested `with` raising `KeyError`; probe `free`; `local` free; `acquire(timeout=0)` succeeds |
| P17 | `test_a_flock_failure_releases_the_in_process_layer` | `ProcessLock(tmp_path / "missing" / "x.lock", local=local).acquire(timeout=0)` → `FileNotFoundError`; `local` free |
| P18 | `test_an_interrupted_wait_closes_the_file_and_frees_both_layers` | holder; `FakeTime(on_sleep=<raise KeyboardInterrupt>)`; `acquire(timeout=5)` raises it; `local` free; after `let_go`, probe `free` (our descriptor was closed) |
| P19 | `test_a_child_of_the_holder_does_not_keep_the_lock` | `with lock:` start `idle_child()`; leave the `with`; probe `free` while the child still runs; reap it |
| P20 | `test_one_object_per_real_path` | `lock(repo, "board") is` the same for `repo`, `link` (symlink to `repo`), `repo / "sub" / ".."` (with `repo / "sub"` made); `lock(repo, "git")` is another; `lock(repo, "board").path == data / "locks" / f"{sha256(str(LocalFiles().real_path(repo)).encode()).hexdigest()}.board.lock"` (`real_path`, since a unit test may not call `.resolve()`); `with lock(repo): with lock(link):` probe `busy`, after both `free` |
| P21 | `test_two_registries_share_one_object_per_file` | `ProcessLocks(data).lock(repo, "git") is ProcessLocks(data).lock(repo, "git")` |
| P22 | `test_a_relative_spelling_names_the_same_file` | `lock_path_from(tmp_path, data, "repo", "git") == ProcessLocks(data).lock(repo, "git").path` |
| P23 | `test_the_file_name_matches_a_fixed_vector` | `ProcessLocks(data).lock(Path("/nonexistent/repo"), "git").path.name == "5b6e8e2d129e523b4fabf8a73dcdc18cb7f253565385fd9e6e5c0888ba865785.git.lock"` |
| P24 | `test_lock_makes_the_folder_but_not_the_file` | before: `data / "locks"` missing; after `lock(repo, "git")`: the folder is a folder, `lock.path` does not exist |
| P25 | `test_the_file_differs_per_name_and_per_root` | `board` ≠ `git` for one root; `git` differs for `repo1` and `repo2`; the same pair gives the same path |
| P26 | `test_lock_refuses_a_different_local_for_a_registered_file` | as `am` l. 357: same `local` → same object; `None` → same object; another `RLock` → `ValueError` |
| P27 | `test_lock_refuses_an_explicit_local_after_a_default_one` | as `am` l. 366 |
| P28 | `test_a_file_where_the_locks_folder_must_be_raises` | `data / "locks"` written as a file; `lock(repo, "git")` raises `OSError` |

##### 5.3 Unit, domain: `tests/modules/harness/domain/test_errors.py`

| # | Test | Proves |
|---|---|---|
| E1 | `test_lock_timeout_names_the_path_and_the_wait` | `LockTimeoutError(Path("/x.lock"), 1.5)`: a `RuntimeError`; `path == Path("/x.lock")`, `timeout == 1.5`; `str == "timed out after 1.5s waiting for the lock /x.lock"` |
| E2 | `test_lock_order_is_a_runtime_error` | `issubclass(LockOrderError, RuntimeError)`; its message is what it was given |

##### 5.4 Not written

- No soak test: `am`'s soak test (l. 215) proves one shared budget in one pass, so by the soak litmus it is a unit test,
  P10, with the clock injected.
- No integration, acceptance or wiring test: no use case, controller method or command uses the lock in this card.

#### 6. The test map

##### 6.1 `docs/project/engine-test-map/test_locks.md` (new)

Layout as `test_detach.md`: `Source: am at 74cc2a0, tests/test_locks.py. Card 1d7a9b7a.`, `## Findings`,
`## Where each name went`, `## Tests` (`am test | verdict | unlit test | note`, the `am` test with its `def` line). No
other card names `tests/test_locks.py`, so every row is this card's. The `unlit test` cell holds full
`tests/...::<function>` references (the P/E labels are shorthand here only).

Where each name went: `LOCK_TIMEOUT_SECONDS` → `adapters/process_lock.py`; `_BACKOFF_*`, `_backoff`, `_HELD`, `_held`,
`_LOCKS`, `_LOCKS_GUARD` → private in `adapters/process_lock.py`; `_flock` → `ProcessLock.acquire` over `infra/`'s
`FlockFiles` (`open`, `try_lock`, `close`); `LockTimeoutError`, `LockOrderError` → `domain/errors.py`; `ProcessLock` →
`adapters/process_lock.py`; `project_lock` → `ProcessLocks.lock`; `paths.project_lock_path` → `ProcessLocks.lock`'s
file naming (`LOCKS_FOLDER`, `kernel/logic/project_digest`, `infra/`'s `LocalFiles.real_path`); `tests/lockhelpers.py`'s
`_holder`, `_release`, `_probe`, `_reap` → `hold`, `let_go`, `probe`, `reap` of `lock_children.py`; `test_locks.py`'s
`_free_to_another_thread` → `free_to_another_thread`.

| `am` test (line) | verdict | `unlit` test | note |
|---|---|---|---|
| `test_a_lock_held_by_another_process_times_out_then_is_acquired:44` | moved | P1 | |
| `test_a_killed_holder_releases_the_lock:58` | moved | P2 | |
| `test_nesting_on_one_thread_takes_one_flock:70` | moved | P3 | |
| `test_two_threads_serialise_on_the_in_process_layer:79` | moved | P4 | hang guards asserted true, never compared |
| `test_holding_one_project_lock_and_asking_for_another_is_refused:117` | moved | P5 | |
| `test_the_lock_file_is_under_the_data_directory_not_the_repository:132` | moved | P6 | |
| `test_a_timeout_releases_the_in_process_layer:144` | moved | P7 | |
| `test_a_positive_timeout_polls_until_it_runs_out:162` | reshaped | P8 | the clock and the sleeper injected; the pauses counted |
| `test_a_positive_timeout_retries_and_gets_the_lock_once_it_is_freed:176` | reshaped | P9 | the sleeper frees the holder instead of a patch of the private `_backoff` |
| `test_the_timeout_bounds_the_wait_across_both_layers:215` | reshaped | P10 | soak in `am`; one pass proves it, with the clock injected and no wall-clock budget |
| `test_the_instance_timeout_applies_when_acquire_gets_none:247` | moved | P11 | |
| `test_timeout_default_is_ten_minutes:257` | reshaped | P12 | the default proved by behaviour, not by `inspect.signature` |
| `test_backoff_doubles_then_caps_and_never_overflows:265` | reshaped | P13 | through the sleeper; `_backoff` is private |
| `test_the_errors_are_runtime_errors:273` | reshaped | E1, E2 | |
| `test_release_by_a_thread_that_does_not_hold_it_is_refused:284` | moved | P15 | |
| `test_an_exception_in_the_body_releases_both_layers:307` | moved | P16 | |
| `test_a_flock_failure_releases_the_in_process_layer:320` | moved | P17 | |
| `test_the_lock_descriptor_is_not_inheritable:328` | reshaped | P19 | what non-inheritable means, seen from outside: a child does not keep the lock; `_fd` is private |
| `test_project_lock_is_one_object_per_resolved_path:337` | reshaped | P20, P22 | the relative spelling in a child with `cwd`, since a test may not `chdir` |
| `test_project_lock_refuses_a_different_local_for_a_registered_path:357` | moved | P26 | |
| `test_project_lock_refuses_an_explicit_local_after_a_default_one:366` | moved | P27 | |

Plus one `added` row each for P14, P18, P21 and P28. P23, P24 and P25 are credited in `test_paths.md` (§6.2), not
here.

Findings (each ends with what closes it):

1. Nothing calls the lock yet, so it has no port: `am`'s callers are `board.write_lock` (name `board`) and
   `steps/worktree.git_lock` (name `git`), and `LockTimeoutError` is caught in `comments.py` and `cli.py`. The port, its
   fake, the wiring of one `ProcessLocks(settings.data_dir)` in bootstrap, and the mapping of `LockTimeoutError` to a
   result land with the first user. Milestone 4 (the git lock) and Milestone 5 (the board's write lock).
2. The lock files live in `<data dir>/locks/` (`~/.local/share/unlit/locks/`), not `am`'s
   `~/.local/share/agent-manager/projects/`, so `am` and `unlit` driving one repository at once do not exclude each
   other. None, by design (design §5; [test_paths.md](test_paths.md) Finding 3).
3. A positive in-process wait (`local.acquire(timeout=…)`) is a real `threading.RLock` wait, not injectable; it is
   proved without a clock by P4 (a blocking acquire that succeeds once the other thread releases) and its budget
   accounting by P10 with a stand-in. None, by design.

##### 6.2 `docs/project/engine-test-map/test_paths.md` (edit)

- Name row `paths.project_lock_path` (l. 42): → `harness`'s `ProcessLocks.lock` (`adapters/process_lock.py`), the
  folder `<data dir>/locks/`, card `1d7a9b7a`.
- Test rows (l. 62-67):

| `am` test | verdict | `unlit` test | note |
|---|---|---|---|
| `test_project_lock_path_sits_beside_the_project_db:129` | reshaped | P20 (the name `<digest>.board.lock`), P6 | the folder is `<data dir>/locks/`, there is no project database beside it (Finding 2 of `test_locks.md`) |
| `test_project_lock_path_creates_the_projects_dir_but_not_the_file:141` | reshaped | P24 | |
| `test_project_lock_path_differs_per_name_and_per_root:155` | moved | P25 | |
| `test_project_lock_path_resolves_relative_and_symlinked_spelling:173` | reshaped | P20, P22 | |
| `test_project_lock_path_digest_matches_a_fixed_vector:189` | moved | P23 | the vector carried |
| `test_project_lock_path_never_lands_inside_the_repository:199` | reshaped | P6 | no `chdir` |

- Finding 1: its lock half is closed (the registry resolves the root through `LocalFiles.real_path` before
  `project_digest`, pinned by P20 and P22, card `1d7a9b7a`); the entry keeps ending with what closes the rest:
  "Milestone 5." (the board-run logs).
- `docs/project/engine-test-map/README.md`: recount `test_paths.md` (l. 226: `Mapped` +6, `Left` −6, and the table's
  total row) and its Finding 1 summary (l. 270-274); add a row
  `[test_locks.md](test_locks.md) | tests/test_locks.py | 1d7a9b7a | 21 | 21 | 0 | <added count>` to
  `## Milestone 3: the files mapped`; remove `locks.py` and `paths.py`'s `project_lock_path` from the milestone 3 row
  of the source-files table (l. 788) and `tests/test_locks.py`, `tests/lockhelpers.py (helper)` from the test-files
  row (l. 843); add a "Milestone 3 brought over" bullet in the style of the `detach.py` one: `locks.py` in full, with
  its tests `tests/test_locks.py` ([test_locks.md](test_locks.md)): `ProcessLock` and `project_lock` as `harness`'s
  adapter `ProcessLock` / `ProcessLocks` over `infra/`'s `FlockFiles`, the errors in `domain/errors.py`; and
  `paths.py`'s `project_lock_path` as `ProcessLocks.lock`'s file naming ([test_paths.md](test_paths.md)). Add the
  findings of `test_locks.md` to the README's findings list if milestone 3's maps are summarised there.

Write the maps after the tests exist: `tests/architecture/test_map_rows_name_real_tests.py` checks every non-`left`
row's tests.

#### 7. Out of scope

- A port for the lock, its fake, a use case, a controller method, a contract type, bootstrap wiring, the mapping of
  `LockTimeoutError` to an envelope (milestones 4 and 5, Finding 1).
- `am`'s callers: `board.write_lock` (milestone 5, the board adapters), `steps/worktree.git_lock` (milestone 4), the
  `LockTimeoutError` handling in `comments.py` and `cli.py` (milestone 5).
- `am`'s Wiring tests that use `lockhelpers` (`tests/steps/test_rollup.py`, `tests/steps/test_worktree.py`,
  `tests/test_orchestrate.py`): milestones 4 and 5 bring them, with `lock_children.py`.
- The launcher, isolation, timeouts, limits (stories S1, S2); detach and the argv guard (done).
- Any `tests/scenario/` file (frozen) and any soak test.

#### 8. Deviations

None. The code is carried as it is; the changes are placement, not behaviour:

- the root is resolved by the registry through `infra/`'s `LocalFiles.real_path` instead of inside `project_digest`
  (the same result, `test_paths.md` Finding 1);
- the clock, the sleeper and the `flock` client are injected; the default sleeper (`infra/sleeper.py`, `time.sleep`)
  replaces `threading.Event().wait`, which waits the same time;
- the folder is `<data dir>/locks/` (design §5, Finding 2), not a deviation from a defect.

`docs/project/engine-deviations.md` is not edited. If the engineer finds an obvious defect while carrying the code, it
is fixed with its own pinning test and a section in that file (the `am` behaviour, the `unlit` behaviour, the
recording or `am` test it differs from, the commit, the line for milestone 5's replay). Checked and not defects:
`release` after a raising unlock still closes the descriptor, drops the thread's hold and releases `local` (kept);
`acquire` with a negative timeout tries once (kept, P14).

#### 9. Review focus for the planner

1. `sleep` raising mid-wait (`KeyboardInterrupt`, a `SystemExit` from a signal handler): the descriptor must close and
   `local` must be released, or the process deadlocks itself on the next acquire. P18.
2. A nested `lock(link)` inside `lock(repo)`: if the registry keyed on the spelling, the second acquire would `flock`
   a new descriptor and block its own process forever. P20 (`with lock(repo): with lock(link):`).
3. Two `ProcessLocks` built in one process (a later milestone wiring two by mistake) must still share objects. P21.
4. A long wait must not overflow `2 ** n`, and the last pause must be clamped so the total never exceeds the budget.
   P13.
5. A harness child (the agent) started while a lock is held must not keep the lock past the holder's release. P19.
<!-- task-pipeline: validated -->
