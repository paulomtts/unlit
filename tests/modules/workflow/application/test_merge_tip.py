"""Integration: merging a story tip into the integration branch, answered as a result through the controller."""

from pathlib import Path

import pytest

from tests.modules.workflow.application.services.integrate_answers import (
    BASE,
    CONFLICT_MESSAGE,
    INTEGRATION,
    MERGE_HEAD_SHA,
    MERGED,
    REPO,
    TIP,
    TIP_B,
    WT,
    absent,
    ancestry,
    merge,
    merge_head,
    registered,
    unmerged,
    unregistered,
)
from tests.modules.workflow.application.wired import lock_path, no_wait_controller, wired
from unlit.modules.workflow.contract import GitFailed, MergeInProgress, MergeTip, RepositoryBusy, StepRefused, TipMerged
from unlit.modules.workflow.domain.errors import GitError, MergeInProgressError

ON_DISK = [Path(REPO)]
CHECKED_OUT = [Path(REPO), Path(WT)]
BUSY_MESSAGE = f"timed out after 0s waiting for the git lock {lock_path(REPO)}"

CONFLICT = GitError(CONFLICT_MESSAGE, argv=list(merge(TIP_B)), exit_code=1)
LOCAL_EDITS = GitError(
    "error: Your local changes to the following files would be overwritten by merge:\n\tb.js\nPlease commit your changes or "
    "stash them before you merge.\nAborting", argv=list(merge(TIP_B)), exit_code=2,
)


def merge_command(**changes: object) -> MergeTip:
    fields = {"repo_dir": Path(REPO), "worktree": Path(WT), "integration_branch": INTEGRATION, "base_branch": BASE, "tip": TIP}
    return MergeTip(**(fields | changes))


MERGES = [
    pytest.param({**unregistered(), ancestry(): absent(ancestry()), merge(): MERGED}, ON_DISK, (), merge_command(),
                 TipMerged(True, False, (), TIP, False, ""), id="a clean merge reports the tip merged"),
    pytest.param({**registered(), ancestry(): ""}, CHECKED_OUT, (), merge_command(),
                 TipMerged(False, False, (), TIP, True, ""), id="a tip already merged is the no-op"),
    pytest.param({**registered(), ancestry(TIP_B): absent(ancestry(TIP_B)), merge(TIP_B): CONFLICT, unmerged(): "a.js\n"},
                 CHECKED_OUT, (), merge_command(tip=TIP_B),
                 TipMerged(False, True, ("a.js",), None, False, "Auto-merging a.js"),
                 id="a conflict is a merge left in progress and not a failure"),
    pytest.param({**registered(), merge_head(): f"{MERGE_HEAD_SHA}\n"}, CHECKED_OUT, (), merge_command(),
                 MergeInProgress(WT, str(MergeInProgressError(WT))), id="a merge already in progress is reported for a human"),
    pytest.param({}, ON_DISK, (), merge_command(tip="  "), StepRefused("merge_tip needs a non-empty tip ref, got '  '"),
                 id="a blank tip is refused before git runs"),
    pytest.param({**registered(), ancestry(TIP_B): absent(ancestry(TIP_B)), merge(TIP_B): LOCAL_EDITS, unmerged(): ""},
                 CHECKED_OUT, (), merge_command(tip=TIP_B), GitFailed(str(LOCAL_EDITS), 2),
                 id="a merge refused with no unmerged file is a git failure"),
    pytest.param(unregistered(), ON_DISK, (REPO,), merge_command(), RepositoryBusy(REPO, BUSY_MESSAGE),
                 id="a busy lock while making the worktree is reported"),
]


@pytest.mark.parametrize("given, folders, busy, when, then", MERGES)
def test_merge_tip(given, folders, busy, when, then):
    w = wired(git=given, folders=folders, busy=busy)

    assert no_wait_controller(w).merge_tip(when) == then
