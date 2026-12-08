from pathlib import Path

from unlit.modules.workflow.application.logic.worktree import (
    add_argv,
    branch_exists,
    commit_count,
    paths_holding,
    required_absolute,
    required_name,
    worktree_paths,
)
from unlit.modules.workflow.application.ports.files import Files
from unlit.modules.workflow.application.ports.git import GitPort
from unlit.modules.workflow.application.ports.repository_lock import RepositoryLock
from unlit.modules.workflow.application.services.stale_base_service import StaleBaseService
from unlit.modules.workflow.domain.errors import GitError


class WorktreeService:
    """Makes sure a subtask's worktree exists, and reports what was already there."""

    def __init__(self, git: GitPort, files: Files, lock: RepositoryLock, stale_base: StaleBaseService) -> None:
        self._git = git
        self._files = files
        self._lock = lock
        self._stale_base = stale_base

    def ensure(
        self, branch: object, base: object, worktree: object, repo_dir: object, fast_forward: bool = False,
    ) -> dict[str, object]:
        """Make sure `branch` is checked out in a worktree at `worktree` of the repository at `repo_dir`.

        Returns `{"branch", "worktree", "branch_existed", "worktree_existed", "created", "commit_count"}`, in that order,
        then `"base_fast_forwarded": True` as a seventh key only when the base was fast-forwarded (never the key with
        `False`): `worktree` is the stripped text given, `commit_count` the commits on `HEAD` not on
        `cut_ref(repo_dir, base)`, `0` when git's count is not a number. A missing branch is cut from that ref; an
        existing one is checked out as it is. A path git still has registered but whose folder is gone
        is re-added with `-f`, unless the branch is checked out in a live folder at another path.

        With `fast_forward` true, local `base` is first fast-forwarded to `origin/<base>` when that loses nothing, whether
        or not the worktree exists; with it false no command for that runs. When the worktree does not exist, the
        re-check of the registered worktrees and the `worktree add` hold the repository's git lock; an existing worktree
        takes no lock here. A `RepositoryLockTimeoutError` from either lock propagates, and nothing after it runs.

        A blank `branch` or `base`, or a `worktree` or `repo_dir` that is not an absolute path, raises `ValueError`
        (`worktree.ensure needs a non-empty <field> name, got <value!r>` or
        `worktree.ensure needs an absolute path for <field>, got <value!r>`) before git runs. Any `GitError` but the
        origin probe's and the fast-forward's refusals propagates as it is, the lock released, and nothing after it runs.
        It never resets, cleans, commits, pushes, prunes, removes a worktree or deletes anything.
        """
        branch = required_name(branch, "branch")
        base = required_name(base, "base")
        target = required_absolute(worktree, "worktree")
        repo = required_absolute(repo_dir, "repo_dir")
        branch_existed = branch_exists(
            self._git.run(["-C", repo, "for-each-ref", "--format=%(refname:short)", "refs/heads/"]), branch
        )
        registered = worktree_paths(self._git.run(["-C", repo, "worktree", "list", "--porcelain"]))
        worktree_existed = self._is_live(target, registered)
        base_fast_forwarded = bool(fast_forward) and self._stale_base.fast_forward_base(repo, base)
        resolved = self.cut_ref(repo, base)
        created = False
        if not worktree_existed:
            with self._lock.held(repo):
                porcelain = self._git.run(["-C", repo, "worktree", "list", "--porcelain"])
                registered = worktree_paths(porcelain)
                if self._is_live(target, registered):
                    worktree_existed = True
                else:
                    force = self._is_registered(target, registered) and not self._live_elsewhere(target, porcelain, branch)
                    self._git.run(add_argv(repo, target, branch, resolved, branch_existed=branch_existed, force=force))
                    created = True
        count = commit_count(self._git.run(["-C", target, "rev-list", "--count", f"{resolved}..HEAD"]))
        result: dict[str, object] = {
            "branch": branch,
            "worktree": target,
            "branch_existed": branch_existed,
            "worktree_existed": worktree_existed,
            "created": created,
            "commit_count": count,
        }
        if base_fast_forwarded:
            result["base_fast_forwarded"] = True
        return result

    def is_registered(self, repo_dir: str, worktree: str) -> bool:
        """Whether git has a worktree registered at `worktree` in the repository at `repo_dir`: `worktree` is one of the
        paths `git worktree list --porcelain` lists, as text or as the same place (a trailing `/` or a `.` segment is the
        same place). Its folder need not exist. Runs that one command; a `GitError` from it propagates."""
        return self._is_registered(worktree, worktree_paths(self._git.run(["-C", repo_dir, "worktree", "list", "--porcelain"])))

    def is_live(self, repo_dir: str, worktree: str) -> bool:
        """Whether `worktree` is registered as `is_registered` says and its folder exists. Runs that one command; a
        `GitError` from it propagates."""
        return self._is_live(worktree, worktree_paths(self._git.run(["-C", repo_dir, "worktree", "list", "--porcelain"])))

    def cut_ref(self, repo_dir: str, base: str) -> str:
        """The ref a card's branch is cut from and measured against: `origin/<base>` when that resolves in the repository
        at `repo_dir`, else `base`. Runs that one probe; its `GitError` means `base`."""
        try:
            self._git.run(["-C", repo_dir, "rev-parse", "--verify", "--quiet", f"origin/{base}"])
        except GitError:
            return base
        return f"origin/{base}"

    def _is_registered(self, target: str, registered: list[str]) -> bool:
        if target in registered:
            return True
        return any(self._files.same_place(Path(target), Path(path)) for path in registered)

    def _is_live(self, target: str, registered: list[str]) -> bool:
        return self._is_registered(target, registered) and self._files.is_folder(Path(target))

    def _live_elsewhere(self, target: str, porcelain: str, branch: str) -> bool:
        return any(
            not self._files.same_place(Path(path), Path(target)) and self._files.is_folder(Path(path))
            for path in paths_holding(porcelain, branch)
        )
