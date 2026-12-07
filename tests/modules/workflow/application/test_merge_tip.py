"""Integration: merging a story tip into the integration branch, answered as a result through the controller."""

from pathlib import Path

import pytest

from tests.fakes.fake_files import FakeFiles
from tests.modules.workflow.application.helpers import step_parts
from tests.modules.workflow.application.services.integrate_answers import (
    CONFLICT_MESSAGE,
    INTEGRATION,
    MERGE_HEAD_SHA,
    MERGED,
    TIP,
    TIP_B,
    absent,
    ancestry,
    merge,
    merge_head,
    registered,
    unmerged,
    unregistered,
)
from tests.modules.workflow.application.services.worktree_answers import BASE, REPO, WT
from unlit.modules.workflow.contract import GitFailed, MergeInProgress, MergeTip, RepositoryBusy, StepRefused, TipMerged
from unlit.modules.workflow.domain.errors import GitError, MergeInProgressError

ON_DISK = [Path(REPO)]
CHECKED_OUT = [Path(REPO), Path(WT)]
BUSY_MESSAGE = f"the git lock of {REPO} is held by another holder"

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
    assert step_parts(given, FakeFiles(folders=folders), busy).controller.merge_tip(when) == then
