from collections.abc import Iterable, Iterator
from contextlib import contextmanager

from unlit.modules.workflow.domain.errors import RepositoryLockTimeoutError


class FakeRepositoryLock:
    """`RepositoryLock` in memory, journaling each hold.

    `journal` is the list given, kept as that very object (pass `FakeGitPort.calls` to read lock events interleaved
    with git argvs), else a new list. Entering `held(repo)` appends `["lock", repo]`; leaving it appends
    `["unlock", repo]` whatever the block raised, and the block's exception propagates. `busy` holds the repositories
    another holder holds, and a test may change it between holds: entering `held` on one of them appends nothing and
    raises `RepositoryLockTimeoutError("the git lock of <repo> is held by another holder", repo=repo)`. Keys are the
    text as given: no spelling of a repository is resolved to another."""

    def __init__(self, journal: list[list[str]] | None = None, busy: Iterable[str] = ()) -> None:
        self.journal: list[list[str]] = journal if journal is not None else []
        self.busy: set[str] = set(busy)

    @contextmanager
    def held(self, repo: str) -> Iterator[None]:
        if repo in self.busy:
            raise RepositoryLockTimeoutError(f"the git lock of {repo} is held by another holder", repo=repo)
        self.journal.append(["lock", repo])
        try:
            yield
        finally:
            self.journal.append(["unlock", repo])
