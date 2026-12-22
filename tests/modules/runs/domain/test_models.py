import json
import typing
from datetime import UTC, datetime
from pathlib import Path

import pytest
from pydantic import ValidationError

from unlit.kernel.logic.canceled import CANCELED, LEGACY_CANCELED
from unlit.modules.runs.domain.models import (
    Attempt,
    AttemptStatus,
    CheckConfig,
    Dispatch,
    HarnessAssignment,
    PhaseRun,
    Run,
    RunConfig,
    Status,
    StoryRun,
    SubtaskRun,
)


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


def test_minimal_run_needs_only_its_identity_fields():
    run = Run(
        id="run-2026-09-23-01",
        workflow="task",
        repo_dir=Path("/home/dev/agent-manager"),
        base_branch="main",
        branch_prefix="m1/",
    )
    assert run.status == "pending"
    assert run.started_at is None
    assert run.stories == []
    assert run.config.max_concurrent_stories == 4
    assert run.config.dry_run is False
    assert run.config.launcher == "direct"
    assert run.config.harness_map == {}


MILESTONE_ID = "9c44c2fb-0000-4000-8000-000000000000"


def test_a_run_without_a_milestone_id_defaults_to_none_and_a_given_one_round_trips():
    identity = dict(
        id="20260924T120000Z-9c44c2fb",
        workflow="milestone",
        repo_dir=Path("/home/dev/agent-manager"),
        base_branch="main",
        branch_prefix="m1/",
    )
    assert Run(**identity).milestone_id is None

    stamped = Run(**identity, milestone_id=MILESTONE_ID)
    restored = Run.model_validate(stamped.model_dump(mode="json"))
    assert restored.milestone_id == MILESTONE_ID
    assert restored == stamped

    old_line = stamped.model_dump(mode="json", exclude={"stories", "milestone_id"})
    assert "milestone_id" not in old_line
    assert Run.model_validate(old_line).milestone_id is None


def test_run_requires_an_id():
    with pytest.raises(ValidationError) as excinfo:
        Run(
            workflow="task",
            repo_dir=Path("/home/dev/agent-manager"),
            base_branch="main",
            branch_prefix="m1/",
        )
    assert [error["loc"] for error in excinfo.value.errors()] == [("id",)]


def test_run_rejects_an_empty_id():
    with pytest.raises(ValidationError) as excinfo:
        Run(
            id="",
            workflow="task",
            repo_dir=Path("/home/dev/agent-manager"),
            base_branch="main",
            branch_prefix="m1/",
        )
    assert [error["loc"] for error in excinfo.value.errors()] == [("id",)]


def test_run_rejects_a_non_list_stories():
    with pytest.raises(ValidationError) as excinfo:
        Run(
            id="run-2026-09-23-01",
            workflow="task",
            repo_dir=Path("/home/dev/agent-manager"),
            base_branch="main",
            branch_prefix="m1/",
            stories="8831189b",
        )
    assert "stories" in str(excinfo.value)


def test_run_config_accepts_a_populated_harness_map():
    config = RunConfig(
        max_concurrent_stories=3,
        dry_run=True,
        launcher="bwrap",
        harness_map={
            "coder": HarnessAssignment(harness="claude", model="sonnet"),
            "reviewer": {"harness": "claude", "model": "opus"},
        },
    )
    assert config.max_concurrent_stories == 3
    assert config.dry_run is True
    assert config.launcher == "bwrap"
    assert config.harness_map["coder"].model == "sonnet"
    assert config.harness_map["reviewer"].harness == "claude"


def test_run_config_rejects_zero_concurrency():
    with pytest.raises(ValidationError) as excinfo:
        RunConfig(max_concurrent_stories=0)
    assert "max_concurrent_stories" in str(excinfo.value)


def test_run_config_rejects_an_unknown_launcher():
    with pytest.raises(ValidationError) as excinfo:
        RunConfig(launcher="docker")
    message = str(excinfo.value)
    for allowed in ("direct", "bwrap", "unshare", "container"):
        assert allowed in message


def test_run_config_accepts_and_round_trips_the_unshare_launcher():
    config = RunConfig(launcher="unshare")
    assert config.launcher == "unshare"
    restored = RunConfig.model_validate_json(config.model_dump_json())
    assert restored.launcher == "unshare"
    assert restored == config


def test_run_config_rejects_a_harness_map_entry_missing_its_model():
    with pytest.raises(ValidationError) as excinfo:
        RunConfig(harness_map={"coder": {"harness": "claude"}})
    assert "model" in str(excinfo.value)


