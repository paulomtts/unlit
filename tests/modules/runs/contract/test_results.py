"""Contract: what comes back from starting a run."""

import dataclasses
from pathlib import Path
from typing import get_args

import pytest

from unlit.modules.runs.contract import (
    BlockerCycle,
    BoardFailed,
    CancelResult,
    CheckpointMismatched,
    Claimed,
    ControlRefused,
    ControlRequested,
    MilestoneBlockers,
    MilestoneNotFound,
    ParentlessCard,
    PauseResult,
    RecordedSettings,
    RecordsRefused,
    RepositoryBusy,
    ResetRefused,
    ResetResult,
    ResumeRefused,
    ResumeResult,
    RunDetached,
    RunFlagRefused,
    RunIsLive,
    RunPreviewed,
    RunRefused,
    RunReported,
    RunReset,
    RunResult,
    RunResumed,
    RunSettled,
    SettleRefused,
    SettleResult,
    SiblingsUnordered,
    StoryBlocked,
    StoryNotFound,
    WalkFailed,
    WorkflowStepFailed,
)


@pytest.mark.parametrize("make", [
    pytest.param(lambda: RunReported({"ok": False, "board": True, "levels": [], "milestones": []}), id="a report"),
    pytest.param(lambda: RunDetached({"run_id": "r1", "pid": 4242, "log": "/data/runs/r1/run.log", "detached": True}),
                 id="a detached run"),
    pytest.param(lambda: RunPreviewed({"board": True, "max_concurrent": 4, "levels": []}), id="a previewed run"),
    pytest.param(lambda: StoryNotFound("m"), id="an unknown story"),
    pytest.param(lambda: StoryBlocked("s1", ("s0",), "m"), id="a blocked story"),
    pytest.param(lambda: MilestoneNotFound("m"), id="an unknown milestone"),
    pytest.param(lambda: SiblingsUnordered("m"), id="unordered siblings"),
    pytest.param(lambda: BlockerCycle("m"), id="a blocker cycle"),
    pytest.param(lambda: MilestoneBlockers("m"), id="too many blockers"),
    pytest.param(lambda: RunRefused("m"), id="a refused input"),
    pytest.param(lambda: ParentlessCard("m"), id="a parentless card"),
    pytest.param(lambda: Claimed("card:c1", "r1", "m"), id="a claim"),
    pytest.param(lambda: RunIsLive("r1", "m"), id="a live run"),
    pytest.param(lambda: BoardFailed("m", "LockTimeoutError"), id="a board failure"),
    pytest.param(lambda: RecordsRefused("StoreBusyError", "m"), id="a refused store"),
    pytest.param(lambda: RepositoryBusy("/abs/repo", "m"), id="a busy repository"),
    pytest.param(lambda: WorkflowStepFailed("m"), id="a failed step"),
    pytest.param(lambda: WalkFailed("m"), id="a failed walk"),
    pytest.param(lambda: CheckpointMismatched("m"), id="a mismatched checkpoint"),
])
def test_run_result_variants_compare_by_value(make):
    assert make() == make()


def test_run_results_differ_by_any_field():
    assert [
        RunReported({"ok": True}) != RunReported({"ok": False}),
        RunDetached({"pid": 1}) != RunDetached({"pid": 2}),
        RunDetached({"pid": 1}) != RunReported({"pid": 1}),
        RunPreviewed({"levels": []}) != RunPreviewed({"levels": [{"level": 0}]}),
        RunPreviewed({"levels": []}) != RunReported({"levels": []}),
        StoryNotFound("a") != StoryNotFound("b"),
        StoryBlocked("s1", ("s0",), "m") != StoryBlocked("s2", ("s0",), "m"),
        StoryBlocked("s1", ("s0",), "m") != StoryBlocked("s1", ("s9",), "m"),
        StoryBlocked("s1", ("s0",), "m") != StoryBlocked("s1", ("s0",), "n"),
        MilestoneNotFound("a") != MilestoneNotFound("b"),
        SiblingsUnordered("a") != SiblingsUnordered("b"),
        BlockerCycle("a") != BlockerCycle("b"),
        MilestoneBlockers("a") != MilestoneBlockers("b"),
        RunRefused("a") != RunRefused("b"),
        RunRefused("a") != RunRefused("a", "BoardLogExistsError"),
        ParentlessCard("a") != ParentlessCard("b"),
        Claimed("card:c1", "r1", "m") != Claimed("card:c2", "r1", "m"),
        Claimed("card:c1", "r1", "m") != Claimed("card:c1", "r2", "m"),
        Claimed("card:c1", "r1", "m") != Claimed("card:c1", "r1", "n"),
        RunIsLive("r1", "m") != RunIsLive("r2", "m"),
        RunIsLive("r1", "m") != RunIsLive("r1", "n"),
        BoardFailed("m", None) != BoardFailed("n", None),
        BoardFailed("m", None) != BoardFailed("m", "LockTimeoutError"),
        RecordsRefused("StoreBusyError", "m") != RecordsRefused("NoRunOpenError", "m"),
        RecordsRefused("StoreBusyError", "m") != RecordsRefused("StoreBusyError", "n"),
        RepositoryBusy("/a", "m") != RepositoryBusy("/b", "m"),
        RepositoryBusy("/a", "m") != RepositoryBusy("/a", "n"),
        WorkflowStepFailed("a") != WorkflowStepFailed("b"),
        WalkFailed("a") != WalkFailed("b"),
        CheckpointMismatched("a") != CheckpointMismatched("b"),
    ] == [True] * 30


