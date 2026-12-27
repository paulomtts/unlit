import dataclasses
from typing import get_args

import pytest

from unlit.modules.runs.domain.steps import CheckVerdict, SubtaskDrive, SuiteVerdict, TipMerge, WalkEnd, WalkStatus


@pytest.mark.parametrize("value, same, field", [
    pytest.param(TipMerge(conflict=True, files=("a.py",), already_merged=False), TipMerge(True, False, ("a.py",)), "conflict",
                 id="a tip merge"),
    pytest.param(SuiteVerdict(kind="failed", detail="red"), SuiteVerdict("failed", "red"), "kind", id="a suite verdict"),
    pytest.param(WalkEnd(status="escalated", failed_phase="resolve", detail="gave up"), WalkEnd("escalated", "resolve", "gave up"),
                 "status", id="a walk end"),
    pytest.param(SubtaskDrive(status="stopped", before_phase="verify", results={"plan": "ok"}, warnings=("w1",)),
                 SubtaskDrive("stopped", None, None, "verify", None, {"plan": "ok"}, ("w1",)), "status", id="a subtask drive"),
    pytest.param(CheckVerdict(kind="findings", report={"clean": False}, detail=""), CheckVerdict("findings", {"clean": False}),
                 "kind", id="a check verdict"),
])
def test_each_step_value_is_frozen_and_compares_by_value(value, same, field):
    assert value == same
    with pytest.raises(dataclasses.FrozenInstanceError):
        setattr(value, field, None)


def test_the_defaults():
    drive, other = SubtaskDrive("done"), SubtaskDrive("done")
    assert (SuiteVerdict("verified").detail, WalkEnd("done").failed_phase, WalkEnd("done").detail) == ("", None, None)
    assert (drive.failed_phase, drive.detail, drive.before_phase, drive.resumed_at, drive.results, drive.warnings) == (
        None, None, None, None, {}, (),
    )
    assert drive.results is not other.results


def test_a_drive_s_skipped_phases_default_to_empty_and_take_part_in_equality():
    plain = SubtaskDrive("done")
    skipped = SubtaskDrive("done", skipped=("plan", "plan_check"))
    positional = SubtaskDrive("stopped", None, None, "verify", None, {"plan": "ok"}, ("w1",))

    assert (
        plain.skipped, skipped.skipped, plain == skipped,
        positional.before_phase, positional.results, positional.warnings, positional.skipped,
    ) == ((), ("plan", "plan_check"), False, "verify", {"plan": "ok"}, ("w1",), ())


def test_a_check_verdict_s_defaults():
    verdict = CheckVerdict("clean")

    assert (verdict.kind, verdict.report, verdict.detail) == ("clean", None, "")


def test_a_walk_ends_done_escalated_or_stopped():
    assert get_args(WalkStatus) == ("done", "escalated", "stopped")
