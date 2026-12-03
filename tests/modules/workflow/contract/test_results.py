"""Contract: what comes back from walking one subtask."""

import pytest

from unlit.modules.workflow.contract import (
    BoardFailed,
    CardStatusSet,
    CheckpointMismatched,
    GitFailed,
    GitRan,
    MergeInProgress,
    MergeMeasured,
    RefChecked,
    RepositoryBusy,
    RepositoryRefreshed,
    StepRefused,
    SubtaskSummary,
    SubtaskWalked,
    TipMerged,
    WalkBusy,
    WalkRefused,
    WorktreeEnsured,
)


@pytest.mark.parametrize("make", [
    pytest.param(lambda: SubtaskWalked(SubtaskSummary(status="stopped", before_phase="plan")), id="a walked subtask"),
    pytest.param(lambda: WalkRefused("p", "phase 'p': r"), id="a refusal naming a phase"),
    pytest.param(lambda: WalkRefused(None, "r"), id="a refusal naming no phase"),
    pytest.param(lambda: CheckpointMismatched("m"), id="a mismatched checkpoint"),
    pytest.param(lambda: WalkBusy("busy"), id="a busy journal"),
])
def test_walk_subtask_result_variants(make):
    assert make() == make()


def test_results_differ_by_any_field():
    assert (WalkRefused("p", "r") != WalkRefused(None, "r"), WalkBusy("a") != WalkBusy("b"),
            SubtaskWalked(SubtaskSummary()) != SubtaskWalked(SubtaskSummary(status="escalated"))) == (True, True, True)


@pytest.mark.parametrize("make", [
    pytest.param(lambda: StepRefused("check_ref needs a non-empty ref, got ''"), id="a refused step"),
    pytest.param(lambda: GitFailed("no output (argv=['remote'], exit_code=1)", 1), id="a git failure with an exit code"),
    pytest.param(lambda: GitFailed("could not run git: gone (argv=['remote'], exit_code=None)", None),
                 id="a git failure where git could not start"),
    pytest.param(lambda: RepositoryBusy("/abs/repo", "held"), id="a busy repository"),
    pytest.param(lambda: MergeInProgress("/abs/wt", "finish it"), id="a merge in progress"),
    pytest.param(lambda: GitRan("main\n"), id="git ran"),
    pytest.param(lambda: RefChecked(True), id="a ref checked"),
    pytest.param(lambda: RepositoryRefreshed(False), id="a repository refreshed"),
    pytest.param(lambda: WorktreeEnsured("b", "/abs/wt", False, False, True, 0, False), id="a worktree ensured"),
    pytest.param(lambda: TipMerged(True, False, (), "m5/story-a", False, ""), id="a tip merged"),
    pytest.param(lambda: MergeMeasured(True, "UU a.js\n", ("a.js",)), id="a merge measured"),
    pytest.param(lambda: CardStatusSet("c1", "done"), id="a card status set"),
    pytest.param(lambda: BoardFailed("no card with id c1"), id="a board failure"),
])
def test_step_result_variants(make):
    assert make() == make()


def test_step_results_differ_by_any_field():
    ensured = WorktreeEnsured("b", "/abs/wt", False, False, True, 0, False)
    merged = TipMerged(True, False, (), "t", False, "")
    measured = MergeMeasured(True, "UU a.js\n", ("a.js",))

    assert [
        StepRefused("a") != StepRefused("b"),
        GitFailed("m", 1) != GitFailed("m", 128),
        GitFailed("m", None) != GitFailed("n", None),
        RepositoryBusy("/a", "m") != RepositoryBusy("/b", "m"),
        RepositoryBusy("/a", "m") != RepositoryBusy("/a", "n"),
        MergeInProgress("/w", "m") != MergeInProgress("/v", "m"),
        MergeInProgress("/w", "m") != MergeInProgress("/w", "n"),
        GitRan("a\n") != GitRan("a"),
        RefChecked(True) != RefChecked(False),
        RepositoryRefreshed(True) != RepositoryRefreshed(False),
        ensured != WorktreeEnsured("c", "/abs/wt", False, False, True, 0, False),
        ensured != WorktreeEnsured("b", "/abs/vt", False, False, True, 0, False),
        ensured != WorktreeEnsured("b", "/abs/wt", True, False, True, 0, False),
        ensured != WorktreeEnsured("b", "/abs/wt", False, True, True, 0, False),
        ensured != WorktreeEnsured("b", "/abs/wt", False, False, False, 0, False),
        ensured != WorktreeEnsured("b", "/abs/wt", False, False, True, 1, False),
        ensured != WorktreeEnsured("b", "/abs/wt", False, False, True, 0, True),
        merged != TipMerged(False, False, (), "t", False, ""),
        merged != TipMerged(True, True, (), "t", False, ""),
        merged != TipMerged(True, False, ("a.js",), "t", False, ""),
        merged != TipMerged(True, False, (), None, False, ""),
        merged != TipMerged(True, False, (), "t", True, ""),
        merged != TipMerged(True, False, (), "t", False, "d"),
        measured != MergeMeasured(False, "UU a.js\n", ("a.js",)),
        measured != MergeMeasured(True, "", ("a.js",)),
        measured != MergeMeasured(True, "UU a.js\n", ()),
    ] == [True] * 26