def test_a_detached_run_is_a_run_result():
    assert RunDetached in get_args(RunResult)


def test_a_previewed_run_is_a_run_result():
    assert RunPreviewed in get_args(RunResult)


def test_the_control_results_are_frozen_and_compare_by_value():
    with pytest.raises(dataclasses.FrozenInstanceError):
        ControlRefused("NotRunningError", "m").kind = "DeadRunError"

    assert [
        ControlRequested({"run_id": "r1"}) == ControlRequested({"run_id": "r1"}),
        ControlRequested({"run_id": "r1"}) != ControlRequested({"run_id": "r2"}),
        ControlRefused("NotRunningError", "m") == ControlRefused("NotRunningError", "m"),
        ControlRefused("NotRunningError", "m") != ControlRefused("DeadRunError", "m"),
        ControlRefused("NotRunningError", "m") != ControlRefused("NotRunningError", "n"),
    ] == [True] * 5


def test_a_pause_or_a_cancel_is_requested_or_refused():
    assert (set(get_args(PauseResult)), set(get_args(CancelResult))) == ({ControlRequested, ControlRefused},) * 2


def test_the_reset_results_are_frozen_and_compare_by_value():
    with pytest.raises(dataclasses.FrozenInstanceError):
        ResetRefused("NotResettableError", "m").kind = "UnknownRunError"

    assert [
        RunReset({"run_id": "r1"}) == RunReset({"run_id": "r1"}),
        RunReset({"run_id": "r1"}) != RunReset({"run_id": "r2"}),
        ResetRefused("NotResettableError", "m") == ResetRefused("NotResettableError", "m"),
        ResetRefused("NotResettableError", "m") != ResetRefused("UnknownRunError", "m"),
        ResetRefused("NotResettableError", "m") != ResetRefused("NotResettableError", "n"),
        ResetRefused("NotResettableError", "m") != ControlRefused("NotResettableError", "m"),
    ] == [True] * 6


def test_a_reset_is_done_or_refused():
    assert set(get_args(ResetResult)) == {RunReset, ResetRefused}


def test_the_resume_results_are_frozen_and_compare_by_value():
    with pytest.raises(dataclasses.FrozenInstanceError):
        ResumeRefused("NotResumableError", "m").kind = "UnknownRunError"

    assert [
        RunResumed({"run_id": "r1"}) == RunResumed({"run_id": "r1"}),
        RunResumed({"run_id": "r1"}) != RunResumed({"run_id": "r2"}),
        ResumeRefused("NotResumableError", "m") == ResumeRefused("NotResumableError", "m"),
        ResumeRefused("NotResumableError", "m") != ResumeRefused("UnknownRunError", "m"),
        ResumeRefused("NotResumableError", "m") != ResumeRefused("NotResumableError", "n"),
        ResumeRefused("NotResumableError", "m") != ResetRefused("NotResumableError", "m"),
    ] == [True] * 6


def test_a_resume_is_resumed_or_refused():
    assert set(get_args(ResumeResult)) == {RunResumed, ResumeRefused, RunFlagRefused}


def test_the_settle_results_are_frozen_and_compare_by_value():
    settled = RunSettled(Path("/r"), RecordedSettings(), "main")

    with pytest.raises(dataclasses.FrozenInstanceError):
        RunFlagRefused("'--board' / '--card'", "m").option = "x"

    assert ([field.name for field in dataclasses.fields(RunSettled)], settled.launcher, settled.isolation_warning) == (
        ["root", "settings", "base_branch", "launcher", "isolation_warning"], None, None,
    )
    assert [
        settled == RunSettled(Path("/r"), RecordedSettings(), "main"),
        settled != RunSettled(Path("/s"), RecordedSettings(), "main"),
        settled != RunSettled(Path("/r"), RecordedSettings(max_concurrent=2), "main"),
        settled != RunSettled(Path("/r"), RecordedSettings(), "trunk"),
        settled != RunSettled(Path("/r"), RecordedSettings(), "main", "bwrap"),
        settled != RunSettled(Path("/r"), RecordedSettings(), "main", None, "weak"),
        RunFlagRefused("a", "m") == RunFlagRefused("a", "m"),
        RunFlagRefused("a", "m") != RunFlagRefused("b", "m"),
        RunFlagRefused("a", "m") != RunFlagRefused("a", "n"),
        SettleRefused("RepoDirError", "m") == SettleRefused("RepoDirError", "m"),
        SettleRefused("RepoDirError", "m") != SettleRefused("InvalidProfileError", "m"),
        SettleRefused("RepoDirError", "m") != ResumeRefused("RepoDirError", "m"),
    ] == [True] * 12


def test_a_settle_is_settled_or_refused():
    assert set(get_args(SettleResult)) == {RunSettled, RunFlagRefused, SettleRefused}


def test_a_refused_run_names_value_error_unless_told_otherwise():
    assert ([field.name for field in dataclasses.fields(RunRefused)], RunRefused("m").kind) == (
        ["message", "kind"], "ValueError",
    )
