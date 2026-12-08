from unlit.kernel.time import Clock
from unlit.modules.workflow.application.logic.docs_commit import (
    BACKFILL_REFLOG,
    branch_carries,
    branches_under_head_argv,
    excluded_range,
    is_stamped,
    linear_range,
    other_branches,
    rebuild_commit,
    split_commit,
    stale_ref,
    with_trailer,
)
from unlit.modules.workflow.application.ports.git import GitPort
from unlit.modules.workflow.application.ports.scratch import Scratch
from unlit.modules.workflow.domain.errors import GitError, SharedStaleBranchError


class DocsBackfillService:
    """Stamps a task branch's unstamped commits with the current plan hash, and retires a branch whose own commits all
    belong to an older plan."""

    def __init__(self, git: GitPort, scratch: Scratch, clock: Clock) -> None:
        self._git = git
        self._scratch = scratch
        self._clock = clock

    def retire_stale_branch(self, worktree: str, base_branch: str, digest: str, documents: tuple[str, str]) -> str | None:
        """Preserve and recreate the branch at `HEAD` when every commit of `HEAD` on neither `<base>` nor `origin/<base>`
        carries some plan hash, none carries `digest`, and the worktree is clean apart from `documents`; returns the ref
        that keeps the old tip (`refs/unlit/stale/<branch>/<sha8>-<UTC stamp>`), or `None` when nothing was done. The
        branch is then reset to `origin/<base>` when that resolves, else to `<base>`; with neither, nothing is done. No
        commit is rewritten; the clock is read once, only when a branch is retired. A document present in the worktree
        keeps its bytes through the reset, written back and left staged, even when the base lacks it. When such a branch
        also has the tip of another local branch on `HEAD` and on neither base, it is `SharedStaleBranchError` with
        nothing preserved or reset. A `GitError` of the listing, a `cat-file`, the status, the branch listing, the tip,
        the preserving `update-ref`, the reset or the saving and restoring of a document propagates as that object."""
        local = self._resolves(worktree, base_branch)
        if not local and not self._resolves(worktree, f"origin/{base_branch}"):
            return None
        ref = self._head_ref(worktree)
        if ref is None or not ref.startswith("refs/heads/"):
            return None
        excluded = excluded_range(base_branch, self._resolves(worktree, f"origin/{base_branch}"), local)
        rows = linear_range(self._git.run(["-C", worktree, "rev-list", "--parents", "HEAD", *excluded, "--"]))
        if not rows:
            return None
        for sha, _ in rows:
            message = split_commit(self._git.run(["-C", worktree, "cat-file", "commit", sha]))[1]
            if not is_stamped(message) or branch_carries(message, digest):
                return None
        status = self._git.run(
            ["-C", worktree, "status", "--porcelain", "--", ".", *(f":(exclude){path}" for path in documents)]
        )
        if status.strip():
            return None
        under = other_branches(self._git.run(branches_under_head_argv(worktree, excluded)), ref)
        if under:
            raise SharedStaleBranchError(branch=ref.removeprefix("refs/heads/"), base_branch=base_branch, others=under)
        tip = self._git.run(["-C", worktree, "rev-parse", "--verify", "HEAD^{commit}"]).strip()
        preserved = stale_ref(ref, tip, self._clock.now())
        self._git.run(["-C", worktree, "update-ref", preserved, tip])
        origin = f"origin/{base_branch}"
        target = origin if self._resolves(worktree, origin) else base_branch
        saved = self._saved(worktree, documents)
        self._git.run(["-C", worktree, "reset", "--hard", "-q", target])
        self._restore(worktree, saved)
        return preserved

    def _saved(self, worktree: str, documents: tuple[str, str]) -> list[tuple[str, str]]:
        saved = []
        for path in documents:
            try:
                blob = self._git.run(["-C", worktree, "hash-object", "-w", "--", path]).strip()
            except GitError as error:
                if error.exit_code == 128:
                    continue
                raise
            saved.append((path, blob))
        return saved

    def _restore(self, worktree: str, saved: list[tuple[str, str]]) -> None:
        for path, blob in saved:
            self._git.run(["-C", worktree, "update-index", "--add", "--cacheinfo", f"100644,{blob},{path}"])
            self._git.run(["-C", worktree, "checkout-index", "-f", "--", path])

    def backfill(self, worktree: str, base_branch: str, digest: str) -> list[str]:
        """Stamp every commit of `HEAD` on neither `<base>` nor `origin/<base>` that carries no well-formed plan hash with
        `Plan-Hash: <digest>`; returns the pre-rewrite shas of the commits that gained it, oldest first. Commits before
        the first unstamped one keep their shas; from there on each is recreated on its recreated parent with its tree,
        author and committer as they were, a signature dropped; the branch moves once, from the tip read at the start,
        under the reflog message `docs_commit: backfill Plan-Hash <digest>`. A commit text that is not UTF-8 is written back as
        the bytes it was. Nothing is reset or checked out. An
        base that resolves neither way, a detached `HEAD`, a merge or a root in range, or nothing unstamped is `[]` with nothing
        written. A `GitError` of the tip, the listing, a `cat-file`, a `hash-object` or the final `update-ref` (a branch
        moved meanwhile) propagates as that object."""
        local = self._resolves(worktree, base_branch)
        if not local and not self._resolves(worktree, f"origin/{base_branch}"):
            return []
        ref = self._head_ref(worktree)
        if ref is None:
            return []
        old_tip = self._git.run(["-C", worktree, "rev-parse", "--verify", "HEAD^{commit}"]).strip()
        excluded = excluded_range(base_branch, self._resolves(worktree, f"origin/{base_branch}"), local)
        rows = linear_range(
            self._git.run(["-C", worktree, "rev-list", "--reverse", "--topo-order", "--parents", old_tip, *excluded, "--"])
        )
        if rows is None:
            return []
        commits = [(sha, parent, self._git.run(["-C", worktree, "cat-file", "commit", sha])) for sha, parent in rows]
        first = next((index for index, (_, _, raw) in enumerate(commits) if not is_stamped(split_commit(raw)[1])), None)
        if first is None:
            return []
        parent = commits[first][1]
        backfilled: list[str] = []
        for sha, _, raw in commits[first:]:
            headers, message = split_commit(raw)
            if not is_stamped(message):
                message = with_trailer(message, digest)
                backfilled.append(sha)
            with self._scratch.holding(rebuild_commit(headers, parent, message).encode("utf-8", errors="surrogateescape")) as path:
                parent = self._git.run(["-C", worktree, "hash-object", "-t", "commit", "-w", str(path)]).strip()
        self._git.run(["-C", worktree, "update-ref", "-m", BACKFILL_REFLOG.format(digest=digest), ref, parent, old_tip])
        return backfilled

    def _resolves(self, worktree: str, revision: str) -> bool:
        try:
            self._git.run(["-C", worktree, "rev-parse", "--verify", "--quiet", f"{revision}^{{commit}}"])
        except GitError:
            return False
        return True

    def _head_ref(self, worktree: str) -> str | None:
        try:
            return self._git.run(["-C", worktree, "symbolic-ref", "-q", "HEAD"]).strip()
        except GitError:
            return None
