from pathlib import Path

import pytest

from unlit.modules.runs.application.logic.merged_base import (
    MERGE_HEAD,
    RESUMED_LABEL,
    bases_story,
    commit_of,
    is_already_merged,
    missing_tips_detail,
    no_resolver_detail,
    no_resume_resolver_detail,
    no_tips_message,
    not_a_commit_message,
    resolver_card_id,
    resolver_context,
    resolver_detail,
    resolver_subtask,
    stopped_detail,
    unfinished_merge_detail,
    verdict_failure,
    walk_failure,
)
from unlit.modules.runs.domain.models import StoryRun, SubtaskRun
from unlit.modules.runs.domain.steps import SuiteVerdict, TipMerge, WalkEnd

BRANCH = "m7/base-s9"
WT = Path("/w/repo/.claude/worktrees/m7/base-s9")
ESCALATED = WalkEnd("escalated", "resolve", "the resolver gave up")
STOPPED = WalkEnd("stopped", None, "stopped before verify")
ESCALATED_TEXT = (
    "the resolver did not finish merging m7/b into the merged base m7/base-s9: phase 'resolve' ended escalated (the"
    " resolver gave up). The branch and worktree are left as they are in /w/repo/.claude/worktrees/m7/base-s9; a human"
    " must finish the merge there, then relaunch."
)
STOPPED_TEXT = (
    "the resolver merging m7/b into the merged base m7/base-s9 was stopped (stopped before verify). The branch and"
    " worktree are left as they are in /w/repo/.claude/worktrees/m7/base-s9, with a parked checkpoint to continue from."
)
RED = "verification failed: uv run pytest — exit 1 — 1 failed"
HELD = TipMerge(conflict=False, files=(), already_merged=True)
CLEAN = TipMerge(conflict=False, files=(), already_merged=False)


def test_the_resolver_card_is_base_and_the_story_id():
    assert resolver_card_id("1c61cb95") == "base-1c61cb95"


def test_the_bases_story_is_recorded_started_at_level_0():
    assert bases_story() == StoryRun(card_id="bases", title="Merged bases", level=0, status="started")


def test_the_resolver_subtask_is_started_on_the_base_in_its_worktree():
    assert resolver_subtask("s9", BRANCH, "m7/a", WT) == SubtaskRun(
        card_id="base-s9", branch=BRANCH, base_branch="m7/a", status="started", worktree_path=WT,
    )


@pytest.mark.parametrize("allow", [
    pytest.param(False, id="no opt-out"),
    pytest.param(True, id="opted out"),
])
def test_the_resolver_context_names_the_tip_and_files_then_the_gate(allow):
    context = resolver_context("m7/b", ("src/app.py", "README.md"), ("uv run pytest",), allow)
    assert (context, list(context)) == (
        {
            "merge_tip": "m7/b", "conflict_files": ["src/app.py", "README.md"], "suite_cmds": ["uv run pytest"],
            "allow_no_verification": allow, "caller_provided": False, "provided_verification": None,
        },
        ["merge_tip", "conflict_files", "suite_cmds", "allow_no_verification", "caller_provided", "provided_verification"],
    )


def test_the_refs_a_resume_reads():
    assert (MERGE_HEAD, commit_of("m7/b"), RESUMED_LABEL) == ("MERGE_HEAD", "m7/b^{commit}", "the tip it was resolving")


@pytest.mark.parametrize("text, whole", [
    pytest.param(no_tips_message(BRANCH), "bases.build needs at least one blocker tip to build m7/base-s9, got none",
                 id="no tips"),
    pytest.param(missing_tips_detail(BRANCH, ["m7/a", "m7/b"], Path("/w/repo")),
                 "cannot build the merged base m7/base-s9: blocker tip m7/a, m7/b does not exist in /w/repo",
                 id="missing tips"),
    pytest.param(not_a_commit_message("m7/b", WT), "m7/b does not name a commit in /w/repo/.claude/worktrees/m7/base-s9",
                 id="a tip that names no commit"),
    pytest.param(no_resume_resolver_detail(BRANCH, WT),
                 "cannot continue the resolver of the merged base m7/base-s9: no resolver is available; the worktree is left"
                 " as it is in /w/repo/.claude/worktrees/m7/base-s9",
                 id="a resume with no resolver"),
    pytest.param(unfinished_merge_detail(BRANCH, "a merge is already in progress in /w/wt"),
                 "cannot build the merged base m7/base-s9: a merge is already in progress in /w/wt",
                 id="an unfinished merge"),
    pytest.param(no_resolver_detail("m7/b", BRANCH, ("src/app.py", "README.md"), WT),
                 "conflict merging m7/b into the merged base m7/base-s9 (src/app.py, README.md): no resolver is available,"
                 " so the merge is left in progress in /w/repo/.claude/worktrees/m7/base-s9 for a human",
                 id="a conflict with no resolver"),
    pytest.param(resolver_detail("m7/b", BRANCH, WT, ESCALATED), ESCALATED_TEXT, id="an escalated resolver"),
    pytest.param(resolver_detail("m7/b", BRANCH, WT, WalkEnd("escalated")),
                 "the resolver did not finish merging m7/b into the merged base m7/base-s9: phase None ended escalated"
                 " (None). The branch and worktree are left as they are in /w/repo/.claude/worktrees/m7/base-s9; a human"
                 " must finish the merge there, then relaunch.",
                 id="an escalation with no phase and no detail"),
    pytest.param(stopped_detail("m7/b", BRANCH, WT, STOPPED), STOPPED_TEXT, id="a stopped resolver"),
])
def test_each_text_is_whole(text, whole):
    assert text == whole


@pytest.mark.parametrize("end, then", [
    pytest.param(WalkEnd("done"), None, id="done passes"),
    pytest.param(ESCALATED, (ESCALATED_TEXT, False), id="escalated fails the base"),
    pytest.param(STOPPED, (STOPPED_TEXT, True), id="stopped parks the base"),
])
def test_walk_failure(end, then):
    failure = walk_failure("m7/b", BRANCH, WT, end)
    assert (None if failure is None else (failure.detail, failure.stopped)) == then


@pytest.mark.parametrize("verdict, then", [
    pytest.param(SuiteVerdict("verified"), None, id="verified passes"),
    pytest.param(SuiteVerdict("missing", "none given"), ("the merged base m7/base-s9 has no verification: none given", False),
                 id="missing fails the base"),
    pytest.param(SuiteVerdict("failed", RED),
                 (f"the merged base m7/base-s9 failed its verification in /w/repo/.claude/worktrees/m7/base-s9: {RED}", False),
                 id="failed fails the base naming the worktree"),
    pytest.param(SuiteVerdict("stopped", "waited"),
                 ("the verification of the merged base m7/base-s9 in /w/repo/.claude/worktrees/m7/base-s9 was stopped"
                  " before it ran: waited", True),
                 id="stopped parks the base naming the worktree"),
])
def test_verdict_failure(verdict, then):
    failure = verdict_failure(BRANCH, WT, verdict)
    assert (None if failure is None else (failure.detail, failure.stopped)) == then


@pytest.mark.parametrize("merge, resolved, then", [
    pytest.param(HELD, (), True, id="already merged and not resolved"),
    pytest.param(HELD, ("m7/b",), False, id="already merged but resolved by this build"),
    pytest.param(CLEAN, (), False, id="merged now"),
])
def test_is_already_merged(merge, resolved, then):
    assert is_already_merged(merge, "m7/b", resolved) is then
