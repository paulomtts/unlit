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