def test_run_config_story_id_defaults_to_none():
    assert RunConfig().story_id is None
    run = Run(
        id="run-2026-09-23-01",
        workflow="task",
        repo_dir=Path("/home/dev/agent-manager"),
        base_branch="main",
        branch_prefix="m1/",
    )
    assert run.config.story_id is None


def test_run_config_accepts_a_story_id():
    config = RunConfig(story_id="2aeb8b6e-b24f-4d4e-ab81-138f8d7dfbae")
    assert config.story_id == "2aeb8b6e-b24f-4d4e-ab81-138f8d7dfbae"
    assert config.model_dump(mode="json")["story_id"] == "2aeb8b6e-b24f-4d4e-ab81-138f8d7dfbae"
    assert RunConfig().model_dump(mode="json")["story_id"] is None


@pytest.mark.parametrize("value", [
    pytest.param(123, id="an int story id is rejected"),
    pytest.param(["2aeb8b6e"], id="a list story id is rejected"),
])
def test_run_config_rejects_a_non_string_story_id(value):
    with pytest.raises(ValidationError) as excinfo:
        RunConfig(story_id=value)
    assert "story_id" in str(excinfo.value)


def test_run_config_verify_defaults_to_an_empty_list_and_the_opt_out_to_false():
    first, second = RunConfig(), RunConfig()

    assert first.verify == []
    assert first.allow_no_verification is False
    first.verify.append("uv run pytest")
    assert second.verify == []


def test_run_config_keeps_a_verify_list_verbatim():
    suite = ["b", "a", "a", " x ", ""]

    dumped = RunConfig(verify=suite).model_dump(mode="json")

    assert dumped["verify"] == suite
    assert RunConfig.model_validate(dumped).verify == suite


@pytest.mark.parametrize("value", [
    pytest.param("true", id="a string verify is rejected"),
    pytest.param([1], id="a list of ints verify is rejected"),
    pytest.param(None, id="a none verify is rejected"),
])
def test_run_config_rejects_a_non_list_verify(value):
    with pytest.raises(ValidationError) as excinfo:
        RunConfig(verify=value)
    assert "verify" in str(excinfo.value)


def test_run_config_accepts_allow_no_verification_true():
    dumped = RunConfig(allow_no_verification=True).model_dump(mode="json")

    assert dumped["allow_no_verification"] is True
    assert RunConfig.model_validate(dumped).allow_no_verification is True


FALLBACK_WARNING = "isolation: none (bwrap and unshare are unavailable): agents can signal the engine"


def test_run_config_isolation_warning_defaults_to_none_and_round_trips():
    assert RunConfig().isolation_warning is None
    legacy = RunConfig().model_dump(mode="json")
    del legacy["isolation_warning"]
    assert RunConfig.model_validate(legacy).isolation_warning is None

    dumped = RunConfig(isolation_warning=FALLBACK_WARNING).model_dump(mode="json")

    assert dumped["isolation_warning"] == FALLBACK_WARNING
    assert RunConfig.model_validate(dumped).isolation_warning == FALLBACK_WARNING


IDENTITY_BASELINES = {
    Dispatch: dict(
        harness="claude",
        model="opus",
        role="coder",
        cwd=Path("/repo/wt"),
        prompt_path=Path("/runs/run-1/1535b285/implement.1/prompt.txt"),
        result_path=Path("/runs/run-1/1535b285/implement.1/result.json"),
    ),
    PhaseRun: dict(name="implement", kind="agent"),
    SubtaskRun: dict(card_id="1535b285", branch="m1/x-1535b285", base_branch="main"),
    StoryRun: dict(card_id="8831189b", title="Foundations", level=0),
    HarnessAssignment: dict(harness="claude", model="sonnet"),
    Run: dict(
        id="run-2026-09-23-01",
        workflow="task",
        repo_dir=Path("/home/dev/agent-manager"),
        base_branch="main",
        branch_prefix="m1/",
    ),
}


@pytest.mark.parametrize("record, field", [
    pytest.param(Dispatch, "harness", id="Dispatch.harness rejects an empty string"),
    pytest.param(Dispatch, "model", id="Dispatch.model rejects an empty string"),
    pytest.param(Dispatch, "role", id="Dispatch.role rejects an empty string"),
    pytest.param(PhaseRun, "name", id="PhaseRun.name rejects an empty string"),
    pytest.param(SubtaskRun, "card_id", id="SubtaskRun.card_id rejects an empty string"),
    pytest.param(SubtaskRun, "branch", id="SubtaskRun.branch rejects an empty string"),
    pytest.param(SubtaskRun, "base_branch", id="SubtaskRun.base_branch rejects an empty string"),
    pytest.param(StoryRun, "card_id", id="StoryRun.card_id rejects an empty string"),
    pytest.param(HarnessAssignment, "harness", id="HarnessAssignment.harness rejects an empty string"),
    pytest.param(HarnessAssignment, "model", id="HarnessAssignment.model rejects an empty string"),
    pytest.param(Run, "id", id="Run.id rejects an empty string"),
    pytest.param(Run, "workflow", id="Run.workflow rejects an empty string"),
    pytest.param(Run, "base_branch", id="Run.base_branch rejects an empty string"),
    pytest.param(Run, "branch_prefix", id="Run.branch_prefix rejects an empty string"),
])
def test_empty_identity_strings_are_rejected_everywhere(record, field):
    with pytest.raises(ValidationError) as excinfo:
        record(**{**IDENTITY_BASELINES[record], field: ""})
    assert [error["loc"] for error in excinfo.value.errors()] == [(field,)]


