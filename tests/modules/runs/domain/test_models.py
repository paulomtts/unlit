import typing
from datetime import UTC, datetime
from pathlib import Path

import pytest
from pydantic import ValidationError

from unlit.modules.runs.domain.models import Attempt, AttemptStatus, Dispatch, PhaseRun, Status, StoryRun, SubtaskRun


def a_dispatch() -> Dispatch:
    return Dispatch(
        harness="claude",
        model="opus",
        role="coder",
        cwd=Path("/repo/.claude/worktrees/m1/task-add-the-run-state-models-1535b285"),
        prompt_path=Path("/runs/run-1/1535b285/implement.1/prompt.txt"),
        result_path=Path("/runs/run-1/1535b285/implement.1/result.json"),
    )


def test_dispatch_carries_the_six_launch_coordinates():
    dispatch = a_dispatch()
    assert dispatch.harness == "claude"
    assert dispatch.model == "opus"
    assert dispatch.role == "coder"
    assert dispatch.cwd.name == "task-add-the-run-state-models-1535b285"
    assert dispatch.prompt_path.name == "prompt.txt"
    assert dispatch.result_path.name == "result.json"


def test_dispatch_requires_harness_and_role():
    with pytest.raises(ValidationError) as excinfo:
        Dispatch(
            model="opus",
            cwd=Path("/repo/wt"),
            prompt_path=Path("/runs/run-1/1535b285/implement.1/prompt.txt"),
            result_path=Path("/runs/run-1/1535b285/implement.1/result.json"),
        )
    message = str(excinfo.value)
    assert "harness" in message
    assert "role" in message


def test_dispatch_carries_an_explicit_timeout():
    dispatch = Dispatch(
        harness="claude",
        model="opus",
        role="coder",
        cwd=Path("/repo/wt"),
        prompt_path=Path("/runs/run-1/1535b285/implement.1/prompt.txt"),
        result_path=Path("/runs/run-1/1535b285/implement.1/result.json"),
        timeout=90.0,
    )
    assert dispatch.timeout == 90.0


def test_dispatch_defaults_its_timeout_so_older_journal_lines_still_load():
    payload = a_dispatch().model_dump(mode="json")
    del payload["timeout"]
    restored = Dispatch.model_validate(payload)
    assert restored.timeout == 1800.0


@pytest.mark.parametrize("bad", [
    pytest.param(0, id="a zero timeout is rejected"),
    pytest.param(-1.0, id="a negative timeout is rejected"),
    pytest.param(float("inf"), id="an infinite timeout is rejected"),
    pytest.param(float("nan"), id="a nan timeout is rejected"),
])
def test_dispatch_rejects_a_useless_timeout(bad):
    with pytest.raises(ValidationError) as excinfo:
        Dispatch(
            harness="claude",
            model="opus",
            role="coder",
            cwd=Path("/repo/wt"),
            prompt_path=Path("/runs/run-1/1535b285/implement.1/prompt.txt"),
            result_path=Path("/runs/run-1/1535b285/implement.1/result.json"),
            timeout=bad,
        )
    assert [error["loc"] for error in excinfo.value.errors()] == [("timeout",)]


def test_attempt_in_flight_has_no_terminal_fields():
    attempt = Attempt(n=1, dispatch=a_dispatch())
    assert attempt.status == "started"
    assert attempt.exit_code is None
    assert attempt.duration is None
    assert attempt.stdout_path is None


def test_attempt_records_a_finished_outcome():
    attempt = Attempt(
        n=2,
        dispatch=a_dispatch(),
        status="ok",
        exit_code=0,
        duration=12.5,
        prompt_path=Path("/runs/run-1/1535b285/implement.2/prompt.txt"),
        result_path=Path("/runs/run-1/1535b285/implement.2/result.json"),
        stdout_path=Path("/runs/run-1/1535b285/implement.2/stdout.log"),
    )
    assert attempt.n == 2
    assert attempt.status == "ok"
    assert attempt.stdout_path.name == "stdout.log"


def test_attempt_requires_n_and_dispatch():
    with pytest.raises(ValidationError) as excinfo:
        Attempt()
    assert {error["loc"] for error in excinfo.value.errors()} == {("n",), ("dispatch",)}


