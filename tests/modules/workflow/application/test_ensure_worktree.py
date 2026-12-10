"""Integration: making sure a worktree exists, answered as a result through the controller."""

from pathlib import Path

import pytest

from tests.modules.workflow.application.services.worktree_answers import (
    BASE,
    BEHIND,
    BRANCH,
    LIST,
    NEW,
    NO_ORIGIN,
    ONLY_REPO_LISTING,
    PROBE,
    REFS,
    REPO,
    WT,
    add,
    porcelain,
    refs,
    rev_list,
)
from tests.modules.workflow.application.services.worktree_answers import merge as fast_forward_merge
from tests.modules.workflow.application.services.worktree_answers import status as checkout_status
from tests.modules.workflow.application.wired import lock_path, no_wait_controller, wired
from unlit.modules.workflow.contract import EnsureWorktree, GitFailed, RepositoryBusy, StepRefused, WorktreeEnsured
from unlit.modules.workflow.domain.errors import GitError

ON_DISK = [Path(REPO)]
CHECKED_OUT = [Path(REPO), Path(WT)]
BUSY_MESSAGE = f"timed out after 0s waiting for the git lock {lock_path(REPO)}"

FRESH_ADD = add(WT, "-b", BRANCH, BASE)
FRESH = {REFS: refs(BASE), LIST: ONLY_REPO_LISTING, PROBE: NO_ORIGIN, FRESH_ADD: "", rev_list(): "0\n"}
LIVE = {REFS: refs(BASE, BRANCH), LIST: porcelain((REPO, BASE), (WT, BRANCH)), PROBE: NO_ORIGIN, rev_list(): "2\n"}
BEHIND_FRESH = {REFS: refs(BASE), LIST: ONLY_REPO_LISTING, PROBE: f"{NEW}\n", add(WT, "-b", BRANCH, "origin/main"): "",
                rev_list("origin/main"): "0\n", **BEHIND, checkout_status(): "", fast_forward_merge(): ""}
ADD_REFUSED = GitError(f"fatal: '{WT}' already exists", argv=list(FRESH_ADD), exit_code=128)


def ensure(**changes: object) -> EnsureWorktree:
    return EnsureWorktree(**({"branch": BRANCH, "base": BASE, "worktree": Path(WT), "repo_dir": Path(REPO)} | changes))


ENSURE = [
    pytest.param(FRESH, ON_DISK, (), ensure(), WorktreeEnsured(BRANCH, WT, False, False, True, 0, False),
                 id="a new worktree is created and reported"),
    pytest.param(LIVE, CHECKED_OUT, (), ensure(), WorktreeEnsured(BRANCH, WT, True, True, False, 2, False),
                 id="an existing worktree is reused and reported"),
    pytest.param(BEHIND_FRESH, ON_DISK, (), ensure(fast_forward=True), WorktreeEnsured(BRANCH, WT, False, False, True, 0, True),
                 id="a stale base fast-forwarded on request is reported"),
    pytest.param(BEHIND_FRESH, ON_DISK, (), ensure(), WorktreeEnsured(BRANCH, WT, False, False, True, 0, False),
                 id="a stale base is left alone unless fast-forwarding is asked for"),
    pytest.param({}, ON_DISK, (), ensure(branch="  "), StepRefused("worktree.ensure needs a non-empty branch name, got '  '"),
                 id="a blank branch is refused with the step's message"),
    pytest.param(FRESH, ON_DISK, (REPO,), ensure(), RepositoryBusy(REPO, BUSY_MESSAGE), id="a busy lock is reported"),
    pytest.param({**FRESH, FRESH_ADD: ADD_REFUSED}, ON_DISK, (), ensure(), GitFailed(str(ADD_REFUSED), 128),
                 id="a failing worktree add is a git failure"),
]


@pytest.mark.parametrize("given, folders, busy, when, then", ENSURE)
def test_ensure_worktree(given, folders, busy, when, then):
    w = wired(git=given, folders=folders, busy=busy)

    assert no_wait_controller(w).ensure_worktree(when) == then
