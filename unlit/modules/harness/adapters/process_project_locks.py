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
