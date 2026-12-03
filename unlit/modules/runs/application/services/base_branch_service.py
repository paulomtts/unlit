from pathlib import Path

from unlit.modules.runs.application.logic.base_branch import (
    CHECKED_OUT,
    LOCAL_BRANCHES,
    ORIGIN_HEAD,
    branch_probes,
    derived_names,
    listed_branches,
)
from unlit.modules.runs.application.ports.workflow_steps import WorkflowSteps
from unlit.modules.runs.domain.errors import BaseBranchError


class BaseBranchService:
    """Finds the branch a run starts from, reading the repository through `WorkflowSteps` and changing nothing."""

    def __init__(self, steps: WorkflowSteps) -> None:
        self._steps = steps

    def resolve(self, repo: Path, requested: str | None) -> str:
        """The base branch of a run in the repository at `repo`, an absolute path.

        A branch exists when `refs/heads/<name>` or else `refs/remotes/origin/<name>` verifies. A `requested` name is
        returned as given when it exists. With none requested, `origin/HEAD`'s branch, then the checked-out branch,
        then `master` are tried in that order, and the first that exists is returned. Otherwise raises
        `BaseBranchError` listing the local branches (none when git cannot list them). A relative `repo` raises
        `ValueError` and runs no git. Only read-only git commands run.
        """
        if not repo.is_absolute():
            raise ValueError(f"resolve needs an absolute repo, got {repo!r}")
        if requested is None:
            origin_head = self._steps.run_git(repo, ORIGIN_HEAD)
            checked_out = self._steps.run_git(repo, CHECKED_OUT)
            names = derived_names(origin_head, checked_out)
        else:
            names = (requested,)
        for name in names:
            if any(self._steps.run_git(repo, probe) is not None for probe in branch_probes(name)):
                return name
        raise BaseBranchError(repo, requested, listed_branches(self._steps.run_git(repo, LOCAL_BRANCHES)))
