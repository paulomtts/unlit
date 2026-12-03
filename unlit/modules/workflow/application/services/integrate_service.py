from unlit.modules.workflow.application.logic.integrate import (
    first_line,
    listed_lines,
    merge_result,
    required_tip,
    says_already_up_to_date,
)
from unlit.modules.workflow.application.logic.worktree import required_absolute, required_name
from unlit.modules.workflow.application.ports.git import GitPort
from unlit.modules.workflow.application.services.worktree_service import WorktreeService
from unlit.modules.workflow.domain.errors import GitError, MergeInProgressError


class IntegrateService:
    """Merges one story tip into the integration branch's worktree, leaving any conflict in progress for a resolver."""

    def __init__(self, git: GitPort, worktree: WorktreeService) -> None:
        self._git = git
        self._worktree = worktree

    def merge_tip(
        self, repo_dir: object, worktree: object, integration_branch: object, base_branch: object, tip: object,
    ) -> dict[str, object]:
        """Merge `tip` with `--no-ff` into `integration_branch`, checked out at `worktree` of the repository at `repo_dir`
        (made from `base_branch` when missing), and report it as
        `{"created", "conflict", "files", "merged", "already_merged", "detail"}`.

        A blank `tip`, `integration_branch` or `base_branch`, or a `worktree` or `repo_dir` that is not an absolute path,
        raises `ValueError` before git runs. A merge already in progress in a registered `worktree` whose folder exists raises
        `MergeInProgressError` before anything else runs. A tip `HEAD` already contains, or one git reports already up to
        date, is the no-op (`already_merged` true). A merge git refuses with unmerged files is left in progress and
        reported with `conflict` true, the files in git's order and the first line of git's message as `detail`; any other
        `GitError` propagates as it is. `merged` is `tip` exactly as given, `None` on a conflict. It never resets, cleans,
        commits, pushes, prunes, aborts a merge, forces a checkout, removes a worktree, moves a ref or writes the base."""
        tip = required_tip(tip)
        integration_branch = required_name(integration_branch, "integration_branch")
        base_branch = required_name(base_branch, "base_branch")
        wt = required_absolute(worktree, "worktree")
        repo = required_absolute(repo_dir, "repo_dir")
        self._refuse_unfinished_merge(repo, wt)
        created = bool(self._worktree.ensure(integration_branch, base_branch, wt, repo)["created"])
        if self._contains(wt, tip):
            return merge_result(created=created, merged=tip, already_merged=True)
        try:
            output = self._git.run(["-C", wt, "merge", "--no-ff", "--no-edit", tip])
        except GitError as error:
            files = listed_lines(self._git.run(["-C", wt, "diff", "--name-only", "--diff-filter=U"]))
            if not files:
                raise
            return merge_result(created=created, conflict=True, files=files, detail=first_line(error.message))
        if says_already_up_to_date(output):
            return merge_result(created=created, merged=tip, already_merged=True)
        return merge_result(created=created, merged=tip)

    def _refuse_unfinished_merge(self, repo: str, wt: str) -> None:
        if not self._worktree.is_live(repo, wt):
            return
        try:
            self._git.run(["-C", wt, "rev-parse", "--verify", "--quiet", "MERGE_HEAD"])
        except GitError as error:
            if error.exit_code == 1:
                return
            raise
        raise MergeInProgressError(wt)

    def _contains(self, wt: str, tip: str) -> bool:
        try:
            self._git.run(["-C", wt, "merge-base", "--is-ancestor", tip, "HEAD"])
        except GitError as error:
            if error.exit_code == 1:
                return False
            raise
        return True
