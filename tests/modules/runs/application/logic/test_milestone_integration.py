from pathlib import Path

import pytest

from unlit.modules.runs.application.logic.milestone_integration import (
    check_broken_detail,
    check_repair_detail,
    check_subtask,
    final_verification_failure,
    integrate_resolver_detail,
    integrate_story,
    integrate_subtask,
)
from unlit.modules.runs.domain.models import StoryRun, SubtaskRun
from unlit.modules.runs.domain.steps import SuiteVerdict, WalkEnd

BRANCH = "m7-integrate"
WT = Path("/w/repo/.claude/worktrees/m7-integrate")
TIP = "m7/task-task-bbbb0001-bbbb0001"
RED = "verification failed: uv run pytest — exit 1 — 1 failed"
MISSING = "no full-suite command is available for this repo, so nothing downstream could verify this subtask"


@pytest.mark.parametrize("given, status", [
    pytest.param((), "started", id="started by default"),
    pytest.param(("done",), "done", id="done"),
    pytest.param(("escalated",), "escalated", id="escalated"),
])
def test_the_integrate_story_is_level_0_on_the_integration_branch(given, status):
    assert integrate_story(BRANCH, *given) == StoryRun(
        card_id="integrate", title="Integrate", level=0, status=status, tip_branch=BRANCH,
    )


def test_the_integrate_subtask_is_the_conflicting_story_on_the_integration_branch():
    assert integrate_subtask("0000000b", BRANCH, "main", WT) == SubtaskRun(
        card_id="0000000b", branch=BRANCH, base_branch="main", status="started", worktree_path=WT,
    )


@pytest.mark.parametrize("end, whole", [
    pytest.param(WalkEnd("escalated", "resolve", "MERGE_HEAD exists"),
                 "the resolver did not finish merging m7/task-task-bbbb0001-bbbb0001 into m7-integrate: phase 'resolve' ended"
                 " escalated (MERGE_HEAD exists). The branch and worktree are left as they are in"
                 " /w/repo/.claude/worktrees/m7-integrate; a human must finish the merge there, then relaunch.",
                 id="an escalated resolver"),
    pytest.param(WalkEnd("stopped", "verify", "stopped before verify"),
                 "the resolver did not finish merging m7/task-task-bbbb0001-bbbb0001 into m7-integrate: phase 'verify' ended"
                 " stopped (stopped before verify). The branch and worktree are left as they are in"
                 " /w/repo/.claude/worktrees/m7-integrate; a human must finish the merge there, then relaunch.",
                 id="a stopped resolver"),
    pytest.param(WalkEnd("escalated"),
                 "the resolver did not finish merging m7/task-task-bbbb0001-bbbb0001 into m7-integrate: phase None ended"
                 " escalated (None). The branch and worktree are left as they are in /w/repo/.claude/worktrees/m7-integrate;"
                 " a human must finish the merge there, then relaunch.",
                 id="an escalation with no phase and no detail"),
])
def test_the_integrate_resolver_detail_is_whole(end, whole):
    assert integrate_resolver_detail(TIP, BRANCH, WT, end) == whole


@pytest.mark.parametrize("verdict, then", [
    pytest.param(SuiteVerdict("verified"), None, id="verified passes"),
    pytest.param(SuiteVerdict("missing", MISSING), MISSING, id="missing is the verdict's detail alone"),
    pytest.param(SuiteVerdict("failed", RED),
                 f"the integrated branch failed its final verification in /w/repo/.claude/worktrees/m7-integrate: {RED}",
                 id="failed names the worktree"),
    pytest.param(SuiteVerdict("stopped", "waited"),
                 "the final verification of the integrated branch in /w/repo/.claude/worktrees/m7-integrate was stopped"
                 " before it ran: waited",
                 id="stopped names the worktree"),
])
def test_final_verification_failure(verdict, then):
    assert final_verification_failure(WT, verdict) == then


def test_the_check_subtask_is_card_check_on_the_integration_branch():
    assert check_subtask(BRANCH, "main", WT) == SubtaskRun(
        card_id="check", branch=BRANCH, base_branch="main", status="started", worktree_path=WT,
    )


def test_the_check_broken_detail_is_whole():
    assert check_broken_detail(WT, "checker: command not found") == (
        "the check of the integrated branch could not run in /w/repo/.claude/worktrees/m7-integrate:"
        " checker: command not found"
    )


@pytest.mark.parametrize("end, whole", [
    pytest.param(WalkEnd("escalated", "recheck", "1 finding(s) from the check"),
                 "the fixer did not clear the check of m7-integrate: phase 'recheck' ended escalated"
                 " (1 finding(s) from the check). The branch and worktree are left as they are in"
                 " /w/repo/.claude/worktrees/m7-integrate; a human must fix what the check reports there and commit the"
                 " fix, then resume the run.",
                 id="an escalated repair"),
    pytest.param(WalkEnd("stopped", "fix", "stopped before fix"),
                 "the fixer did not clear the check of m7-integrate: phase 'fix' ended stopped (stopped before fix)."
                 " The branch and worktree are left as they are in /w/repo/.claude/worktrees/m7-integrate; a human must"
                 " fix what the check reports there and commit the fix, then resume the run.",
                 id="a stopped repair"),
    pytest.param(WalkEnd("stopped"),
                 "the fixer did not clear the check of m7-integrate: phase None ended stopped (None). The branch and"
                 " worktree are left as they are in /w/repo/.claude/worktrees/m7-integrate; a human must fix what the"
                 " check reports there and commit the fix, then resume the run.",
                 id="a bare stopped end"),
])
def test_the_check_repair_detail_is_whole(end, whole):
    assert check_repair_detail(BRANCH, WT, end) == whole