def test_attempt_rejects_a_non_numeric_n():
    with pytest.raises(ValidationError) as excinfo:
        Attempt(n="first", dispatch=a_dispatch())
    assert [error["loc"] for error in excinfo.value.errors()] == [("n",)]


def test_attempt_rejects_a_bool_n():
    with pytest.raises(ValidationError):
        Attempt(n=True, dispatch=a_dispatch())


@pytest.mark.parametrize("bad", [
    pytest.param(0, id="attempt zero is rejected"),
    pytest.param(-1, id="a negative attempt number is rejected"),
])
def test_attempt_numbers_start_at_one(bad):
    with pytest.raises(ValidationError):
        Attempt(n=bad, dispatch=a_dispatch())


def test_attempt_rejects_a_negative_duration():
    with pytest.raises(ValidationError) as excinfo:
        Attempt(n=1, dispatch=a_dispatch(), duration=-5.0)
    assert [error["loc"] for error in excinfo.value.errors()] == [("duration",)]


@pytest.mark.parametrize("bad", [
    pytest.param(float("nan"), id="a nan duration is rejected"),
    pytest.param(float("inf"), id="an infinite duration is rejected"),
])
def test_attempt_rejects_a_nan_or_infinite_duration(bad):
    with pytest.raises(ValidationError):
        Attempt(n=1, dispatch=a_dispatch(), duration=bad)


def test_attempt_keeps_a_signal_exit_code():
    attempt = Attempt(n=1, dispatch=a_dispatch(), status="harness_error", exit_code=-9)
    assert attempt.exit_code == -9


def test_attempt_rejects_an_unknown_status_naming_the_allowed_set():
    with pytest.raises(ValidationError) as excinfo:
        Attempt(n=1, dispatch=a_dispatch(), status="finished")
    message = str(excinfo.value)
    for allowed in ("started", "ok", "schema_invalid", "gate_failed", "harness_error"):
        assert allowed in message


def test_attempt_carries_exactly_eight_fields_and_no_usage():
    assert set(Attempt.model_fields) == {
        "n",
        "dispatch",
        "status",
        "exit_code",
        "duration",
        "prompt_path",
        "result_path",
        "stdout_path",
    }


@pytest.mark.parametrize("retired", [
    pytest.param("tokens_in", id="a tokens_in key is rejected"),
    pytest.param("tokens_out", id="a tokens_out key is rejected"),
    pytest.param("cost", id="a cost key is rejected"),
])
def test_attempt_itself_still_forbids_a_retired_usage_key(retired):
    payload = Attempt(n=1, dispatch=a_dispatch()).model_dump(mode="json")
    payload[retired] = None

    with pytest.raises(ValidationError) as excinfo:
        Attempt.model_validate(payload)

    assert [error["loc"] for error in excinfo.value.errors()] == [(retired,)]


def test_phase_in_flight_has_no_end_time():
    phase = PhaseRun(
        name="implement",
        kind="agent",
        status="started",
        started_at=datetime(2026, 9, 23, 10, 0, tzinfo=UTC),
        attempts=[Attempt(n=1, dispatch=a_dispatch())],
    )
    assert phase.ended_at is None
    assert phase.attempts[0].status == "started"
    assert phase.attempts[0].exit_code is None


def test_phase_defaults_to_pending_with_no_attempts():
    phase = PhaseRun(name="verify", kind="deterministic")
    assert phase.status == "pending"
    assert phase.started_at is None
    assert phase.ended_at is None
    assert phase.attempts == []


def test_phase_rejects_an_unknown_status_naming_the_allowed_set():
    with pytest.raises(ValidationError) as excinfo:
        PhaseRun(name="implement", kind="agent", status="in_flight")
    message = str(excinfo.value)
    for allowed in ("pending", "started", "done", "failed", "escalated"):
        assert allowed in message


def test_phase_rejects_an_unknown_kind():
    with pytest.raises(ValidationError) as excinfo:
        PhaseRun(name="implement", kind="wizard")
    message = str(excinfo.value)
    assert "agent" in message
    assert "deterministic" in message


def test_phase_requires_a_name():
    with pytest.raises(ValidationError) as excinfo:
        PhaseRun(kind="agent")
    assert "name" in str(excinfo.value)