def a_full_run() -> Run:
    return Run(
        id="run-2026-09-23-01",
        workflow="milestone",
        repo_dir=Path("/home/dev/agent-manager"),
        base_branch="main",
        branch_prefix="m1/",
        status="started",
        started_at=datetime(2026, 9, 23, 10, 0, tzinfo=UTC),
        config=RunConfig(
            max_concurrent_stories=2,
            harness_map={"coder": HarnessAssignment(harness="claude", model="sonnet")},
        ),
        stories=[
            StoryRun(
                card_id="8831189b",
                title="Foundations: paths, run store and journal",
                level=0,
                status="started",
                tip_branch="m1/task-add-paths-and-the-run-fdebc746",
                subtasks=[
                    SubtaskRun(
                        card_id="fdebc746",
                        branch="m1/task-add-paths-and-the-run-fdebc746",
                        base_branch="main",
                        worktree_path=Path("/repo/.claude/worktrees/m1/task-add-paths-and-the-run-fdebc746"),
                        status="done",
                        phases=[
                            PhaseRun(
                                name="verify",
                                kind="deterministic",
                                status="done",
                                started_at=datetime(2026, 9, 23, 10, 5, tzinfo=UTC),
                                ended_at=datetime(2026, 9, 23, 10, 6, tzinfo=UTC),
                            )
                        ],
                    ),
                    SubtaskRun(
                        card_id="1535b285",
                        branch="m1/task-add-the-run-state-models-1535b285",
                        base_branch="m1/task-add-paths-and-the-run-fdebc746",
                        worktree_path=Path("/repo/.claude/worktrees/m1/task-add-the-run-state-models-1535b285"),
                        status="started",
                        phases=[
                            PhaseRun(
                                name="explore",
                                kind="agent",
                                status="done",
                                started_at=datetime(2026, 9, 23, 10, 10, tzinfo=UTC),
                                ended_at=datetime(2026, 9, 23, 10, 12, tzinfo=UTC),
                                attempts=[
                                    Attempt(
                                        n=1,
                                        dispatch=a_dispatch(),
                                        status="ok",
                                        exit_code=0,
                                        duration=31.25,
                                        prompt_path=Path("/runs/run-1/1535b285/explore.1/prompt.txt"),
                                        result_path=Path("/runs/run-1/1535b285/explore.1/result.json"),
                                        stdout_path=Path("/runs/run-1/1535b285/explore.1/stdout.log"),
                                    )
                                ],
                            ),
                            PhaseRun(
                                name="implement",
                                kind="agent",
                                status="started",
                                started_at=datetime(2026, 9, 23, 10, 13, tzinfo=UTC),
                                attempts=[Attempt(n=1, dispatch=a_dispatch())],
                            ),
                        ],
                    ),
                ],
            )
        ],
    )


def test_full_tree_preserves_nesting_and_subtask_order():
    run = a_full_run()
    assert [story.card_id for story in run.stories] == ["8831189b"]
    story = run.stories[0]
    assert story.level == 0
    assert [subtask.card_id for subtask in story.subtasks] == ["fdebc746", "1535b285"]
    in_progress = story.subtasks[1]
    assert [phase.name for phase in in_progress.phases] == ["explore", "implement"]
    assert in_progress.phases[1].attempts[0].dispatch.role == "coder"
    assert in_progress.phases[1].ended_at is None


def test_full_run_round_trips_through_json():
    run = a_full_run()
    assert Run.model_validate(run.model_dump(mode="json")) == run


def test_round_trip_survives_a_naive_started_at():
    naive = datetime.fromisoformat("2026-09-23T10:00:00")
    run = a_full_run().model_copy(update={"started_at": naive})
    restored = Run.model_validate(run.model_dump(mode="json"))
    assert restored.started_at == naive
    assert restored == run


