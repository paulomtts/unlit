import os
from collections.abc import Iterable, Iterator
from contextlib import contextmanager

from unlit.modules.workflow.domain.errors import RepositoryLockTimeoutError


class FakeRepositoryLock:
    """`RepositoryLock` in memory, journaling each hold.

    `journal` is the list given, kept as that very object (pass `FakeGitPort.calls` to read lock events interleaved
    with git argvs), else a new list. Entering `held(repo)` appends `["lock", repo]`; leaving it appends
    `["unlock", repo]` whatever the block raised, and the block's exception propagates. `busy` holds the repositories
    another holder holds, and a test may change it between holds: entering `held` on one of them appends nothing and
    raises `RepositoryLockTimeoutError("the git lock of <repo> is held by another holder", repo=repo)`. Busy is read as
    the path `os.path.realpath` makes of the text, so every spelling of one repository (a trailing separator, a `.` or `..`
    segment, a symlink) is one lock; the journal and the error keep the text as given."""

    def __init__(self, journal: list[list[str]] | None = None, busy: Iterable[str] = ()) -> None:
        self.journal: list[list[str]] = journal if journal is not None else []
        self.busy: set[str] = set(busy)

    @contextmanager
    def held(self, repo: str) -> Iterator[None]:
        if _key(repo) in {_key(each) for each in self.busy}:
            raise RepositoryLockTimeoutError(f"the git lock of {repo} is held by another holder", repo=repo)
        self.journal.append(["lock", repo])
        try:
            yield
        finally:
            self.journal.append(["unlock", repo])


def _key(repo: str) -> str:
    return os.path.realpath(repo)
