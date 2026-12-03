from unlit.modules.workflow.application.logic.worktree import checkout_of
from unlit.modules.workflow.application.ports.git import GitPort
from unlit.modules.workflow.application.ports.repository_lock import RepositoryLock
from unlit.modules.workflow.domain.errors import GitError


class StaleBaseService:
    """Brings a repository's local base branch up to its fetched upstream when that loses nothing."""

    def __init__(self, git: GitPort, lock: RepositoryLock) -> None:
        self._git = git
        self._lock = lock

    def fast_forward_base(self, repo: str, base: str) -> bool:
        """Fast-forward local `base` to `origin/<base>` in the repository at `repo`, and return whether it moved.

        It moves only when the local branch is a strict ancestor of `origin/<base>`, so a branch holding local-only
        commits is never touched; a missing local or origin branch, or one already at origin's commit, is not moved.
        Under the repository's git lock, a base checked out nowhere is moved by a compare-and-swap `update-ref` (refused,
        and `False`, when the branch is no longer where it was read), and a checked-out base by `merge --ff-only` in its
        checkout, only when that checkout has no change, untracked files included. A git failure of the probes, the
        swap or the merge is `False`; any other `GitError` propagates as it is, the lock released when it was held. A
        `RepositoryLockTimeoutError` propagates before any command under the lock runs. It never resets, rewrites,
        commits, pushes, forces or deletes."""
        local, remote = f"refs/heads/{base}", f"refs/remotes/origin/{base}"
        if not (self._ok(["-C", repo, "rev-parse", "--verify", "--quiet", local])
                and self._ok(["-C", repo, "rev-parse", "--verify", "--quiet", remote])):
            return False
        old = self._git.run(["-C", repo, "rev-parse", local]).strip()
        new = self._git.run(["-C", repo, "rev-parse", remote]).strip()
        if old == new or not self._ok(["-C", repo, "merge-base", "--is-ancestor", old, new]):
            return False
        with self._lock.held(repo):
            checkout = checkout_of(self._git.run(["-C", repo, "worktree", "list", "--porcelain"]), base)
            if checkout is None:
                return self._ok(["-C", repo, "update-ref", local, new, old])
            if self._git.run(["-C", checkout, "status", "--porcelain"]).strip():
                return False
            return self._ok(["-C", checkout, "merge", "--ff-only", "-q", new])

    def _ok(self, argv: list[str]) -> bool:
        try:
            self._git.run(argv)
        except GitError:
            return False
        return True
