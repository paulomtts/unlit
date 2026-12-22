import math
from dataclasses import FrozenInstanceError
from datetime import UTC, datetime
from pathlib import Path

import pytest
from pydantic import BaseModel, ConfigDict, ValidationError

from unlit.modules.workflow.domain.dispatch import (
    DEFAULT_TIMEOUT,
    LIMIT_MARGIN,
    LIMIT_POLL,
    MAX_LIMIT_WAITS,
    STDOUT_NAME,
    UNKNOWN_RESET_BACKOFF,
    UNKNOWN_RESET_RETRIES,
    Adopted,
    Dispatch,
    HarnessAssignment,
    HarnessNames,
    RunnerSettings,
    Verdict,
)
from unlit.modules.workflow.domain.journal import PhaseRecord, RecordedPhase, RecordedRun, RecordedSubtask

RESULT = Path("/data/unlit/runs/r1/bf8e415b/explore.1/result.json")
BASE = {
    "harness": "claude",
    "model": "sonnet",
    "role": "explorer",
    "cwd": Path("/w/task-bf8e415b"),
    "prompt_path": Path("/data/unlit/runs/r1/bf8e415b/explore.1/prompt.txt"),
    "result_path": RESULT,
}


class SummaryResult(BaseModel):
    model_config = ConfigDict(extra="forbid")

    summary: str
    ok: bool = True


@pytest.mark.parametrize("text, then", [
    pytest.param('{"summary": "explored the tree", "ok": true}',
                 Verdict("ok", result={"summary": "explored the tree", "ok": True}),
                 id="valid json the model accepts is ok with its json dump"),
    pytest.param("I could not produce JSON, sorry.",
                 Verdict("schema_invalid", detail=f"{RESULT} is not valid JSON: Expecting value: line 1 column 1 (char 0)"),
                 id="text that is not json is schema_invalid"),
])
def test_of_result_text(text, then):
    assert Verdict.of_result_text(RESULT, text, SummaryResult) == then


def test_json_the_model_refuses_is_schema_invalid_with_the_models_own_text():
    with pytest.raises(ValidationError) as refused:
        SummaryResult.model_validate({"ok": True})

    verdict = Verdict.of_result_text(RESULT, '{"ok": true}', SummaryResult)

    assert verdict == Verdict("schema_invalid", detail=str(refused.value))
    assert "summary" in verdict.detail


@pytest.mark.parametrize("fields", [
    pytest.param({**BASE, "harness": ""}, id="an empty harness"),
    pytest.param({**BASE, "model": ""}, id="an empty model"),
    pytest.param({**BASE, "role": ""}, id="an empty role"),
    pytest.param({**BASE, "timeout": 0}, id="a timeout of 0"),
    pytest.param({**BASE, "timeout": -1.0}, id="a negative timeout"),
    pytest.param({**BASE, "timeout": math.inf}, id="a timeout of inf"),
    pytest.param({**BASE, "timeout": math.nan}, id="a timeout of nan"),
    pytest.param({**BASE, "launcher": "direct"}, id="an unknown key"),
])
def test_the_dispatch_record_refuses(fields):
    with pytest.raises(ValidationError):
        Dispatch(**fields)


def test_the_dispatch_record_defaults_its_timeout():
    assert Dispatch(**BASE).timeout == DEFAULT_TIMEOUT == 1800.0


def test_the_dispatch_record_cannot_be_changed():
    record = Dispatch(**BASE)

    with pytest.raises(ValidationError):
        record.timeout = 90.0


@pytest.mark.parametrize("fields", [
    pytest.param({"harness": "", "model": "sonnet"}, id="an empty harness"),
    pytest.param({"harness": "claude", "model": ""}, id="an empty model"),
    pytest.param({"harness": "claude", "model": "sonnet", "role": "explorer"}, id="an unknown key"),
])
def test_a_harness_assignment_refuses_an_empty_name(fields):
    with pytest.raises(ValidationError):
        HarnessAssignment(**fields)


SETTINGS = RunnerSettings(story_id="2143808b", card_id="bf8e415b", run_folder=Path("/data/unlit/runs/r1"),
                          launcher_mode="direct")


def test_the_log_of_an_attempt_is_stdout_log():
    assert STDOUT_NAME == "stdout.log"


def test_the_runner_settings_default_to_no_assignment_and_no_timeouts():
    assert (dict(SETTINGS.harness_map), SETTINGS.harness_timeout, dict(SETTINGS.harness_timeouts)) == ({}, None, {})


def test_the_runner_settings_cannot_be_changed():
    with pytest.raises(FrozenInstanceError):
        SETTINGS.harness_timeout = 5.0


def test_harness_names_compare_by_value():
    assert HarnessNames(frozenset({"claude", "fake"}), "claude") == HarnessNames(frozenset({"fake", "claude"}), "claude")


def test_adopted_is_a_frozen_plain_value():
    adopted = Adopted({"summary": "explored"}, 2, "r0")

    assert ((adopted.result, adopted.attempt, adopted.source_run), adopted == Adopted({"summary": "explored"}, 2, "r0"),
            adopted == Adopted({"summary": "explored"}, 3, "r0")) == (({"summary": "explored"}, 2, "r0"), True, False)
    with pytest.raises(FrozenInstanceError):
        adopted.attempt = 3


def test_the_runner_settings_limit_defaults():
    assert ((SETTINGS.max_limit_wait_hours, SETTINGS.limit_margin, SETTINGS.unknown_reset_backoff, SETTINGS.poll_interval),
            (MAX_LIMIT_WAITS, LIMIT_MARGIN, UNKNOWN_RESET_BACKOFF, UNKNOWN_RESET_RETRIES, LIMIT_POLL)) == (
        (0.0, 60.0, 3600.0, 5.0), (5, 60.0, 3600.0, 5, 5.0))


STARTED = datetime(2026, 12, 2, 2, 7, tzinfo=UTC)
RECORDED_PHASE = RecordedPhase(PhaseRecord("explore", "agent", "done", STARTED, STARTED, None), ())
RECORDED_SUBTASK = RecordedSubtask("2143808b", "bf8e415b", (RECORDED_PHASE,))


@pytest.mark.parametrize("value, name", [
    pytest.param(RECORDED_PHASE, "attempts", id="a recorded phase"),
    pytest.param(RECORDED_SUBTASK, "phases", id="a recorded subtask"),
    pytest.param(RecordedRun("r0", (RECORDED_SUBTASK,)), "subtasks", id="a recorded run"),
])
def test_the_recorded_values_are_frozen(value, name):
    with pytest.raises(FrozenInstanceError):
        setattr(value, name, ())
