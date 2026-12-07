from collections.abc import Sequence

from unlit.modules.workflow.application.logic.repository_git import has_origin, required_argv, required_ref, required_repo
from unlit.modules.workflow.application.ports.git import GitPort
from unlit.modules.workflow.application.ports.repository_lock import RepositoryLock
from unlit.modules.workflow.domain.errors import GitError

FETCH_TIMEOUT = 600.0
"""Seconds `git fetch origin` gets before it is killed and the refresh fails."""


class RepositoryGitService:
    """Runs git in a repository: one command, a ref probe, or a refresh under the repository's git lock."""

    def __init__(self, git: GitPort, lock: RepositoryLock) -> None:
        self._git = git
        self._lock = lock

    def run(self, repo: object, argv: Sequence[str]) -> str:
        """Run `git -C <repo> <argv...>` once, with no lock, and return git's whole stdout untouched. `repo` must be an
        absolute path (its text is stripped) and `argv` must hold at least one argument, else `ValueError`
        (`run_git needs an absolute path for repo, got <repo!r>` or `run_git needs at least one git argument, got ()`)
        before git runs. A `GitError` propagates as it is."""
        path = required_repo(repo, "run_git")
        return self._git.run(["-C", path, *required_argv(argv)])

    def ref_exists(self, repo: object, ref: object) -> bool:
        """Whether `ref` resolves in the repository at `repo`, by `git -C <repo> rev-parse --verify --quiet <ref>`, with no
        lock: `True` on exit 0, `False` on exit 1; any other `GitError` propagates. A `repo` that is not an absolute path
        or a blank `ref` raises `ValueError` (`check_ref needs an absolute path for repo, got <repo!r>` or
        `check_ref needs a non-empty ref, got <ref!r>`) before git runs."""
        path = required_repo(repo, "check_ref")
        name = required_ref(ref)
        try:
            self._git.run(["-C", path, "rev-parse", "--verify", "--quiet", name])
        except GitError as error:
            if error.exit_code == 1:
                return False
            raise
        return True

    def refresh(self, repo: object) -> bool:
        """Inside one hold of the repository's git lock: `git -C <repo> remote`; `git -C <repo> fetch origin` only when
        `origin` is exactly one of its entries; then `git -C <repo> worktree prune`. Returns whether the fetch ran.

        A `repo` that is not an absolute path raises `ValueError` (`refresh_repository needs an absolute path for repo,
        got <repo!r>`) before the lock is taken. A `RepositoryLockTimeoutError` propagates before any git command runs.
        A `GitError` propagates as it is, no later command runs, and the lock is released. The fetch is given
        `FETCH_TIMEOUT` seconds."""
        path = required_repo(repo, "refresh_repository")
        with self._lock.held(path):
            fetched = has_origin(self._git.run(["-C", path, "remote"]))
            if fetched:
                self._git.run(["-C", path, "fetch", "origin"], timeout=FETCH_TIMEOUT)
            self._git.run(["-C", path, "worktree", "prune"])
        return fetched
