"""Contract: what a caller sends to start a run."""

import dataclasses
from pathlib import Path

import pytest

from unlit.modules.runs.contract import (
    CancelRun,
    PauseRun,
    ResetRun,
    ResumeRun,
    RunBoard,
    RunCard,
    RunMilestone,
    RunStory,
    SettleRun,
    StartRun,
)

FIELDS = ["target", "root", "base_branch", "commands", "allow_no_verification", "launcher", "isolation_warning",
          "harness_timeout", "harness_timeouts", "detach", "dry_run", "max_limit_wait_hours", "checks", "task_edits"]


def test_start_run_defaults_and_field_order():
    first, second = StartRun(RunCard("c1", "m1"), Path("/abs/repo"), "main"), StartRun(RunCard("c1", "m1"), Path("/abs/repo"), "main")

    assert [each.name for each in dataclasses.fields(StartRun)] == FIELDS
    assert (first.commands, first.allow_no_verification, first.launcher, first.isolation_warning, first.harness_timeout,
            first.harness_timeouts, first.detach, first.dry_run, first.max_limit_wait_hours, first.checks,
            first.task_edits) == (
        (), False, None, None, None, {}, False, False, 0.0, None, None,
    )
    assert first.harness_timeouts is not second.harness_timeouts


def test_the_bounded_targets_default_to_one_lane_and_the_board_to_no_prefix():
    assert (RunMilestone("m", "m1").max_concurrent, dataclasses.astuple(RunBoard())) == (1, (None, 1))


@pytest.mark.parametrize("make", [
    pytest.param(lambda: RunCard("c1", "m1"), id="a card"),
    pytest.param(lambda: RunStory("Story 1", "m1"), id="a story"),
    pytest.param(lambda: RunMilestone("Milestone 3", "m3", 2), id="a milestone"),
    pytest.param(lambda: RunBoard("sprint9", 2), id="the board"),
    pytest.param(lambda: StartRun(RunStory("s", "m1"), Path("/abs/repo"), "main", ("uv run pytest",), True, "bwrap",
                                  "bwrap is old", 600.0, {"review": 900.0}), id="a start with every value"),
])
def test_a_command_compares_by_value(make):
    assert make() == make()


def test_commands_differ_by_any_field():
    start = StartRun(RunCard("c1", "m1"), Path("/abs/repo"), "main")

    assert [
        RunCard("c1", "m1") != RunCard("c2", "m1"),
        RunCard("c1", "m1") != RunCard("c1", "m2"),
        RunStory("s", "m1") != RunStory("t", "m1"),
        RunMilestone("m", "m1") != RunMilestone("m", "m1", 2),
        RunBoard() != RunBoard(max_concurrent=2),
        RunBoard() != RunBoard("sprint9"),
        start != dataclasses.replace(start, base_branch="trunk"),
        start != dataclasses.replace(start, commands=("uv run pytest",)),
        start != dataclasses.replace(start, harness_timeouts={"review": 900.0}),
        start != dataclasses.replace(start, detach=True),
        start != dataclasses.replace(start, dry_run=True),
        start != dataclasses.replace(start, max_limit_wait_hours=1.0),
    ] == [True] * 12


def test_the_control_commands_are_frozen_and_compare_by_value():
    pause, cancel = PauseRun("r1", Path(".")), CancelRun("r1", Path("."))

    with pytest.raises(dataclasses.FrozenInstanceError):
        pause.run_id = "r2"

    assert [
        pause == PauseRun("r1", Path(".")),
        cancel == CancelRun("r1", Path(".")),
        pause != PauseRun("r2", Path(".")),
        pause != PauseRun("r1", Path("rel/dir")),
        cancel != CancelRun("r2", Path(".")),
        cancel != CancelRun("r1", Path("rel/dir")),
        pause != cancel,
    ] == [True] * 7


def test_the_reset_command_is_frozen_and_compares_by_value():
    reset = ResetRun("r1", Path("."))

    with pytest.raises(dataclasses.FrozenInstanceError):
        reset.run_id = "r2"

    assert [
        reset == ResetRun("r1", Path(".")),
        reset != ResetRun("r2", Path(".")),
        reset != ResetRun("r1", Path("rel/dir")),
        reset != CancelRun("r1", Path(".")),
    ] == [True] * 4


RESUME_FIELDS = [
    "run_id", "repo_dir", "verify", "allow_no_verification", "isolation", "harness_timeouts", "verify_from_env",
    "verify_json", "max_concurrent", "max_limit_wait_hours", "detach",
]


def test_the_resume_command_is_frozen_and_compares_by_value():
    resume = ResumeRun("r1", Path("."))

    with pytest.raises(dataclasses.FrozenInstanceError):
        resume.run_id = "r2"

    assert [each.name for each in dataclasses.fields(ResumeRun)] == RESUME_FIELDS
    assert [
        (resume.verify, resume.allow_no_verification, resume.isolation, resume.harness_timeouts, resume.verify_from_env,
         resume.verify_json, resume.max_concurrent, resume.max_limit_wait_hours) == ((), False, None, (), False, None,
                                                                                    None, None),
        resume == ResumeRun("r1", Path(".")),
        resume != ResumeRun("r2", Path(".")),
        resume != ResumeRun("r1", Path("."), verify=("x",)),
        resume != ResumeRun("r1", Path("."), allow_no_verification=True),
        resume != ResumeRun("r1", Path("."), isolation="none"),
        resume != ResumeRun("r1", Path("."), harness_timeouts=("600",)),
        resume != ResumeRun("r1", Path("."), verify_from_env=True),
        resume != ResumeRun("r1", Path("."), verify_json="[]"),
        resume != ResumeRun("r1", Path("."), max_concurrent=4),
        resume != ResumeRun("r1", Path("."), max_limit_wait_hours=8.0),
        resume != ResetRun("r1", Path(".")),
    ] == [True] * 12


def test_the_verify_json_never_shows_in_the_resume_command_s_repr():
    resume = ResumeRun("r1", Path("."), verify_from_env=True, verify_json='["SECRET"]')

    assert ("SECRET" in repr(resume), resume.verify_json) == (False, '["SECRET"]')


SETTLE_FIELDS = [
    "repo_dir", "card", "milestone", "story", "board", "branch_prefix", "dry_run", "detach", "max_concurrent",
    "base_branch", "isolation", "verify", "verify_from_env", "verify_json", "harness_timeouts", "max_limit_wait_hours",
    "workflow",
]


def test_the_settle_command_defaults_and_field_order():
    settle = SettleRun(Path("rel/repo"))

    with pytest.raises(dataclasses.FrozenInstanceError):
        settle.card = "c1"

    assert ([each.name for each in dataclasses.fields(SettleRun)], dataclasses.astuple(settle)) == (
        SETTLE_FIELDS,
        (Path("rel/repo"), None, None, None, False, None, False, False, None, None, None, (), False, None, (), None, None),
    )


def test_the_verify_json_never_shows_in_the_settle_command_s_repr():
    settle = SettleRun(Path("."), verify_from_env=True, verify_json='["SECRET"]')

    assert ("SECRET" in repr(settle), settle.verify_json, settle == SettleRun(Path("."), verify_from_env=True)) == (
        False, '["SECRET"]', False,
    )