def test_round_trip_keeps_an_in_flight_attempt_in_flight():
    run = a_full_run()
    restored = Run.model_validate(run.model_dump(mode="json"))
    attempt = restored.stories[0].subtasks[1].phases[1].attempts[0]
    assert attempt.status == "started"
    assert attempt.exit_code is None
    assert attempt.duration is None


def test_journal_coordinates_are_reachable_from_the_tree():
    run = a_full_run()
    subtask = run.stories[0].subtasks[1]
    phase = subtask.phases[1]
    attempt = phase.attempts[0]
    assert (run.id, subtask.card_id, phase.name, attempt.n) == ("run-2026-09-23-01", "1535b285", "implement", 1)


def test_unknown_fields_are_rejected_at_every_level():
    with pytest.raises(ValidationError) as excinfo:
        Run(
            id="run-2026-09-23-01",
            workflow="task",
            repo_dir=Path("/home/dev/agent-manager"),
            base_branch="main",
            branch_prefix="m1/",
            sequence=7,
        )
    assert "sequence" in str(excinfo.value)

    with pytest.raises(ValidationError) as excinfo:
        Attempt(n=1, dispatch=a_dispatch(), tokens=10)
    assert "tokens" in str(excinfo.value)

    with pytest.raises(ValidationError) as excinfo:
        PhaseRun(name="verify", kind="deterministic", finished_at=None)
    assert "finished_at" in str(excinfo.value)


def test_nested_collection_defaults_are_per_instance():
    first = Run(
        id="run-1",
        workflow="task",
        repo_dir=Path("/home/dev/agent-manager"),
        base_branch="main",
        branch_prefix="m1/",
    )
    second = Run(
        id="run-2",
        workflow="task",
        repo_dir=Path("/home/dev/agent-manager"),
        base_branch="main",
        branch_prefix="m1/",
    )
    first.stories.append(StoryRun(card_id="8831189b", title="Foundations", level=0))
    first.config.harness_map["coder"] = HarnessAssignment(harness="claude", model="sonnet")
    assert second.stories == []
    assert second.config.harness_map == {}
    assert first.config is not second.config


def test_every_status_carrying_model_accepts_stopped():
    assert PhaseRun(name="implement", kind="agent", status="stopped").status == "stopped"
    assert SubtaskRun(card_id="a3dd82f4", branch="m4/x-a3dd82f4", base_branch="main", status="stopped").status == "stopped"
    assert StoryRun(card_id="9bfb5ac2", title="Stop cleanly", level=0, status="stopped").status == "stopped"
    assert (
        Run(
            id="run-2026-09-24-01",
            workflow="task",
            repo_dir=Path("/home/dev/agent-manager"),
            base_branch="main",
            branch_prefix="m4/",
            status="stopped",
        ).status
        == "stopped"
    )


@pytest.mark.parametrize("status", [
    pytest.param(CANCELED, id="the canonical spelling loads and dumps as canceled at every depth"),
    pytest.param(LEGACY_CANCELED, id="the legacy spelling loads and dumps as canceled at every depth"),
])
def test_status_normalises_legacy_cancelled(status):
    phase = PhaseRun(name="implement", kind="agent", status=status)
    subtask = SubtaskRun(card_id="a3dd82f4", branch="m9/x-a3dd82f4", base_branch="main", status=status, phases=[phase])
    story = StoryRun(card_id="9bfb5ac2", title="Cancel", level=0, status=status, subtasks=[subtask])
    run = Run(
        id="run-2026-09-29-01",
        workflow="milestone",
        repo_dir=Path("/home/dev/agent-manager"),
        base_branch="main",
        branch_prefix="m9/",
        status=status,
        stories=[story],
    )
    assert phase.status == CANCELED
    assert subtask.status == CANCELED
    assert story.status == CANCELED
    assert run.status == CANCELED
    assert run.model_dump()["status"] == "canceled"
    assert run.model_dump()["stories"][0]["subtasks"][0]["phases"][0]["status"] == "canceled"

    reloaded = Run.model_validate_json(run.model_dump_json())
    assert reloaded.status == CANCELED
    assert reloaded.stories[0].status == CANCELED
    assert reloaded.stories[0].subtasks[0].status == CANCELED
    assert reloaded.stories[0].subtasks[0].phases[0].status == CANCELED


def test_status_normalises_legacy_cancelled_from_a_raw_payload():
    payload = {
        "id": "run-2026-09-29-01",
        "workflow": "milestone",
        "repo_dir": "/home/dev/agent-manager",
        "base_branch": "main",
        "branch_prefix": "m9/",
        "status": "cancelled",
    }
    assert Run.model_validate(payload).status == CANCELED
    assert Run.model_validate_json(json.dumps(payload)).status == CANCELED


