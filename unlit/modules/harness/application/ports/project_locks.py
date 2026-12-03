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
