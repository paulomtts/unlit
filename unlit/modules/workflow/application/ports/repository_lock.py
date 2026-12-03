from contextlib import AbstractContextManager
from typing import Protocol


class RepositoryLock(Protocol):
    """Where the workflow's steps take a repository's git lock."""

    def held(self, repo: str) -> AbstractContextManager[None]:
        """A context manager that holds the git lock of the repository at `repo`, an absolute path, for its block.

        Entering it takes the lock, waiting at most the lock's wait, and raises `RepositoryLockTimeoutError` when that
        wait runs out, holding nothing. Leaving it releases the lock whatever the block raised; the block's exception
        propagates as it is. There is one lock per repository: every spelling of one repository (a trailing separator,
        a `..` hop, a symlink) names the same lock, shared by every thread of the process and every other `unlit`
        process, and different repositories never block each other."""
        ...