def a_bare_run(**overrides) -> Run:
    fields = {
        "id": "run-2026-10-06-01",
        "workflow": "milestone",
        "repo_dir": Path("/home/dev/agent-manager"),
        "base_branch": "main",
        "branch_prefix": "m1",
    }
    fields.update(overrides)
    return Run(**fields)


def test_run_config_harness_timeouts_default_to_none_and_empty():
    config = RunConfig()
    assert config.harness_timeout is None
    assert config.harness_timeouts == {}
    run = a_bare_run()
    assert run.config.harness_timeout is None
    assert run.config.harness_timeouts == {}
    dumped = config.model_dump(mode="json")
    assert dumped["harness_timeout"] is None
    assert dumped["harness_timeouts"] == {}
    run_dumped = run.model_dump(mode="json")["config"]
    assert run_dumped["harness_timeout"] is None
    assert run_dumped["harness_timeouts"] == {}


def test_run_config_accepts_a_harness_timeout_and_per_phase_map():
    config = RunConfig(harness_timeout=900.0, harness_timeouts={"implement": 3600.0, "resolve": 600.0})
    assert config.harness_timeout == 900.0
    assert config.harness_timeouts == {"implement": 3600.0, "resolve": 600.0}
    dumped = config.model_dump(mode="json")
    assert dumped["harness_timeout"] == 900.0
    assert dumped["harness_timeouts"] == {"implement": 3600.0, "resolve": 600.0}
    assert RunConfig.model_validate(dumped) == config
    run = a_bare_run(config=config)
    assert Run.model_validate(run.model_dump(mode="json")) == run


def test_run_config_accepts_a_harness_timeout_below_the_cli_floor():
    config = RunConfig(harness_timeout=2.0, harness_timeouts={"implement": 2.0})
    assert config.harness_timeout == 2.0
    assert config.harness_timeouts == {"implement": 2.0}
    above = RunConfig(harness_timeout=86401.0)
    assert above.harness_timeout == 86401.0


@pytest.mark.parametrize("value", [
    pytest.param(float("nan"), id="a nan harness timeout is rejected"),
    pytest.param(float("inf"), id="an infinite harness timeout is rejected"),
    pytest.param(0, id="a zero harness timeout is rejected"),
    pytest.param(-1, id="a negative harness timeout is rejected"),
])
def test_run_config_rejects_a_non_finite_or_non_positive_harness_timeout(value):
    with pytest.raises(ValidationError) as excinfo:
        RunConfig(harness_timeout=value)
    assert "harness_timeout" in str(excinfo.value)

    with pytest.raises(ValidationError) as excinfo:
        RunConfig(harness_timeouts={"implement": value})
    assert "harness_timeouts" in str(excinfo.value)


def test_run_config_rejects_an_empty_phase_key():
    with pytest.raises(ValidationError) as excinfo:
        RunConfig(harness_timeouts={"": 600.0})
    assert "harness_timeouts" in str(excinfo.value)


def test_run_config_loads_a_payload_written_before_harness_timeouts():
    old_config = {
        "max_concurrent_stories": 2,
        "dry_run": False,
        "launcher": "direct",
        "harness_map": {},
        "story_id": None,
    }
    config = RunConfig.model_validate(old_config)
    assert config.harness_timeout is None
    assert config.harness_timeouts == {}
    old_run = {
        "id": "run-2026-10-06-01",
        "workflow": "milestone",
        "repo_dir": "/home/dev/agent-manager",
        "base_branch": "main",
        "branch_prefix": "m1",
        "status": "started",
        "config": old_config,
    }
    run = Run.model_validate(old_run)
    assert run.config.harness_timeout is None
    assert run.config.harness_timeouts == {}


@pytest.mark.parametrize("bad", [
    pytest.param(-1, id="a negative limit wait is rejected"),
    pytest.param(float("nan"), id="a nan limit wait is rejected"),
    pytest.param(float("inf"), id="an infinite limit wait is rejected"),
])
def test_run_config_max_limit_wait_defaults_to_five_hours_and_is_bounded_below(bad):
    assert RunConfig().max_limit_wait_hours == 5.0
    assert RunConfig(max_limit_wait_hours=0).max_limit_wait_hours == 0
    with pytest.raises(ValidationError):
        RunConfig(max_limit_wait_hours=bad)


def test_a_recorded_run_config_keeps_its_own_max_limit_wait():
    assert RunConfig(max_limit_wait_hours=1).max_limit_wait_hours == 1
    assert RunConfig.model_validate({"max_limit_wait_hours": 6}).max_limit_wait_hours == 6
    assert RunConfig.model_validate({}).max_limit_wait_hours == 5.0
    assert RunConfig.model_validate({"max_limit_wait_hours": 0.0}).max_limit_wait_hours == 0.0


