from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path
from typing import Protocol

from unlit.modules.harness.contract import HoldProjectLock, HoldProjectLockResult, LockHeld, LockRefused, LockTimedOut
from unlit.modules.workflow.domain.errors import RepositoryLockTimeoutError

_LOCK_NAME = "git"


class _Harness(Protocol):
    def hold_project_lock(self, cmd: HoldProjectLock) -> HoldProjectLockResult: ...


class HarnessRepositoryLock:
    """`RepositoryLock` over the `harness` module's project lock `git`: one lock per repository across spellings, threads
    and processes. `timeout` is the wait in seconds; `None` is the harness's default wait. A wait that ran out, and a
    lock the harness refused, raise `RepositoryLockTimeoutError` naming `repo` as given, nothing held."""

    def __init__(self, harness: _Harness, timeout: float | None = None) -> None:
        self._harness = harness
        self._timeout = timeout

    @contextmanager
    def held(self, repo: str) -> Iterator[None]:
        match self._harness.hold_project_lock(HoldProjectLock(Path(repo), _LOCK_NAME, self._timeout)):
            case LockHeld(lock):
                with lock:
                    yield
            case LockTimedOut(path, timeout):
                raise RepositoryLockTimeoutError(f"timed out after {timeout}s waiting for the git lock {path}", repo=repo)
            case LockRefused(kind, message):
                raise RepositoryLockTimeoutError(f"{kind}: {message}", repo=repo)