def test_phase_carries_the_reason_it_failed():
    assert PhaseRun(name="verify", kind="deterministic").detail is None
    failed = PhaseRun(name="verify", kind="deterministic", status="failed", detail="OSError: gone")
    assert failed.detail == "OSError: gone"
    assert failed.model_dump(mode="json")["detail"] == "OSError: gone"


def test_subtask_holds_its_phases_in_order():
    subtask = SubtaskRun(
        card_id="1535b285",
        branch="m1/task-add-the-run-state-models-1535b285",
        base_branch="m1/task-add-paths-and-the-run-fdebc746",
        worktree_path=Path("/repo/.claude/worktrees/m1/task-add-the-run-state-models-1535b285"),
        status="started",
        phases=[
            PhaseRun(name="explore", kind="agent", status="done"),
            PhaseRun(name="implement", kind="agent", status="started"),
            PhaseRun(name="verify", kind="deterministic"),
        ],
    )
    assert [phase.name for phase in subtask.phases] == ["explore", "implement", "verify"]
    assert subtask.base_branch == "m1/task-add-paths-and-the-run-fdebc746"


def test_subtask_defaults_to_pending_with_no_worktree_yet():
    subtask = SubtaskRun(card_id="1535b285", branch="m1/task-add-the-run-state-models-1535b285", base_branch="main")
    assert subtask.status == "pending"
    assert subtask.worktree_path is None
    assert subtask.phases == []


def test_subtask_requires_a_card_id():
    with pytest.raises(ValidationError) as excinfo:
        SubtaskRun(branch="m1/x-1535b285", base_branch="main")
    assert "card_id" in str(excinfo.value)


def test_subtask_rejects_an_empty_card_id():
    with pytest.raises(ValidationError) as excinfo:
        SubtaskRun(card_id="", branch="m1/x-1535b285", base_branch="main")
    assert "card_id" in str(excinfo.value)


def test_story_rejects_a_negative_level():
    with pytest.raises(ValidationError) as excinfo:
        StoryRun(card_id="8831189b", title="Foundations", level=-1)
    assert "level" in str(excinfo.value)


CANONICAL_STATUSES = (
    "pending",
    "started",
    "done",
    "failed",
    "escalated",
    "stopped",
    "canceled",
)


def test_status_literal_is_canonical():
    (literal, *_) = typing.get_args(Status)
    assert typing.get_args(literal) == CANONICAL_STATUSES
    with pytest.raises(ValidationError) as excinfo:
        SubtaskRun(card_id="a3dd82f4", branch="m4/x-a3dd82f4", base_branch="main", status="halted")
    message = str(excinfo.value)
    for allowed in CANONICAL_STATUSES:
        assert f"'{allowed}'" in message
    assert "'cancelled'" not in message


def test_attempt_status_does_not_pick_up_stopped():
    with pytest.raises(ValidationError):
        Attempt(n=1, dispatch=a_dispatch(), status="stopped")


@pytest.mark.parametrize("status", [
    pytest.param("canceled", id="the canonical spelling is not an attempt status"),
    pytest.param("cancelled", id="the legacy spelling is not an attempt status"),
])
def test_attempt_status_does_not_pick_up_cancelled(status):
    assert typing.get_args(AttemptStatus) == (
        "started",
        "ok",
        "schema_invalid",
        "gate_failed",
        "harness_error",
    )
    with pytest.raises(ValidationError):
        Attempt(n=1, dispatch=a_dispatch(), status=status)


@pytest.mark.parametrize("status", [
    pytest.param("Cancelled", id="a title-case spelling is rejected"),
    pytest.param("CANCELLED", id="an upper-case spelling is rejected"),
    pytest.param(" cancelled", id="a leading space is rejected"),
    pytest.param("cancelled ", id="a trailing space is rejected"),
    pytest.param(None, id="none is rejected"),
    pytest.param(1, id="an int is rejected"),
    pytest.param(["cancelled"], id="a list is rejected"),
    pytest.param({}, id="a dict is rejected"),
])
def test_status_does_not_normalise_near_misses(status):
    with pytest.raises(ValidationError):
        SubtaskRun(card_id="a3dd82f4", branch="m9/x-a3dd82f4", base_branch="main", status=status)