@pytest.mark.parametrize("key, default", [
    pytest.param("max_concurrent_stories", 4, id="a payload without max_concurrent_stories loads 4"),
    pytest.param("dry_run", False, id="a payload without dry_run loads false"),
    pytest.param("launcher", "direct", id="a payload without launcher loads direct"),
    pytest.param("harness_map", {}, id="a payload without harness_map loads an empty map"),
    pytest.param("story_id", None, id="a payload without story_id loads none"),
    pytest.param("verify", [], id="a payload without verify loads an empty suite"),
    pytest.param("allow_no_verification", False, id="a payload without allow_no_verification loads false"),
    pytest.param("isolation_warning", None, id="a payload without isolation_warning loads none"),
    pytest.param("harness_timeout", None, id="a payload without harness_timeout loads none"),
    pytest.param("harness_timeouts", {}, id="a payload without harness_timeouts loads an empty map"),
    pytest.param("max_limit_wait_hours", 5.0, id="a payload without max_limit_wait_hours loads five hours"),
])
def test_a_run_config_payload_without_a_key_loads_its_default(key, default):
    payload = RunConfig().model_dump(mode="json")
    del payload[key]
    assert getattr(RunConfig.model_validate(payload), key) == default


def test_a_check_config_takes_the_defaults():
    config = CheckConfig(commands=["c"])

    assert (config.commands, config.max_fixes, config.protected) == (["c"], 2, [])


@pytest.mark.parametrize("payload", [
    pytest.param({"commands": []}, id="no-command"),
    pytest.param({"commands": [""]}, id="an-empty-command"),
    pytest.param({"commands": ["c", ""]}, id="an-empty-command-after-a-good-one"),
    pytest.param({}, id="commands-missing"),
    pytest.param({"commands": ["c"], "max_fixes": 0}, id="max-fixes-zero"),
    pytest.param({"commands": ["c"], "max_fixes": 6}, id="max-fixes-six"),
    pytest.param({"commands": ["c"], "patterns": ["*.py"]}, id="an-unknown-key"),
])
def test_a_check_config_out_of_bounds_is_refused(payload):
    with pytest.raises(ValidationError):
        CheckConfig.model_validate(payload)


@pytest.mark.parametrize("max_fixes", [
    pytest.param(1, id="one"),
    pytest.param(5, id="five"),
])
def test_a_check_config_takes_its_bounds(max_fixes):
    assert CheckConfig(commands=["c"], max_fixes=max_fixes).max_fixes == max_fixes


def test_a_check_config_is_frozen():
    config = CheckConfig(commands=["c"])

    with pytest.raises(ValidationError):
        config.max_fixes = 3


def test_a_check_config_round_trips_through_json():
    config = CheckConfig(commands=["uv run pytest -q", "uv run ruff check"], max_fixes=4, protected=["tests/x.py"])

    assert (
        CheckConfig.model_validate(config.model_dump(mode="json")),
        CheckConfig.model_validate_json(config.model_dump_json()),
    ) == (config, config)


def test_a_check_config_keeps_its_own_lists():
    commands = ["c"]
    protected = ["p.py"]
    config = CheckConfig(commands=commands, protected=protected)

    commands.append("d")
    protected.append("q.py")

    assert (config.commands, config.protected) == (["c"], ["p.py"])


TODAYS_CONFIG_DUMP = {
    "max_concurrent_stories": 4,
    "dry_run": False,
    "launcher": "direct",
    "harness_map": {},
    "story_id": None,
    "verify": [],
    "allow_no_verification": False,
    "isolation_warning": None,
    "harness_timeout": None,
    "harness_timeouts": {},
    "max_limit_wait_hours": 5.0,
}
A_CHECKER = CheckConfig(commands=["c1", "c2"], max_fixes=3, protected=["a/"])
A_CHECKER_DUMP = {"commands": ["c1", "c2"], "max_fixes": 3, "protected": ["a/"]}


def test_a_config_without_a_checker_dumps_without_the_key():
    config = RunConfig()

    assert (config.model_dump(mode="json"), config.model_dump(), json.loads(config.model_dump_json())) == (
        TODAYS_CONFIG_DUMP, TODAYS_CONFIG_DUMP, TODAYS_CONFIG_DUMP,
    )


def test_a_config_with_a_checker_round_trips():
    config = RunConfig(check=A_CHECKER)
    dumped = config.model_dump(mode="json")

    assert dumped == {**TODAYS_CONFIG_DUMP, "check": A_CHECKER_DUMP}
    assert config.model_dump()["check"] == A_CHECKER_DUMP
    assert json.loads(config.model_dump_json())["check"] == A_CHECKER_DUMP
    assert (RunConfig.model_validate(dumped), RunConfig.model_validate_json(config.model_dump_json())) == (config, config)


def test_a_stored_config_without_the_key_loads():
    assert RunConfig().check is None
    assert RunConfig.model_validate({}).check is None
    assert RunConfig.model_validate(TODAYS_CONFIG_DUMP).check is None
    assert RunConfig.model_validate_json(json.dumps(TODAYS_CONFIG_DUMP)).check is None


def test_a_run_without_a_checker_dumps_its_config_without_the_key():
    run = a_bare_run()

    assert "check" not in run.model_dump(mode="json", exclude={"stories"})["config"]
    assert "check" not in run.model_dump()["config"]
    assert "check" not in json.loads(run.model_dump_json())["config"]

    checked = a_bare_run(config=RunConfig(check=A_CHECKER))
    upsert = checked.model_dump(mode="json", exclude={"stories"})

    assert upsert["config"]["check"] == A_CHECKER_DUMP
    assert json.loads(checked.model_dump_json())["config"]["check"] == A_CHECKER_DUMP
    assert Run.model_validate_json(checked.model_dump_json()) == checked
    assert Run.model_validate({**upsert, "stories": []}) == checked


@pytest.mark.parametrize("payload", [
    pytest.param({"check": {"commands": []}}, id="no-command"),
    pytest.param({"check": {"commands": ["c"], "x": 1}}, id="an-unknown-key"),
    pytest.param({"check": {"commands": ["c"], "max_fixes": 6}}, id="max-fixes-six"),
    pytest.param({"check": "uv run pytest -q"}, id="not-an-object"),
])
def test_a_stored_config_with_a_broken_checker_is_refused(payload):
    with pytest.raises(ValidationError):
        RunConfig.model_validate(payload)


def test_a_stored_config_with_a_null_checker_loads_none():
    assert RunConfig.model_validate({"check": None}).check is None
    assert "check" not in RunConfig.model_validate({"check": None}).model_dump(mode="json")


def test_a_config_with_a_checker_honours_the_dump_filters():
    config = RunConfig(check=A_CHECKER)
    cleared = config.model_copy(update={"check": None})

    assert config.model_dump(mode="json", exclude_none=True)["check"] == A_CHECKER_DUMP
    assert "check" not in config.model_dump(mode="json", exclude={"check"})
    assert cleared.model_dump(mode="json") == TODAYS_CONFIG_DUMP
    assert config.model_copy(update={"verify": ["v"]}).check == A_CHECKER


AN_EDITS = {"name": "task", "remove": ["validate_plan"]}
A_LOADED_PROMPT_EDITS = {
    "name": "task",
    "steps": ["plan", "changelog"],
    "step": {"changelog": {"after": "plan", "prompt": {"path": "p.md", "text": "Write the changelog.\n"}}},
}


def test_a_config_with_no_edits_dumps_as_it_did():
    config = RunConfig()

    assert (config.model_dump(mode="json"), config.model_dump(), json.loads(config.model_dump_json())) == (
        TODAYS_CONFIG_DUMP, TODAYS_CONFIG_DUMP, TODAYS_CONFIG_DUMP,
    )
    assert "task_edits" not in config.model_dump_json()
    assert (
        RunConfig.model_validate({}).task_edits,
        RunConfig.model_validate(TODAYS_CONFIG_DUMP).task_edits,
        RunConfig.model_validate_json(json.dumps(TODAYS_CONFIG_DUMP)).task_edits,
        RunConfig.model_validate({"task_edits": None}).task_edits,
    ) == (None, None, None, None)
    assert RunConfig.model_validate({"task_edits": None}).model_dump(mode="json") == TODAYS_CONFIG_DUMP


@pytest.mark.parametrize("edits", [
    pytest.param(AN_EDITS, id="a-removal"),
    pytest.param(A_LOADED_PROMPT_EDITS, id="a-loaded-prompt"),
])
def test_a_config_with_edits_round_trips(edits):
    config = RunConfig(task_edits=edits)
    dumped = config.model_dump(mode="json")
    through_json = RunConfig.model_validate_json(config.model_dump_json())

    assert dumped == {**TODAYS_CONFIG_DUMP, "task_edits": edits}
    assert config.model_dump()["task_edits"] == edits
    assert json.loads(config.model_dump_json())["task_edits"] == edits
    assert (RunConfig.model_validate(dumped), through_json) == (config, config)
    assert through_json.task_edits == edits


OWN_STEPS_OUT_OF_NAME_ORDER = {
    "name": "task",
    "step": {
        "zed": {"after": "implement", "run": ["true"]},
        "alpha": {"after": "implement", "run": ["true"]},
        "lint": {"after": "review", "run": ["true"]},
        "build": {"after": "lint", "run": ["true"]},
    },
}
"""A flow whose own steps are written out of their names' order: two on one anchor, and a chain whose later step sorts
first."""


def test_the_step_order_survives_a_store_that_sorts_keys():
    config = RunConfig(task_edits=OWN_STEPS_OUT_OF_NAME_ORDER)
    stored = json.dumps(config.model_dump(mode="json"), sort_keys=True)

    loaded = RunConfig.model_validate_json(stored)

    assert list(loaded.task_edits["step"]) == ["zed", "alpha", "lint", "build"]
    assert loaded == config
    assert config.model_dump(mode="json")["task_step_order"] == ["zed", "alpha", "lint", "build"]


@pytest.mark.parametrize("edits", [
    pytest.param(AN_EDITS, id="no-step-table"),
    pytest.param(A_LOADED_PROMPT_EDITS, id="one-step-table"),
])
def test_a_flow_with_fewer_than_two_step_tables_dumps_no_order(edits):
    assert "task_step_order" not in RunConfig(task_edits=edits).model_dump(mode="json")


@pytest.mark.parametrize("payload", [
    pytest.param({"task_step_order": ["zed"], "task_edits": OWN_STEPS_OUT_OF_NAME_ORDER}, id="missing-a-name"),
    pytest.param({"task_step_order": ["zed", "alpha", "lint", "build", "x"], "task_edits": OWN_STEPS_OUT_OF_NAME_ORDER}, id="extra-name"),
    pytest.param({"task_step_order": ["zed"]}, id="no-edits"),
    pytest.param({"task_step_order": "zed", "task_edits": OWN_STEPS_OUT_OF_NAME_ORDER}, id="not-a-list"),
])
def test_a_step_order_that_does_not_name_the_step_tables_is_refused(payload):
    with pytest.raises(ValidationError, match="task_step_order must name exactly the tables of task_edits.step"):
        RunConfig.model_validate(payload)


def test_a_loaded_prompt_keeps_its_text_byte_for_byte():
    config = RunConfig(task_edits=A_LOADED_PROMPT_EDITS)

    loaded = RunConfig.model_validate_json(config.model_dump_json())

    assert loaded.task_edits["step"]["changelog"]["prompt"]["text"] == "Write the changelog.\n"


def test_a_run_without_edits_dumps_its_config_without_the_key():
    run = a_bare_run()

    assert "task_edits" not in run.model_dump(mode="json", exclude={"stories"})["config"]
    assert "task_edits" not in run.model_dump()["config"]
    assert "task_edits" not in json.loads(run.model_dump_json())["config"]

    edited = a_bare_run(config=RunConfig(task_edits=AN_EDITS))
    upsert = edited.model_dump(mode="json", exclude={"stories"})

    assert upsert["config"]["task_edits"] == AN_EDITS
    assert json.loads(edited.model_dump_json())["config"]["task_edits"] == AN_EDITS
    assert Run.model_validate_json(edited.model_dump_json()) == edited
    assert Run.model_validate({**upsert, "stories": []}) == edited


@pytest.mark.parametrize("check, task_edits, expected", [
    pytest.param(None, None, TODAYS_CONFIG_DUMP, id="neither"),
    pytest.param(A_CHECKER, None, {**TODAYS_CONFIG_DUMP, "check": A_CHECKER_DUMP}, id="checker-only"),
    pytest.param(None, AN_EDITS, {**TODAYS_CONFIG_DUMP, "task_edits": AN_EDITS}, id="edits-only"),
    pytest.param(A_CHECKER, AN_EDITS, {**TODAYS_CONFIG_DUMP, "check": A_CHECKER_DUMP, "task_edits": AN_EDITS},
                 id="both"),
])
def test_the_checker_and_the_edits_are_left_out_apart(check, task_edits, expected):
    config = RunConfig(check=check, task_edits=task_edits)

    assert (config.model_dump(mode="json"), config.model_dump(), json.loads(config.model_dump_json())) == (
        expected, expected, expected,
    )


@pytest.mark.parametrize("value", [
    pytest.param(["x"], id="a-list"),
    pytest.param("x", id="a-string"),
])
def test_a_stored_edits_value_that_is_not_an_object_is_refused(value):
    with pytest.raises(ValidationError) as raised:
        RunConfig.model_validate({"task_edits": value})

    assert [error["type"] for error in raised.value.errors()] == ["dict_type"]
